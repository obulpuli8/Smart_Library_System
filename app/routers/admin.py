from fastapi import APIRouter, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from app.database import get_db_connection

router = APIRouter(prefix="/admin", tags=["admin"])
templates = Jinja2Templates(directory="templates")

from app.analytics import get_category_trends

@router.get("/dashboard")
async def admin_dashboard(request: Request):
    trends = get_category_trends()
    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "trends": trends
    })

@router.get("/analytics")
async def admin_analytics(request: Request):
    from app.analytics import get_most_borrowed_books, get_book_availability, get_high_demand_books, get_late_return_stats, get_out_of_stock_books
    
    most_borrowed = get_most_borrowed_books()
    availability = get_book_availability()
    high_demand = get_high_demand_books()
    late_stats = get_late_return_stats()
    out_of_stock = get_out_of_stock_books()
    
    return templates.TemplateResponse("admin_analytics.html", {
        "request": request,
        "most_borrowed": most_borrowed,
        "availability": availability,
        "high_demand": high_demand,
        "late_stats": late_stats,
        "out_of_stock": out_of_stock
    })

@router.get("/books")
async def manage_books(request: Request):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM books ORDER BY id DESC")
    books = cursor.fetchall()
    conn.close()
    return templates.TemplateResponse("admin_books.html", {"request": request, "books": books})

