import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "library.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('student', 'admin')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Books Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        isbn TEXT UNIQUE NOT NULL,
        category TEXT NOT NULL,
        year INTEGER,
        total_copies INTEGER DEFAULT 1,
        available_copies INTEGER DEFAULT 1,
        image_url TEXT,
        popularity_score REAL DEFAULT 0.0,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Issue Records Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS issue_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        issue_date DATE NOT NULL,
        return_date DATE NOT NULL,
        actual_return_date DATE,
        status TEXT DEFAULT 'issued' CHECK(status IN ('issued', 'returned', 'late', 'requested')),
        fine_amount REAL DEFAULT 0.0,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (book_id) REFERENCES books (id)
    )
    """)
    
    conn.commit()
    
    # Seed data if empty
    cursor.execute("SELECT count(*) FROM users")
    if cursor.fetchone()[0] == 0:
        print("Seeding database...")
        cursor.execute("INSERT INTO users (username, email, full_name, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                       ('admin', 'admin@library.com', 'Admin User', 'admin', 'admin'))
        cursor.execute("INSERT INTO users (username, email, full_name, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                       ('student', 'student@library.com', 'Student User', 'student', 'student'))
        conn.commit()

    conn.close()
    print("Database initialized successfully.")

if __name__ == "__main__":
    init_db()
