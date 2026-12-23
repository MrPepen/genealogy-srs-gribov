"""Unit tests for the UAV gRPC data services."""

import json

import flight_logs_pb2
import grpc
import missions_pb2
import uav_pb2
import pytest
from src_services import flight_logs_server, missions_server, uav_server


class FakeContext:
    def __init__(self):
        self.code = None
        self.details = None

    def set_code(self, code):
        self.code = code

    def set_details(self, details):
        self.details = details


@pytest.fixture
def logs_service(tmp_path, monkeypatch):
    monkeypatch.setattr(flight_logs_server, "DATA_FILE", tmp_path / "flight_logs.json")
    return flight_logs_server.FlightLogsServiceServicer()


@pytest.fixture
def missions_service(tmp_path, monkeypatch):
    monkeypatch.setattr(missions_server, "DATA_FILE", tmp_path / "missions.json")
    return missions_server.MissionsServiceServicer()


@pytest.fixture
def uav_service(tmp_path, monkeypatch):
    monkeypatch.setattr(uav_server, "DATA_FILE", tmp_path / "uav.json")
    return uav_server.UAVServiceServicer()


def test_flight_log_create_list_and_read(logs_service):
    context = FakeContext()
    request = flight_logs_pb2.CreateFlightLogRequest(
        title="Маршрут осмотра",
        uav_id="uav-01",
        started_at="2026-12-23T10:00:00Z",
        points=[flight_logs_pb2.RoutePoint(latitude=55.7, longitude=37.6, altitude_m=40)]
    )

    created = logs_service.CreateLog(request, context)
    listed = logs_service.GetLogs(flight_logs_pb2.Empty(), context)
    loaded = logs_service.GetLog(flight_logs_pb2.FlightLogRequest(log_id=created.id), context)

    assert created.id == 1
    assert len(listed.logs) == 1
    assert loaded.title == "Маршрут осмотра"
    assert loaded.points[0].altitude_m == 40


def test_flight_log_rejects_missing_required_fields(logs_service):
    context = FakeContext()
    result = logs_service.CreateLog(flight_logs_pb2.CreateFlightLogRequest(), context)

    assert result.id == 0
    assert context.code == grpc.StatusCode.INVALID_ARGUMENT


def test_flight_log_not_found(logs_service):
    context = FakeContext()
    result = logs_service.GetLog(flight_logs_pb2.FlightLogRequest(log_id=404), context)

    assert result.id == 0
    assert context.code == grpc.StatusCode.NOT_FOUND


def test_mission_create_list_and_read(missions_service):
    context = FakeContext()
    created = missions_service.CreateMission(
        missions_pb2.CreateMissionRequest(
            name="Повторный облёт",
            uav_id="uav-01",
            source_log_id="1"
        ),
        context
    )
    listed = missions_service.GetMissions(missions_pb2.Empty(), context)
    loaded = missions_service.GetMission(
        missions_pb2.MissionRequest(mission_id=created.id),
        context
    )

    assert created.id
    assert created.status == "draft"
    assert len(listed.missions) == 1
    assert loaded.name == "Повторный облёт"


def test_mission_rejects_missing_fields(missions_service):
    context = FakeContext()
    result = missions_service.CreateMission(missions_pb2.CreateMissionRequest(), context)

    assert result.id == ""
    assert context.code == grpc.StatusCode.INVALID_ARGUMENT


def test_mission_not_found(missions_service):
    context = FakeContext()
    result = missions_service.GetMission(missions_pb2.MissionRequest(mission_id="missing"), context)

    assert result.id == ""
    assert context.code == grpc.StatusCode.NOT_FOUND


def test_uav_create_list_and_read(uav_service):
    context = FakeContext()
    created = uav_service.CreateUAV(
        uav_pb2.CreateUAVRequest(
            id="uav-01",
            model="Quadcopter X",
            status="available",
            max_flight_time_min=35
        ),
        context
    )
    listed = uav_service.GetUAVs(uav_pb2.Empty(), context)
    loaded = uav_service.GetUAV(uav_pb2.UAVRequest(uav_id="uav-01"), context)

    assert created.id == "uav-01"
    assert len(listed.uavs) == 1
    assert loaded.model == "Quadcopter X"
    assert loaded.max_flight_time_min == 35


def test_uav_rejects_duplicate_id(uav_service):
    context = FakeContext()
    request = uav_pb2.CreateUAVRequest(id="uav-01", model="Quadcopter X")
    uav_service.CreateUAV(request, context)
    result = uav_service.CreateUAV(request, context)

    assert result.id == ""
    assert context.code == grpc.StatusCode.ALREADY_EXISTS


def test_uav_rejects_missing_fields(uav_service):
    context = FakeContext()
    result = uav_service.CreateUAV(uav_pb2.CreateUAVRequest(), context)

    assert result.id == ""
    assert context.code == grpc.StatusCode.INVALID_ARGUMENT


def test_uav_not_found(uav_service):
    context = FakeContext()
    result = uav_service.GetUAV(uav_pb2.UAVRequest(uav_id="missing"), context)

    assert result.id == ""
    assert context.code == grpc.StatusCode.NOT_FOUND


def test_saved_log_file_is_valid_json(logs_service):
    context = FakeContext()
    logs_service.CreateLog(
        flight_logs_pb2.CreateFlightLogRequest(
            title="Test log",
            uav_id="uav-01",
            started_at="2026-12-23T10:00:00Z"
        ),
        context
    )
    stored = json.loads(flight_logs_server.DATA_FILE.read_text(encoding="utf-8"))

    assert stored[0]["title"] == "Test log"
