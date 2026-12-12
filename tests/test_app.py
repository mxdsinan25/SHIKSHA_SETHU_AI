"""Unit tests for Shiksha Setu AI 2.0 modules."""

from __future__ import annotations

import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from docx import Document
from PIL import Image, ImageDraw
from pptx import Presentation

from src.auth import (
    SECURITY_QUESTIONS,
    AuthError,
    authenticate_user,
    get_recovery_question,
    register_user,
    reset_password_with_answer,
)
from src.database import (
    delete_quiz_attempt,
    delete_topic_studied,
    delete_uploaded_note,
    get_dashboard_summary,
    get_note_by_id,
    get_quiz_attempts,
    get_topics_studied,
    get_uploaded_notes,
    get_user_theme,
    init_db,
    log_topic_studied,
    reset_all_progress,
    save_quiz_attempt,
    save_uploaded_note,
    save_user_theme,
    update_topic_notes,
)
from src.document_parser import DocumentParseError, parse_uploaded_file
from src.gemini_client import (
    DEFAULT_MODEL,
    GeminiClient,
    GeminiConfigError,
    QuizQuestion,
    QuizResponse,
    WrongAnswerFeedback,
)


class DocumentParserTests(unittest.TestCase):
    """Verify extraction across TXT, DOCX, PPTX, DOC/RTF, and unsupported files."""

    def test_parse_txt(self) -> None:
        parsed = parse_uploaded_file(BytesIO(b"Operating System\n\nScheduling basics"), "os.txt")
        self.assertEqual(parsed.file_type, "TXT")
        self.assertIn("Scheduling basics", parsed.text)
        self.assertEqual(parsed.unit_count, 2)

    def test_parse_docx(self) -> None:
        buf = BytesIO()
        doc = Document()
        doc.add_paragraph("Database Normalization")
        doc.add_paragraph("1NF removes repeating groups.")
        doc.save(buf)
        buf.seek(0)

        parsed = parse_uploaded_file(buf, "dbms.docx")
        self.assertEqual(parsed.file_type, "DOCX")
        self.assertIn("Database Normalization", parsed.text)
        self.assertIn("1NF removes repeating groups.", parsed.text)

    def test_parse_pptx(self) -> None:
        buf = BytesIO()
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Computer Networks"
        slide.placeholders[1].text = "TCP ensures reliable delivery."
        prs.save(buf)
        buf.seek(0)

        parsed = parse_uploaded_file(buf, "networks.pptx")
        self.assertEqual(parsed.file_type, "PPTX")
        self.assertEqual(parsed.unit_count, 1)
        self.assertIn("[Slide 1]", parsed.text)
        self.assertIn("TCP ensures reliable delivery.", parsed.text)

    def test_parse_rtf_doc_and_reject_unknown(self) -> None:
        rtf_bytes = b"{\\rtf1\\ansi Study Notes\\par Virtual Memory Basics}"
        parsed = parse_uploaded_file(BytesIO(rtf_bytes), "legacy.doc")
        self.assertEqual(parsed.file_type, "DOC")
        self.assertIn("Virtual Memory Basics", parsed.text)

        with self.assertRaises(DocumentParseError):
            parse_uploaded_file(BytesIO(b"abc"), "archive.zip")

    def test_parse_image_pdf_uses_ocr_callback(self) -> None:
        img = Image.new("RGB", (500, 180), "white")
        draw = ImageDraw.Draw(img)
        draw.text((20, 40), "Physics Chapter 2: Concave Mirror", fill="black")
        pdf_buf = BytesIO()
        img.save(pdf_buf, format="PDF")
        pdf_bytes = pdf_buf.getvalue()

        with self.assertRaises(DocumentParseError):
            parse_uploaded_file(BytesIO(pdf_bytes), "scanned_notes.pdf")

        parsed = parse_uploaded_file(
            BytesIO(pdf_bytes),
            "scanned_notes.pdf",
            pdf_ocr_fn=lambda data, name: (f"[Page 1]\nOCR content from {name}", "gemini-3.5-flash-lite"),
        )
        self.assertTrue(parsed.used_ai_vision)
        self.assertEqual(parsed.file_type, "PDF")
        self.assertIn("OCR content from scanned_notes.pdf", parsed.text)


