"""
Unit tests for GoogleDriveService.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import json
import io

from meal_buddy.storage.google_drive_service import GoogleDriveService
from meal_buddy.storage.default_schemas import get_default_data


class TestGoogleDriveService(unittest.TestCase):
    """Test cases for GoogleDriveService class."""

    def setUp(self):
        """Set up test fixtures."""
        # Mock the credentials and service
        with patch('meal_buddy.storage.google_drive_service.Credentials') as mock_creds, \
             patch('meal_buddy.storage.google_drive_service.build') as mock_build:

            mock_creds.from_authorized_user_file.return_value = Mock()
            mock_build.return_value = Mock()

            self.service = GoogleDriveService('mock/path/token.json')
            self.mock_drive_service = self.service.service

    def test_initialization(self):
        """Test service initialization."""
        self.assertIsNotNone(self.service)
        self.assertEqual(self.service.credentials_path, 'mock/path/token.json')
        self.assertIsInstance(self.service._folder_cache, dict)

    def test_get_or_create_folder_existing(self):
        """Test getting an existing folder."""
        # Mock the API response for existing folder
        self.mock_drive_service.files().list().execute.return_value = {
            'files': [{'id': 'folder_123', 'name': 'test_folder'}]
        }

        folder_id = self.service.get_or_create_folder('test_folder')

        self.assertEqual(folder_id, 'folder_123')
        self.assertIn('root:test_folder', self.service._folder_cache)

    def test_get_or_create_folder_new(self):
        """Test creating a new folder."""
        # Mock API responses
        self.mock_drive_service.files().list().execute.return_value = {
            'files': []  # Folder doesn't exist
        }
        self.mock_drive_service.files().create().execute.return_value = {
            'id': 'new_folder_456'
        }

        folder_id = self.service.get_or_create_folder('new_folder')

        self.assertEqual(folder_id, 'new_folder_456')
        self.assertIn('root:new_folder', self.service._folder_cache)

    def test_get_or_create_folder_with_parent(self):
        """Test creating folder with parent."""
        # Mock API responses
        self.mock_drive_service.files().list().execute.return_value = {
            'files': []
        }
        self.mock_drive_service.files().create().execute.return_value = {
            'id': 'child_folder_789'
        }

        folder_id = self.service.get_or_create_folder('child', parent_id='parent_123')

        self.assertEqual(folder_id, 'child_folder_789')
        self.assertIn('parent_123:child', self.service._folder_cache)

    def test_save_json_new_file(self):
        """Test saving a new JSON file."""
        test_data = {"key": "value", "count": 10}

        # Mock folder creation
        self.mock_drive_service.files().list().execute.return_value = {
            'files': [{'id': 'folder_123'}]
        }

        # Mock file doesn't exist
        with patch.object(self.service, '_get_file_id', return_value=None):
            # Mock file creation
            self.mock_drive_service.files().create().execute.return_value = {
                'id': 'new_file_123'
            }

            result = self.service.save_json('test_folder/test.json', test_data)

            self.assertTrue(result)

    def test_save_json_update_existing(self):
        """Test updating an existing JSON file."""
        test_data = {"key": "updated_value"}

        # Mock file exists
        with patch.object(self.service, '_get_file_id', return_value='existing_file_123'):
            with patch.object(self.service, '_ensure_parent_folder', return_value='folder_123'):
                self.mock_drive_service.files().update().execute.return_value = {}

                result = self.service.save_json('test_folder/test.json', test_data)

                self.assertTrue(result)

    def test_get_default_data_family_profile(self):
        """Test getting default family profile data."""
        result = get_default_data('test/family_profile.json')

        self.assertIn('chat_id', result)
        self.assertIn('family_members', result)
        self.assertIn('shared_dietary_habits', result)
        self.assertIn('cooking_preferences', result)

    def test_get_default_data_meal_plans(self):
        """Test getting default meal plans data."""
        result = get_default_data('test/meal_plans.json')

        self.assertIn('current_week', result)
        self.assertIn('history', result)

    def test_get_default_data_conversation_history(self):
        """Test getting default conversation history data."""
        result = get_default_data('test/conversation_history.json')

        self.assertIn('interactions', result)
        self.assertIn('metadata', result)

    def test_get_default_data_cooking_feedback(self):
        """Test getting default cooking feedback data."""
        result = get_default_data('test/cooking_feedback.json')

        self.assertIn('recipes_completed', result)
        self.assertIn('optimization_notes', result)
        self.assertIn('stats', result)

    def test_delete_file_existing(self):
        """Test deleting an existing file."""
        with patch.object(self.service, '_get_file_id', return_value='file_to_delete'):
            self.mock_drive_service.files().delete().execute.return_value = {}

            result = self.service.delete_file('test_folder/test.json')

            self.assertTrue(result)

    def test_delete_file_nonexistent(self):
        """Test deleting a non-existent file."""
        with patch.object(self.service, '_get_file_id', return_value=None):
            result = self.service.delete_file('test_folder/nonexistent.json')

            self.assertFalse(result)

    def test_list_files_in_folder(self):
        """Test listing files in a folder."""
        # Mock folder exists
        self.mock_drive_service.files().list().execute.side_effect = [
            {'files': [{'id': 'folder_123'}]},  # Folder lookup
            {'files': [  # Files in folder
                {'id': 'file1', 'name': 'file1.json', 'mimeType': 'application/json'},
                {'id': 'file2', 'name': 'file2.json', 'mimeType': 'application/json'}
            ]}
        ]

        files = self.service.list_files_in_folder('test_folder')

        self.assertEqual(len(files), 2)
        self.assertIn('file1.json', files)
        self.assertIn('file2.json', files)


if __name__ == '__main__':
    unittest.main()
