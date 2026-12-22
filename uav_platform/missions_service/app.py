from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4
import json

from flask import Flask, jsonify, request

app = Flask(__name__)
DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "missions.json"
LOCK = Lock()


def read_missions():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def write_missions(items):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


@app.get("/health")
def health():
    return jsonify({"service": "missions", "status": "ok"})


@app.get("/missions")
def get_missions():
    with LOCK:
        return jsonify(read_missions())


@app.get("/missions/<mission_id>")
def get_mission(mission_id):
    with LOCK:
        item = next((x for x in read_missions() if x["id"] == mission_id), None)
    if item is None:
        return jsonify({"error": "Mission not found"}), 404
    return jsonify(item)


@app.post("/missions")
def create_mission():
    payload = request.get_json(silent=True) or {}
    required = ("name", "source_log_id", "drone_id")
    missing = [key for key in required if not payload.get(key)]
    if missing:
        return jsonify({"error": "Missing required fields", "fields": missing}), 400
    item = {
        "id": str(uuid4()),
        "name": str(payload["name"]),
        "source_log_id": str(payload["source_log_id"]),
        "drone_id": str(payload["drone_id"]),
        "status": "draft",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    with LOCK:
        items = read_missions()
        items.append(item)
        write_missions(items)
    return jsonify(item), 201


@app.post("/missions/<mission_id>/validate")
def validate_mission(mission_id):
    with LOCK:
        items = read_missions()
        item = next((x for x in items if x["id"] == mission_id), None)
        if item is None:
            return jsonify({"error": "Mission not found"}), 404
        item["status"] = "ready_for_simulation"
        item["validated_at"] = datetime.now(timezone.utc).isoformat()
        write_missions(items)
    return jsonify(item)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002, debug=True)
