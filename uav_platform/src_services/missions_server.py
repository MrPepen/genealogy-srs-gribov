import json
import logging
import sys
from concurrent import futures
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import grpc
import missions_pb2
import missions_pb2_grpc

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("missions_grpc")
DATA_FILE = Path(__file__).resolve().parent / "data" / "missions.json"
DATA_LOCK = Lock()


def load_missions():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_missions(items):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def to_message(item):
    return missions_pb2.MissionResponse(
        id=str(item["id"]), name=item["name"], uav_id=item["uav_id"],
        source_log_id=str(item["source_log_id"]), status=item.get("status", "draft"),
        created_at=item.get("created_at", "")
    )


class MissionsServiceServicer(missions_pb2_grpc.MissionsServiceServicer):
    def GetMissions(self, request, context):
        response = missions_pb2.MissionList()
        with DATA_LOCK:
            items = load_missions()
        for item in items:
            response.missions.add().CopyFrom(to_message(item))
        return response

    def GetMission(self, request, context):
        with DATA_LOCK:
            item = next((x for x in load_missions() if str(x["id"]) == request.mission_id), None)
        if item is None:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Полётное задание {request.mission_id} не найдено")
            return missions_pb2.MissionResponse()
        return to_message(item)

    def CreateMission(self, request, context):
        if not request.name.strip() or not request.uav_id.strip() or not request.source_log_id.strip():
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("Поля name, uav_id и source_log_id обязательны")
            return missions_pb2.MissionResponse()
        item = {
            "id": str(uuid4()),
            "name": request.name,
            "uav_id": request.uav_id,
            "source_log_id": request.source_log_id,
            "status": "draft",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        with DATA_LOCK:
            items = load_missions()
            items.append(item)
            save_missions(items)
        logger.info("Создано полётное задание ID=%s", item["id"])
        return to_message(item)


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    missions_pb2_grpc.add_MissionsServiceServicer_to_server(MissionsServiceServicer(), server)
    server.add_insecure_port("[::]:5002")
    server.start()
    print("gRPC Missions Service успешно запущен на порту 5002", flush=True)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        server.stop(0)


if __name__ == "__main__":
    serve()
