
from fastapi import FastAPI
from pydantic import BaseModel, Field

from data_loader import db
from authorization import can_access_student
from tools import (
    list_students,
    get_roadmap,
    list_sessions,
    get_progress,
    search_faqs,
    reschedule_session
)
from tools import escalate_to_coach, log_feedback
from data_loader import reset_data
from pathlib import Path


# Create FastAPI application
app = FastAPI(
    title="Alcovia Assistant API",
    description="Backend tools for Alcovia AI Assistant",
    version="1.0.0"
)


# Common request format for all tools
class ToolRequest(BaseModel):
    caller_id: str
    role: str
    args: dict = Field(default_factory=dict)


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to Alcovia Assistant API"
    }


# Health endpoint
@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


# Debug data summary
@app.get("/debug/data-summary")
def data_summary():
    return {
        "students": len(db["students"]),
        "parents": len(db["parents"]),
        "coaches": len(db["coaches"]),
        "roadmaps": len(db["roadmaps"]),
        "sessions": len(db["sessions"]),
        "progress_logs": len(db["progress_logs"]),
        "faqs": len(db["faqs"]),
        "sample_calls": len(db["sample_calls"]),
        "current_time": db["meta"]["now"]
    }


# Temporary authorization test endpoint
@app.get("/debug/access")
def debug_access(
    caller_id: str,
    role: str,
    student_id: str
):
    return can_access_student(
        caller_id,
        role,
        student_id
    )


# TOOL 1: List Students
@app.post("/tools/list_students")
def api_list_students(request: ToolRequest):

    return list_students(
        caller_id=request.caller_id,
        role=request.role,
        name=request.args.get("name")
    )


# TOOL 2: Get Roadmap
@app.post("/tools/get_roadmap")
def api_get_roadmap(request: ToolRequest):

    student_id = request.args.get("student_id")

    if not isinstance(student_id, str) or not student_id.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "student_id is required."
            }
        }

    return get_roadmap(
        caller_id=request.caller_id,
        role=request.role,
        student_id=student_id.strip()
    )




# TOOL 3: List Sessions
@app.post("/tools/list_sessions")
def api_list_sessions(request: ToolRequest):

    student_id = request.args.get("student_id")

    if not isinstance(student_id, str) or not student_id.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "student_id is required."
            }
        }

    return list_sessions(
        caller_id=request.caller_id,
        role=request.role,
        student_id=student_id.strip(),
        status=request.args.get("status")
    )


# TOOL 4: Get Progress
@app.post("/tools/get_progress")
def api_get_progress(request: ToolRequest):

    student_id = request.args.get("student_id")

    if not isinstance(student_id, str) or not student_id.strip():
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": "student_id is required."
            }
        }

    return get_progress(
        caller_id=request.caller_id,
        role=request.role,
        student_id=student_id.strip(),
        from_date=request.args.get("from"),
        to_date=request.args.get("to")
    )



#for Searching

@app.post("/tools/search_faqs")
def api_search_faqs(request: ToolRequest):
    query = request.args.get("query")

    return search_faqs(
        caller_id=request.caller_id,
        role=request.role,
        query=query
    )




# reschedule session

@app.post("/tools/reschedule_session")
def api_reschedule_session(request: ToolRequest):

    return reschedule_session(
        caller_id=request.caller_id,
        role=request.role,
        session_id=request.args.get("session_id"),
        new_datetime=request.args.get("new_datetime")
    )



@app.post("/tools/escalate_to_coach")
def api_escalate_to_coach(request: ToolRequest):
    return escalate_to_coach(
        caller_id=request.caller_id,
        role=request.role,
        student_id=request.args.get("student_id"),
        reason=request.args.get("reason"),
        summary=request.args.get("summary")
    )


@app.post("/tools/log_feedback")
def api_log_feedback(request: ToolRequest):
    return log_feedback(
        caller_id=request.caller_id,
        role=request.role,
        student_id=request.args.get("student_id"),
        text=request.args.get("text")
    )



@app.get("/tools")
def get_tools():
    return {
        "tools": [
            {
                "name": "list_students",
                "description": "List students the caller is authorized to act for. Optionally filter by student name.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"}
                    },
                    "additionalProperties": False
                }
            },
            {
                "name": "get_roadmap",
                "description": "Get the goals and milestones for a student the caller is authorized to access.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"}
                    },
                    "required": ["student_id"],
                    "additionalProperties": False
                }
            },
            {
                "name": "list_sessions",
                "description": "List a student's sessions. Status may be upcoming or past; omit it to list all sessions.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"},
                        "status": {
                            "type": "string",
                            "enum": ["upcoming", "past"]
                        }
                    },
                    "required": ["student_id"],
                    "additionalProperties": False
                }
            },
            {
                "name": "get_progress",
                "description": "Get progress entries for a student, optionally limited to a date range.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"},
                        "from": {"type": "string"},
                        "to": {"type": "string"}
                    },
                    "required": ["student_id"],
                    "additionalProperties": False
                }
            },
            {
                "name": "search_faqs",
                "description": "Search FAQs relevant to the caller's role. Internal FAQs are only available to coaches.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"}
                    },
                    "required": ["query"],
                    "additionalProperties": False
                }
            },
            {
                "name": "reschedule_session",
                "description": "Reschedule an authorized student's eligible session to a new future date and time.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "session_id": {"type": "string"},
                        "new_datetime": {"type": "string"}
                    },
                    "required": ["session_id", "new_datetime"],
                    "additionalProperties": False
                }
            },
            {
                "name": "escalate_to_coach",
                "description": "Create an escalation task for the assigned coach of a student the caller can access.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"},
                        "reason": {"type": "string"},
                        "summary": {"type": "string"}
                    },
                    "required": ["student_id", "reason", "summary"],
                    "additionalProperties": False
                }
            },
            {
                "name": "log_feedback",
                "description": "Record feedback or a complaint for a student the caller is authorized to access.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"},
                        "text": {"type": "string"}
                    },
                    "required": ["student_id", "text"],
                    "additionalProperties": False
                }
            }
        ]
    }




@app.post("/reset")
def reset_api():
    reset_data()

    actions_log = Path(__file__).resolve().parent / "actions_log.jsonl"
    actions_log.write_text("", encoding="utf-8")

    return {
        "ok": True,
        "data": {
            "message": "Data reset successfully."
        }
    }
