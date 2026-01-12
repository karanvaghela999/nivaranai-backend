import asyncio
import os
from dotenv import load_dotenv
from supabase import create_client

# Load environment variables
load_dotenv()

async def test_database():
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    
    print(f"SUPABASE_URL: {SUPABASE_URL}")
    print(f"SUPABASE_KEY: {'*' * 20 if SUPABASE_KEY else 'NOT SET'}")
    
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("ERROR: Supabase credentials not set!")
        return
    
    try:
        # Create client
        client = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("✓ Supabase client created")
        
        # Test connection by listing tables
        result = client.table("complaints").select("*").limit(5).execute()
        print(f"✓ Connected to database")
        print(f"✓ Found {len(result.data) if result.data else 0} complaints in database")
        
        if result.data:
            print("\nRecent complaints:")
            for complaint in result.data:
                print(f"  - ID: {complaint.get('id')}, Text: {complaint.get('complaint_text', '')[:50]}...")
        
        # Test insert
        test_data = {
            "session_id": "test-session-123",
            "complaint_text": "Test complaint from debug script",
            "location": "Test Location",
            "contact_number": "9876543210",
            "category": "test",
            "status": "pending"
        }
        
        print("\nAttempting to insert test complaint...")
        insert_result = client.table("complaints").insert(test_data).execute()
        
        if insert_result.data:
            print(f"✓ Test complaint inserted successfully! ID: {insert_result.data[0].get('id')}")
            
            # Delete test complaint
            delete_result = client.table("complaints").delete().eq("id", insert_result.data[0].get('id')).execute()
            print(f"✓ Test complaint deleted")
        else:
            print(f"✗ Failed to insert test complaint: {insert_result}")
            
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_database())
