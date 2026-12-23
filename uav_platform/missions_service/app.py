import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("missions_service")

PORT = int(os.getenv("PORT", "5002"))
DATA_FILE = Path(__file__).resolve().parent / "data" / "missions.json"
DATA_LOCK = Lock()


def read_missions():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def write_missions(missions):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(missions, ensure_ascii=False, indent=2), encoding="utf-8")


@app.before_request
def log_request():
    logger.info("%s %s", request.method, request.path)


@app.get("/health")
def health():
    return jsonify({"service": "Missions Service", "status": "ok"})


@app.get("/missions")
def get_missions():
    with DATA_LOCK:
        return jsonify(read_missions())


@app.get("/missions/<mission_id>")
def get_mission(mission_id):
    with DATA_LOCK:
        item = next((entry for entry in read_missions() if str(entry["id"]) == str(mission_id)), None)
    if item is None:
        return jsonify({"error": "Полётное задание не найдено"}), 404
    return jsonify(item)


@app.post("/missions")
def create_mission():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Тело запроса должно быть JSON-объектом"}), 400

    required_fields = ("name", "uav_id", "source_log_id")
    missing = [field for field in required_fields if not payload.get(field)]
    if missing:
        return jsonify({"error": "Не заполнены обязательные поля", "fields": missing}), 400

    with DATA_LOCK:
        missions = read_missions()
        item = {
            "id": str(uuid4()),
            "name": str(payload["name"]),
            "uav_id": str(payload["uav_id"]),
            "source_log_id": str(payload["source_log_id"]),
            "status": "draft",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        missions.append(item)
        write_missions(missions)

    return jsonify(item), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=PORT, debug=False)
