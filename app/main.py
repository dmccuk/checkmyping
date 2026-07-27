"""checkmyping.io — Part 1

A small FastAPI app: add a website or server, check whether it's up, and see
how fast it responds. Data lives in a local SQLite file for now; Part 3 moves
it to Supabase and adds user logins.

Run it:
    uvicorn app.main:app --reload
Then open http://127.0.0.1:8000
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db
from .checker import classify_kind, run_check

BASE = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()  # make sure the table exists before we serve anything
    yield


app = FastAPI(title="checkmyping.io", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))


@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"targets": db.list_targets()}
    )


@app.post("/targets")
async def add(label: str = Form(""), address: str = Form(...)):
    address = address.strip()
    label = label.strip() or address
    kind = classify_kind(address)
    target_id = db.add_target(label, address, kind)
    # check it straight away so the user sees a result immediately
    ok, latency, status = await run_check(kind, address)
    db.save_result(target_id, ok, latency, status)
    return RedirectResponse("/", status_code=303)


@app.post("/targets/{target_id}/check")
async def check_one(target_id: int):
    target = db.get_target(target_id)
    if target:
        ok, latency, status = await run_check(target["kind"], target["address"])
        db.save_result(target_id, ok, latency, status)
    return RedirectResponse("/", status_code=303)


@app.post("/check-all")
async def check_all():
    for target in db.list_targets():
        ok, latency, status = await run_check(target["kind"], target["address"])
        db.save_result(target["id"], ok, latency, status)
    return RedirectResponse("/", status_code=303)


@app.post("/targets/{target_id}/delete")
def delete(target_id: int):
    db.delete_target(target_id)
    return RedirectResponse("/", status_code=303)
