import pandas as pd
import numpy as np
from app.database import get_db_connection

def load_data():
    conn = get_db_connection()
    books_df = pd.read_sql_query("SELECT * FROM books", conn)
    issues_df = pd.read_sql_query("SELECT * FROM issue_records", conn)
    users_df = pd.read_sql_query("SELECT * FROM users", conn)
    conn.close()
    return books_df, issues_df, users_df

def calculate_popularity():
    """
    Calculate popularity score based on number of issues.
    Updates the books table directly.
    """
    books_df, issues_df, _ = load_data()
    
    if issues_df.empty:
        return
    
    # Count issues per book
    popularity_counts = issues_df['book_id'].value_counts()
    
    # Normalize scores (0 to 10)
    if not popularity_counts.empty:
        max_issues = popularity_counts.max()
        normalized_scores = (popularity_counts / max_issues) * 10
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        for book_id, score in normalized_scores.items():
            cursor.execute("UPDATE books SET popularity_score = ? WHERE id = ?", (float(score), int(book_id)))
        
        conn.commit()
        conn.close()

def get_category_trends():
    """
    Returns circulation stats by category.
    """
    books_df, issues_df, _ = load_data()
    
    if issues_df.empty or books_df.empty:
        return {}
    
    # Merge issues with books to get categories
    merged_df = pd.merge(issues_df, books_df, left_on='book_id', right_on='id')
    
    category_counts = merged_df['category'].value_counts().to_dict()
    return category_counts

def get_popular_books(n=5):
    """
    Returns top N popular books based on issue count.
    """
    books_df, issues_df, _ = load_data()
    if issues_df.empty:
        return books_df.head(n).to_dict('records')
        
    popular_books = books_df.sort_values(by='popularity_score', ascending=False).head(n)
    return popular_books.to_dict('records')

def get_recommendations(user_id: int, n: int = 5):
    """
    Advanced Content-based filtering using Vector Space Model & Cosine Similarity.
    Features: Category (One-Hot), Author (One-Hot).
    """
    books_df, issues_df, _ = load_data()
    
    # 1. Fetch all books
    if books_df.empty:
        return []
        
    # 2. Create DataFrame (already have books_df)
    # Ensure we have the columns we need
    df = books_df[['id', 'title', 'category', 'author', 'popularity_score']].copy()
    
    # 3. One-Hot Encoding for Features (Category + Author)
    # We create a "Feature Bag"
    df_features = pd.get_dummies(df[['category', 'author']], prefix=['cat', 'auth'])
    
    # Convert to NumPy matrix
    book_vectors = df_features.values # Shape: (num_books, num_features)
    book_ids = df['id'].values
    
    # 4. Build User Profile Vector
    user_history = issues_df[issues_df['user_id'] == user_id]['book_id'].unique()
    
    if len(user_history) == 0:
        return get_popular_books(n)
        
    # Get indices of books read by user
    # We need to match book_ids from history to indices in book_vectors
    # Create a map from book_id to index
    id_to_idx = {bid: idx for idx, bid in enumerate(book_ids)}
    
    read_indices = [id_to_idx[bid] for bid in user_history if bid in id_to_idx]
    
    if len(read_indices) == 0:
         return get_popular_books(n)

    # User Vector = Average of vectors of books read
    user_vector = np.mean(book_vectors[read_indices], axis=0) # Shape: (num_features,)
    
    # 5. Calculate Cosine Similarity
    # Cosine Sim = (A . B) / (||A|| * ||B||)
    
    # Norm of user vector
    user_norm = np.linalg.norm(user_vector)
    if user_norm == 0:
        return get_popular_books(n)
        
    # Norm of all book vectors
    book_norms = np.linalg.norm(book_vectors, axis=1)
    
    # Avoid division by zero
    book_norms[book_norms == 0] = 1e-9
    
    # Dot product
    dot_products = np.dot(book_vectors, user_vector)
    
    # Similarity scores
    similarities = dot_products / (book_norms * user_norm)
    
    # 6. Rank Books
    # Create a list of (index, score)
    sim_scores = list(enumerate(similarities))
    
    # Sort by score descending
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    
    # Get top N recommendations (excluding read books)
    recommended_books = []
    for idx, score in sim_scores:
        book_id = book_ids[idx]
        if book_id not in user_history:
            # Get book details
            book_data = df.iloc[idx].to_dict()
            recommended_books.append(book_data)
            if len(recommended_books) >= n:
                break
                
    return recommended_books
    return recommended_books

