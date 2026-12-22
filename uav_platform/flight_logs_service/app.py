from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4
import json

from flask import Flask, jsonify, request

app = Flask(__name__)
DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "flight_logs.json"
LOCK = Lock()


def read_logs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def write_logs(items):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


@app.get("/health")
def health():
    return jsonify({"service": "flight-logs", "status": "ok"})


@app.get("/logs")
def get_logs():
    with LOCK:
        return jsonify(read_logs())


@app.get("/logs/<log_id>")
def get_log(log_id):
    with LOCK:
        item = next((x for x in read_logs() if x["id"] == log_id), None)
    if item is None:
        return jsonify({"error": "Flight log not found"}), 404
    return jsonify(item)


@app.post("/logs")
def create_log():
    payload = request.get_json(silent=True) or {}
    required = ("title", "drone_id", "started_at")
    missing = [key for key in required if not payload.get(key)]
    if missing:
        return jsonify({"error": "Missing required fields", "fields": missing}), 400
    if not isinstance(payload.get("points", []), list):
        return jsonify({"error": "points must be an array"}), 400

    item = {
        "id": str(uuid4()),
        "title": str(payload["title"]),
        "drone_id": str(payload["drone_id"]),
        "started_at": str(payload["started_at"]),
        "ended_at": payload.get("ended_at"),
        "status": payload.get("status", "saved"),
        "points": payload.get("points", []),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    with LOCK:
        items = read_logs()
        items.append(item)
        write_logs(items)
    return jsonify(item), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
