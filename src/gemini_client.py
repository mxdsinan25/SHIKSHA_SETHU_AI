"""Google Gemini API client wrapper using the official google-genai SDK."""

from __future__ import annotations

import os
from io import BytesIO
from typing import Callable, TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field

T = TypeVar("T")

DEFAULT_MODEL = "gemini-2.5-flash"
FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]

SUPPORTED_LANGUAGES = [
    "English",
    "Kannada",
    "Hindi",
    "Tamil",
    "Telugu",
    "Marathi",
    "Bengali",
]

DIFFICULTY_LEVELS = [
    "Beginner",
    "Intermediate",
    "Advanced",
]


class GeminiConfigError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or unconfigured."""


class QuizQuestion(BaseModel):
    """Single multiple-choice question returned by Gemini structured output."""

    question: str = Field(description="Clear conceptual question in the target language")
    options: list[str] = Field(
        description="Exactly 4 distinct answer choices",
        min_length=4,
        max_length=4,
    )
    correct_index: int = Field(
        description="0-based index (0, 1, 2, or 3) of the correct option",
        ge=0,
        le=3,
    )
    concept_tag: str = Field(
        description="Short 2-4 word sub-concept label tested by this question"
    )


class QuizResponse(BaseModel):
    """Structured 5-question quiz payload."""

    topic: str
    language: str
    difficulty: str
    questions: list[QuizQuestion] = Field(
        description="List of multiple-choice questions",
        min_length=1,
    )


class WrongAnswerFeedback(BaseModel):
    """Personalized coaching feedback for an incorrect quiz answer."""

    why_wrong: str = Field(
        description="Encouraging explanation of why the selected option is incorrect"
    )
    correct_concept: str = Field(
        description="Clear explanation of the right concept and correct option"
    )
    memory_tip: str = Field(
        description="Simple mnemonic, analogy, or rule of thumb to remember it"
    )


def has_valid_api_key() -> bool:
    """Return True if a non-placeholder GEMINI_API_KEY is available in the environment."""
    load_dotenv()
    key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    return bool(key) and key != "your_api_key_here" and key != "your_gemini_api_key_here"


class GeminiClient:
    """Handles all Google Gemini API interactions for Shiksha Setu AI 2.0."""

    def __init__(
        self,
        api_key: str | None = None,
        default_model: str = DEFAULT_MODEL,
    ) -> None:
        load_dotenv()
        resolved_key = (api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
        if not resolved_key or resolved_key in {"your_api_key_here", "your_gemini_api_key_here"}:
            raise GeminiConfigError(
                "GEMINI_API_KEY is not configured. Add it to your .env file to enable AI features."
            )
        self._client = genai.Client(api_key=resolved_key)
        self.default_model = default_model
        self._active_model = default_model

    @property
    def active_model(self) -> str:
        """Return the model currently succeeding for API calls."""
        return self._active_model

    def extract_text_from_pdf(self, pdf_bytes: bytes, filename: str) -> tuple[str, str]:
        """Transcribe text, formulas, and diagrams from scanned or image-based PDFs."""
        ocr_prompt = (
            f"Read every page of '{filename}' carefully. "
            "Transcribe all printed or handwritten study notes accurately, preserve headings, "
            "formulas, and bullet points, and briefly describe any important diagrams, "
            "graphs, or labeled figures in plain text so a student can study and be quizzed on them. "
            "Prefix each page clearly as [Page N]."
        )
        inline_limit_bytes = 18 * 1024 * 1024

        def _invoke(model_name: str) -> str:
            if len(pdf_bytes) <= inline_limit_bytes:
                pdf_part = types.Part.from_bytes(
                    data=pdf_bytes,
                    mime_type="application/pdf",
                )
                response = self._client.models.generate_content(
                    model=model_name,
                    contents=[pdf_part, ocr_prompt],
                    config=types.GenerateContentConfig(temperature=0.1),
                )
            else:
                uploaded = self._client.files.upload(
                    file=BytesIO(pdf_bytes),
                    config={"mime_type": "application/pdf", "display_name": filename},
                )
                try:
                    response = self._client.models.generate_content(
                        model=model_name,
                        contents=[uploaded, ocr_prompt],
                        config=types.GenerateContentConfig(temperature=0.1),
                    )
                finally:
                    if getattr(uploaded, "name", None):
                        try:
                            self._client.files.delete(name=uploaded.name)
                        except Exception:
                            pass

            if not response.text:
                raise RuntimeError("Gemini Vision could not extract text from this PDF.")
            return response.text.strip()

        return self._execute_with_fallback(_invoke)

    def generate_explanation(
        self,
        topic: str,
        difficulty: str,
        language: str,
        notes_text: str = "",
    ) -> tuple[str, str]:
        """Generate a personalized vernacular explanation grounded in optional study notes."""
        notes_block = ""
        if notes_text.strip():
            notes_block = (
                "\nUploaded Study Notes (ground your explanation, examples, and definitions in this material):\n"
                f"\"\"\"\n{notes_text.strip()[:14000]}\n\"\"\"\n"
            )

        topic_line = topic.strip() or "Key concepts from the uploaded study notes"
        prompt = f"""
