"""REST-to-gRPC API Gateway tests with isolated gRPC stubs."""

import grpc
from fastapi.testclient import TestClient

import api_gateway.main as gateway
import flight_logs_pb2
import missions_pb2
import uav_pb2


client = TestClient(gateway.app)


class DummyChannel:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False


def install_stub(monkeypatch, grpc_module, stub_name, stub):
    monkeypatch.setattr(gateway.grpc, "insecure_channel", lambda target: DummyChannel())
    monkeypatch.setattr(grpc_module, stub_name, lambda channel: stub)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["backend_protocol"] == "gRPC"


def test_get_logs_translates_protobuf_to_json(monkeypatch):
    item = flight_logs_pb2.FlightLogResponse(
        id=7,
        title="Route A",
        uav_id="uav-01",
        started_at="2026-12-23T10:00:00Z",
        points=[flight_logs_pb2.RoutePoint(latitude=55.7, longitude=37.6, altitude_m=40)]
    )
    stub = type("Stub", (), {"GetLogs": lambda self, request, timeout: flight_logs_pb2.FlightLogList(logs=[item])})()
    install_stub(monkeypatch, gateway.flight_logs_pb2_grpc, "FlightLogsServiceStub", stub)

    response = client.get("/logs")

    assert response.status_code == 200
    assert response.json()[0]["id"] == 7
    assert response.json()[0]["points"][0]["altitude_m"] == 40


def test_get_single_log(monkeypatch):
    item = flight_logs_pb2.FlightLogResponse(id=3, title="Route B", uav_id="uav-02")
    stub = type("Stub", (), {"GetLog": lambda self, request, timeout: item})()
    install_stub(monkeypatch, gateway.flight_logs_pb2_grpc, "FlightLogsServiceStub", stub)

    response = client.get("/logs/3")

    assert response.status_code == 200
    assert response.json()["title"] == "Route B"


def test_create_log_sends_protobuf_request(monkeypatch):
    captured = {}
    item = flight_logs_pb2.FlightLogResponse(id=9, title="Recorded route", uav_id="uav-01")

    def create_log(self, request, timeout):
        captured["request"] = request
        return item

    stub = type("Stub", (), {"CreateLog": create_log})()
    install_stub(monkeypatch, gateway.flight_logs_pb2_grpc, "FlightLogsServiceStub", stub)
    response = client.post(
        "/logs",
        json={
            "title": "Recorded route",
            "uav_id": "uav-01",
            "started_at": "2026-12-23T10:00:00Z",
            "points": [{"latitude": 55.7, "longitude": 37.6, "altitude_m": 40}]
        }
    )

    assert response.status_code == 200
    assert captured["request"].points[0].latitude == 55.7


