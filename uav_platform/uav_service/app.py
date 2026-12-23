import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("uav_service")

PORT = int(os.getenv("PORT", "5003"))
DATA_FILE = Path(__file__).resolve().parent / "data" / "uav.json"
DATA_LOCK = Lock()


def read_uav():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def write_uav(items):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


@app.before_request
def log_request():
    logger.info("%s %s", request.method, request.path)


@app.get("/health")
def health():
    return jsonify({"service": "UAV Service", "status": "ok"})


@app.get("/uav")
def get_uav_list():
    with DATA_LOCK:
        return jsonify(read_uav())


@app.get("/uav/<uav_id>")
def get_uav(uav_id):
    with DATA_LOCK:
        item = next((entry for entry in read_uav() if entry["id"] == uav_id), None)
    if item is None:
        return jsonify({"error": "БПЛА не найден"}), 404
    return jsonify(item)


@app.post("/uav")
def create_uav():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Тело запроса должно быть JSON-объектом"}), 400

    missing = [field for field in ("id", "model") if not payload.get(field)]
    if missing:
        return jsonify({"error": "Не заполнены обязательные поля", "fields": missing}), 400

    with DATA_LOCK:
        items = read_uav()
        if any(entry["id"] == str(payload["id"]) for entry in items):
            return jsonify({"error": "БПЛА с таким ID уже зарегистрирован"}), 409

        item = {
            "id": str(payload["id"]),
            "model": str(payload["model"]),
            "status": str(payload.get("status", "available")),
            "max_flight_time_min": payload.get("max_flight_time_min"),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        items.append(item)
        write_uav(items)

    return jsonify(item), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=PORT, debug=False)
