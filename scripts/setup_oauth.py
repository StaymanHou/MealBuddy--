#!/usr/bin/env python3
"""
OAuth 2.0 Setup Script for Google Drive
Run this script ONCE to generate the token.json file
"""

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import os
import sys

# Scopes needed for Google Drive access
SCOPES = ['https://www.googleapis.com/auth/drive']

def setup_oauth():
    """
    Run OAuth 2.0 flow to get user credentials
    """
    print("=" * 60)
    print("MealBuddy - Google Drive OAuth 2.0 Setup")
    print("=" * 60)
    print()

    # Check if credentials.json exists
    if not os.path.exists('credentials/credentials.json'):
        print("❌ Error: credentials/credentials.json not found")
        print()
        print("You need to download OAuth 2.0 credentials from Google Cloud Console:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Select your project")
        print("3. Go to: APIs & Services > Credentials")
        print("4. Click 'Create Credentials' > 'OAuth 2.0 Client ID'")
        print("5. Application type: 'Desktop app'")
        print("6. Name: 'MealBuddy Desktop'")
        print("7. Download the JSON file")
        print("8. Save it as 'credentials/credentials.json'")
        print()
        sys.exit(1)

    print("Step 1: Loading OAuth client configuration...")
    try:
        flow = InstalledAppFlow.from_client_secrets_file(
            'credentials/credentials.json',
            SCOPES
        )
        print("✅ Configuration loaded")
        print()
    except Exception as e:
        print(f"❌ Error loading credentials.json: {e}")
        sys.exit(1)

    print("Step 2: Starting OAuth flow...")
    print()
    print("⚠️  Since we're in a container, we'll use manual authentication")
    print()

    try:
        # Use console flow instead of browser flow
        # This will print a URL that you can open manually
        flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'

        auth_url, _ = flow.authorization_url(prompt='consent')

        print("=" * 60)
        print("MANUAL AUTHENTICATION REQUIRED")
        print("=" * 60)
        print()
        print("1. Open this URL in your browser:")
        print()
        print(auth_url)
        print()
        print("2. Log in to your Google account")
        print("3. Click 'Continue' if you see a warning")
        print("4. Click 'Allow' to grant Drive access")
        print("5. Copy the authorization code from the browser")
        print()

        auth_code = input("6. Paste the authorization code here: ").strip()
        print()

        # Exchange authorization code for credentials
        flow.fetch_token(code=auth_code)
        creds = flow.credentials

        print("✅ Authentication successful!")
        print()
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
        sys.exit(1)

    print("Step 3: Saving credentials...")
    try:
        with open('credentials/token.json', 'w') as token_file:
            token_file.write(creds.to_json())
        print("✅ Token saved to credentials/token.json")
        print()
    except Exception as e:
        print(f"❌ Error saving token: {e}")
        sys.exit(1)

    print("=" * 60)
    print("🎉 OAuth 2.0 setup complete!")
    print("=" * 60)
    print()
    print("Next step: Run the test script to verify:")
    print("  docker-compose exec crewai-app python test_google_drive.py")
    print()

if __name__ == "__main__":
    try:
        setup_oauth()
    except KeyboardInterrupt:
        print("\n\nSetup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
