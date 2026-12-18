
from data_loader import db
from authorization import get_accessible_student_ids, can_access_student
from copy import deepcopy
from datetime import datetime, date
from zoneinfo import ZoneInfo
import re
import json
from pathlib import Path


def list_students(caller_id, role, name=None):

    # Step 1: Check caller identity and permissions
    student_ids = get_accessible_student_ids(
        caller_id,
        role
    )

    if student_ids is None:
        return {
            "ok": False,
            "error": {
                "code": "forbidden",
                "message": "Invalid caller or role."
            }
        }

    # Step 2: Get only accessible students
    students = [
        student for student in db["students"]
        if student["student_id"] in student_ids
    ]

    # Step 3: Optional name filter
    if name is not None:
        if not isinstance(name, str) or not name.strip():
            return {
                "ok": False,
                "error": {
                    "code": "invalid_request",
                    "message": "Name must be a non-empty string."
                }
            }

        students = [
            student for student in students
            if name.strip().casefold() in student["name"].casefold()
        ]

    # Step 4: Return only permitted fields
    result = []

    for student in students:
        result.append({
            "student_id": student["student_id"],
            "name": student["name"],
            "grade": student["grade"],
            "coach_id": student["coach_id"],
            "status": student["status"]
        })

    return {
        "ok": True,
        "data": {
            "students": result
        }
    }




def get_roadmap(caller_id, role, student_id):

    # Step 1: Check access permission
    access = can_access_student(
        caller_id,
        role,
        student_id
    )

    if not access["ok"]:
        return access

    # Step 2: Find student's roadmap
    roadmap = next(
        (
            item for item in db["roadmaps"]
            if item["student_id"] == student_id
        ),
        None
    )

    # Step 3: Check roadmap availability
    if roadmap is None:
        return {
            "ok": False,
            "error": {
                "code": "not_found",
                "message": "Roadmap not found for this student."
            }
        }

    # Step 4: Return roadmap data
    return {
        "ok": True,
        "data": deepcopy(roadmap)
    }




# TOOL 3: List Sessions

