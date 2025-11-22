"""
Local Filesystem Service for MealBuddy testing.

This module provides a local filesystem implementation that matches the
GoogleDriveService interface, enabling fast testing without API calls.
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
import logging
import time
import uuid

logger = logging.getLogger(__name__)


class LocalFileSystemService:
    """
    Local filesystem storage service with the same interface as GoogleDriveService.

    This service manages JSON file storage on the local filesystem with folder
    hierarchy support, matching the GoogleDriveService interface for testing.
    """

    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize the Local Filesystem service.

        Args:
            base_path: Base directory for test data. If None, uses 'test_data/{uuid}'
        """
        if base_path is None:
            # Generate unique test run ID for isolation
            test_run_id = str(uuid.uuid4())[:8]
            base_path = f"test_data/{test_run_id}"

        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

        logger.info(f"LocalFileSystemService initialized with base_path: {self.base_path}")

    def get_or_create_folder(
        self,
        folder_name: str,
        parent_id: Optional[str] = None
    ) -> str:
        """
        Get or create a folder in the local filesystem.

        Args:
            folder_name: Name of the folder
            parent_id: Parent folder path (None for base_path)

        Returns:
            Folder path (used as ID in filesystem implementation)
        """
        if parent_id:
            folder_path = Path(parent_id) / folder_name
        else:
            folder_path = self.base_path / folder_name

        # Create folder if it doesn't exist
        folder_path.mkdir(parents=True, exist_ok=True)

        folder_path_str = str(folder_path)
        logger.debug(f"Folder ensured: {folder_path_str}")
        return folder_path_str

    def _resolve_file_path(self, file_path: str) -> Path:
        """
        Resolve a file path relative to base_path.

        Args:
            file_path: Path in format "folder1/folder2/file.json"

        Returns:
            Resolved Path object
        """
        return self.base_path / file_path

    def _ensure_parent_folder(self, file_path: str) -> str:
        """
        Ensure all parent folders exist for a file path.

        Args:
            file_path: Path in format "folder1/folder2/file.json"

        Returns:
            Parent folder path
        """
        resolved_path = self._resolve_file_path(file_path)
        parent_dir = resolved_path.parent
        parent_dir.mkdir(parents=True, exist_ok=True)
        return str(parent_dir)

    def load_json(self, file_path: str) -> Dict[str, Any]:
        """
        Load JSON data from the local filesystem.

        Args:
            file_path: Path in format "folder1/folder2/file.json"

        Returns:
            Dictionary with file contents, or default structure if file doesn't exist
        """
        resolved_path = self._resolve_file_path(file_path)
        logger.debug(f"Loading JSON from: {resolved_path}")

        if not resolved_path.exists():
            logger.info(f"File not found, returning default data: {file_path}")
            return self._get_default_data(file_path)

        try:
            with open(resolved_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info(f"Successfully loaded JSON from: {file_path}")
            return data

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in file {file_path}: {e}")
            return self._get_default_data(file_path)
        except IOError as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return self._get_default_data(file_path)

    def save_json(
        self,
        file_path: str,
        data: Dict[str, Any],
        max_retries: int = 3
    ) -> bool:
        """
        Save JSON data to the local filesystem.

        Args:
            file_path: Path in format "folder1/folder2/file.json"
            data: Dictionary to save
            max_retries: Maximum number of retry attempts

        Returns:
            True if successful, False otherwise
        """
        resolved_path = self._resolve_file_path(file_path)
        logger.debug(f"Saving JSON to: {resolved_path}")

        # Ensure parent folders exist
        try:
            self._ensure_parent_folder(file_path)
        except OSError as e:
            logger.error(f"Error creating parent folders for {file_path}: {e}")
            return False

        # Retry logic for filesystem operations
        for attempt in range(max_retries):
            try:
                # Write to temp file first, then rename (atomic operation)
                temp_path = resolved_path.with_suffix('.tmp')

                with open(temp_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)

                # Atomic rename
                temp_path.replace(resolved_path)

                logger.info(f"Successfully saved JSON to: {file_path}")
                return True

            except (IOError, OSError, TypeError, ValueError) as e:
                logger.warning(f"Attempt {attempt + 1}/{max_retries} failed for {file_path}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(0.1 * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f"Failed to save {file_path} after {max_retries} attempts")
                    return False

        return False

    def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from the local filesystem.

        Args:
            file_path: Path to the file

        Returns:
            True if successful, False otherwise
        """
        resolved_path = self._resolve_file_path(file_path)

        if not resolved_path.exists():
            logger.warning(f"File not found for deletion: {file_path}")
            return False

        try:
            resolved_path.unlink()
            logger.info(f"Deleted file: {file_path}")
            return True
        except OSError as e:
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
        resolved_path = self._resolve_file_path(folder_path)

        if not resolved_path.exists():
            logger.warning(f"Folder not found: {folder_path}")
            return []

        if not resolved_path.is_dir():
            logger.warning(f"Path is not a folder: {folder_path}")
            return []

        try:
            files = [f.name for f in resolved_path.iterdir() if f.is_file()]
            logger.debug(f"Listed {len(files)} files in {folder_path}")
            return files
        except OSError as e:
            logger.error(f"Error listing files in {folder_path}: {e}")
            return []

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

    def cleanup(self):
        """
        Clean up test data directory (useful for test teardown).
        """
        import shutil
        if self.base_path.exists():
            try:
                shutil.rmtree(self.base_path)
                logger.info(f"Cleaned up test data: {self.base_path}")
            except OSError as e:
                logger.error(f"Error cleaning up {self.base_path}: {e}")
