import logging
import os

import grpc
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import JSONResponse

import flight_logs_pb2
import flight_logs_pb2_grpc
import missions_pb2
import missions_pb2_grpc
import uav_pb2
import uav_pb2_grpc

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("rest_to_grpc_gateway")

FLIGHT_LOGS_TARGET = os.getenv("FLIGHT_LOGS_GRPC_TARGET", "127.0.0.1:5001")
MISSIONS_TARGET = os.getenv("MISSIONS_GRPC_TARGET", "127.0.0.1:5002")
UAV_TARGET = os.getenv("UAV_GRPC_TARGET", "127.0.0.1:5003")
GRPC_TIMEOUT = float(os.getenv("GRPC_TIMEOUT", "4.0"))

app = FastAPI(
    title="UAV Mission API Gateway (REST to gRPC)",
    description="Внешний REST/JSON интерфейс и внутреннее взаимодействие с gRPC-сервисами БПЛА.",
    version="2.0.0"
)



class RoutePointInput(BaseModel):
    """Проверяемая точка маршрута в географических координатах."""

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    altitude_m: float = Field(ge=0)


class FlightLogInput(BaseModel):
    """Данные полётного лога, поступающие через REST API."""

    title: str = Field(min_length=1, max_length=120)
    uav_id: str = Field(min_length=1, max_length=80)
    started_at: str = Field(min_length=1, max_length=40)
    ended_at: str | None = None
    points: list[RoutePointInput] = Field(default_factory=list)


class MissionInput(BaseModel):
    """Данные полётного задания."""

    name: str = Field(min_length=1, max_length=120)
    uav_id: str = Field(min_length=1, max_length=80)
    source_log_id: str = Field(min_length=1, max_length=80)


class UAVInput(BaseModel):
    """Данные регистрируемого беспилотного аппарата."""

    id: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=120)
    status: str = Field(default="available", min_length=1, max_length=40)
    max_flight_time_min: int = Field(default=0, ge=0)


def handle_grpc_error(error: grpc.RpcError, service_name: str):
    code = error.code()
    details = error.details() or "Неизвестная ошибка gRPC"
    logger.warning("gRPC error from %s: %s — %s", service_name, code, details)
    if code == grpc.StatusCode.UNAVAILABLE:
        raise HTTPException(status_code=503, detail=f"gRPC {service_name} Service is unavailable")
    if code == grpc.StatusCode.NOT_FOUND:
        raise HTTPException(status_code=404, detail=details)
    if code == grpc.StatusCode.INVALID_ARGUMENT:
        raise HTTPException(status_code=400, detail=details)
    if code == grpc.StatusCode.ALREADY_EXISTS:
        raise HTTPException(status_code=409, detail=details)
    raise HTTPException(status_code=500, detail=f"Internal gRPC error: {details}")


def log_to_dict(item):
    return {
        "id": item.id,
        "title": item.title,
        "uav_id": item.uav_id,
        "started_at": item.started_at,
        "ended_at": item.ended_at,
        "points": [
            {"latitude": point.latitude, "longitude": point.longitude, "altitude_m": point.altitude_m}
            for point in item.points
        ]
    }


def mission_to_dict(item):
    return {
        "id": item.id,
        "name": item.name,
        "uav_id": item.uav_id,
        "source_log_id": item.source_log_id,
        "status": item.status,
        "created_at": item.created_at
    }


def uav_to_dict(item):
    return {
        "id": item.id,
        "model": item.model,
        "status": item.status,
        "max_flight_time_min": item.max_flight_time_min
    }


@app.get("/")
def root():
    return {"application": "UAV Mission API Gateway", "status": "running", "backend_protocol": "gRPC"}


@app.get("/health")
def health():
    checks = {}

    try:
        with grpc.insecure_channel(FLIGHT_LOGS_TARGET) as channel:
            flight_logs_pb2_grpc.FlightLogsServiceStub(channel).GetLogs(
                flight_logs_pb2.Empty(), timeout=GRPC_TIMEOUT
            )
        checks["flight_logs"] = {"status": "ok"}
    except grpc.RpcError as error:
        checks["flight_logs"] = {"status": "unavailable", "error": error.code().name}

    try:
        with grpc.insecure_channel(MISSIONS_TARGET) as channel:
            missions_pb2_grpc.MissionsServiceStub(channel).GetMissions(
                missions_pb2.Empty(), timeout=GRPC_TIMEOUT
            )
        checks["missions"] = {"status": "ok"}
    except grpc.RpcError as error:
        checks["missions"] = {"status": "unavailable", "error": error.code().name}

    try:
        with grpc.insecure_channel(UAV_TARGET) as channel:
            uav_pb2_grpc.UAVServiceStub(channel).GetUAVs(
                uav_pb2.Empty(), timeout=GRPC_TIMEOUT
            )
        checks["uav"] = {"status": "ok"}
    except grpc.RpcError as error:
        checks["uav"] = {"status": "unavailable", "error": error.code().name}

    status = "ok" if all(item["status"] == "ok" for item in checks.values()) else "degraded"
    return JSONResponse(
        content={"status": status, "services": checks},
        status_code=200 if status == "ok" else 503
    )


