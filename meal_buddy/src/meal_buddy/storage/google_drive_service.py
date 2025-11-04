"""
Google Drive Service for MealBuddy data storage.

This module provides a wrapper around the Google Drive API for managing
JSON-based data storage with folder hierarchy management.
"""

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload
from googleapiclient.errors import HttpError
import json
import io
import os
from typing import Optional, Dict, Any
import time
import logging

logger = logging.getLogger(__name__)


class GoogleDriveService:
    """
    Encapsulates Google Drive API operations for MealBuddy data storage.

    This service manages JSON file storage on Google Drive with folder hierarchy
    support, caching, and error handling.
    """

    def __init__(self, credentials_path: Optional[str] = None):
        """
        Initialize the Google Drive service.

        Args:
            credentials_path: Path to OAuth token file. If None, uses env variable
                            or defaults to 'credentials/token.json'
        """
        if credentials_path is None:
            credentials_path = os.getenv(
                'GOOGLE_DRIVE_CREDENTIALS_PATH',
                'credentials/token.json'
            )

        self.credentials_path = credentials_path
        self.creds = Credentials.from_authorized_user_file(credentials_path)
        self.service = build('drive', 'v3', credentials=self.creds)
        self._folder_cache: Dict[str, str] = {}  # Cache folder paths to IDs
        logger.info(f"GoogleDriveService initialized with credentials from {credentials_path}")

    def get_or_create_folder(
        self,
        folder_name: str,
        parent_id: Optional[str] = None
    ) -> str:
        """
        Get or create a folder in Google Drive.

        Args:
            folder_name: Name of the folder
            parent_id: Parent folder ID (None for root)

        Returns:
            Folder ID

        Raises:
            HttpError: If Drive API call fails
        """
        # Build cache key
        cache_key = f"{parent_id or 'root'}:{folder_name}"

        # Check cache first
        if cache_key in self._folder_cache:
            logger.debug(f"Folder found in cache: {folder_name}")
            return self._folder_cache[cache_key]

        # Query for existing folder
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        if parent_id:
            query += f" and '{parent_id}' in parents"

        try:
            results = self.service.files().list(
                q=query,
                fields='files(id, name)',
                spaces='drive'
            ).execute()

            files = results.get('files', [])

            if files:
                folder_id = files[0]['id']
                logger.debug(f"Folder exists: {folder_name} (ID: {folder_id})")
                self._folder_cache[cache_key] = folder_id
                return folder_id

            # Folder doesn't exist, create it
            metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            if parent_id:
                metadata['parents'] = [parent_id]

            folder = self.service.files().create(
                body=metadata,
                fields='id'
            ).execute()

            folder_id = folder['id']
            logger.info(f"Created folder: {folder_name} (ID: {folder_id})")
            self._folder_cache[cache_key] = folder_id
            return folder_id

        except HttpError as e:
            logger.error(f"Error creating/getting folder {folder_name}: {e}")
            raise

    def _get_file_id(self, file_path: str) -> Optional[str]:
        """
        Get file ID from a file path.

        Args:
            file_path: Path in format "folder1/folder2/file.json"

        Returns:
            File ID if found, None otherwise
        """
        parts = file_path.split('/')
        file_name = parts[-1]
        folder_path = parts[:-1]

        # Navigate to parent folder
        parent_id = None
        for folder_name in folder_path:
            try:
                parent_id = self.get_or_create_folder(folder_name, parent_id)
            except HttpError:
                return None

        # Search for file in parent folder
        query = f"name='{file_name}' and trashed=false"
        if parent_id:
            query += f" and '{parent_id}' in parents"

        try:
            results = self.service.files().list(
                q=query,
                fields='files(id, name)',
                spaces='drive'
            ).execute()

            files = results.get('files', [])
            if files:
                return files[0]['id']
            return None

        except HttpError as e:
            logger.error(f"Error searching for file {file_path}: {e}")
            return None

    def _ensure_parent_folder(self, file_path: str) -> str:
        """
        Ensure all parent folders exist for a file path.

        Args:
            file_path: Path in format "folder1/folder2/file.json"

        Returns:
            Parent folder ID
        """
        parts = file_path.split('/')
        folder_path = parts[:-1]

        parent_id = None
        for folder_name in folder_path:
            parent_id = self.get_or_create_folder(folder_name, parent_id)

        return parent_id

    def load_json(self, file_path: str) -> Dict[str, Any]:
        """
        Load JSON data from Google Drive.

        Args:
            file_path: Path in format "folder1/folder2/file.json"

        Returns:
            Dictionary with file contents, or default structure if file doesn't exist
        """
        logger.debug(f"Loading JSON from: {file_path}")

        file_id = self._get_file_id(file_path)

        if not file_id:
            logger.info(f"File not found, returning default data: {file_path}")
            return self._get_default_data(file_path)

        try:
            # Download file content
            request = self.service.files().get_media(fileId=file_id)
            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, request)

            done = False
            while not done:
                status, done = downloader.next_chunk()
                if status:
                    logger.debug(f"Download progress: {int(status.progress() * 100)}%")

            fh.seek(0)
            data = json.loads(fh.read().decode('utf-8'))
            logger.info(f"Successfully loaded JSON from: {file_path}")
            return data

        except HttpError as e:
            logger.error(f"Error loading file {file_path}: {e}")
            return self._get_default_data(file_path)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in file {file_path}: {e}")
            return self._get_default_data(file_path)

    def save_json(
        self,
        file_path: str,
        data: Dict[str, Any],
        max_retries: int = 3
    ) -> bool:
        """
        Save JSON data to Google Drive.

        Args:
            file_path: Path in format "folder1/folder2/file.json"
            data: Dictionary to save
            max_retries: Maximum number of retry attempts

        Returns:
            True if successful, False otherwise
        """
        logger.debug(f"Saving JSON to: {file_path}")

        # Ensure parent folders exist
        try:
            parent_id = self._ensure_parent_folder(file_path)
        except HttpError as e:
            logger.error(f"Error creating parent folders for {file_path}: {e}")
            return False

        # Convert to JSON bytes
        try:
            json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
            fh = io.BytesIO(json_bytes)
        except (TypeError, ValueError) as e:
            logger.error(f"Error serializing data to JSON: {e}")
            return False

        file_name = file_path.split('/')[-1]
        file_id = self._get_file_id(file_path)

        media = MediaIoBaseUpload(
            fh,
            mimetype='application/json',
            resumable=True
        )

        # Retry logic
        for attempt in range(max_retries):
            try:
                if file_id:
                    # Update existing file
                    self.service.files().update(
                        fileId=file_id,
                        media_body=media
                    ).execute()
                    logger.info(f"Updated existing file: {file_path}")
                else:
                    # Create new file
                    metadata = {
                        'name': file_name,
                        'parents': [parent_id]
                    }
                    self.service.files().create(
                        body=metadata,
                        media_body=media,
                        fields='id'
                    ).execute()
                    logger.info(f"Created new file: {file_path}")

                return True

            except HttpError as e:
                logger.warning(f"Attempt {attempt + 1}/{max_retries} failed for {file_path}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    fh.seek(0)  # Reset file pointer
                else:
                    logger.error(f"Failed to save {file_path} after {max_retries} attempts")
                    return False

        return False

    def _get_default_data(self, file_path: str) -> Dict[str, Any]:
        """
        Get default data structure based on file type.

        Args:
            file_path: Path to the file

        Returns:
            Default data structure
        """
        if "family_profile" in file_path:
            return {
                "chat_id": "",
                "chat_type": "",
                "chat_title": "",
                "created_at": "",
                "last_updated": "",
                "family_members": {},
                "shared_dietary_habits": {
                    "meals_per_day": 0,
                    "cooking_frequency": "",
                    "cuisine_preferences": []
                },
                "cooking_preferences": {
                    "difficulty_level": "",
                    "time_constraints": {},
                    "equipment_available": []
                },
                "nutrition_needs": {
                    "restrictions": [],
                    "goals": []
                },
                "ingredient_inventory": {
                    "items": [],
                    "last_updated": ""
                }
            }
        elif "meal_plans" in file_path:
            return {
                "current_week": {},
                "history": []
            }
        elif "conversation_history" in file_path:
            return {
                "interactions": [],
                "metadata": {
                    "total_messages": 0,
                    "last_interaction": ""
                }
            }
        elif "cooking_feedback" in file_path:
            return {
                "recipes_completed": [],
                "optimization_notes": [],
                "stats": {
                    "total_dishes_cooked": 0,
                    "average_rating": 0.0,
                    "most_cooked_dishes": []
                }
            }

        return {}

    def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from Google Drive.

        Args:
            file_path: Path to the file

        Returns:
            True if successful, False otherwise
        """
        file_id = self._get_file_id(file_path)

        if not file_id:
            logger.warning(f"File not found for deletion: {file_path}")
            return False

        try:
            self.service.files().delete(fileId=file_id).execute()
            logger.info(f"Deleted file: {file_path}")
            return True
        except HttpError as e:
            logger.error(f"Error deleting file {file_path}: {e}")
            return False

    def list_files_in_folder(self, folder_path: str) -> list:
        """
        List all files in a folder.

        Args:
            folder_path: Path to the folder

        Returns:
            List of file names
        """
        parts = folder_path.split('/')
        parent_id = None

        for folder_name in parts:
            try:
                parent_id = self.get_or_create_folder(folder_name, parent_id)
            except HttpError:
                return []

        query = f"'{parent_id}' in parents and trashed=false"

        try:
            results = self.service.files().list(
                q=query,
                fields='files(id, name, mimeType)',
                spaces='drive'
            ).execute()

            files = results.get('files', [])
            return [f['name'] for f in files]

        except HttpError as e:
            logger.error(f"Error listing files in {folder_path}: {e}")
            return []
