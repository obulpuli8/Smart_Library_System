import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add parent directory to path to import app modules
sys.path.append(str(Path(__file__).parent.parent))

from app.database import get_db_connection

def seed_users_and_history():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("Seeding 15 students and history...")
    
    # Fetch all book IDs
    cursor.execute("SELECT id, category FROM books")
    books = cursor.fetchall()
    if not books:
        print("No books found. Please run seed_books.py first.")
        return

    book_ids = [b['id'] for b in books]
    
    # Create 15 students
    for i in range(1, 16):
        username = f"student{i}"
        email = f"student{i}@library.com"
        full_name = f"Student {i}"
        password = "password" # Simple password for all
        role = "student"
        
        try:
            cursor.execute("INSERT INTO users (username, email, full_name, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                           (username, email, full_name, password, role))
            user_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            print(f"User {username} already exists, skipping creation but adding history.")
            cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
            user_id = cursor.fetchone()['id']

        # Create 5-15 issue records per student
        num_records = random.randint(5, 15)
        
        for _ in range(num_records):
            book_id = random.choice(book_ids)
            
            # Random issue date in the last 6 months
            days_ago = random.randint(1, 180)
            issue_date = datetime.now() - timedelta(days=days_ago)
            return_date = issue_date + timedelta(days=14)
            
            # Determine status
            rand_val = random.random()
            
            if rand_val < 0.7: # Returned on time or slightly late (Closed)
                actual_return_days = random.randint(10, 20)
                actual_return_date = issue_date + timedelta(days=actual_return_days)
                
                if actual_return_date > return_date:
                    status = 'returned' # It is returned, but was late
                    overdue_days = (actual_return_date - return_date).days
                    fine_amount = overdue_days * 1.0 # $1 per day
                else:
                    status = 'returned'
                    fine_amount = 0.0
                    
            elif rand_val < 0.85: # Currently Issued (Active)
                actual_return_date = None
                status = 'issued'
                fine_amount = 0.0
                
            else: # Late (Active)
                actual_return_date = None
                status = 'late'
                # Calculate fine up to today
                if datetime.now() > return_date:
                    overdue_days = (datetime.now() - return_date).days
                    fine_amount = overdue_days * 1.0
                else:
                    fine_amount = 0.0 # Should not happen if status is late, but logic check
            
            # Format dates for SQLite
            issue_date_str = issue_date.strftime("%Y-%m-%d")
            return_date_str = return_date.strftime("%Y-%m-%d")
            actual_return_date_str = actual_return_date.strftime("%Y-%m-%d") if actual_return_date else None
            
            cursor.execute("""
                INSERT INTO issue_records (user_id, book_id, issue_date, return_date, actual_return_date, status, fine_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (user_id, book_id, issue_date_str, return_date_str, actual_return_date_str, status, fine_amount))

            # Update popularity score (simple increment for now, real calculation is in analytics.py)
            # We will run calculate_popularity() at the end to sync everything
            
    conn.commit()
    conn.close()
    print("Successfully added students and borrowing history.")

    # Update popularity scores based on new history
    from app.analytics import calculate_popularity
    print("Updating book popularity scores...")
    calculate_popularity()
    print("Done.")

if __name__ == "__main__":
    seed_users_and_history()
