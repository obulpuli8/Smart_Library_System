from fastapi import APIRouter, Depends, HTTPException, status, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from app.database import get_db_connection
from app.models import User
import sqlite3

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.get("/signup")
async def signup_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})

@router.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Simple query for now, should use hashing in production
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user_data = cursor.fetchone()
    conn.close()
    
    if not user_data:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})
    
    # Verify password (plain text for initial setup, will upgrade to bcrypt later)
    if user_data["password_hash"] != password:
         return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})
    
    # Simple session management using cookies (insecure for prod, but okay for prototype)
    response = RedirectResponse(url=f"/{user_data['role']}/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="user_id", value=str(user_data["id"]))
    response.set_cookie(key="role", value=user_data["role"])
    return response

@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("user_id")
    response.delete_cookie("role")
    return response
