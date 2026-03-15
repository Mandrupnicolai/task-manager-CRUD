import json
import os
import uuid
from pathlib import Path
from typing import Any

from flask import Flask, redirect, render_template, request, url_for
from pymongo import MongoClient
from pymongo.errors import PyMongoError


def _is_truthy(value: str | None) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


class TaskRepository:
    def __init__(self, use_mock_db: bool, json_db_file: Path, mongo_uri: str, mongo_db_name: str):
        self.use_mock_db = use_mock_db
        self.json_db_file = json_db_file
        self.mongo_uri = mongo_uri
        self.mongo_db_name = mongo_db_name
        self.mongo_client = None
        self.mongo_collection = None

        if self.use_mock_db:
            self.json_db_file.parent.mkdir(parents=True, exist_ok=True)
            if not self.json_db_file.exists():
                self._save_json([])
        else:
            try:
                self.mongo_client = MongoClient(self.mongo_uri, serverSelectionTimeoutMS=5000)
                self.mongo_client.admin.command("ping")
                db = self.mongo_client[self.mongo_db_name]
                self.mongo_collection = db.tasks
            except PyMongoError as exc:
                raise RuntimeError(
                    "Could not connect to MongoDB. Check MONGO_URI and make sure MongoDB is running."
                ) from exc

    def _load_json(self) -> list[dict[str, Any]]:
        if not self.json_db_file.exists():
            return []
        with self.json_db_file.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save_json(self, tasks: list[dict[str, Any]]) -> None:
        with self.json_db_file.open("w", encoding="utf-8") as file:
            json.dump(tasks, file, indent=2)

    def all(self) -> list[dict[str, Any]]:
        if self.use_mock_db:
            tasks = self._load_json()
            return sorted(tasks, key=lambda task: task.get("created_order", 0))

        tasks = []
        assert self.mongo_collection is not None
        for task in self.mongo_collection.find().sort("created_order", 1):
            task["id"] = str(task.pop("_id"))
            tasks.append(task)
        return tasks

    def create(self, content: str) -> None:
        new_task = {
            "id": str(uuid.uuid4()),
            "content": content,
            "done": False,
            "created_order": self._next_order(),
        }

        if self.use_mock_db:
            tasks = self._load_json()
            tasks.append(new_task)
            self._save_json(tasks)
            return

        assert self.mongo_collection is not None
        mongo_doc = {
            "content": new_task["content"],
            "done": new_task["done"],
            "created_order": new_task["created_order"],
        }
        self.mongo_collection.insert_one(mongo_doc)

    def _next_order(self) -> int:
        tasks = self.all()
        if not tasks:
            return 1
        return int(tasks[-1].get("created_order", len(tasks))) + 1

    def update(self, task_id: str, content: str, done: bool) -> None:
        if self.use_mock_db:
            tasks = self._load_json()
            for task in tasks:
                if task.get("id") == task_id:
                    task["content"] = content
                    task["done"] = done
                    break
            self._save_json(tasks)
            return

        assert self.mongo_collection is not None
        from bson import ObjectId

        self.mongo_collection.update_one(
            {"_id": ObjectId(task_id)},
            {"$set": {"content": content, "done": done}},
        )

    def delete(self, task_id: str) -> None:
        if self.use_mock_db:
            tasks = self._load_json()
            tasks = [task for task in tasks if task.get("id") != task_id]
            self._save_json(tasks)
            return

        assert self.mongo_collection is not None
        from bson import ObjectId

        self.mongo_collection.delete_one({"_id": ObjectId(task_id)})


# Flask app factory for local run and CI tests.
def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")

    app.config["USE_MOCK_DB"] = _is_truthy(os.getenv("USE_MOCK_DB", "false"))
    app.config["MONGO_URI"] = os.getenv("MONGO_URI", "mongodb://localhost:27017/TaskMangerCRUD")
    app.config["MONGO_DB_NAME"] = os.getenv("MONGO_DB_NAME", "TaskMangerCRUD")
    app.config["JSON_DB_FILE"] = os.getenv("JSON_DB_FILE", "tasks.json")

    repo = TaskRepository(
        use_mock_db=app.config["USE_MOCK_DB"],
        json_db_file=Path(app.config["JSON_DB_FILE"]),
        mongo_uri=app.config["MONGO_URI"],
        mongo_db_name=app.config["MONGO_DB_NAME"],
    )

    @app.get("/")
    def index():
        tasks = repo.all()
        return render_template("index.html", tasks=tasks)

    @app.post("/tasks")
    def create_task():
        content = request.form.get("content", "").strip()
        if content:
            repo.create(content)
        return redirect(url_for("index"))

    @app.post("/tasks/<task_id>/update")
    def update_task(task_id: str):
        content = request.form.get("content", "").strip()
        done = request.form.get("done") == "on"
        if content:
            repo.update(task_id, content, done)
        return redirect(url_for("index"))

    @app.post("/tasks/<task_id>/delete")
    def delete_task(task_id: str):
        repo.delete(task_id)
        return redirect(url_for("index"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
