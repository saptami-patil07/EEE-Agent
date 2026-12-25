# EEEAgent

EEEAgent is a terminal EEE study assistant with a Groq-powered free-text mode
and local offline study tools. Mode 0 uses Groq's chat-completions API with
`llama-3.3-70b-versatile`; it searches the local formula catalog and can call a
local Python calculator restricted to catalog formulas.

## Requirements

- Python 3.9 or newer
- Internet access and a Groq API key for mode 0
- Offline modes do not require an API key

## Install and run (Windows PowerShell)

From this project folder:

```powershell
py -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

In `.env`, replace the placeholder with your key:

```text
GROQ_API_KEY=your_key_here
```

Save the file, then run:

```powershell
py main.py
```

Choose **0. Ask / Solve Anything EEE (Groq AI)** and type your question.
Choose **Q** to exit. If the key is missing, mode 0 explains how to configure
it; the offline modes remain usable.

### Get a Groq API key

1. Sign in to the [Groq Console](https://console.groq.com/).
2. Open [API Keys](https://console.groq.com/keys).
3. Create a key and copy it.
4. Paste it after `GROQ_API_KEY=` in the project's `.env` file and save.
5. Keep the key private. `.env` is ignored by `.gitignore`; never commit it or
   paste it into chat or source code.

Check Groq's current model availability, account limits, and pricing before
use. Requests send your question and matching local formula excerpts to Groq;
do not submit private, confidential, or sensitive information.

## Modes

- **0. Ask / Solve Anything EEE (Groq AI)** — free-text questions for any
  semester, GATE, theory, numerical, lab, viva, or project topic. Relevant
  entries from `eee_formulas.py` are searched and included in the prompt.
- **1. Solve Numerical** — offline guided calculator using catalog formulas.
- **2. Theory / Notes for Exam** — local structured notes.
- **3. GATE / MCQ Practice** — local original GATE-style MCQ, MSQ, and NAT
  questions with explanations.
- **4. Lab Experiments & Viva** — local experiment outlines and viva answers.
- **5. Project Help** — project starters, block diagrams, report/PPT outlines,
  and illustrative Arduino, 8051, and PLC snippets.
- **6. Ask Anything EEE (offline reference)** — local topic lookup.
- **7. Formula Revision** — local formulas and assumptions by subject.
- **8. Mock Test** — a mixed set of original practice questions.
- **9. Show Semester & GATE Syllabus** — displays the subject index.

The formula catalog and question bank are curated, not exhaustive. Groq can
still make mistakes; verify important results against course material,
datasheets, standards, and qualified supervision. Never use generated advice
as a substitute for electrical safety procedures.

## Run tests

```powershell
py -m unittest test_groq
```

The Groq integration tests use mocked HTTP responses and do not make API calls.