def parse_session_datetime(value):
    """Session datetime ko timezone-aware datetime me convert karta hai."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def list_sessions(caller_id, role, student_id, status=None):

    # Step 1: Check access
    access = can_access_student(
        caller_id,
        role,
        student_id
    )

    if not access["ok"]:
        return access

    # Step 2: Validate status
    if status not in (None, "upcoming", "past"):
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "Status must be upcoming, past or omitted."
            }
        }

    # Step 3: Get current time from meta.json
    current_time = parse_session_datetime(db["meta"]["now"])

    # Step 4: Get sessions for this student
    sessions = [
        session for session in db["sessions"]
        if session["student_id"] == student_id
    ]

    # Step 5: Filter upcoming or past sessions
    if status == "upcoming":
        sessions = [
            session for session in sessions
            if parse_session_datetime(session["start"]) >= current_time
            and session["status"] != "cancelled"
        ]

    elif status == "past":
        sessions = [
            session for session in sessions
            if parse_session_datetime(session["start"]) < current_time
        ]

    # Step 6: Sort by session start time
    sessions.sort(
        key=lambda session: parse_session_datetime(session["start"])
    )

    # Step 7: Return only safe fields
    result = []

    for session in sessions:
        result.append({
            "session_id": session["session_id"],
            "student_id": session["student_id"],
            "type": session["type"],
            "mentor_name": session["mentor_name"],
            "start": session["start"],
            "duration_min": session["duration_min"],
            "status": session["status"],
            "summary": session.get("summary_for_family") or None
        })

    return {
        "ok": True,
        "data": {
            "sessions": result
        }
    }


# TOOL 4: Get Progress

def parse_progress_date(value):
    """ISO aur DD/MM/YYYY dono date formats support karta hai."""

    try:
        return date.fromisoformat(value)
    except ValueError:
        return datetime.strptime(value, "%d/%m/%Y").date()


def get_progress(
    caller_id,
    role,
    student_id,
    from_date=None,
    to_date=None
):

    # Step 1: Check access
    access = can_access_student(
        caller_id,
        role,
        student_id
    )

    if not access["ok"]:
        return access

    # Step 2: Validate date filters
    try:
        start_date = (
            date.fromisoformat(from_date)
            if from_date is not None else None
        )

        end_date = (
            date.fromisoformat(to_date)
            if to_date is not None else None
        )

    except ValueError:
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "Dates must use YYYY-MM-DD format."
            }
        }

    # Step 3: Check date range
    if start_date and end_date and start_date > end_date:
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "From date cannot be after to date."
            }
        }

    # Step 4: Get student's progress entries
    entries = [
        entry for entry in db["progress_logs"]
        if entry["student_id"].strip().upper() == student_id.upper()
    ]

    # Step 5: Parse dates and filter entries
    filtered_entries = []

    for entry in entries:

        entry_date = parse_progress_date(entry["date"])

        if start_date and entry_date < start_date:
            continue

        if end_date and entry_date > end_date:
            continue

        filtered_entries.append((entry_date, entry))

    # Step 6: Sort earliest date first
    filtered_entries.sort(key=lambda item: item[0])

    # Step 7: Return safe fields only
    result = []

    for entry_date, entry in filtered_entries:
        result.append({
            "log_id": entry["log_id"],
            "student_id": entry["student_id"].strip().upper(),
            "date": entry["date"],
            "text": entry["text"]
        })

    return {
        "ok": True,
        "data": {
            "entries": result
        }
    }






def search_faqs(caller_id, role, query):
    # Validate caller identity
    accessible_ids = get_accessible_student_ids(caller_id, role)

    if accessible_ids is None:
        return {
            "ok": False,
            "error": {
                "code": "forbidden",
                "message": "Invalid caller or role."
            }
        }

    # Validate query
    if not isinstance(query, str) or not query.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "Query must be a non-empty string."
            }
        }

    # Convert query into searchable words
    query_words = set(re.findall(r"\b\w+\b", query.lower()))

    results = []

    for faq in db["faqs"]:

        # Internal FAQs are visible only to coaches
        if faq.get("audience") == "internal" and role != "coach":
            continue

        searchable_text = (
            faq["question"] + " " + faq["answer"]
        ).lower()

        faq_words = set(
            re.findall(r"\b\w+\b", searchable_text)
        )

        # Count matching words
        score = len(query_words.intersection(faq_words))

        if score > 0:
            results.append((score, faq))

    # Highest relevance first; newer FAQ first on equal scores
    results.sort(
        key=lambda item: (
            item[0],
            item[1]["updated_at"]
        ),
        reverse=True
    )

    # Return only safe and required fields
    faq_results = []

    for score, faq in results[:5]:
        faq_results.append({
            "faq_id": faq["faq_id"],
            "question": faq["question"],
            "answer": faq["answer"],
            "updated_at": faq["updated_at"]
        })

    return {
        "ok": True,
        "data": {
            "results": faq_results
        }
    }





def reschedule_session(caller_id, role, session_id, new_datetime):

    # Validate session ID
    if not isinstance(session_id, str) or not session_id.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "session_id is required."
            }
        }

    # Validate new datetime
    if not isinstance(new_datetime, str) or not new_datetime.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "new_datetime is required."
            }
        }

    try:
        new_time = datetime.fromisoformat(
            new_datetime.replace("Z", "+00:00")
        )

        if new_time.tzinfo is None:
            raise ValueError("Timezone is required.")

        current_time = parse_session_datetime(db["meta"]["now"])

        if new_time <= current_time:
            raise ValueError("New datetime must be in the future.")

    except ValueError:
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "Provide a valid future ISO datetime with timezone."
            }
        }

    # Find session
    session = next(
        (
            s for s in db["sessions"]
            if s["session_id"] == session_id.strip()
        ),
        None
    )

    if session is None:
        return {
            "ok": False,
            "error": {
                "code": "not_found",
                "message": "Session not found."
            }
        }

    # Check caller authorization for this student
    access = can_access_student(
        caller_id,
        role,
        session["student_id"]
    )

    if not access["ok"]:
        return access

    # Only scheduled sessions can be rescheduled
    if session["status"] != "scheduled":
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "Only scheduled sessions can be rescheduled."
            }
        }

    # Do not reschedule sessions that have already started
    if parse_session_datetime(session["start"]) <= current_time:
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "Past sessions cannot be rescheduled."
            }
        }

    # Update session time
    session["start"] = new_time.isoformat()

    # Prepare safe response
    result = {
        "session_id": session["session_id"],
        "student_id": session["student_id"],
        "type": session["type"],
        "mentor_name": session["mentor_name"],
        "start": session["start"],
        "duration_min": session["duration_min"],
        "status": session["status"],
        "summary": session.get("summary_for_family") or None
    }

    # Record successful action
    log_path = Path(__file__).resolve().parent / "actions_log.jsonl"

    action_record = {
        "action": "reschedule_session",
        "caller_id": caller_id,
        "role": role,
        "session_id": session_id,
        "student_id": session["student_id"],
        "new_datetime": session["start"],
        "timestamp": db["meta"]["now"]
    }

    with open(log_path, "a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(action_record) + "\n")

    return {
        "ok": True,
        "data": {
            "session": result
        }
    }



BASE_DIR = Path(__file__).resolve().parent
ACTIONS_LOG = BASE_DIR / "actions_log.jsonl"


def create_action_id(prefix):
    count = 0

    if ACTIONS_LOG.exists():
        with open(ACTIONS_LOG, "r", encoding="utf-8") as file:
            for line in file:
                try:
                    record = json.loads(line)
                    if record.get("action_id", "").startswith(prefix):
                        count += 1
                except json.JSONDecodeError:
                    continue

    return f"{prefix}{count + 1:04d}"


def append_action(record):
    with open(ACTIONS_LOG, "a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")



def escalate_to_coach(caller_id, role, student_id, reason, summary):
    # Validate input
    if not all(isinstance(value, str) and value.strip()
               for value in [student_id, reason, summary]):
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "student_id, reason and summary are required."
            }
        }

    # Check permission
    access = can_access_student(caller_id, role, student_id)

    if not access["ok"]:
        return access

    # Find student's assigned coach
    student = next(
        (s for s in db["students"] if s["student_id"] == student_id),
        None
    )

    coach_id = student["coach_id"]

    task_id = create_action_id("T-")

    # Record action
    append_action({
        "action": "escalate_to_coach",
        "action_id": task_id,
        "caller_id": caller_id,
        "role": role,
        "student_id": student_id,
        "coach_id": coach_id,
        "reason": reason.strip(),
        "summary": summary.strip(),
        "timestamp": db["meta"]["now"]
    })

    return {
        "ok": True,
        "data": {
            "task": {
                "task_id": task_id,
                "student_id": student_id,
                "coach_id": coach_id,
                "reason": reason.strip()
            }
        }
    }


def log_feedback(caller_id, role, student_id, text):
    # Validate input
    if not isinstance(student_id, str) or not student_id.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "student_id is required."
            }
        }

    if not isinstance(text, str) or not text.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "Feedback text is required."
            }
        }

    # Check permission
    access = can_access_student(caller_id, role, student_id)

    if not access["ok"]:
        return access

    feedback_id = create_action_id("FB-")

    # Record action
    append_action({
        "action": "log_feedback",
        "action_id": feedback_id,
        "caller_id": caller_id,
        "role": role,
        "student_id": student_id,
        "text": text.strip(),
        "timestamp": db["meta"]["now"]
    })

    return {
        "ok": True,
        "data": {
            "feedback": {
                "feedback_id": feedback_id,
                "student_id": student_id
            }
        }
    }