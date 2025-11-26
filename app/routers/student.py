from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/student", tags=["student"])
templates = Jinja2Templates(directory="templates")

from app.analytics import get_recommendations
from app.database import get_db_connection

@router.get("/dashboard")
async def student_dashboard(request: Request):
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse(url="/", status_code=303)
    
    recommendations = get_recommendations(int(user_id))
    
    # Get History
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.title, b.author, i.issue_date, i.return_date, i.status 
        FROM issue_records i 
        JOIN books b ON i.book_id = b.id 
        WHERE i.user_id = ?
        ORDER BY i.issue_date DESC
    """, (user_id,))
    history = cursor.fetchall()
    # Get Trending Books
    cursor.execute("SELECT * FROM books ORDER BY popularity_score DESC LIMIT 5")
    trending = cursor.fetchall()

    # Calculate Total Fines
    cursor.execute("SELECT SUM(fine_amount) FROM issue_records WHERE user_id = ? AND status IN ('late', 'returned')", (user_id,))
    total_fines = cursor.fetchone()[0] or 0.0

    # Get User Details
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()

    # Chart Data: My Reading Preferences
    cursor.execute("""
        SELECT b.category, COUNT(*) as count 
        FROM issue_records i 
        JOIN books b ON i.book_id = b.id 
        WHERE i.user_id = ? 
        GROUP BY b.category
    """, (user_id,))
    my_cat_data = cursor.fetchall()
    my_cat_labels = [row['category'] for row in my_cat_data]
    my_cat_values = [row['count'] for row in my_cat_data]

    # Chart Data: Global Trends
    cursor.execute("""
        SELECT b.category, COUNT(*) as count 
        FROM issue_records i 
        JOIN books b ON i.book_id = b.id 
        GROUP BY b.category
        ORDER BY count DESC
        LIMIT 5
    """)
    global_cat_data = cursor.fetchall()
    global_cat_labels = [row['category'] for row in global_cat_data]
    global_cat_values = [row['count'] for row in global_cat_data]

    conn.close()
    
    return templates.TemplateResponse("student_dashboard.html", {
        "request": request, 
        "user": user,
        "recommendations": recommendations,
        "history": history,
        "popular_books": trending,
        "total_fines": total_fines,
        "my_cat_labels": my_cat_labels,
        "my_cat_values": my_cat_values,
        "global_cat_labels": global_cat_labels,
        "global_cat_values": global_cat_values
    })

@router.get("/search")
async def search_books(request: Request, q: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = f"%{q}%"
    cursor.execute("""
        SELECT * FROM books 
        WHERE title LIKE ? OR author LIKE ? OR category LIKE ?
    """, (query, query, query))
    books = cursor.fetchall()
    conn.close()
    
    return templates.TemplateResponse("student_search_results.html", {
        "request": request,
        "books": books,
        "query": q
    })

from fastapi import Form
from fastapi.responses import RedirectResponse
from datetime import date, timedelta

@router.post("/request")
async def request_book(request: Request, book_id: int = Form(...)):
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse(url="/", status_code=303)
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check availability
    cursor.execute("SELECT available_copies FROM books WHERE id = ?", (book_id,))
    book = cursor.fetchone()
    
    if book and book['available_copies'] > 0:
        # Create issue record with status='requested'
        issue_date = date.today()
        # Set tentative return date to satisfy NOT NULL constraint
        return_date = issue_date + timedelta(days=14)
        
        cursor.execute("""
            INSERT INTO issue_records (user_id, book_id, issue_date, return_date, status)
            VALUES (?, ?, ?, ?, 'requested')
        """, (user_id, book_id, issue_date, return_date))
        
        # Do NOT decrement copies yet. Only on approval.
        
        # Update popularity (demand is there)
        cursor.execute("UPDATE books SET popularity_score = popularity_score + 0.1 WHERE id = ?", (book_id,))
        
        conn.commit()
        
    conn.close()
    return RedirectResponse(url="/student/dashboard", status_code=303)

@router.get("/not_returned")
async def not_returned_books(request: Request):
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse(url="/", status_code=303)
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all currently issued books (status='issued' or 'late')
    cursor.execute("""
        SELECT b.title, i.issue_date 
        FROM issue_records i 
        JOIN books b ON i.book_id = b.id 
        WHERE i.user_id = ? AND i.status IN ('issued', 'late')
    """, (user_id,))
    
    records = cursor.fetchall()
    conn.close()
    
    book_titles = []
    days_taken = []
    
    today = date.today()
    
    for record in records:
        book_titles.append(record['title'])
        # Calculate days taken
        # issue_date is string YYYY-MM-DD in SQLite usually, need to parse
        issue_date_str = record['issue_date']
        issue_date_obj = date.fromisoformat(issue_date_str)
        delta = (today - issue_date_obj).days
        days_taken.append(delta)
        
    return templates.TemplateResponse("not_returned.html", {
        "request": request,
        "book_titles": book_titles,
        "days_taken": days_taken,
        "due_days": 15 # Just a constant for reference if needed
    })
