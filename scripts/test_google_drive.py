#!/usr/bin/env python3
"""
Test Google Drive OAuth 2.0 Connection
Run this script to verify your Google Drive setup is working correctly.
"""

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload
import json
import io
import sys
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Path to your OAuth token
TOKEN_PATH = os.getenv('GOOGLE_DRIVE_CREDENTIALS_PATH', 'credentials/token.json')
FOLDER_NAME = os.getenv('GOOGLE_DRIVE_FOLDER_NAME', 'MealBuddy2025/data')

def test_drive_connection():
    """Test Google Drive connection and basic operations"""

    print("=" * 60)
    print("MealBuddy - Google Drive OAuth 2.0 Test")
    print("=" * 60)
    print()

    # Step 1: Load credentials
    print("Step 1: Loading OAuth 2.0 credentials...")
    try:
        credentials = Credentials.from_authorized_user_file(
            TOKEN_PATH,
            scopes=['https://www.googleapis.com/auth/drive']
        )

        # Refresh token if expired
        if credentials.expired and credentials.refresh_token:
            print("   Token expired, refreshing...")
            credentials.refresh(Request())
            # Save refreshed token
            with open(TOKEN_PATH, 'w') as token_file:
                token_file.write(credentials.to_json())
            print("   ✅ Token refreshed")

        print(f"✅ Credentials loaded successfully")
        print()
    except FileNotFoundError:
        print(f"❌ Token file not found: {TOKEN_PATH}")
        print()
        print("   You need to run the OAuth setup first:")
        print("   docker-compose exec crewai-app python setup_oauth.py")
        print()
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error loading credentials: {e}")
        print()
        print("   Try running OAuth setup again:")
        print("   docker-compose exec crewai-app python setup_oauth.py")
        print()
        sys.exit(1)

    # Step 2: Build Drive service
    print("Step 2: Building Google Drive service...")
    try:
        service = build('drive', 'v3', credentials=credentials)
        print("✅ Drive service initialized")
        print()
    except Exception as e:
        print(f"❌ Error building service: {e}")
        sys.exit(1)

    # Step 3: Find the data folder
    print(f"Step 3: Looking for '{FOLDER_NAME}' folder...")
    try:
        # For nested paths like "MealBuddy2025/data", search for the last folder name
        folder_parts = FOLDER_NAME.split('/')
        target_folder_name = folder_parts[-1]

        # Search for the folder
        query = f"name='{target_folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        results = service.files().list(q=query, fields='files(id, name, owners, permissions)').execute()
        folders = results.get('files', [])

        if not folders:
            print(f"❌ '{FOLDER_NAME}' folder not found")
            print()
            print("ACTION REQUIRED:")
            print(f"1. Create a folder path '{FOLDER_NAME}' in your Google Drive")
            print("   (Since you're using OAuth, you already have access to all your Drive folders)")
            print("2. Run this test again")
            sys.exit(1)

        folder_id = folders[0]['id']
        print(f"✅ Found '{FOLDER_NAME}' folder")
        print(f"   Folder ID: {folder_id}")
        print()
    except Exception as e:
        print(f"❌ Error searching for folder: {e}")
        print()
        print("Make sure the folder exists in your Google Drive.")
        sys.exit(1)

    # Step 4: Create test folder inside data folder
    print("Step 4: Creating test folder 'chat_test_123'...")
    try:
        test_folder_metadata = {
            'name': 'chat_test_123',
            'mimeType': 'application/vnd.google-apps.folder',
            'parents': [folder_id]
        }
        test_folder = service.files().create(
            body=test_folder_metadata,
            fields='id'
        ).execute()
        test_folder_id = test_folder.get('id')
        print(f"✅ Test folder created")
        print(f"   Folder ID: {test_folder_id}")
        print()
    except Exception as e:
        print(f"❌ Error creating test folder: {e}")
        sys.exit(1)

    # Step 5: Write test JSON file
    print("Step 5: Writing test JSON file...")
    try:
        test_data = {
            "test": "hello from MealBuddy",
            "timestamp": datetime.now().isoformat(),
            "auth_method": "OAuth 2.0",
            "status": "success"
        }

        json_content = json.dumps(test_data, ensure_ascii=False, indent=2)
        fh = io.BytesIO(json_content.encode('utf-8'))

        file_metadata = {
            'name': 'test_file.json',
            'parents': [test_folder_id]
        }

        media = MediaIoBaseUpload(fh, mimetype='application/json', resumable=True)
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id'
        ).execute()
        file_id = file.get('id')

        print(f"✅ Test file created")
        print(f"   File ID: {file_id}")
        print(f"   Content: {json_content}")
        print()
    except Exception as e:
        print(f"❌ Error writing test file: {e}")
        sys.exit(1)

    # Step 6: Read test file back
    print("Step 6: Reading test file back...")
    try:
        request = service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)

        done = False
        while not done:
            status, done = downloader.next_chunk()

        fh.seek(0)
        read_data = json.loads(fh.read().decode('utf-8'))

        print(f"✅ Test file read successfully")
        print(f"   Data matches: {read_data == test_data}")
        print()
    except Exception as e:
        print(f"❌ Error reading test file: {e}")
        sys.exit(1)

    # Step 7: Clean up test data
    print("Step 7: Cleaning up test data...")
    try:
        service.files().delete(fileId=test_folder_id).execute()
        print(f"✅ Test folder deleted")
        print()
    except Exception as e:
        print(f"⚠️  Warning: Could not delete test folder: {e}")
        print("   You may need to delete it manually")
        print()

    # Success!
    print("=" * 60)
    print("🎉 SUCCESS! Google Drive is properly configured!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Your Google Drive setup is ready")
    print("2. You can now proceed with implementing the storage layer")
    print("3. The bot will use this service account to store family data")
    print()

if __name__ == "__main__":
    try:
        test_drive_connection()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
