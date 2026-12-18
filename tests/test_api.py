from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def setup_function():
    client.post("/reset")


def test_health():
    response = client.get("/health")
    assert response.status_code == 200


def test_tools_list_contains_eight_tools():
    response = client.get("/tools")
    assert response.status_code == 200

    names = [tool["name"] for tool in response.json()["tools"]]
    assert len(names) == 8
    assert "log_feedback" in names
    assert "escalate_to_coach" in names


def test_parent_cannot_access_unrelated_student():
    response = client.post("/tools/get_roadmap", json={
        "caller_id": "P001",
        "role": "parent",
        "args": {"student_id": "ST009"}
    })

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "forbidden"


def test_teen_cannot_search_internal_faq():
    response = client.post("/tools/search_faqs", json={
        "caller_id": "ST004",
        "role": "teen",
        "args": {"query": "escalation SLA"}
    })

    assert response.json()["ok"] is True
    assert all(
        "escalation SLA" not in item["question"]
        for item in response.json()["data"]["results"]
    )


def test_reset_clears_action_log():
    client.post("/tools/log_feedback", json={
        "caller_id": "ST010",
        "role": "teen",
        "args": {
            "student_id": "ST010",
            "text": "Testing feedback"
        }
    })

    response = client.post("/reset")
    assert response.json()["ok"] is True

    with open("actions_log.jsonl", "r", encoding="utf-8") as file:
        assert file.read() == ""