class DatabaseTests(unittest.TestCase):
    """Verify SQLite CRUD operations for notes, topics, and quiz attempts."""

    def test_notes_topics_quiz_crud_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test_shiksha.db"
            init_db(db_path)

            note_id = save_uploaded_note(
                filename="unit1.pdf",
                file_type="PDF",
                unit_count=4,
                unit_label="pages",
                char_count=120,
                content="CPU scheduling notes",
                db_path=db_path,
            )
            self.assertGreater(note_id, 0)
            # Re-uploading the same filename for the same user must update, not duplicate
            duplicate_id = save_uploaded_note(
                filename="unit1.pdf",
                file_type="PDF",
                unit_count=4,
                unit_label="pages",
                char_count=140,
                content="Updated CPU scheduling notes",
                db_path=db_path,
            )
            self.assertEqual(duplicate_id, note_id)
            self.assertEqual(len(get_uploaded_notes(db_path=db_path)), 1)
            self.assertEqual(get_note_by_id(note_id, db_path=db_path)["filename"], "unit1.pdf")

            topic_id = log_topic_studied(
                topic="CPU Scheduling",
                difficulty="Beginner",
                language="Kannada",
                summary_notes="Round robin overview",
                db_path=db_path,
            )
            self.assertTrue(update_topic_notes(topic_id, "Updated note", db_path=db_path))
            self.assertEqual(len(get_topics_studied(db_path=db_path)), 1)

            quiz_id = save_quiz_attempt(
                topic="CPU Scheduling",
                difficulty="Beginner",
                language="Kannada",
                score=3,
                total_questions=5,
                weak_concepts=["Time quantum"],
                db_path=db_path,
            )
            quizzes_df = get_quiz_attempts(db_path=db_path)
            self.assertEqual(quizzes_df.iloc[0]["percentage"], 60.0)

            summary = get_dashboard_summary(db_path=db_path)
            self.assertEqual(summary["notes_uploaded"], 1)
            self.assertEqual(summary["total_topics_learned"], 1)
            self.assertEqual(summary["quizzes_taken"], 1)

            self.assertTrue(delete_uploaded_note(note_id, db_path=db_path))
            self.assertTrue(delete_quiz_attempt(quiz_id, db_path=db_path))
            self.assertTrue(delete_topic_studied(topic_id, db_path=db_path))
            save_user_theme(
                user_id=1,
                preset_name="Custom",
                primary_color="#BE185D",
                secondary_color="#D97706",
                bg_color="#FDF8F4",
                sidebar_color="#3B0764",
                db_path=db_path,
            )
            saved_theme = get_user_theme(1, db_path=db_path)
            self.assertIsNotNone(saved_theme)
            self.assertEqual(saved_theme["primary_color"], "#BE185D")
            reset_all_progress(db_path=db_path)
            self.assertTrue(get_uploaded_notes(db_path=db_path).empty)


