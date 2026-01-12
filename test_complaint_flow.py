"""
Test script to debug complaint saving issue.
This simulates the actual flow in main.py
"""
import asyncio
import os
import logging
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Import after loading env
import sys
sys.path.insert(0, os.path.dirname(__file__))
from database import save_complaint, get_supabase

async def test_complaint_flow():
    """Test the exact flow used in main.py"""
    
    print("=" * 60)
    print("Testing Complaint Saving Flow")
    print("=" * 60)
    
    # Simulate the data that would be passed
    session_id = "test-session-456"
    
    # Simulate extracted complaint data (what extract_complaint_data returns)
    extracted = {
        "complaint_text": "There is a water leakage problem in my area",
        "location": "MG Road, Ahmedabad",
        "contact_number": "9876543210",
        "category": "water",
        "detected_language": "english"
    }
    
    print(f"\n1. Session ID: {session_id}")
    print(f"2. Extracted data: {extracted}")
    
    # Call save_complaint exactly as done in main.py (lines 181-187)
    print(f"\n3. Calling save_complaint...")
    result = await save_complaint(
        session_id=session_id,
        complaint_text=extracted.get("complaint_text", "fallback text"),
        location=extracted.get("location"),
        contact_number=extracted.get("contact_number"),
        category=extracted.get("category", "general")
    )
    
    print(f"\n4. Result from save_complaint: {result}")
    
    if result:
        print(f"\n✓ SUCCESS: Complaint saved with ID: {result.get('id')}")
        print(f"   Full record: {result}")
        
        # Clean up - delete test complaint
        client = get_supabase()
        if client:
            client.table("complaints").delete().eq("id", result.get('id')).execute()
            print(f"\n✓ Test complaint deleted")
    else:
        print(f"\n✗ FAILED: Complaint was not saved!")
        print(f"   This is the bug - save_complaint returned None")

if __name__ == "__main__":
    asyncio.run(test_complaint_flow())
