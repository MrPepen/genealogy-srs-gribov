import asyncio
import logging
import os
import time

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
logger = logging.getLogger("api_gateway")

FLIGHT_LOGS_SERVICE = os.getenv("FLIGHT_LOGS_URL", "http://127.0.0.1:5001")
MISSIONS_SERVICE = os.getenv("MISSIONS_URL", "http://127.0.0.1:5002")
UAV_SERVICE = os.getenv("UAV_URL", "http://127.0.0.1:5003")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "5.0"))

app = FastAPI(
    title="UAV Mission API Gateway",
    version="1.0.0",
    description="Единая точка доступа к сервисам полётных логов, заданий и беспилотных аппаратов."
)


@app.middleware("http")
async def log_incoming_requests(request: Request, call_next):
    started_at = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed = time.perf_counter() - started_at
        logger.info(
            "%s %s -> %s (%.3f sec)",
            request.method, request.url.path, response.status_code, elapsed
        )
        return response
    except Exception:
        logger.exception("Ошибка обработки запроса %s %s", request.method, request.url.path)
        raise


async def forward_request(method: str, url: str, payload=None):
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.request(method, url, json=payload)
            response.raise_for_status()
            return response.json() if response.content else {}
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json()
        except ValueError:
            detail = exc.response.text
        raise HTTPException(status_code=exc.response.status_code, detail=detail)
    except httpx.RequestError as exc:
        logger.error("Внутренний сервис недоступен (%s): %s", url, exc)
        raise HTTPException(
            status_code=503,
            detail=f"Внутренний сервис временно недоступен: {url}"
        )


@app.get("/")
async def root():
    return {"application": "UAV Mission API Gateway", "status": "running"}


@app.get("/health")
async def health():
    services = {
        "flight_logs": f"{FLIGHT_LOGS_SERVICE}/health",
        "missions": f"{MISSIONS_SERVICE}/health",
        "uav": f"{UAV_SERVICE}/health"
    }

    async def check_service(name, url):
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                return name, {"status": "ok", "details": response.json()}
        except Exception as exc:
            return name, {"status": "unavailable", "error": str(exc)}

    results = dict(await asyncio.gather(
        *(check_service(name, url) for name, url in services.items())
    ))
    overall_status = (
        "ok" if all(item["status"] == "ok" for item in results.values())
        else "degraded"
    )
    return JSONResponse(
        content={"status": overall_status, "services": results},
        status_code=200 if overall_status == "ok" else 503
    )


@app.get("/logs")
async def get_logs():
    return await forward_request("GET", f"{FLIGHT_LOGS_SERVICE}/logs")


@app.get("/logs/{log_id}")
async def get_log(log_id: str):
    return await forward_request("GET", f"{FLIGHT_LOGS_SERVICE}/logs/{log_id}")


@app.post("/logs")
async def create_log(request: Request):
    payload = await request.json()
    return await forward_request("POST", f"{FLIGHT_LOGS_SERVICE}/logs", payload)


@app.get("/missions")
async def get_missions():
    return await forward_request("GET", f"{MISSIONS_SERVICE}/missions")


@app.get("/missions/{mission_id}")
async def get_mission(mission_id: str):
    return await forward_request("GET", f"{MISSIONS_SERVICE}/missions/{mission_id}")


@app.post("/missions")
async def create_mission(request: Request):
    payload = await request.json()
    return await forward_request("POST", f"{MISSIONS_SERVICE}/missions", payload)


@app.get("/uav")
async def get_uav_list():
    return await forward_request("GET", f"{UAV_SERVICE}/uav")


@app.get("/uav/{uav_id}")
async def get_uav(uav_id: str):
    return await forward_request("GET", f"{UAV_SERVICE}/uav/{uav_id}")


@app.post("/uav")
async def create_uav(request: Request):
    payload = await request.json()
    return await forward_request("POST", f"{UAV_SERVICE}/uav", payload)
