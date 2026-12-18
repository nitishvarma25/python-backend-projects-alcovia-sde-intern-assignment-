
from data_loader import db


# Check caller identity and return accessible student IDs
def get_accessible_student_ids(caller_id, role):

    # Role validation
    if role not in ["teen", "parent", "coach"]:
        return None

    # Teen: can access only their own student ID
    if role == "teen":

        student = next(
            (
                s for s in db["students"]
                if s["student_id"] == caller_id
            ),
            None
        )

        if student is None:
            return None

        return [caller_id]

    # Parent: can access linked children
    if role == "parent":

        parent = next(
            (
                p for p in db["parents"]
                if p["parent_id"] == caller_id
            ),
            None
        )

        if parent is None:
            return None

        return parent["student_ids"]

    # Coach: can access assigned students
    if role == "coach":

        coach = next(
            (
                c for c in db["coaches"]
                if c["coach_id"] == caller_id
            ),
            None
        )

        if coach is None:
            return None

        return coach["student_ids"]


# Check whether caller can access a particular student

def can_access_student(caller_id, role, student_id):

    # Step 1: Authenticate caller first
    accessible_ids = get_accessible_student_ids(
        caller_id,
        role
    )

    if accessible_ids is None:
        return {
            "ok": False,
            "error": {
                "code": "forbidden",
                "message": "Invalid caller or role."
            }
        }

    # Step 2: Check if student exists
    student_exists = any(
        s["student_id"] == student_id
        for s in db["students"]
    )

    if not student_exists:
        return {
            "ok": False,
            "error": {
                "code": "not_found",
                "message": "Student not found."
            }
        }

    # Step 3: Check permission
    if student_id not in accessible_ids:
        return {
            "ok": False,
            "error": {
                "code": "forbidden",
                "message": "You are not allowed to access this student."
            }
        }

    return {
        "ok": True,
        "student_id": student_id
    }
