# Alcovia Assistant Tool Service

A Python-based REST API built using FastAPI for an assistant supporting teens, parents, and coaches.

## Features

The service provides eight tools:

1. `list_students` – Lists students accessible to the caller, with optional name filtering.
2. `get_roadmap` – Retrieves a student's roadmap.
3. `list_sessions` – Lists upcoming, past, or all sessions for a student.
4. `get_progress` – Retrieves student progress entries with optional date filters.
5. `search_faqs` – Searches FAQs based on the caller's role and query.
6. `reschedule_session` – Reschedules an eligible session.
7. `escalate_to_coach` – Creates an escalation task for the assigned coach.
8. `log_feedback` – Records feedback for a student.

## Technology Stack

- Python
- FastAPI
- Pydantic
- JSON
- Pytest

## Project Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd sde-intern-take-home-main
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the API server

```bash
uvicorn main:app --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

## API Endpoints

- `GET /health` – Health check.
- `GET /tools` – Lists available tools and their input schemas.
- `POST /tools/{tool_name}` – Executes a tool.
- `POST /reset` – Restores original data and clears the action log.

## Request Format

```json
{
  "caller_id": "ST001",
  "role": "teen",
  "args": {
    "student_id": "ST001"
  }
}
```

Supported roles: `teen`, `parent`, and `coach`.

## Design Decisions

- Role-based access control restricts access to authorized students.
- Internal FAQs are accessible only to coaches.
- Session timing is calculated using the reference time in `data/meta.json`.
- Sensitive internal session notes are not exposed in API responses.
- Progress responses exclude internal logging metadata.
- Successful actions are appended to `actions_log.jsonl`.
- Session rescheduling updates the in-memory dataset.
- The reset endpoint restores original data and clears the action log.

## Running Tests

Run the automated test suite:

```bash
python -m pytest -v
```

## Project Structure

```text
project/
├── data/
│   ├── students.json
│   ├── parents.json
│   ├── coaches.json
│   ├── roadmaps.json
│   ├── sessions.json
│   ├── progress_logs.json
│   ├── faqs.json
│   ├── meta.json
│   └── sample_calls.json
├── tests/
│   └── test_api.py
├── authorization.py
├── data_loader.py
├── tools.py
├── main.py
├── actions_log.jsonl
├── requirements.txt
├── .gitignore
└── README.md
```

## License

Created as part of the Alcovia SDE Intern Take-Home Assignment.