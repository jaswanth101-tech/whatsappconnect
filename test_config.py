#!/usr/bin/env python3
"""
Test script to verify webhook auto-reply configuration.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))


def load_env_file(env_path: Path = None):
    """Load environment variables from .env file."""
    if env_path is None:
        env_path = Path(__file__).parent / ".env"

    if not env_path.exists():
        return {}

    env_vars = {}
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                env_vars[key.strip()] = value.strip()

    return env_vars


def check_configuration():
    """Check if all required environment variables are set."""
    print("=" * 60)
    print("Webhook Auto-Reply Configuration Check")
    print("=" * 60)
    print()

    env_vars = load_env_file()

    if not env_vars:
        print("❌ ERROR: .env file not found!")
        print("   Run 'make update-env' to create .env file")
        print()
        return False

    all_valid = True

    # Check META_WH_TOKEN
    meta_wh_token = env_vars.get("META_WH_TOKEN", "")
    if meta_wh_token:
        print("✅ META_WH_TOKEN: Set (webhook verification)")
    else:
        print("❌ META_WH_TOKEN: NOT SET")
        print("   Add to .env: META_WH_TOKEN=your_verify_token")
        all_valid = False

    # Check META_API_SECRET
    meta_api_secret = env_vars.get("META_API_SECRET", "")
    if meta_api_secret:
        if not meta_api_secret.startswith("EAAM") and not meta_api_secret.startswith("EAA"):
            print("✅ META_API_SECRET: Set (App Secret for signature validation)")
        else:
            print("⚠️  META_API_SECRET: Looks like Access Token, not App Secret")
            print("   Get App Secret from: https://developers.facebook.com/apps/")
            print("   → App → Settings → Basic → App Secret")
            all_valid = False
    else:
        print("❌ META_API_SECRET: NOT SET")
        print("   Add to .env: META_API_SECRET=your_app_secret")
        all_valid = False

    # Check META_ACCESS_TOKEN (for auto-reply)
    meta_access_token = env_vars.get("META_ACCESS_TOKEN", "")
    if meta_access_token:
        if meta_access_token.startswith("EAAM") or meta_access_token.startswith("EAA"):
            print("✅ META_ACCESS_TOKEN: Set (for sending auto-replies)")
        else:
            print("⚠️  META_ACCESS_TOKEN: Invalid format (should start with EAAM or EAA)")
            print("   Get Access Token from: https://developers.facebook.com/apps/")
            print("   → WhatsApp → API Setup → Generate Token")
            all_valid = False
    else:
        print("❌ META_ACCESS_TOKEN: NOT SET (auto-reply won't work)")
        print("   Add to .env: META_ACCESS_TOKEN=EAAM...")
        print("   Get from: https://developers.facebook.com/apps/ → WhatsApp → API Setup")
        all_valid = False

    # Check META_PHONE_NUMBER_ID (for auto-reply)
    phone_number_id = env_vars.get("META_PHONE_NUMBER_ID", "")
    if phone_number_id:
        if phone_number_id.isdigit():
            print("✅ META_PHONE_NUMBER_ID: Set (for identifying sender)")
        else:
            print("⚠️  META_PHONE_NUMBER_ID: Invalid format (should be numeric)")
            print("   Get from: https://developers.facebook.com/apps/")
            print("   → WhatsApp → API Setup → Phone Number ID")
            all_valid = False
    else:
        print("❌ META_PHONE_NUMBER_ID: NOT SET (auto-reply won't work)")
        print("   Add to .env: META_PHONE_NUMBER_ID=123456789012345")
        print("   Get from: https://developers.facebook.com/apps/")
        print("   → WhatsApp → API Setup (next to your phone number)")
        all_valid = False

    print()
    print("=" * 60)

    if all_valid:
        print("✅ Configuration is complete!")
        print()
        print("Auto-reply is enabled and ready to work.")
        print()
        print("Next steps:")
        print("1. Start server: make run")
        print("2. Send message to your WhatsApp test number")
        print("3. Check server logs for auto-reply confirmation")
    else:
        print("❌ Configuration incomplete!")
        print()
        print("Required for auto-reply:")
        print("  - META_ACCESS_TOKEN (from WhatsApp → API Setup)")
        print("  - META_PHONE_NUMBER_ID (from WhatsApp → API Setup)")
        print()
        print("See AUTO_REPLY.md for detailed instructions.")

    print()
    print("=" * 60)

    return all_valid


if __name__ == "__main__":
    check_configuration()