You are Shiksha Setu AI 2.0 ("Learn in Your Language. Understand Your Way."), a warm, crystal-clear personal tutor.

Focus Topic / Goal: {topic_line}
Difficulty Level: {difficulty}
Preferred Language: {language}
{notes_block}
Instructions:
1. Write the ENTIRE response in {language}. For technical terms, include the English term in parentheses if helpful for exams.
2. Tailor depth strictly to "{difficulty}" level.
3. If uploaded study notes are provided, prioritize teaching the concepts, terminology, and details from those notes accurately.
4. Structure the response cleanly in Markdown with these sections:
   - **Core Concept (Simple Explanation)**
   - **Real-World Analogy** (relatable everyday example)
   - **Step-by-Step Breakdown** (numbered points)
   - **Worked Example / Practical Illustration**
   - **Quick Summary & Key Takeaways** (3 bullet points)
""".strip()

        def _invoke(model_name: str) -> str:
            response = self._client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.4),
            )
            if not response.text:
                raise RuntimeError("Gemini returned an empty explanation.")
            return response.text.strip()

        return self._execute_with_fallback(_invoke)

    def answer_followup(
        self,
        topic: str,
        difficulty: str,
        language: str,
        explanation_context: str,
        chat_history: list[dict[str, str]],
        user_question: str,
        notes_text: str = "",
    ) -> tuple[str, str]:
        """Answer a student's follow-up doubt grounded in the explanation and uploaded notes."""
        recent_turns = "\n".join(
            f"{msg['role'].capitalize()}: {msg['content']}"
            for msg in chat_history[-6:]
        )
        notes_excerpt = (
            f"\nReference Study Notes:\n\"\"\"\n{notes_text.strip()[:8000]}\n\"\"\"\n"
            if notes_text.strip()
            else ""
        )
        prompt = f"""
You are Shiksha Setu AI 2.0 continuing a tutoring session.

Topic: {topic}
Difficulty: {difficulty}
Response Language: {language}

Original Explanation Summary:
{explanation_context[:2500]}
{notes_excerpt}
Recent Conversation:
{recent_turns or "(None yet)"}

Student's New Question:
{user_question}

Instructions:
- Reply completely in {language}.
- Be concise, encouraging, and directly address the student's question using the study notes if provided.
""".strip()

        def _invoke(model_name: str) -> str:
            response = self._client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.35),
            )
            if not response.text:
                raise RuntimeError("Gemini returned an empty reply.")
            return response.text.strip()

        return self._execute_with_fallback(_invoke)

    def generate_quiz(
        self,
        topic: str,
        difficulty: str,
        language: str,
        num_questions: int = 5,
        notes_text: str = "",
    ) -> tuple[QuizResponse, str]:
        """Generate structured multiple-choice questions from a topic or uploaded notes."""
        target_count = max(1, min(int(num_questions), 25))
        notes_block = (
            "\nSource Study Notes (base the questions directly on these notes):\n"
            f"\"\"\"\n{notes_text.strip()[:14000]}\n\"\"\"\n"
            if notes_text.strip()
            else ""
        )
        topic_line = topic.strip() or "Uploaded Study Notes"
        prompt = f"""
Create a {target_count}-question multiple-choice quiz for a student studying:
Topic: {topic_line}
Difficulty: {difficulty}
Language: {language}
{notes_block}
Requirements:
1. Generate EXACTLY {target_count} unique question(s) in the `questions` list.
2. Write every question, all 4 options, and the concept_tag in {language}.
3. Each question must have exactly 4 distinct options and a valid correct_index (0, 1, 2, or 3).
4. Test conceptual understanding and practical application from the material rather than rote trivia.
5. Keep difficulty aligned with "{difficulty}".
""".strip()

        def _invoke(model_name: str) -> QuizResponse:
            response = self._client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=QuizResponse,
                    temperature=0.4,
                ),
            )
            if not response.text:
                raise RuntimeError("Gemini returned an empty quiz.")
            parsed = QuizResponse.model_validate_json(response.text)
            if len(parsed.questions) > target_count:
                parsed = parsed.model_copy(
                    update={"questions": parsed.questions[:target_count]}
                )
            return parsed

        return self._execute_with_fallback(_invoke)

    def explain_wrong_answer(
        self,
        topic: str,
        language: str,
        question: str,
        options: list[str],
        chosen_index: int,
        correct_index: int,
    ) -> tuple[WrongAnswerFeedback, str]:
        """Explain why an incorrect answer was wrong and how to remember the right concept."""
        chosen_text = options[chosen_index] if 0 <= chosen_index < len(options) else "Unknown"
        correct_text = options[correct_index] if 0 <= correct_index < len(options) else "Unknown"
        prompt = f"""
You are Shiksha Setu AI 2.0 giving personalized, encouraging feedback on a missed quiz question.

Topic: {topic}
Output Language: {language}
Question: {question}
Student's Chosen (Incorrect) Option: {chosen_text}
Correct Option: {correct_text}

Instructions:
1. Write ALL fields completely in {language}.
2. Warmly explain WHY the student's chosen option is wrong (do not just say "it's wrong").
3. Explain the correct concept clearly.
4. Give a crisp memory tip or analogy so the student never misses this again.
""".strip()

        def _invoke(model_name: str) -> WrongAnswerFeedback:
            response = self._client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=WrongAnswerFeedback,
                    temperature=0.3,
                ),
            )
            if not response.text:
                raise RuntimeError("Gemini returned empty feedback.")
            return WrongAnswerFeedback.model_validate_json(response.text)

        return self._execute_with_fallback(_invoke)

    def _execute_with_fallback(self, fn: Callable[[str], T]) -> tuple[T, str]:
        """Try active/default model first and fall back smoothly if unavailable."""
        candidates: list[str] = [self._active_model]
        for fallback in [self.default_model, *FALLBACK_MODELS]:
            if fallback not in candidates:
                candidates.append(fallback)

        last_exc: Exception | None = None
        for model_name in candidates:
            try:
                result = fn(model_name)
                self._active_model = model_name
                return result, model_name
            except (genai_errors.APIError, RuntimeError, ValueError) as exc:
                last_exc = exc
                message = str(exc)
                # Do not retry other models on auth errors; fail immediately with a clear message.
                if "API_KEY_INVALID" in message or "API key not valid" in message:
                    break
                continue

        raise RuntimeError(self._format_error(last_exc))

    @staticmethod
    def _format_error(exc: Exception | None) -> str:
        """Convert raw SDK exceptions into clean, student-friendly messages."""
        if exc is None:
            return "Unknown Gemini API error."
        msg = str(exc)
        if "API_KEY_INVALID" in msg or "API key not valid" in msg:
            return "Invalid GEMINI_API_KEY. Please double-check your .env file."
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            return "Gemini API rate limit reached. Please wait a moment and try again."
        if "ConnectError" in msg or "getaddrinfo" in msg:
            return "Unable to reach Gemini API. Please check your internet connection."
        return f"Gemini API error: {msg[:240]}"