def test_invalid_route_coordinates_are_rejected_before_grpc(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("gRPC must not be called for invalid coordinates")

    stub = type("Stub", (), {"CreateLog": fail_if_called})()
    install_stub(monkeypatch, gateway.flight_logs_pb2_grpc, "FlightLogsServiceStub", stub)
    response = client.post(
        "/logs",
        json={
            "title": "Invalid route",
            "uav_id": "uav-01",
            "started_at": "2026-12-23T10:00:00Z",
            "points": [{"latitude": 95, "longitude": 37.6, "altitude_m": 40}]
        }
    )

    assert response.status_code == 422


def test_get_missions_translates_protobuf_to_json(monkeypatch):
    item = missions_pb2.MissionResponse(id="mission-1", name="Inspection", uav_id="uav-01")
    response_data = missions_pb2.MissionList(missions=[item])
    stub = type("Stub", (), {"GetMissions": lambda self, request, timeout: response_data})()
    install_stub(monkeypatch, gateway.missions_pb2_grpc, "MissionsServiceStub", stub)

    response = client.get("/missions")

    assert response.status_code == 200
    assert response.json()[0]["name"] == "Inspection"


def test_get_single_mission(monkeypatch):
    item = missions_pb2.MissionResponse(id="mission-2", name="Repeat route")
    stub = type("Stub", (), {"GetMission": lambda self, request, timeout: item})()
    install_stub(monkeypatch, gateway.missions_pb2_grpc, "MissionsServiceStub", stub)

    response = client.get("/missions/mission-2")

    assert response.status_code == 200
    assert response.json()["id"] == "mission-2"


def test_create_mission(monkeypatch):
    item = missions_pb2.MissionResponse(id="mission-3", name="Repeat route")
    stub = type("Stub", (), {"CreateMission": lambda self, request, timeout: item})()
    install_stub(monkeypatch, gateway.missions_pb2_grpc, "MissionsServiceStub", stub)

    response = client.post(
        "/missions",
        json={"name": "Repeat route", "uav_id": "uav-01", "source_log_id": "7"}
    )

    assert response.status_code == 200
    assert response.json()["id"] == "mission-3"


def test_get_uav_list(monkeypatch):
    item = uav_pb2.UAVResponse(id="uav-01", model="Quadcopter X", max_flight_time_min=35)
    response_data = uav_pb2.UAVList(uavs=[item])
    stub = type("Stub", (), {"GetUAVs": lambda self, request, timeout: response_data})()
    install_stub(monkeypatch, gateway.uav_pb2_grpc, "UAVServiceStub", stub)

    response = client.get("/uav")

    assert response.status_code == 200
    assert response.json()[0]["model"] == "Quadcopter X"


def test_get_single_uav(monkeypatch):
    item = uav_pb2.UAVResponse(id="uav-02", model="Quadcopter Y")
    stub = type("Stub", (), {"GetUAV": lambda self, request, timeout: item})()
    install_stub(monkeypatch, gateway.uav_pb2_grpc, "UAVServiceStub", stub)

    response = client.get("/uav/uav-02")

    assert response.status_code == 200
    assert response.json()["id"] == "uav-02"


def test_create_uav(monkeypatch):
    item = uav_pb2.UAVResponse(id="uav-03", model="Quadcopter Z", max_flight_time_min=42)
    stub = type("Stub", (), {"CreateUAV": lambda self, request, timeout: item})()
    install_stub(monkeypatch, gateway.uav_pb2_grpc, "UAVServiceStub", stub)

    response = client.post(
        "/uav",
        json={"id": "uav-03", "model": "Quadcopter Z", "max_flight_time_min": 42}
    )

    assert response.status_code == 200
    assert response.json()["max_flight_time_min"] == 42


def test_negative_uav_flight_time_is_rejected():
    response = client.post(
        "/uav",
        json={"id": "uav-04", "model": "Quadcopter", "max_flight_time_min": -1}
    )
    assert response.status_code == 422


def test_health_reports_all_services(monkeypatch):
    log_stub = type("LogStub", (), {"GetLogs": lambda self, request, timeout: flight_logs_pb2.FlightLogList()})()
    mission_stub = type("MissionStub", (), {"GetMissions": lambda self, request, timeout: missions_pb2.MissionList()})()
    uav_stub = type("UAVStub", (), {"GetUAVs": lambda self, request, timeout: uav_pb2.UAVList()})()
    monkeypatch.setattr(gateway.grpc, "insecure_channel", lambda target: DummyChannel())
    monkeypatch.setattr(gateway.flight_logs_pb2_grpc, "FlightLogsServiceStub", lambda channel: log_stub)
    monkeypatch.setattr(gateway.missions_pb2_grpc, "MissionsServiceStub", lambda channel: mission_stub)
    monkeypatch.setattr(gateway.uav_pb2_grpc, "UAVServiceStub", lambda channel: uav_stub)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert set(response.json()["services"]) == {"flight_logs", "missions", "uav"}


class UnavailableError(grpc.RpcError):
    def code(self):
        return grpc.StatusCode.UNAVAILABLE

    def details(self):
        return "service stopped"


def test_gateway_maps_grpc_unavailable_to_http_503(monkeypatch):
    def unavailable(self, request, timeout):
        raise UnavailableError()

    stub = type("Stub", (), {"GetLogs": unavailable})()
    install_stub(monkeypatch, gateway.flight_logs_pb2_grpc, "FlightLogsServiceStub", stub)

    response = client.get("/logs")

    assert response.status_code == 503
