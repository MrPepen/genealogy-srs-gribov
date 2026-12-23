import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("flight_logs_service")

PORT = int(os.getenv("PORT", "5001"))
DATA_FILE = Path(__file__).resolve().parent / "data" / "flight_logs.json"
DATA_LOCK = Lock()


def read_logs():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def write_logs(logs):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding="utf-8")


@app.before_request
def log_request():
    logger.info("%s %s", request.method, request.path)


@app.get("/health")
def health():
    return jsonify({"service": "Flight Logs Service", "status": "ok"})


@app.get("/logs")
def get_logs():
    with DATA_LOCK:
        return jsonify(read_logs())


@app.get("/logs/<log_id>")
def get_log(log_id):
    with DATA_LOCK:
        item = next((entry for entry in read_logs() if str(entry["id"]) == str(log_id)), None)
    if item is None:
        return jsonify({"error": "Полётный лог не найден"}), 404
    return jsonify(item)


@app.post("/logs")
def create_log():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Тело запроса должно быть JSON-объектом"}), 400

    required_fields = ("title", "uav_id", "started_at")
    missing = [field for field in required_fields if not payload.get(field)]
    if missing:
        return jsonify({"error": "Не заполнены обязательные поля", "fields": missing}), 400

    points = payload.get("points", [])
    if not isinstance(points, list):
        return jsonify({"error": "Поле points должно быть массивом"}), 400

    with DATA_LOCK:
        logs = read_logs()
        numeric_ids = [int(entry["id"]) for entry in logs if str(entry.get("id", "")).isdigit()]
        next_id = max(numeric_ids, default=0) + 1

        requested_id = payload.get("id", next_id)
        if not str(requested_id).isdigit() or int(requested_id) < 1:
            return jsonify({"error": "ID полётного лога должен быть положительным целым числом"}), 400
        if any(str(entry["id"]) == str(requested_id) for entry in logs):
            return jsonify({"error": "Полётный лог с таким ID уже существует"}), 409

        item = {
            "id": int(requested_id),
            "title": str(payload["title"]),
            "uav_id": str(payload["uav_id"]),
            "started_at": str(payload["started_at"]),
            "ended_at": payload.get("ended_at"),
            "points": points,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        logs.append(item)
        write_logs(logs)

    return jsonify(item), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=PORT, debug=False)
