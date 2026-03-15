# Flask Task Manager

A full CRUD task manager built with:

- Python + Flask (backend)
- MongoDB (primary database)
- JSON file database mode (for local/CI testing)
- HTML/CSS (frontend)

## Features

- Create a task
- Read/list tasks
- Update a task (content + done status)
- Delete a task
- Toggle between MongoDB and JSON file storage using environment variables

## Project Structure

```
.
├── static/
│   └── style.css
├── templates/
│   └── index.html
├── tests/
│   └── test_app.py
├── app.py
├── tasks.json
├── requirements.txt
├── .gitignore
└── README.md
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run Locally With MongoDB

Make sure MongoDB is running on your machine, then:

```bash
set USE_MOCK_DB=false
set MONGO_URI=mongodb://localhost:27017/TaskMangerCRUD
set MONGO_DB_NAME=TaskMangerCRUD
python app.py
```

Open: http://localhost:5000

## Run Locally With JSON (Testing Mode)

```bash
set USE_MOCK_DB=true
set JSON_DB_FILE=tasks.json
python app.py
```

## Run Tests

```bash
pytest -q
```

The tests use JSON database mode automatically and validate all CRUD operations.