def get_most_borrowed_books():
    """
    Returns top borrowed books aggregated by Month, Year, Category, and Author.
    """
    books_df, issues_df, _ = load_data()
    
    if issues_df.empty:
        return {}
        
    # Merge for details
    merged = pd.merge(issues_df, books_df, left_on='book_id', right_on='id')
    
    # Convert issue_date to datetime
    merged['issue_date'] = pd.to_datetime(merged['issue_date'])
    merged['month'] = merged['issue_date'].dt.month_name()
    merged['year'] = merged['issue_date'].dt.year
    
    stats = {}
    
    # By Month
    stats['month'] = merged['month'].value_counts().head(5).to_dict()
    
    # By Year
    stats['year'] = merged['year'].value_counts().head(5).to_dict()
    
    # By Category
    stats['category'] = merged['category'].value_counts().head(5).to_dict()
    
    # By Author
    stats['author'] = merged['author'].value_counts().head(5).to_dict()
    
    return stats

def get_book_availability():
    """
    Returns availability stats for Donut chart.
    """
    books_df, issues_df, _ = load_data()
    
    total_books = books_df['total_copies'].sum() if not books_df.empty else 0
    
    # Issued now = status 'issued' or 'late'
    if not issues_df.empty:
        issued_now = issues_df[issues_df['status'].isin(['issued', 'late'])].shape[0]
    else:
        issued_now = 0
        
    available = total_books - issued_now
    
    return {
        "total": int(total_books),
        "issued": int(issued_now),
        "available": int(available)
    }

def get_high_demand_books():
    """
    Returns books with high popularity or pending requests.
    """
    books_df, issues_df, _ = load_data()
    
    if books_df.empty:
        return []
        
    # Get pending request counts per book
    if not issues_df.empty:
        pending_counts = issues_df[issues_df['status'] == 'requested']['book_id'].value_counts()
    else:
        pending_counts = pd.Series()
        
    # Add pending counts to books_df
    books_df['pending_requests'] = books_df['id'].map(pending_counts).fillna(0).astype(int)
    
    # Filter: High popularity (>5) OR Pending requests > 0
    high_demand = books_df[
        (books_df['popularity_score'] > 5) | (books_df['pending_requests'] > 0)
    ].sort_values(by=['pending_requests', 'popularity_score'], ascending=False).head(10)
    
    return high_demand.to_dict('records')

def get_late_return_stats():
    """
    Returns statistics about late returns.
    """
    books_df, issues_df, users_df = load_data()
    
    if issues_df.empty:
        return {
            "total_late": 0,
            "avg_delay": 0,
            "top_late_books": [],
            "top_late_users": []
        }
        
    # Filter late returns (status 'late' or 'returned' with actual_return_date > return_date)
    # For simplicity, let's look at 'late' status or where actual > return
    # But our current logic updates status to 'returned' when returned.
    # So we need to check if it WAS late.
    # We can check if actual_return_date > return_date for returned items, OR status is 'late'
    
    issues_df['return_date'] = pd.to_datetime(issues_df['return_date'])
    issues_df['actual_return_date'] = pd.to_datetime(issues_df['actual_return_date'])
    
    # Calculate delay
    # If returned: actual - return
    # If not returned (late): today - return
    
    today = pd.Timestamp.now().normalize()
    
    def calculate_delay(row):
        if row['status'] == 'returned' and pd.notnull(row['actual_return_date']):
            return (row['actual_return_date'] - row['return_date']).days
        elif row['status'] == 'late':
            return (today - row['return_date']).days
        return 0
        
    issues_df['delay'] = issues_df.apply(calculate_delay, axis=1)
    
    late_df = issues_df[issues_df['delay'] > 0].copy()
    
    if late_df.empty:
         return {
            "total_late": 0,
            "avg_delay": 0,
            "top_late_books": [],
            "top_late_users": []
        }
        
    total_late = len(late_df)
    avg_delay = late_df['delay'].mean()
    
    # Top Late Books
    late_books = late_df['book_id'].value_counts().head(5)
    top_late_books = []
    for bid, count in late_books.items():
        title = books_df[books_df['id'] == bid]['title'].values[0] if not books_df[books_df['id'] == bid].empty else "Unknown"
        top_late_books.append({"title": title, "count": int(count)})
        
    # Top Late Users
    late_users = late_df['user_id'].value_counts().head(5)
    top_late_users = []
    for uid, count in late_users.items():
        username = users_df[users_df['id'] == uid]['username'].values[0] if not users_df[users_df['id'] == uid].empty else "Unknown"
        top_late_users.append({"username": username, "count": int(count)})
        
    return {
        "total_late": int(total_late),
        "avg_delay": round(float(avg_delay), 1),
        "top_late_books": top_late_books,
        "top_late_users": top_late_users
    }

def get_out_of_stock_books():
    """
    Returns a list of books that are currently out of stock (available_copies = 0).
    """
    books_df, _, _ = load_data()
    
    if books_df.empty:
        return []
        
    out_of_stock = books_df[books_df['available_copies'] == 0]
    
    if out_of_stock.empty:
        return []
        
    return out_of_stock.to_dict('records')
