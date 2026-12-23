import os

import requests
from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "uav-demo-secret-change-before-deployment")
API_GATEWAY_URL = os.getenv("API_GATEWAY_URL", "http://127.0.0.1:8000")
TIMEOUT = 5.0


def gateway_get(path):
    response = requests.get(f"{API_GATEWAY_URL}{path}", timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def gateway_post(path, payload):
    response = requests.post(f"{API_GATEWAY_URL}{path}", json=payload, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


@app.get("/")
def index():
    try:
        health = gateway_get("/health")
    except requests.RequestException as exc:
        health = {"status": "unavailable", "error": str(exc)}
    return render_template("index.html", health=health)


@app.get("/logs")
def logs_page():
    try:
        logs = gateway_get("/logs")
        error = None
    except requests.RequestException as exc:
        logs, error = [], str(exc)
    return render_template("logs.html", logs=logs, error=error)


@app.post("/logs")
def create_log():
    payload = {
        "title": request.form.get("title", "").strip(),
        "uav_id": request.form.get("uav_id", "").strip(),
        "started_at": request.form.get("started_at", "").strip(),
        "points": []
    }
    try:
        gateway_post("/logs", payload)
        flash("Полётный лог успешно сохранён.", "success")
    except requests.RequestException as exc:
        flash(f"Не удалось сохранить полётный лог: {exc}", "error")
    return redirect(url_for("logs_page"))


@app.get("/missions")
def missions_page():
    try:
        missions = gateway_get("/missions")
        error = None
    except requests.RequestException as exc:
        missions, error = [], str(exc)
    return render_template("missions.html", missions=missions, error=error)


@app.post("/missions")
def create_mission():
    payload = {
        "name": request.form.get("name", "").strip(),
        "uav_id": request.form.get("uav_id", "").strip(),
        "source_log_id": request.form.get("source_log_id", "").strip()
    }
    try:
        gateway_post("/missions", payload)
        flash("Полётное задание успешно создано.", "success")
    except requests.RequestException as exc:
        flash(f"Не удалось создать задание: {exc}", "error")
    return redirect(url_for("missions_page"))


@app.get("/uav")
def uav_page():
    try:
        uav_list = gateway_get("/uav")
        error = None
    except requests.RequestException as exc:
        uav_list, error = [], str(exc)
    return render_template("uav.html", uav_list=uav_list, error=error)


@app.post("/uav")
def create_uav():
    payload = {
        "id": request.form.get("id", "").strip(),
        "model": request.form.get("model", "").strip(),
        "status": request.form.get("status", "available").strip(),
        "max_flight_time_min": request.form.get("max_flight_time_min") or None
    }
    if payload["max_flight_time_min"]:
        try:
            payload["max_flight_time_min"] = int(payload["max_flight_time_min"])
        except ValueError:
            flash("Максимальное время полёта должно быть целым числом.", "error")
            return redirect(url_for("uav_page"))

    try:
        gateway_post("/uav", payload)
        flash("Беспилотный аппарат успешно зарегистрирован.", "success")
    except requests.RequestException as exc:
        flash(f"Не удалось зарегистрировать БПЛА: {exc}", "error")
    return redirect(url_for("uav_page"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5004, debug=False)
