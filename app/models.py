from datetime import date
from typing import Optional

class User:
    def __init__(self, id: int, username: str, email: str, full_name: str, role: str = "student"):
        self.id = id
        self.username = username
        self.email = email
        self.full_name = full_name
        self.role = role

class Book:
    def __init__(self, id: int, title: str, author: str, isbn: str, category: str, 
                 total_copies: int, available_copies: int, year: int = None, image_url: str = None, popularity_score: float = 0.0):
        self.id = id
        self.title = title
        self.author = author
        self.isbn = isbn
        self.category = category
        self.year = year
        self.total_copies = total_copies
        self.available_copies = available_copies
        self.image_url = image_url
        self.popularity_score = popularity_score

class IssueRecord:
    def __init__(self, id: int, user_id: int, book_id: int, issue_date: date, return_date: date, 
                 actual_return_date: Optional[date] = None, status: str = "issued", fine_amount: float = 0.0):
        self.id = id
        self.user_id = user_id
        self.book_id = book_id
        self.issue_date = issue_date
        self.return_date = return_date
        self.actual_return_date = actual_return_date
        self.status = status
        self.fine_amount = fine_amount
