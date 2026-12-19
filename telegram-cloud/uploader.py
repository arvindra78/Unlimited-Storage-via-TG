import os
import time
import threading
from utils.chunker import yield_chunks, calculate_total_chunks, get_file_size
from utils.hasher import calculate_sha256, calculate_file_hash
from telegram_client import TelegramClient
from db import get_database

class UploadWorker(threading.Thread):
    def __init__(self, user_id, file_id, temp_path, filename, bot_token, channel_id):
        threading.Thread.__init__(self)
        self.user_id = user_id
        self.file_id = file_id
        self.temp_path = temp_path
        self.filename = filename
        self.client = TelegramClient(token=bot_token, channel_id=channel_id)


    def run(self):
        print(f"[UploadWorker] Starting upload for {self.filename} (ID: {self.file_id})")
        
        # Use the shared, thread-safe Mongo client in this worker.
        db = get_database()
        
        try:
            # 1. State: Uploading (Already set by caller, but we verify or update)
            # Verify channel first
            try:
                self.client.get_chat()
            except Exception as e:
                print(f"[UploadWorker] Channel verify failed: {e}")
                raise

            # Get total size and chunks
            size = get_file_size(self.temp_path)
            total_chunks = calculate_total_chunks(size)
            
            # Calculate full file hash (optional but good for integrity)
            full_hash = calculate_file_hash(self.temp_path)

            db.files.update_one({'_id': int(self.file_id)}, {'$set': {
                'size': size, 'chunks': total_chunks, 'file_hash': full_hash
            }})

            message_ids = []
            chunk_hashes = []
            
            chunk_index = 0
            
            # 2. Loop Chunks
            for chunk_data in yield_chunks(self.temp_path):
                # Setup chunk filename
                chunk_index += 1
                chunk_name = f"{self.filename}.part{chunk_index:04d}"
                
                # Compute Hash
                chunk_hash = calculate_sha256(chunk_data)
                
                # Upload
                # We need a file-like object. memory is fine for 20MB.
                from io import BytesIO
                f = BytesIO(chunk_data)
                f.name = chunk_name # flask/requests might need this
                
                msg = self.client.send_document(f, chunk_name)
                msg_id = msg['message_id']
                
                # Update State
                message_ids.append(msg_id)
                chunk_hashes.append(chunk_hash)
                
                db.files.update_one({'_id': int(self.file_id)}, {'$set': {
                    'uploaded_chunks': chunk_index,
                    'message_ids': message_ids,
                    'chunk_hashes': chunk_hashes,
                }})
                
                print(f"[UploadWorker] Uploaded chunk {chunk_index}/{total_chunks} for {self.filename}")
                
                # Rate Limit
                time.sleep(1.5)

            # 3. Completion
            db.files.update_one({'_id': int(self.file_id)}, {'$set': {'status': 'completed'}})
            print(f"[UploadWorker] Completed upload for {self.filename}")

        except Exception as e:
            print(f"[UploadWorker] Failed upload for {self.filename}: {e}")
            db.files.update_one({'_id': int(self.file_id)}, {'$set': {'status': 'failed'}})
            
            # Detect 401 Unauthorized or similar token issues
            if "401" in str(e) or "Unauthorized" in str(e):
                print(f"[UploadWorker] Detected invalid credentials for user {self.user_id}")
                db.users.update_one({'_id': int(self.user_id)}, {'$set': {'credentials_verified': 0}})
        finally:
            # Clean up temp file
            if os.path.exists(self.temp_path):
                try:
                    os.remove(self.temp_path)
                except Exception as e:
                    print(f"Error removing temp file: {e}")

def start_upload(user_id, file_id, temp_path, filename, bot_token, channel_id):
    worker = UploadWorker(user_id, file_id, temp_path, filename, bot_token, channel_id)
    worker.start()

