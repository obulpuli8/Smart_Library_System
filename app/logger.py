import os
from datetime import datetime

# Define log directory relative to the project root (assuming app is run from project root)
LOG_DIR = "logs"

def _ensure_log_dir():
    """Ensure the logs directory exists."""
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)

def log_activity(action: str):
    """
    Log an admin action to logs/activity.log
    """
    _ensure_log_dir()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_file = os.path.join(LOG_DIR, "activity.log")
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {action}\n")
    except Exception as e:
        print(f"Failed to write to activity log: {e}")

def log_error(error_msg: str):
    """
    Log an error to logs/errors.log
    """
    _ensure_log_dir()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_file = os.path.join(LOG_DIR, "errors.log")
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {error_msg}\n")
    except Exception as e:
        print(f"Failed to write to error log: {e}")

def log_history(record: str):
    """
    Log issue/return history to logs/issue_history.txt
    """
    _ensure_log_dir()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_file = os.path.join(LOG_DIR, "issue_history.txt")
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {record}\n")
    except Exception as e:
        print(f"Failed to write to history log: {e}")
