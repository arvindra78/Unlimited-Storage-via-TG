"""MongoDB persistence for user accounts, sessions, limits, and file metadata."""

import os
from datetime import datetime, timezone
from flask import g
from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument

MONGODB_URI = os.getenv('MONGODB_URI', '').strip()
MONGODB_DATABASE = os.getenv('MONGODB_DATABASE', 'telecloud').strip() or 'telecloud'
_client = None


def get_database():
    """Return the shared Mongo database for request and worker code."""
    global _client
    if not MONGODB_URI:
        raise RuntimeError('Set MONGODB_URI to connect TeleCloud to MongoDB.')
    if _client is None:
        _client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
    return _client[MONGODB_DATABASE]


def get_db():
    """Get the Mongo database bound to the current Flask context."""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = get_database()
    return db


def close_db(error=None):
    """The Mongo client is shared across requests and stays open."""
    return None


def next_id(db, sequence_name):
    result = db.counters.find_one_and_update(
        {'_id': sequence_name},
        {'$inc': {'value': 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return result['value']


def init_db():
    """Create indexes and verify the configured MongoDB is reachable."""
    db = get_database()
    db.command('ping')
    db.users.create_index([('email', ASCENDING)], unique=True)
    db.sessions.create_index([('session_token', ASCENDING)], unique=True)
    db.sessions.create_index([('user_id', ASCENDING), ('last_active', DESCENDING)])
    db.files.create_index([('user_id', ASCENDING), ('created_at', DESCENDING)])
    db.files.create_index([('user_id', ASCENDING), ('status', ASCENDING)])
    db.users.create_index([('channel_id', ASCENDING)], sparse=True)
    db.rate_limits.create_index([('user_id', ASCENDING), ('limit_type', ASCENDING), ('window_start', ASCENDING)])


def get_user(user_id):
    user = get_db().users.find_one({'_id': int(user_id)})
    if user:
        user['id'] = user.pop('_id')
    return user


def get_user_by_email(email):
    user = get_db().users.find_one({'email': email})
    if user:
        user['id'] = user.pop('_id')
    return user


def create_user(email, password_hash, bot_token_encrypted=None, channel_id=None):
    db = get_db()
    user_id = next_id(db, 'users')
    has_credentials = bool(bot_token_encrypted)
    db.users.insert_one({
        '_id': user_id,
        'email': email,
        'password_hash': password_hash,
        'created_at': datetime.now(timezone.utc),
        'last_login': None,
        'bot_token_encrypted': bot_token_encrypted,
        'channel_id': channel_id,
        'credentials_verified': int(has_credentials),
        'credentials_verified_at': datetime.now(timezone.utc) if has_credentials else None,
        'account_status': 'active',
        'onboarding_completed': int(has_credentials),
        'max_concurrent_streams': 1,
        'max_file_size_mb': 500,
    })
    return user_id


def create_file(user_id, filename, size):
    db = get_db()
    file_id = next_id(db, 'files')
    db.files.insert_one({
        '_id': file_id,
        'user_id': int(user_id),
        'filename': filename,
        'size': int(size),
        'chunks': 0,
        'uploaded_chunks': 0,
        'message_ids': [],
        'chunk_hashes': [],
        'file_hash': None,
        'status': 'uploading',
        'created_at': datetime.now(timezone.utc),
    })
    return file_id


def get_user_files(user_id, status=None):
    query = {'user_id': int(user_id)}
    if status:
        query['status'] = status
    files = list(get_db().files.find(query).sort('created_at', DESCENDING))
    for file in files:
        file['id'] = file.pop('_id')
    return files


def get_user_file(user_id, file_id):
    file = get_db().files.find_one({'_id': int(file_id), 'user_id': int(user_id)})
    if file:
        file['id'] = file.pop('_id')
    return file


def get_total_size(query=None):
    result = list(get_db().files.aggregate([
        {'$match': query or {}},
        {'$group': {'_id': None, 'total': {'$sum': '$size'}}},
    ]))
    return result[0]['total'] if result else 0
