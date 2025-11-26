from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from app.database import init_db

app = FastAPI(title="Smart Library System")

# Mount static files
static_path = Path(__file__).parent.parent / "static"
app.mount("/static", StaticFiles(directory=static_path), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/")
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

from app.routers import auth, student, admin

app.include_router(auth.router)
app.include_router(student.router)
app.include_router(admin.router)
