"""Download concurrency and per-file size limits for TeleCloud."""

from datetime import datetime, timedelta, timezone
from db import get_db, next_id

MAX_CONCURRENT_DOWNLOADS = 1
MAX_FILE_SIZE_MB = 500

def check_file_size_limit(file_size_bytes):
    """
    Check if file size is within limits.
    Returns (within_limit: bool, size_mb: float)
    """
    size_mb = file_size_bytes / (1024 * 1024)
    return size_mb <= MAX_FILE_SIZE_MB, size_mb

def get_active_downloads(user_id):
    """
    Get count of active downloads for user.
    Uses MongoDB rate_limits documents to track active downloads.
    """
    db = get_db()
    
    # Clean up old entries (older than 1 hour are considered stale)
    db.rate_limits.delete_many({
        'user_id': int(user_id),
        'limit_type': 'download',
        'window_start': {'$lt': datetime.now(timezone.utc) - timedelta(hours=1)},
    })
    
    # Count active downloads
    return db.rate_limits.count_documents({'user_id': int(user_id), 'limit_type': 'download'})

def register_download_start(user_id, file_id):
    """Register that a download has started"""
    db = get_db()
    db.rate_limits.insert_one({
        '_id': next_id(db, 'rate_limits'), 'user_id': int(user_id),
        'limit_type': 'download', 'count': int(file_id), 'window_start': datetime.now(timezone.utc),
    })

def register_download_end(user_id, file_id):
    """Register that a download has ended"""
    db = get_db()
    db.rate_limits.delete_one({'user_id': int(user_id), 'limit_type': 'download', 'count': int(file_id)})

def check_concurrent_download_limit(user_id):
    """
    Check if user can start another download.
    Returns (can_download: bool, active_count: int)
    """
    active_count = get_active_downloads(user_id)
    can_download = active_count < MAX_CONCURRENT_DOWNLOADS
    return can_download, active_count

def get_user_limits_status(user_id):
    """
    Get complete limits status for user.
    Returns dict with all limit information.
    """
    can_download, download_count = check_concurrent_download_limit(user_id)
    
    return {
        'concurrent_downloads': {
            'current': download_count,
            'max': MAX_CONCURRENT_DOWNLOADS,
            'can_download': can_download,
            'percentage': int((download_count / MAX_CONCURRENT_DOWNLOADS) * 100)
        },
        'file_size_limit_mb': MAX_FILE_SIZE_MB
    }
