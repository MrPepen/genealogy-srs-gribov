import json
import logging
import sys
from concurrent import futures
from pathlib import Path
from threading import Lock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import grpc
import uav_pb2
import uav_pb2_grpc

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("uav_grpc")
DATA_FILE = Path(__file__).resolve().parent / "data" / "uav.json"
DATA_LOCK = Lock()


def load_uav():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_uav(items):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def to_message(item):
    return uav_pb2.UAVResponse(
        id=item["id"], model=item["model"], status=item.get("status", "available"),
        max_flight_time_min=int(item.get("max_flight_time_min") or 0)
    )


class UAVServiceServicer(uav_pb2_grpc.UAVServiceServicer):
    def GetUAVs(self, request, context):
        response = uav_pb2.UAVList()
        with DATA_LOCK:
            items = load_uav()
        for item in items:
            response.uavs.add().CopyFrom(to_message(item))
        return response

    def GetUAV(self, request, context):
        with DATA_LOCK:
            item = next((x for x in load_uav() if x["id"] == request.uav_id), None)
        if item is None:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"БПЛА {request.uav_id} не найден")
            return uav_pb2.UAVResponse()
        return to_message(item)

    def CreateUAV(self, request, context):
        if not request.id.strip() or not request.model.strip():
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("Поля id и model обязательны")
            return uav_pb2.UAVResponse()
        with DATA_LOCK:
            items = load_uav()
            if any(x["id"] == request.id for x in items):
                context.set_code(grpc.StatusCode.ALREADY_EXISTS)
                context.set_details(f"БПЛА {request.id} уже зарегистрирован")
                return uav_pb2.UAVResponse()
            item = {
                "id": request.id,
                "model": request.model,
                "status": request.status or "available",
                "max_flight_time_min": request.max_flight_time_min
            }
            items.append(item)
            save_uav(items)
        logger.info("Зарегистрирован БПЛА ID=%s", request.id)
        return to_message(item)


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    uav_pb2_grpc.add_UAVServiceServicer_to_server(UAVServiceServicer(), server)
    server.add_insecure_port("[::]:5003")
    server.start()
    print("gRPC UAV Service успешно запущен на порту 5003", flush=True)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        server.stop(0)


if __name__ == "__main__":
    serve()
