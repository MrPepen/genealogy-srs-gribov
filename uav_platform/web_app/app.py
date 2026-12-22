import os, requests
from flask import Flask, flash, redirect, render_template, request, url_for
app=Flask(__name__)
app.secret_key=os.getenv("FLASK_SECRET_KEY","change-this-demo-secret")
GATEWAY=os.getenv("GATEWAY_URL","http://127.0.0.1:8000")

def api_get(path):
    response=requests.get(f"{GATEWAY}{path}",timeout=5); response.raise_for_status(); return response.json()
def api_post(path,payload):
    response=requests.post(f"{GATEWAY}{path}",json=payload,timeout=5); response.raise_for_status(); return response.json()

@app.get("/")
def index(): return render_template("index.html")
@app.get("/logs")
def logs_page():
    try: items=api_get("/logs"); error=None
    except requests.RequestException as exc: items=[]; error=str(exc)
    return render_template("logs.html",items=items,error=error)
@app.post("/logs")
def add_log():
    payload={"title":request.form.get("title","").strip(),"uav_id":request.form.get("uav_id","").strip(),"started_at":request.form.get("started_at","").strip(),"points":[]}
    try: api_post("/logs",payload); flash("Полётный лог сохранён.","success")
    except requests.RequestException as exc: flash(f"Не удалось сохранить лог: {exc}","error")
    return redirect(url_for("logs_page"))
@app.get("/missions")
def missions_page():
    try: items=api_get("/missions"); error=None
    except requests.RequestException as exc: items=[]; error=str(exc)
    return render_template("missions.html",items=items,error=error)
@app.post("/missions")
def add_mission():
    payload={"name":request.form.get("name","").strip(),"uav_id":request.form.get("uav_id","").strip(),"source_log_id":request.form.get("source_log_id","").strip()}
    try: api_post("/missions",payload); flash("Полётное задание создано.","success")
    except requests.RequestException as exc: flash(f"Не удалось создать задание: {exc}","error")
    return redirect(url_for("missions_page"))
@app.get("/uav")
def uav_page():
    try: items=api_get("/uav"); error=None
    except requests.RequestException as exc: items=[]; error=str(exc)
    return render_template("uav.html",items=items,error=error)
@app.post("/uav")
def add_uav():
    payload={"id":request.form.get("id","").strip(),"model":request.form.get("model","").strip(),"status":request.form.get("status","available").strip(),"max_flight_time_min":request.form.get("max_flight_time_min") or None}
    if payload["max_flight_time_min"]:
        try: payload["max_flight_time_min"]=int(payload["max_flight_time_min"])
        except ValueError:
            flash("Время полёта должно быть целым числом.","error"); return redirect(url_for("uav_page"))
    try: api_post("/uav",payload); flash("БПЛА зарегистрирован.","success")
    except requests.RequestException as exc: flash(f"Не удалось зарегистрировать БПЛА: {exc}","error")
    return redirect(url_for("uav_page"))
@app.get("/health")
def web_health():
    try: return {"web_app":"ok","gateway":api_get("/health")}
    except requests.RequestException as exc: return {"web_app":"ok","gateway":"unavailable","error":str(exc)},503
if __name__=="__main__": app.run(host="127.0.0.1",port=5004,debug=False)