@router.post("/books/add")
async def add_book(
    title: str = Form(...),
    author: str = Form(...),
    isbn: str = Form(...),
    category: str = Form(...),
    year: int = Form(...),
    total_copies: int = Form(...),
    image_url: str = Form(None)
):
    from app.logger import log_activity, log_error
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO books (title, author, isbn, category, year, total_copies, available_copies, image_url, popularity_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0.0)
        """, (title, author, isbn, category, year, total_copies, total_copies, image_url))
        conn.commit()
        conn.close()
        log_activity(f"Added book: {title} (ISBN: {isbn})")
        return RedirectResponse(url="/admin/books", status_code=303)
    except Exception as e:
        log_error(f"Error adding book {title}: {str(e)}")
        return RedirectResponse(url="/admin/books?error=Failed to add book", status_code=303)

@router.post("/books/delete")
async def delete_book(request: Request, book_id: int = Form(...)):
    from app.logger import log_activity, log_error
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get title for logging
        cursor.execute("SELECT title FROM books WHERE id = ?", (book_id,))
        res = cursor.fetchone()
        title = res[0] if res else f"ID {book_id}"
        
        cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
        conn.commit()
        conn.close()
        
        log_activity(f"Deleted book: {title}")
        return RedirectResponse(url="/admin/books", status_code=303)
    except Exception as e:
        log_error(f"Error deleting book {book_id}: {str(e)}")
        return RedirectResponse(url="/admin/books?error=Failed to delete book", status_code=303)

@router.get("/issues")
async def manage_issues(request: Request):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch Pending Requests
    cursor.execute("""
        SELECT i.id, u.username, b.title, i.issue_date as request_date
        FROM issue_records i
        JOIN users u ON i.user_id = u.id
        JOIN books b ON i.book_id = b.id
        WHERE i.status = 'requested'
        ORDER BY i.issue_date ASC
    """)
    requests_list = cursor.fetchall()
    
    # Fetch Issue History
    cursor.execute("""
        SELECT i.id as pk, u.username, b.title, i.issue_date, i.return_date, i.status, 
               i.fine_amount, i.is_fine_paid,
               (CASE WHEN i.status = 'returned' THEN 1 ELSE 0 END) as is_returned
        FROM issue_records i
        JOIN users u ON i.user_id = u.id
        JOIN books b ON i.book_id = b.id
        WHERE i.status != 'requested'
        ORDER BY i.issue_date DESC
    """)
    issues_list = cursor.fetchall()
    
    conn.close()
    return templates.TemplateResponse("admin_issues.html", {
        "request": request, 
        "requests": requests_list, 
        "issues": issues_list
    })

@router.post("/issues/approve")
async def approve_issue(request: Request, issue_id: int = Form(...)):
    from datetime import date, timedelta
    from app.logger import log_activity, log_history, log_error
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get book_id and check availability
        cursor.execute("""
            SELECT i.book_id, b.available_copies, b.title, u.username
            FROM issue_records i 
            JOIN books b ON i.book_id = b.id 
            JOIN users u ON i.user_id = u.id
            WHERE i.id = ?
        """, (issue_id,))
        result = cursor.fetchone()
        
        if result:
            book_id = result[0]
            available_copies = result[1]
            book_title = result[2]
            username = result[3]
            
            if available_copies > 0:
                issue_date = date.today()
                return_date = issue_date + timedelta(days=14)
                
                # Update issue status to 'issued' and set dates
                cursor.execute("""
                    UPDATE issue_records 
                    SET status = 'issued', issue_date = ?, return_date = ?
                    WHERE id = ?
                """, (issue_date, return_date, issue_id))
                
                # Decrement available copies
                cursor.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id = ?", (book_id,))
                
                conn.commit()
                
                log_activity(f"Issued book: {book_title} to {username}")
                log_history(f"ISSUED: {book_title} to {username} on {issue_date}")
        
        conn.close()
        return RedirectResponse(url="/admin/issues", status_code=303)
    except Exception as e:
        log_error(f"Error approving issue {issue_id}: {str(e)}")
        return RedirectResponse(url="/admin/issues?error=Failed to approve issue", status_code=303)

@router.post("/issues/return")
async def return_issue(request: Request, issue_id: int = Form(...)):
    from datetime import date
    from app.logger import log_activity, log_history, log_error
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get issue details
        cursor.execute("""
            SELECT i.book_id, b.title, u.username
            FROM issue_records i
            JOIN books b ON i.book_id = b.id
            JOIN users u ON i.user_id = u.id
            WHERE i.id = ?
        """, (issue_id,))
        result = cursor.fetchone()
        
        if result:
            book_id = result[0]
            book_title = result[1]
            username = result[2]
            
            actual_return_date = date.today()
            
            # Update issue status to 'returned'
            cursor.execute("""
                UPDATE issue_records 
                SET status = 'returned', actual_return_date = ?
                WHERE id = ?
            """, (actual_return_date, issue_id))
            
            # Increment available copies
            cursor.execute("UPDATE books SET available_copies = available_copies + 1 WHERE id = ?", (book_id,))
            
            conn.commit()
            
            log_activity(f"Returned book: {book_title} from {username}")
            log_history(f"RETURNED: {book_title} from {username} on {actual_return_date}")
        
        conn.close()
        return RedirectResponse(url="/admin/issues", status_code=303)
    except Exception as e:
        log_error(f"Error returning issue {issue_id}: {str(e)}")
        return RedirectResponse(url="/admin/issues?error=Failed to return issue", status_code=303)

@router.get("/students")
async def manage_students(request: Request):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE role = 'student'")
    students = cursor.fetchall()
    conn.close()
    return templates.TemplateResponse("admin_students.html", {"request": request, "students": students})

@router.post("/students/delete")
async def delete_student(request: Request, student_id: int = Form(...)):
    from app.logger import log_activity, log_error
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check for active issues
        cursor.execute("""
            SELECT count(*) FROM issue_records 
            WHERE user_id = ? AND status IN ('issued', 'late', 'requested')
        """, (student_id,))
        active_issues = cursor.fetchone()[0]
        
        if active_issues > 0:
            conn.close()
            # In a real app, we'd flash a message. For now, just redirect back.
            # Ideally, we'd pass an error query param.
            return RedirectResponse(url="/admin/students?error=Cannot delete student with active issues", status_code=303)
        
        # Get username for logging
        cursor.execute("SELECT username FROM users WHERE id = ?", (student_id,))
        user_res = cursor.fetchone()
        username = user_res[0] if user_res else f"ID {student_id}"

        # Delete history first (to avoid orphans, though FKs might not be strict)
        cursor.execute("DELETE FROM issue_records WHERE user_id = ?", (student_id,))
        
        # Delete user
        cursor.execute("DELETE FROM users WHERE id = ?", (student_id,))
        
        conn.commit()
        conn.close()
        
        log_activity(f"Deleted student: {username}")
        return RedirectResponse(url="/admin/students", status_code=303)
    except Exception as e:
        log_error(f"Error deleting student {student_id}: {str(e)}")
        return RedirectResponse(url="/admin/students?error=Failed to delete student", status_code=303)

@router.get("/export/users")
async def export_users():
    import csv
    import io
    from fastapi.responses import StreamingResponse
    from app.logger import log_activity, log_error
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users")
        users = cursor.fetchall()
        conn.close()
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['id', 'username', 'email', 'full_name', 'role', 'created_at'])
        
        for user in users:
            writer.writerow([user['id'], user['username'], user['email'], user['full_name'], user['role'], user['created_at']])
            
        output.seek(0)
        
        log_activity("Exported Users to CSV")
        
        response = StreamingResponse(iter([output.getvalue()]), media_type="text/csv")
        response.headers["Content-Disposition"] = "attachment; filename=users_export.csv"
        return response
    except Exception as e:
        log_error(f"Error exporting users: {str(e)}")
        return RedirectResponse(url="/admin/dashboard?error=Export failed", status_code=303)

@router.get("/export/books")
async def export_books():
    import csv
    import io
    from fastapi.responses import StreamingResponse
    from app.logger import log_activity, log_error
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM books")
        books = cursor.fetchall()
        conn.close()
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['id', 'title', 'author', 'isbn', 'category', 'year', 'total_copies', 'available_copies', 'popularity_score'])
        
        for book in books:
            writer.writerow([book['id'], book['title'], book['author'], book['isbn'], book['category'], book['year'], book['total_copies'], book['available_copies'], book['popularity_score']])
            
        output.seek(0)
        
        log_activity("Exported Books to CSV")
        
        response = StreamingResponse(iter([output.getvalue()]), media_type="text/csv")
        response.headers["Content-Disposition"] = "attachment; filename=books_export.csv"
        return response
    except Exception as e:
        log_error(f"Error exporting books: {str(e)}")
        return RedirectResponse(url="/admin/dashboard?error=Export failed", status_code=303)

@router.get("/export/issues")
async def export_issues():
    import json
    from fastapi.responses import Response
    from app.logger import log_activity, log_error
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT i.id, u.username, b.title, i.issue_date, i.return_date, i.actual_return_date, i.status, i.fine_amount
            FROM issue_records i
            JOIN users u ON i.user_id = u.id
            JOIN books b ON i.book_id = b.id
        """)
        issues = cursor.fetchall()
        conn.close()
        
        issues_list = []
        for issue in issues:
            issues_list.append({
                "id": issue['id'],
                "username": issue['username'],
                "book_title": issue['title'],
                "issue_date": str(issue['issue_date']),
                "return_date": str(issue['return_date']),
                "actual_return_date": str(issue['actual_return_date']) if issue['actual_return_date'] else None,
                "status": issue['status'],
                "fine_amount": issue['fine_amount']
            })
            
        json_output = json.dumps(issues_list, indent=4)
        
        log_activity("Exported Issues to JSON")
        
        response = Response(content=json_output, media_type="application/json")
        response.headers["Content-Disposition"] = "attachment; filename=issues_export.json"
        return response
    except Exception as e:
        log_error(f"Error exporting issues: {str(e)}")
        return RedirectResponse(url="/admin/dashboard?error=Export failed", status_code=303)