class GeminiClientTests(unittest.TestCase):
    """Verify GeminiClient configuration, notes grounding, and fallback."""

    def test_missing_api_key_raises(self) -> None:
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}, clear=False):
            with patch("src.gemini_client.load_dotenv"):
                with self.assertRaises(GeminiConfigError):
                    GeminiClient(api_key="")

    def test_generate_explanation_with_notes_and_quiz_fallback(self) -> None:
        quiz_json = QuizResponse(
            topic="OS Notes",
            language="Hindi",
            difficulty="Beginner",
            questions=[
                QuizQuestion(
                    question=f"Q{i}",
                    options=["A", "B", "C", "D"],
                    correct_index=1,
                    concept_tag="Deadlock",
                )
                for i in range(1, 6)
            ],
        ).model_dump_json()

        feedback_json = WrongAnswerFeedback(
            why_wrong="Option A describes starvation.",
            correct_concept="Deadlock needs circular wait.",
            memory_tip="Four Coffman conditions.",
        ).model_dump_json()

        with patch("src.gemini_client.genai.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_client.models.generate_content.side_effect = [
                SimpleNamespace(text="Grounded explanation"),
                RuntimeError("404 NOT_FOUND"),
                SimpleNamespace(text=quiz_json),
                SimpleNamespace(text=feedback_json),
            ]
            client = GeminiClient(api_key="dummy-key")
            self.assertEqual(client.default_model, DEFAULT_MODEL)

            exp, _ = client.generate_explanation(
                topic="Deadlock",
                difficulty="Beginner",
                language="Hindi",
                notes_text="Coffman conditions: mutual exclusion, hold and wait...",
            )
            self.assertEqual(exp, "Grounded explanation")

            quiz, model_used = client.generate_quiz(
                "OS Notes", "Beginner", "Hindi", num_questions=3, notes_text="Coffman conditions..."
            )
            self.assertEqual(len(quiz.questions), 3)
            self.assertEqual(model_used, "gemini-3.5-flash-lite")

            fb, fb_model = client.explain_wrong_answer(
                topic="OS Notes",
                language="Hindi",
                question="Q1",
                options=["A", "B", "C", "D"],
                chosen_index=0,
                correct_index=1,
            )
            self.assertEqual(fb_model, "gemini-3.5-flash-lite")
            self.assertIn("Deadlock", fb.correct_concept)


class AuthTests(unittest.TestCase):
    """Verify registration, login, forgot-password recovery, and user scoping."""

    def test_register_login_and_forgot_password_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test_auth.db"
            init_db(db_path)

            user = register_user(
                full_name="Ananya Rao",
                username="ananya",
                password="secret123",
                security_question=SECURITY_QUESTIONS[0],
                security_answer="Physics",
                db_path=db_path,
            )
            self.assertEqual(user["username"], "ananya")

            # Duplicate username rejected
            with self.assertRaises(AuthError):
                register_user(
                    full_name="Another",
                    username="ananya",
                    password="secret123",
                    security_question=SECURITY_QUESTIONS[0],
                    security_answer="Math",
                    db_path=db_path,
                )

            # Authenticate by full name and by username
            auth_by_name = authenticate_user("Ananya Rao", "secret123", db_path=db_path)
            self.assertEqual(auth_by_name["id"], user["id"])

            with self.assertRaises(AuthError):
                authenticate_user("ananya", "wrongpass", db_path=db_path)

            # Forgot password flow
            question = get_recovery_question("ananya", db_path=db_path)
            self.assertEqual(question, SECURITY_QUESTIONS[0])

            with self.assertRaises(AuthError):
                reset_password_with_answer(
                    identifier="ananya",
                    security_answer="WrongSubject",
                    new_password="newpassword99",
                    db_path=db_path,
                )

            reset_password_with_answer(
                identifier="ananya",
                security_answer="physics",
                new_password="newpassword99",
                db_path=db_path,
            )
            logged_in = authenticate_user("ananya", "newpassword99", db_path=db_path)
            self.assertEqual(logged_in["full_name"], "Ananya Rao")

            # User isolation check
            save_uploaded_note(
                filename="user1_notes.txt",
                file_type="TXT",
                unit_count=2,
                unit_label="lines",
                char_count=20,
                content="Hello",
                user_id=int(user["id"]),
                db_path=db_path,
            )
            self.assertEqual(len(get_uploaded_notes(user_id=int(user["id"]), db_path=db_path)), 1)
            self.assertEqual(len(get_uploaded_notes(user_id=999, db_path=db_path)), 0)


if __name__ == "__main__":
    unittest.main()
