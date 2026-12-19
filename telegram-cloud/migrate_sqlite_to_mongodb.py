"""One-time, insert-only migration of TeleCloud accounts and metadata from SQLite."""

import argparse
import json
import os
import sqlite3
from datetime import datetime, timezone

import dotenv
from pymongo import MongoClient

dotenv.load_dotenv()

COLLECTIONS = ('users', 'files', 'sessions', 'rate_limits', 'system_messages')
JSON_FIELDS = {'message_ids', 'chunk_hashes'}
DATE_FIELDS = {'created_at', 'last_login', 'credentials_verified_at', 'last_active', 'expires_at', 'window_start'}


def normalize_value(key, value):
    if key in JSON_FIELDS and isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return []
    if key in DATE_FIELDS and isinstance(value, str) and value:
        try:
            value = datetime.fromisoformat(value)
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value
        except ValueError:
            return value
    return value


def migrate(sqlite_path, apply):
    uri = os.getenv('MONGODB_URI', '').strip()
    if not uri:
        raise SystemExit('Set MONGODB_URI before running this migration.')
    database_name = os.getenv('MONGODB_DATABASE', 'telecloud').strip() or 'telecloud'
    source = sqlite3.connect(sqlite_path)
    source.row_factory = sqlite3.Row
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    target = client[database_name]
    client.admin.command('ping')

    counts = {}
    for name in COLLECTIONS:
        try:
            rows = source.execute(f'SELECT * FROM {name}').fetchall()
        except sqlite3.OperationalError:
            counts[name] = 0
            continue
        counts[name] = len(rows)
        if not apply:
            continue
        for row in rows:
            document = {key: normalize_value(key, value) for key, value in dict(row).items()}
            doc_id = document.pop('id', None)
            if doc_id is not None:
                document['_id'] = int(doc_id)
            if name == 'users':
                document['max_daily_uploads'] = None
            if document.get('_id') is not None:
                target[name].update_one({'_id': document['_id']}, {'$setOnInsert': document}, upsert=True)
            else:
                target[name].insert_one(document)

    if apply:
        for name in ('users', 'files', 'sessions', 'rate_limits', 'system_messages'):
            try:
                row = source.execute(f'SELECT MAX(id) AS max_id FROM {name}').fetchone()
            except sqlite3.OperationalError:
                row = None
            sqlite_max = int(row['max_id']) if row and row['max_id'] is not None else 0
            existing = target[name].find_one(sort=[('_id', -1)])
            mongo_max = int(existing['_id']) if existing and isinstance(existing.get('_id'), int) else 0
            next_value = max(sqlite_max, mongo_max)
            if next_value:
                target.counters.update_one(
                    {'_id': name}, {'$max': {'value': next_value}}, upsert=True
                )
        target.users.create_index('email', unique=True)
        target.sessions.create_index('session_token', unique=True)
        target.files.create_index([('user_id', 1), ('created_at', -1)])

    source.close()
    client.close()
    verb = 'Migrated' if apply else 'Ready to migrate'
    print(f'{verb} from {sqlite_path} to MongoDB database {database_name}:')
    for name, count in counts.items():
        print(f'  {name}: {count}')
    if not apply:
        print('This was a dry run. Add --apply to insert missing documents; existing MongoDB documents are preserved.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sqlite', default=os.getenv('SQLITE_PATH', 'cloud.db'), help='SQLite file to migrate')
    parser.add_argument('--apply', action='store_true', help='Apply the insert-only migration')
    args = parser.parse_args()
    migrate(args.sqlite, args.apply)
