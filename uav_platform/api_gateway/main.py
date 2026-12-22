import asyncio, logging, os, time
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
logger=logging.getLogger("api-gateway")
FLIGHT_LOGS_URL=os.getenv("FLIGHT_LOGS_URL","http://127.0.0.1:5001")
MISSIONS_URL=os.getenv("MISSIONS_URL","http://127.0.0.1:5002")
UAV_URL=os.getenv("UAV_URL","http://127.0.0.1:5003")
app=FastAPI(title="UAV Mission API Gateway",version="1.0.0",description="Единая точка доступа к сервисам полётных логов, заданий и БПЛА.")

@app.middleware("http")
async def log_requests(request:Request,call_next):
    started=time.perf_counter()
    try:
        response=await call_next(request)
        logger.info("%s %s -> %s (%.3f s)",request.method,request.url.path,response.status_code,time.perf_counter()-started)
        return response
    except Exception:
        logger.exception("Ошибка обработки %s %s",request.method,request.url.path)
        raise

async def forward(method,url,payload=None):
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            response=await client.request(method,url,json=payload)
            response.raise_for_status()
            return response.json() if response.content else {}
    except httpx.HTTPStatusError as exc:
        try: detail=exc.response.json()
        except ValueError: detail=exc.response.text
        raise HTTPException(status_code=exc.response.status_code,detail=detail)
    except (httpx.ConnectError,httpx.TimeoutException):
        logger.exception("Внутренний сервис недоступен: %s",url)
        raise HTTPException(status_code=503,detail="Внутренний сервис временно недоступен")

@app.get("/")
async def root(): return {"application":"UAV Mission API Gateway","status":"running"}

@app.get("/health")
async def health():
    targets={"flight_logs":f"{FLIGHT_LOGS_URL}/health","missions":f"{MISSIONS_URL}/health","uav":f"{UAV_URL}/health"}
    async def check(name,url):
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                response=await client.get(url); response.raise_for_status()
                return name,{"status":"ok","details":response.json()}
        except Exception as exc: return name,{"status":"unavailable","error":str(exc)}
    states=dict(await asyncio.gather(*(check(name,url) for name,url in targets.items())))
    overall="ok" if all(x["status"]=="ok" for x in states.values()) else "degraded"
    return JSONResponse({"status":overall,"services":states},status_code=200 if overall=="ok" else 503)

@app.get("/logs")
async def list_logs(): return await forward("GET",f"{FLIGHT_LOGS_URL}/logs")
@app.get("/logs/{log_id}")
async def get_log(log_id:str): return await forward("GET",f"{FLIGHT_LOGS_URL}/logs/{log_id}")
@app.post("/logs")
async def create_log(request:Request): return await forward("POST",f"{FLIGHT_LOGS_URL}/logs",await request.json())
@app.get("/missions")
async def list_missions(): return await forward("GET",f"{MISSIONS_URL}/missions")
@app.get("/missions/{mission_id}")
async def get_mission(mission_id:str): return await forward("GET",f"{MISSIONS_URL}/missions/{mission_id}")
@app.post("/missions")
async def create_mission(request:Request): return await forward("POST",f"{MISSIONS_URL}/missions",await request.json())
@app.get("/uav")
async def list_uav(): return await forward("GET",f"{UAV_URL}/uav")
@app.get("/uav/{uav_id}")
async def get_uav(uav_id:str): return await forward("GET",f"{UAV_URL}/uav/{uav_id}")
@app.post("/uav")
async def create_uav(request:Request): return await forward("POST",f"{UAV_URL}/uav",await request.json())
