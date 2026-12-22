import json
import logging
import os
from pathlib import Path
from threading import Lock
from uuid import uuid4
from datetime import datetime, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("flight-logs")
PORT = int(os.getenv("PORT", "5001"))
DATA = Path(__file__).parent / "data" / "flight_logs.json"
LOCK = Lock()


def read_items():
    DATA.parent.mkdir(parents=True, exist_ok=True)
    if not DATA.exists():
        DATA.write_text("[]", encoding="utf-8")
    return json.loads(DATA.read_text(encoding="utf-8"))


def save_items(items):
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


@app.before_request
def request_log():
    log.info("%s %s", request.method, request.path)


@app.get("/health")
def health():
    return jsonify(service="flight-logs", status="ok")


@app.get("/logs")
def list_logs():
    with LOCK:
        return jsonify(read_items())


@app.get("/logs/<log_id>")
def get_log(log_id):
    with LOCK:
        item = next((x for x in read_items() if str(x["id"]) == str(log_id)), None)
    if item is None:
        return jsonify(error="Полётный лог не найден"), 404
    return jsonify(item)


@app.post("/logs")
def create_log():
    body = request.get_json(silent=True) or {}
    missing = [k for k in ("title", "uav_id", "started_at") if not body.get(k)]
    if missing:
        return jsonify(error="Не заполнены обязательные поля", fields=missing), 400
    points = body.get("points", [])
    if not isinstance(points, list):
        return jsonify(error="Поле points должно быть массивом"), 400
    with LOCK:
        items = read_items()
        next_id = max([int(x["id"]) for x in items if str(x.get("id", "")).isdigit()] or [0]) + 1
        item = {
            "id": body.get("id", next_id),
            "title": str(body["title"]),
            "uav_id": str(body["uav_id"]),
            "started_at": str(body["started_at"]),
            "ended_at": body.get("ended_at"),
            "points": points,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        items.append(item)
        save_items(items)
    return jsonify(item), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=PORT, debug=False)
