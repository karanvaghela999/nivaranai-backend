from supabase import create_client, Client
import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)

# Initialize Supabase client
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = None

def get_supabase() -> Client:
    global supabase
    if supabase is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            logger.warning("SUPABASE_URL or SUPABASE_KEY not set, database features disabled")
            return None
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    return supabase

async def save_complaint(
    session_id: str,
    complaint_text: str,
    location: str = None,
    contact_number: str = None,
    category: str = "general"
) -> dict:
    """
    Saves a complaint to the Supabase database.
    Returns the created complaint record.
    """
    client = get_supabase()
    if not client:
        logger.error("Supabase client not initialized")
        return None
    
    try:
        complaint_data = {
            "session_id": session_id,
            "complaint_text": complaint_text,
            "location": location,
            "contact_number": contact_number,
            "category": category,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat()
        }
        
        result = client.table("complaints").insert(complaint_data).execute()
        
        if result.data:
            logger.info(f"Complaint saved with ID: {result.data[0].get('id')}")
            return result.data[0]
        else:
            logger.error(f"Failed to save complaint: {result}")
            return None
            
    except Exception as e:
        logger.error(f"Error saving complaint to Supabase: {e}")
        return None

async def get_complaints_by_session(session_id: str) -> list:
    """
    Retrieves all complaints for a given session.
    """
    client = get_supabase()
    if not client:
        return []
    
    try:
        result = client.table("complaints").select("*").eq("session_id", session_id).execute()
        return result.data if result.data else []
    except Exception as e:
        logger.error(f"Error fetching complaints: {e}")
        return []
