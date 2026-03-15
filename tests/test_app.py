import json
import os
import tempfile
from pathlib import Path

import pytest

from app import create_app


@pytest.fixture()
def client():
    with tempfile.TemporaryDirectory() as tmp:
        db_file = Path(tmp) / "tasks-test.json"
        os.environ["USE_MOCK_DB"] = "true"
        os.environ["JSON_DB_FILE"] = str(db_file)

        app = create_app()
        app.config["TESTING"] = True

        with app.test_client() as test_client:
            yield test_client, db_file


def test_create_task(client):
    test_client, db_file = client

    response = test_client.post("/tasks", data={"content": "Write tests"}, follow_redirects=True)

    assert response.status_code == 200
    payload = json.loads(db_file.read_text(encoding="utf-8"))
    assert len(payload) == 1
    assert payload[0]["content"] == "Write tests"
    assert payload[0]["done"] is False


def test_read_tasks(client):
    test_client, _ = client

    test_client.post("/tasks", data={"content": "Task one"}, follow_redirects=True)
    response = test_client.get("/")

    assert response.status_code == 200
    assert b"Task one" in response.data


def test_update_task(client):
    test_client, db_file = client

    test_client.post("/tasks", data={"content": "Initial"}, follow_redirects=True)
    payload = json.loads(db_file.read_text(encoding="utf-8"))
    task_id = payload[0]["id"]

    response = test_client.post(
        f"/tasks/{task_id}/update",
        data={"content": "Updated", "done": "on"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    updated_payload = json.loads(db_file.read_text(encoding="utf-8"))
    assert updated_payload[0]["content"] == "Updated"
    assert updated_payload[0]["done"] is True


def test_delete_task(client):
    test_client, db_file = client

    test_client.post("/tasks", data={"content": "Delete me"}, follow_redirects=True)
    payload = json.loads(db_file.read_text(encoding="utf-8"))
    task_id = payload[0]["id"]

    response = test_client.post(f"/tasks/{task_id}/delete", follow_redirects=True)

    assert response.status_code == 200
    final_payload = json.loads(db_file.read_text(encoding="utf-8"))
    assert final_payload == []
