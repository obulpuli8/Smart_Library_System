from pydantic import BaseModel
from typing import Optional

class UserLogin(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str
    email: str
    full_name: str
    password: str
    role: str = "student"

class BookBase(BaseModel):
    title: str
    author: str
    isbn: str
    category: str
    year: Optional[int] = None
    total_copies: int = 1
    image_url: Optional[str] = None

class BookCreate(BookBase):
    pass

class BookOut(BookBase):
    id: int
    available_copies: int
    popularity_score: float

class IssueRequest(BaseModel):
    book_id: int
