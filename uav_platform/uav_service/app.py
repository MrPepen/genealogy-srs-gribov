import json, logging, os
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app=Flask(__name__)
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
log=logging.getLogger("uav")
PORT=int(os.getenv("PORT","5003"))
DATA=Path(__file__).parent/"data"/"uav.json"
LOCK=Lock()

def read_items():
    DATA.parent.mkdir(parents=True,exist_ok=True)
    if not DATA.exists():
        DATA.write_text(json.dumps([{"id":"UAV-001","model":"Quadcopter","status":"available","max_flight_time_min":25}],ensure_ascii=False,indent=2),encoding="utf-8")
    return json.loads(DATA.read_text(encoding="utf-8"))

def save_items(items):
    DATA.parent.mkdir(parents=True,exist_ok=True)
    DATA.write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")

@app.before_request
def request_log():
    log.info("%s %s",request.method,request.path)

@app.get("/health")
def health():
    return jsonify(service="uav",status="ok")

@app.get("/uav")
def list_uav():
    with LOCK: return jsonify(read_items())

@app.get("/uav/<uav_id>")
def get_uav(uav_id):
    with LOCK: item=next((x for x in read_items() if x["id"]==uav_id),None)
    if item is None: return jsonify(error="БПЛА не найден"),404
    return jsonify(item)

@app.post("/uav")
def create_uav():
    body=request.get_json(silent=True) or {}
    missing=[k for k in ("id","model") if not body.get(k)]
    if missing: return jsonify(error="Не заполнены обязательные поля",fields=missing),400
    with LOCK:
        items=read_items()
        if any(x["id"]==str(body["id"]) for x in items): return jsonify(error="БПЛА с таким ID уже существует"),409
        item={"id":str(body["id"]),"model":str(body["model"]),"status":str(body.get("status","available")),"max_flight_time_min":body.get("max_flight_time_min"),"created_at":datetime.now(timezone.utc).isoformat()}
        items.append(item); save_items(items)
    return jsonify(item),201

if __name__=="__main__": app.run(host="127.0.0.1",port=PORT,debug=False)
