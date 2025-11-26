import sqlite3
import random
from pathlib import Path
import sys

# Add parent directory to path to import app modules
sys.path.append(str(Path(__file__).parent.parent))

from app.database import get_db_connection

CATEGORIES = [
    "Computer Science", "Fiction", "History", "Science", "Philosophy", 
    "Psychology", "Business", "Biography", "Art", "Travel"
]

TITLES_PREFIX = [
    "The Art of", "Introduction to", "Advanced", "History of", "Understanding",
    "The Future of", "Principles of", "Mastering", "The Guide to", "Journey to"
]

TITLES_SUFFIX = [
    "Programming", "Life", "World War II", "Modern Physics", "Ancient Rome",
    "Human Mind", "Digital Marketing", "Machine Learning", "Data Science", "Cloud Computing",
    "Python", "JavaScript", "Artificial Intelligence", "Economics", "Leadership"
]

AUTHORS = [
    "John Smith", "Jane Doe", "Alan Turing", "Grace Hopper", "Ada Lovelace",
    "Isaac Newton", "Albert Einstein", "Charles Darwin", "Marie Curie", "Nikola Tesla",
    "Robert Martin", "Andrew Hunt", "David Thomas", "Eric Evans", "Martin Fowler"
]

def seed_books():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("Seeding 150 books...")
    
    books_generated = 0
    while books_generated < 150:
        category = random.choice(CATEGORIES)
        title = f"{random.choice(TITLES_PREFIX)} {random.choice(TITLES_SUFFIX)}"
        # Add some randomness to title to avoid duplicates
        if random.random() > 0.7:
             title += f" - Vol {random.randint(1, 5)}"
             
        author = random.choice(AUTHORS)
        isbn = f"978-{random.randint(100, 999)}-{random.randint(10000, 99999)}-{random.randint(0, 9)}"
        year = random.randint(1980, 2024)
        total_copies = random.randint(1, 10)
        available_copies = total_copies # Initially all available
        popularity_score = round(random.uniform(0, 10), 1)
        
        try:
            cursor.execute("""
                INSERT INTO books (title, author, isbn, category, year, total_copies, available_copies, popularity_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, author, isbn, category, year, total_copies, available_copies, popularity_score))
            books_generated += 1
        except sqlite3.IntegrityError:
            # Skip duplicates (ISBN or whatever)
            continue
            
    conn.commit()
    conn.close()
    print(f"Successfully added {books_generated} books.")

if __name__ == "__main__":
    seed_books()
