import os
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:8000"
WEB = "http://127.0.0.1:5004"
PROCESSES = {}


def start(name, command):
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    PROCESSES[name] = subprocess.Popen(
        command,
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


def wait_for(check, description, timeout=25):
    deadline = time.time() + timeout
    last_error = None
    while time.time() < deadline:
        try:
            if check():
                print(f"PASS: {description}")
                return
        except Exception as exc:
            last_error = exc
        time.sleep(0.5)
    raise RuntimeError(f"Timeout: {description}. Last error: {last_error}")


def get_json(path, expected=200):
    response = requests.get(f"{BASE}{path}", timeout=5)
    assert response.status_code == expected, (path, response.status_code, response.text)
    return response.json()


def post_json(path, payload, expected=201):
    response = requests.post(f"{BASE}{path}", json=payload, timeout=5)
    assert response.status_code == expected, (path, response.status_code, response.text)
    return response.json()


def stop(name):
    process = PROCESSES.pop(name, None)
    if process and process.poll() is None:
        process.terminate()
        process.wait(timeout=5)


def main():
    try:
        start("flight_logs", [sys.executable, "flight_logs_service/app.py"])
        start("missions", [sys.executable, "missions_service/app.py"])
        start("uav", [sys.executable, "uav_service/app.py"])
        start("gateway", [sys.executable, "-m", "uvicorn", "api_gateway.main:app",
                          "--host", "127.0.0.1", "--port", "8000"])
        start("web", [sys.executable, "web_app/app.py"])

        wait_for(lambda: requests.get(f"{BASE}/", timeout=2).status_code == 200,
                 "API Gateway starts")
        wait_for(lambda: requests.get(f"{WEB}/", timeout=2).status_code == 200,
                 "Flask Web App starts")
        wait_for(lambda: get_json("/health").get("status") == "ok",
                 "all three microservices are healthy")

        logs = get_json("/logs")
        assert len(logs) >= 3, f"Expected at least 3 seed logs, got {len(logs)}"
        print("PASS: GET /logs")

        existing_logs = get_json("/logs")
        fourth_log = next((item for item in existing_logs if str(item["id"]) == "4"), None)
        if fourth_log is None:
            fourth_log = post_json("/logs", {
                "id": 4,
                "title": "CI route verification",
                "uav_id": "UAV-001",
                "started_at": "2026-12-23T12:00:00",
                "points": []
            })
        assert str(fourth_log["id"]) == "4"
        assert any(str(item["id"]) == "4" for item in get_json("/logs"))
        print("PASS: POST /logs and verify fourth log")

        mission = post_json("/missions", {
            "name": "CI mission",
            "uav_id": "UAV-001",
            "source_log_id": "1"
        })
        assert mission["status"] == "draft"
        assert any(item["id"] == mission["id"] for item in get_json("/missions"))
        print("PASS: POST /missions and GET /missions")

        test_uav_id = f"UAV-CI-{int(time.time())}"
        drone = post_json("/uav", {
            "id": test_uav_id,
            "model": "CI Test Quadcopter",
            "status": "available",
            "max_flight_time_min": 20
        })
        assert drone["id"] == test_uav_id
        assert any(item["id"] == test_uav_id for item in get_json("/uav"))
        print("PASS: POST /uav and GET /uav")

        for page in ("/", "/logs", "/missions", "/uav"):
            response = requests.get(f"{WEB}{page}", timeout=5)
            assert response.status_code == 200, (page, response.status_code)
        print("PASS: all four Web App pages")

        stop("flight_logs")
        response = requests.get(f"{BASE}/logs", timeout=8)
        assert response.status_code == 503, (response.status_code, response.text)
        health_response = requests.get(f"{BASE}/health", timeout=5)
        assert health_response.status_code == 503
        assert health_response.json()["status"] == "degraded"
        web_logs = requests.get(f"{WEB}/logs", timeout=5)
        assert web_logs.status_code == 200
        assert "Не удалось загрузить" in web_logs.text
        print("PASS: unavailable microservice is handled with HTTP 503; Web App remains available")

        print("SMOKE TEST RESULT: SUCCESS")
    finally:
        for name in ("web", "gateway", "uav", "missions", "flight_logs"):
            stop(name)


if __name__ == "__main__":
    main()
