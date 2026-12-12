# Shiksha Setu AI 2.0

**"Learn in Your Language. Understand Your Way."**

An AI-powered personalized and regional-language learning companion built with **Python**, **Streamlit**, **Google Gemini API (`google-genai`)**, and **SQLite**.

---

## Overview

Many students struggle with technical and academic subjects due to language barriers, rigid explanations, and a lack of feedback on *why* they got a question wrong. **Shiksha Setu AI 2.0** bridges that gap across three integrated modules:

1. **Smart AI Tutor & Regional Language Learning** (`src/views/tutor.py`)
   - Upload your own study notes in **PDF (`.pdf`), Word (`.docx`, `.doc`), Text (`.txt`, `.md`), or PowerPoint (`.pptx`)**—or enter any topic directly.
   - Explains concepts at Beginner, Intermediate, or Advanced depth in **English, Kannada, Hindi, Tamil, Telugu, Marathi, or Bengali**.
   - Includes real-world analogies, step-by-step breakdowns, and an interactive follow-up Q&A chatbox grounded in your notes.
   - Saves uploaded notes and studied topics to SQLite.
2. **AI Quiz Generator & Smart Answer Evaluation** (`src/views/quiz.py`)
   - Generates 5 multiple-choice questions directly from your uploaded notes or any topic in the selected language using Gemini's structured JSON output (`response_mime_type="application/json"`).
   - Automatically grades responses and calls Gemini for **every incorrect answer** to explain *why* the chosen option was wrong and *how* to remember the concept.
   - Saves quiz scores, topic, language, weak concepts, and timestamp to SQLite.
3. **Learning Progress Dashboard** (`src/views/dashboard.py`)
   - Displays total topics learned, quizzes taken, average score, recent quiz performance charts, and weak topics needing review.

---

## Project Structure

```text
SHIKSH_SETU_AI/
├── app.py                  # Main Streamlit entry point with sidebar navigation & session state
├── src/
│   ├── __init__.py
│   ├── document_parser.py # PDF, DOCX/DOC, TXT/MD, and PPTX study-notes parser
│   ├── gemini_client.py   # Google Gemini API calls, structured JSON schemas & error handling
│   ├── database.py        # SQLite setup and CRUD functions for notes, topics & quiz attempts
│   └── views/
│       ├── __init__.py    # Shared study-material upload & saved-notes selector
│       ├── tutor.py       # Smart AI Tutor + Regional Language Learning UI
│       ├── quiz.py        # AI Quiz Generator + Smart Answer Evaluation UI
│       └── dashboard.py   # Learning Progress Dashboard UI
├── tests/
│   └── test_app.py         # Automated unit tests
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Setup & Run Instructions

1. **Clone the repository** and open the project directory:
   ```bash
   cd SHIKSH_SETU_AI
   ```

2. **Create and activate a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your Gemini API key**:
   Copy `.env.example` to `.env` and replace the placeholder with your actual key:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

5. **Run the Streamlit app**:
   ```bash
   streamlit run app.py
   ```

---

## Team Members & Contributions

| Team Member | Role | Contributions |
| :--- | :--- | :--- |
| Member 1 (Placeholder) | Team Lead & Architecture | Problem framing, system architecture, integration & live demo |
| Member 2 (Placeholder) | Gemini AI Engineer | `src/gemini_client.py`, prompt design & structured JSON quiz schemas |
| Member 3 (Placeholder) | Frontend / Streamlit Developer | `app.py`, `src/views/tutor.py`, `src/views/quiz.py`, UI/UX polish |
| Member 4 (Placeholder) | Backend & Analytics Developer | `src/database.py`, SQLite CRUD operations & `src/views/dashboard.py` |
