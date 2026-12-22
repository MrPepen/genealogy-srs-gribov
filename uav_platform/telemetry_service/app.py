from datetime import datetime, timezone
from threading import Lock

from flask import Flask, jsonify, request

app = Flask(__name__)
LATEST = {}
LOCK = Lock()


@app.get("/health")
def health():
    return jsonify({"service": "telemetry", "status": "ok"})


@app.get("/telemetry/latest")
def latest_telemetry():
    with LOCK:
        return jsonify(LATEST)


@app.post("/telemetry")
def receive_telemetry():
    payload = request.get_json(silent=True) or {}
    if not payload.get("drone_id"):
        return jsonify({"error": "drone_id is required"}), 400
    allowed = ("latitude", "longitude", "altitude_m", "speed_m_s",
               "battery_percent", "flight_mode", "gps_quality")
    record = {key: payload.get(key) for key in allowed if key in payload}
    record["drone_id"] = str(payload["drone_id"])
    record["received_at"] = datetime.now(timezone.utc).isoformat()
    with LOCK:
        LATEST[record["drone_id"]] = record
    return jsonify(record), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5003, debug=True)
