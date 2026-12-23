import subprocess
import sys
import time
import uuid
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
GATEWAY = "http://127.0.0.1:8000"
WEB = "http://127.0.0.1:5004"
PROCESSES = []


def start_process(command):
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    PROCESSES.append(process)
    return process


def wait_for_gateway(timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            root_response = requests.get(f"{GATEWAY}/", timeout=2)
            if root_response.status_code == 200:
                logs_response = requests.get(f"{GATEWAY}/logs", timeout=2)
                missions_response = requests.get(f"{GATEWAY}/missions", timeout=2)
                uav_response = requests.get(f"{GATEWAY}/uav", timeout=2)
                if all(response.status_code == 200 for response in
                       (logs_response, missions_response, uav_response)):
                    return
        except requests.RequestException:
            pass
        time.sleep(0.5)
    raise RuntimeError("API Gateway or one of the gRPC services did not become ready")


def stop_process(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def main():
    try:
        flight_logs = start_process([sys.executable, "src_services/flight_logs_server.py"])
        missions = start_process([sys.executable, "src_services/missions_server.py"])
        uav = start_process([sys.executable, "src_services/uav_server.py"])
        gateway = start_process([
            sys.executable, "-m", "uvicorn", "api_gateway.main:app",
            "--host", "127.0.0.1", "--port", "8000"
        ])
        web = start_process([sys.executable, "web_app/app.py"])

        wait_for_gateway()
        print("PASS: three gRPC services and API Gateway are available")

        logs = requests.get(f"{GATEWAY}/logs", timeout=5)
        assert logs.status_code == 200 and len(logs.json()) >= 3
        assert requests.get(f"{GATEWAY}/missions", timeout=5).status_code == 200
        assert len(requests.get(f"{GATEWAY}/uav", timeout=5).json()) >= 3
        health_ok = requests.get(f"{GATEWAY}/health", timeout=5)
        assert health_ok.status_code == 200 and health_ok.json()["status"] == "ok"
        print("PASS: REST GET endpoints and /health return data from gRPC services")

        current_logs = requests.get(f"{GATEWAY}/logs", timeout=5).json()
        fourth_log = next((item for item in current_logs if int(item["id"]) == 4), None)
        if fourth_log is None:
            response = requests.post(f"{GATEWAY}/logs", json={
                "title": "Проверочный маршрут gRPC",
                "uav_id": "UAV-001",
                "started_at": "2026-12-23T10:00:00",
                "points": [
                    {"latitude": 55.7512, "longitude": 37.6184, "altitude_m": 30}
                ]
            }, timeout=5)
            assert response.status_code == 200, response.text
            fourth_log = response.json()
        assert int(fourth_log["id"]) == 4
        assert requests.get(f"{GATEWAY}/logs/4", timeout=5).status_code == 200
        print("PASS: REST POST/GET for a flight log is translated to gRPC")

        mission_response = requests.post(f"{GATEWAY}/missions", json={
            "name": "Проверка преобразования REST в gRPC",
            "uav_id": "UAV-001",
            "source_log_id": "4"
        }, timeout=5)
        assert mission_response.status_code == 200, mission_response.text
        mission_id = mission_response.json()["id"]
        assert requests.get(f"{GATEWAY}/missions/{mission_id}", timeout=5).status_code == 200
        print("PASS: REST POST/GET for a mission is translated to gRPC")

        test_uav_id = f"UAV-CI-{uuid.uuid4().hex[:8]}"
        uav_response = requests.post(f"{GATEWAY}/uav", json={
            "id": test_uav_id,
            "model": "Integration Test Quadcopter",
            "status": "available",
            "max_flight_time_min": 20
        }, timeout=5)
        assert uav_response.status_code == 200, uav_response.text
        assert requests.get(f"{GATEWAY}/uav/{test_uav_id}", timeout=5).status_code == 200
        print("PASS: REST POST/GET for a UAV is translated to gRPC")

        assert requests.get(f"{GATEWAY}/logs/999999", timeout=5).status_code == 404
        print("PASS: gRPC NOT_FOUND is translated to HTTP 404")

        for page in ("/", "/logs", "/missions", "/uav"):
            page_response = requests.get(f"{WEB}{page}", timeout=5)
            assert page_response.status_code == 200, (page, page_response.status_code)
        print("PASS: existing Flask Web App pages work without frontend changes")

        stop_process(uav)
        unavailable = requests.get(f"{GATEWAY}/uav", timeout=8)
        assert unavailable.status_code == 503, (unavailable.status_code, unavailable.text)
        degraded_health = requests.get(f"{GATEWAY}/health", timeout=8)
        assert degraded_health.status_code == 503
        assert degraded_health.json()["status"] == "degraded"
        web_response = requests.get(f"{WEB}/uav", timeout=5)
        assert web_response.status_code == 200
        print("PASS: gRPC UNAVAILABLE is translated to HTTP 503; Web App stays available")
        print("SMOKE TEST RESULT: SUCCESS")
    finally:
        for process in reversed(PROCESSES):
            stop_process(process)


if __name__ == "__main__":
    main()
