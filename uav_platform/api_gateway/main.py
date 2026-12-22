import asyncio
import os

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

FLIGHT_LOGS_URL = os.getenv("FLIGHT_LOGS_URL", "http://127.0.0.1:5001")
MISSIONS_URL = os.getenv("MISSIONS_URL", "http://127.0.0.1:5002")
TELEMETRY_URL = os.getenv("TELEMETRY_URL", "http://127.0.0.1:5003")

app = FastAPI(
    title="UAV Mission API Gateway",
    description="Единая точка доступа к сервисам полётных логов, заданий и телеметрии.",
    version="1.0.0"
)


async def forward(method: str, url: str, json_body=None):
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.request(method, url, json=json_body)
            response.raise_for_status()
            return response.json() if response.content else {}
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json()
        except ValueError:
            detail = exc.response.text
        raise HTTPException(status_code=exc.response.status_code, detail=detail)
    except (httpx.ConnectError, httpx.TimeoutException):
        raise HTTPException(status_code=503, detail="Внутренний сервис временно недоступен")


@app.get("/")
async def root():
    return {"application": "UAV Mission API Gateway", "status": "running"}


@app.get("/health")
async def health():
    services = {
        "flight_logs": f"{FLIGHT_LOGS_URL}/health",
        "missions": f"{MISSIONS_URL}/health",
        "telemetry": f"{TELEMETRY_URL}/health"
    }

    async def check(name, url):
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                response = await client.get(url)
                response.raise_for_status()
                return name, {"status": "ok", "details": response.json()}
        except Exception as exc:
            return name, {"status": "unavailable", "error": str(exc)}

    results = dict(await asyncio.gather(*(check(name, url) for name, url in services.items())))
    overall = "ok" if all(x["status"] == "ok" for x in results.values()) else "degraded"
    return JSONResponse({"status": overall, "services": results},
                        status_code=200 if overall == "ok" else 503)


@app.get("/logs")
async def list_logs():
    return await forward("GET", f"{FLIGHT_LOGS_URL}/logs")


@app.get("/logs/{log_id}")
async def get_log(log_id: str):
    return await forward("GET", f"{FLIGHT_LOGS_URL}/logs/{log_id}")


@app.post("/logs")
async def create_log(request: Request):
    return await forward("POST", f"{FLIGHT_LOGS_URL}/logs", await request.json())


@app.get("/missions")
async def list_missions():
    return await forward("GET", f"{MISSIONS_URL}/missions")


@app.get("/missions/{mission_id}")
async def get_mission(mission_id: str):
    return await forward("GET", f"{MISSIONS_URL}/missions/{mission_id}")


@app.post("/missions")
async def create_mission(request: Request):
    return await forward("POST", f"{MISSIONS_URL}/missions", await request.json())


@app.post("/missions/{mission_id}/validate")
async def validate_mission(mission_id: str):
    return await forward("POST", f"{MISSIONS_URL}/missions/{mission_id}/validate", {})


@app.get("/telemetry/latest")
async def latest_telemetry():
    return await forward("GET", f"{TELEMETRY_URL}/telemetry/latest")


@app.post("/telemetry")
async def receive_telemetry(request: Request):
    return await forward("POST", f"{TELEMETRY_URL}/telemetry", await request.json())
