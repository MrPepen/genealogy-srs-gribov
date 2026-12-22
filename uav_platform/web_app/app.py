import os
import requests
from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "uav-demo-secret-change-me")
GATEWAY_URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8000")


def api_get(path):
    response = requests.get(f"{GATEWAY_URL}{path}", timeout=4)
    response.raise_for_status()
    return response.json()


@app.get("/")
def index():
    try:
        logs = api_get("/logs")
        missions = api_get("/missions")
        telemetry = api_get("/telemetry/latest")
        try:
            health = api_get("/health")
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 503:
                health = exc.response.json()
            else:
                raise
        return render_template("index.html", logs=logs, missions=missions,
                               telemetry=telemetry, health=health)
    except requests.RequestException:
        return render_template("index.html", logs=[], missions=[], telemetry={},
                               health={"status": "unavailable", "services": {}},
                               gateway_error=True)


@app.post("/logs")
def add_log():
    payload = {
        "title": request.form.get("title", "").strip(),
        "drone_id": request.form.get("drone_id", "").strip(),
        "started_at": request.form.get("started_at", "").strip(),
        "points": []
    }
    try:
        response = requests.post(f"{GATEWAY_URL}/logs", json=payload, timeout=4)
        response.raise_for_status()
        flash("Полётный лог сохранён.", "success")
    except requests.RequestException as exc:
        flash(f"Не удалось сохранить лог: {exc}", "error")
    return redirect(url_for("index"))


@app.post("/missions")
def add_mission():
    payload = {
        "name": request.form.get("name", "").strip(),
        "source_log_id": request.form.get("source_log_id", "").strip(),
        "drone_id": request.form.get("drone_id", "").strip()
    }
    try:
        response = requests.post(f"{GATEWAY_URL}/missions", json=payload, timeout=4)
        response.raise_for_status()
        flash("Полётное задание создано.", "success")
    except requests.RequestException as exc:
        flash(f"Не удалось создать задание: {exc}", "error")
    return redirect(url_for("index"))


@app.post("/telemetry")
def add_telemetry():
    payload = {
        "drone_id": request.form.get("drone_id", "").strip(),
        "latitude": request.form.get("latitude") or None,
        "longitude": request.form.get("longitude") or None,
        "altitude_m": request.form.get("altitude_m") or None,
        "speed_m_s": request.form.get("speed_m_s") or None,
        "battery_percent": request.form.get("battery_percent") or None,
        "flight_mode": request.form.get("flight_mode", "MANUAL"),
        "gps_quality": request.form.get("gps_quality", "unknown")
    }
    for key in ("latitude", "longitude", "altitude_m", "speed_m_s", "battery_percent"):
        if payload[key] is not None:
            try:
                payload[key] = float(payload[key])
            except ValueError:
                flash(f"Поле {key} должно быть числом.", "error")
                return redirect(url_for("index"))
    try:
        response = requests.post(f"{GATEWAY_URL}/telemetry", json=payload, timeout=4)
        response.raise_for_status()
        flash("Телеметрия принята.", "success")
    except requests.RequestException as exc:
        flash(f"Не удалось передать телеметрию: {exc}", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=True)