# REST -> gRPC: Flight Logs Service
@app.get("/logs")
def get_logs():
    try:
        with grpc.insecure_channel(FLIGHT_LOGS_TARGET) as channel:
            stub = flight_logs_pb2_grpc.FlightLogsServiceStub(channel)
            response = stub.GetLogs(flight_logs_pb2.Empty(), timeout=GRPC_TIMEOUT)
            return [log_to_dict(item) for item in response.logs]
    except grpc.RpcError as error:
        handle_grpc_error(error, "Flight Logs")


@app.get("/logs/{log_id}")
def get_log(log_id: int):
    try:
        with grpc.insecure_channel(FLIGHT_LOGS_TARGET) as channel:
            stub = flight_logs_pb2_grpc.FlightLogsServiceStub(channel)
            response = stub.GetLog(flight_logs_pb2.FlightLogRequest(log_id=log_id), timeout=GRPC_TIMEOUT)
            return log_to_dict(response)
    except grpc.RpcError as error:
        handle_grpc_error(error, "Flight Logs")


@app.post("/logs")
def create_log(payload: FlightLogInput):
    try:
        request = flight_logs_pb2.CreateFlightLogRequest(
            title=payload.title,
            uav_id=payload.uav_id,
            started_at=payload.started_at,
            ended_at=payload.ended_at or ""
        )
        for point in payload.points:
            request.points.add(
                latitude=point.latitude,
                longitude=point.longitude,
                altitude_m=point.altitude_m
            )
        with grpc.insecure_channel(FLIGHT_LOGS_TARGET) as channel:
            stub = flight_logs_pb2_grpc.FlightLogsServiceStub(channel)
            response = stub.CreateLog(request, timeout=GRPC_TIMEOUT)
            return log_to_dict(response)
    except (grpc.RpcError, TypeError, ValueError) as error:
        if isinstance(error, grpc.RpcError):
            handle_grpc_error(error, "Flight Logs")
        raise HTTPException(status_code=400, detail=f"Некорректные данные полётного лога: {error}")


# REST -> gRPC: Missions Service
@app.get("/missions")
def get_missions():
    try:
        with grpc.insecure_channel(MISSIONS_TARGET) as channel:
            stub = missions_pb2_grpc.MissionsServiceStub(channel)
            response = stub.GetMissions(missions_pb2.Empty(), timeout=GRPC_TIMEOUT)
            return [mission_to_dict(item) for item in response.missions]
    except grpc.RpcError as error:
        handle_grpc_error(error, "Missions")


@app.get("/missions/{mission_id}")
def get_mission(mission_id: str):
    try:
        with grpc.insecure_channel(MISSIONS_TARGET) as channel:
            stub = missions_pb2_grpc.MissionsServiceStub(channel)
            response = stub.GetMission(missions_pb2.MissionRequest(mission_id=mission_id), timeout=GRPC_TIMEOUT)
            return mission_to_dict(response)
    except grpc.RpcError as error:
        handle_grpc_error(error, "Missions")


@app.post("/missions")
def create_mission(payload: MissionInput):
    try:
        request = missions_pb2.CreateMissionRequest(
            name=payload.name,
            uav_id=payload.uav_id,
            source_log_id=payload.source_log_id
        )
        with grpc.insecure_channel(MISSIONS_TARGET) as channel:
            stub = missions_pb2_grpc.MissionsServiceStub(channel)
            response = stub.CreateMission(request, timeout=GRPC_TIMEOUT)
            return mission_to_dict(response)
    except grpc.RpcError as error:
        handle_grpc_error(error, "Missions")


# REST -> gRPC: UAV Service
@app.get("/uav")
def get_uav_list():
    try:
        with grpc.insecure_channel(UAV_TARGET) as channel:
            stub = uav_pb2_grpc.UAVServiceStub(channel)
            response = stub.GetUAVs(uav_pb2.Empty(), timeout=GRPC_TIMEOUT)
            return [uav_to_dict(item) for item in response.uavs]
    except grpc.RpcError as error:
        handle_grpc_error(error, "UAV")


@app.get("/uav/{uav_id}")
def get_uav(uav_id: str):
    try:
        with grpc.insecure_channel(UAV_TARGET) as channel:
            stub = uav_pb2_grpc.UAVServiceStub(channel)
            response = stub.GetUAV(uav_pb2.UAVRequest(uav_id=uav_id), timeout=GRPC_TIMEOUT)
            return uav_to_dict(response)
    except grpc.RpcError as error:
        handle_grpc_error(error, "UAV")


@app.post("/uav")
def create_uav(payload: UAVInput):
    try:
        request = uav_pb2.CreateUAVRequest(
            id=payload.id,
            model=payload.model,
            status=payload.status,
            max_flight_time_min=payload.max_flight_time_min
        )
        with grpc.insecure_channel(UAV_TARGET) as channel:
            stub = uav_pb2_grpc.UAVServiceStub(channel)
            response = stub.CreateUAV(request, timeout=GRPC_TIMEOUT)
            return uav_to_dict(response)
    except (grpc.RpcError, TypeError, ValueError) as error:
        if isinstance(error, grpc.RpcError):
            handle_grpc_error(error, "UAV")
        raise HTTPException(status_code=400, detail=f"Некорректные данные БПЛА: {error}")
