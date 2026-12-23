import json
import logging
import sys
from concurrent import futures
from pathlib import Path
from threading import Lock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import grpc
import flight_logs_pb2
import flight_logs_pb2_grpc

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("flight_logs_grpc")
DATA_FILE = Path(__file__).resolve().parent / "data" / "flight_logs.json"
DATA_LOCK = Lock()


def load_logs():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_logs(logs):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding="utf-8")


def to_message(item):
    message = flight_logs_pb2.FlightLogResponse(
        id=int(item["id"]), title=item["title"], uav_id=item["uav_id"],
        started_at=item.get("started_at", ""), ended_at=item.get("ended_at") or ""
    )
    for point in item.get("points", []):
        message.points.add(
            latitude=float(point.get("latitude", 0)),
            longitude=float(point.get("longitude", 0)),
            altitude_m=float(point.get("altitude_m", 0))
        )
    return message


class FlightLogsServiceServicer(flight_logs_pb2_grpc.FlightLogsServiceServicer):
    def GetLogs(self, request, context):
        response = flight_logs_pb2.FlightLogList()
        with DATA_LOCK:
            items = load_logs()
        for item in items:
            response.logs.add().CopyFrom(to_message(item))
        return response

    def GetLog(self, request, context):
        with DATA_LOCK:
            item = next((x for x in load_logs() if int(x["id"]) == request.log_id), None)
        if item is None:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Полётный лог с ID {request.log_id} не найден")
            return flight_logs_pb2.FlightLogResponse()
        return to_message(item)

    def CreateLog(self, request, context):
        if not request.title.strip() or not request.uav_id.strip() or not request.started_at.strip():
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("Поля title, uav_id и started_at обязательны")
            return flight_logs_pb2.FlightLogResponse()

        with DATA_LOCK:
            items = load_logs()
            new_id = max([int(x["id"]) for x in items], default=0) + 1
            item = {
                "id": new_id,
                "title": request.title,
                "uav_id": request.uav_id,
                "started_at": request.started_at,
                "ended_at": request.ended_at,
                "points": [
                    {"latitude": p.latitude, "longitude": p.longitude, "altitude_m": p.altitude_m}
                    for p in request.points
                ]
            }
            items.append(item)
            save_logs(items)
        logger.info("Создан полётный лог ID=%s", new_id)
        return to_message(item)


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    flight_logs_pb2_grpc.add_FlightLogsServiceServicer_to_server(FlightLogsServiceServicer(), server)
    server.add_insecure_port("[::]:5001")
    server.start()
    print("gRPC Flight Logs Service успешно запущен на порту 5001", flush=True)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        server.stop(0)


if __name__ == "__main__":
    serve()
