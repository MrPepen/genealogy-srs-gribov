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
log = logging.getLogger("missions")
PORT = int(os.getenv("PORT", "5002"))
DATA = Path(__file__).parent / "data" / "missions.json"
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
    return jsonify(service="missions", status="ok")


@app.get("/missions")
def list_missions():
    with LOCK:
        return jsonify(read_items())


@app.get("/missions/<mission_id>")
def get_mission(mission_id):
    with LOCK:
        item = next((x for x in read_items() if str(x["id"]) == str(mission_id)), None)
    if item is None:
        return jsonify(error="Полётное задание не найдено"), 404
    return jsonify(item)


@app.post("/missions")
def create_mission():
    body = request.get_json(silent=True) or {}
    missing = [k for k in ("name", "uav_id", "source_log_id") if not body.get(k)]
    if missing:
        return jsonify(error="Не заполнены обязательные поля", fields=missing), 400
    with LOCK:
        items = read_items()
        item = {
            "id": str(uuid4()),
            "name": str(body["name"]),
            "uav_id": str(body["uav_id"]),
            "source_log_id": str(body["source_log_id"]),
            "status": "draft",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        items.append(item)
        save_items(items)
    return jsonify(item), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=PORT, debug=False)
