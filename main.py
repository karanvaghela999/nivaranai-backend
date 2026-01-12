import asyncio
import base64
import json
import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from backend.stt import STTService, AudioStream
from backend.tts import TTSService
from backend.session import SessionManager
from backend.models import TranscriptEvent, AudioEvent, ErrorEvent
from backend.database import save_complaint

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def health_check():
    return {"status": "ok", "message": "NivaranAI Backend is running"}

# Initialize Services
# We initialize them globally or per session?
# STT Service needs to be instantiated per stream or generally? 
# STTService in stt.py uses a single client, which is fine.
stt_service = STTService()
tts_service = TTSService()
session_manager = SessionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    session_id = session_manager.create_session()
    session_data = session_manager.get_session(session_id)
    chat_session = session_data["chat_session"]
    
    logger.info(f"Session started: {session_id}")

    audio_stream = AudioStream()
    
    # Send welcome greeting
    async def send_welcome():
        try:
            welcome_text = "Hello! I am Nivaran AI. How can I help you today? नमस्ते! मैं निवारण AI हूं। आपकी क्या शिकायत है?"
            audio_bytes = await tts_service.synthesize(welcome_text)
            audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
            await websocket.send_json({
                "event": "audio",
                "audio": audio_b64,
                "text_chunk": welcome_text
            })
            logger.info("Sent welcome greeting")
        except Exception as e:
            logger.error(f"Error sending welcome: {e}")
    
    await send_welcome()
    
    async def receive_audio():
        """Continuously receive audio from websocket."""
        try:
            while True:
                data = await websocket.receive_bytes()
                await audio_stream.write(data)
        except WebSocketDisconnect:
            logger.info("WebSocket disconnected")
            audio_stream.close()
        except Exception as e:
            logger.error(f"Error receiving audio: {e}")
            audio_stream.close()

    async def process_transcript():
        """Process STT transcripts and respond."""
        last_processed = ""  # Track to avoid duplicate processing
        
        async def on_silence(text):
            """Called when silence timeout is detected."""
            nonlocal last_processed
            if text.strip() and text != last_processed:
                last_processed = text
                logger.info(f"[Silence] Processing: {text[:50]}...")
                await websocket.send_json({
                    "event": "transcript",
                    "text": text,
                    "is_final": True
                })
                await process_llm_and_tts(text)
        
        try:
            async for transcript_data in stt_service.transcribe_stream(
                audio_stream.generator(), 
                on_silence_callback=on_silence
            ):
                # Send transcript to client
                await websocket.send_json({
                    "event": "transcript",
                    "text": transcript_data["text"],
                    "is_final": transcript_data["is_final"]
                })
                
                # Process final transcripts with LLM (from Google's is_final)
                if transcript_data["is_final"] and transcript_data["text"].strip():
                    if transcript_data["text"] != last_processed:
                        last_processed = transcript_data["text"]
                        await process_llm_and_tts(transcript_data["text"])
                    
        except Exception as e:
            logger.error(f"Error in transcription: {e}")

    # Track pending complaint for confirmation
    pending_complaint = {"text": None, "awaiting_confirmation": False}
    
    async def extract_complaint_data(raw_text: str) -> dict:
        """Use LLM to extract structured data from complaint conversation and translate to English."""
        extraction_prompt = f"""Extract information from the following complaint conversation and provide in JSON format.
IMPORTANT: Translate ALL text fields to English, regardless of original language.

Conversation: {raw_text}

Respond in this exact JSON format (only JSON, no other text):
{{
    "complaint_text": "Brief description of the complaint in ENGLISH (2-3 sentences)",
    "location": "Location/address if mentioned, in ENGLISH (or null if not provided)",
    "contact_number": "Phone number as digits only, e.g. 9876543210 (or null if not provided)",
    "category": "Category in English: water/electricity/road/sanitation/other",
    "detected_language": "The language the user was speaking: english/hindi/gujarati"
}}"""
        
        try:
            import json as json_module
            # Use a fresh model instance for extraction (not chat session)
            from vertexai.generative_models import GenerativeModel
            extraction_model = GenerativeModel("gemini-2.0-flash-001")
            response = await extraction_model.generate_content_async(extraction_prompt)
            
            # Parse JSON from response
            response_text = response.text.strip()
            # Clean up markdown code blocks if present
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            
            data = json_module.loads(response_text)
            logger.info(f"Extracted complaint data: {data}")
            return data
        except Exception as e:
            logger.error(f"Error extracting complaint data: {e}")
            # Return raw text as fallback
            return {
                "complaint_text": raw_text[:500],
                "location": None,
                "contact_number": None,
                "category": "other",
                "detected_language": "unknown"
            }
    
    async def process_llm_and_tts(text: str):
        try:
            # Check if user is confirming a pending complaint
            confirmation_words = ["हाँ", "हां", "yes", "ठीक", "ठीक है", "जी", "जी हाँ", "दर्ज करो", "दर्ज कर दो", "सेव करो"]
            rejection_words = ["नहीं", "no", "ना", "रुको", "cancel", "रद्द"]
            
            user_input_lower = text.lower().strip()
            
            if pending_complaint["awaiting_confirmation"]:
                # Check for confirmation
                if any(word in user_input_lower for word in confirmation_words):
                    # Extract structured data using LLM
                    extracted = await extract_complaint_data(pending_complaint["text"])
                    
                    # Save complaint to database with extracted fields
                    result = await save_complaint(
                        session_id=session_id,
                        complaint_text=extracted.get("complaint_text", pending_complaint["text"]),
                        location=extracted.get("location"),
                        contact_number=extracted.get("contact_number"),
                        category=extracted.get("category", "general")
                    )
                    
                    if result:
                        response_text = "आपकी शिकायत सफलतापूर्वक दर्ज हो गई है। शिकायत संख्या जल्द ही आपको SMS द्वारा मिल जाएगी। धन्यवाद!"
                        logger.info(f"Complaint saved: {result}")
                    else:
                        response_text = "शिकायत दर्ज करने में समस्या आई। कृपया कुछ देर बाद पुनः प्रयास करें।"
                    
                    pending_complaint["awaiting_confirmation"] = False
                    pending_complaint["text"] = None
                    
                    # Send confirmation audio
                    audio_bytes = await tts_service.synthesize(response_text)
                    audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
                    await websocket.send_json({
                        "event": "audio",
                        "audio": audio_b64,
                        "text_chunk": response_text
                    })
                    return
                    
                elif any(word in user_input_lower for word in rejection_words):
                    # User rejected, reset
                    pending_complaint["awaiting_confirmation"] = False
                    pending_complaint["text"] = None
                    response_text = "ठीक है, मैंने शिकायत रद्द कर दी है। क्या कोई और शिकायत है?"
                    
                    audio_bytes = await tts_service.synthesize(response_text)
                    audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
                    await websocket.send_json({
                        "event": "audio",
                        "audio": audio_b64,
                        "text_chunk": response_text
                    })
                    return
            
            # Regular LLM response flow
            full_response = ""
            async for chunk_text in session_manager.llm_service.generate_response_stream(chat_session, text):
                if chunk_text:
                    full_response += chunk_text
            
            if not full_response.strip():
                logger.warning("LLM returned empty response, skipping TTS")
                return
            
            logger.info(f"LLM full response: {full_response[:100]}...")
            
            # Check if LLM is asking for confirmation (store the complaint summary)
            if "शिकायत सारांश" in full_response or "क्या मैं यह शिकायत दर्ज कर दूं" in full_response:
                # Extract complaint text (everything before the confirmation question)
                pending_complaint["text"] = text + " | AI Summary: " + full_response
                pending_complaint["awaiting_confirmation"] = True
                logger.info(f"Pending complaint set, awaiting confirmation")
            
            # Convert complete response to Audio (TTS) - single synthesis
            audio_bytes = await tts_service.synthesize(full_response)
            audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
            
            await websocket.send_json({
                "event": "audio",
                "audio": audio_b64,
                "text_chunk": full_response
            })
            logger.info(f"Sent audio for response: {full_response[:50]}...")
        except Exception as e:
            logger.error(f"Error in LLM/TTS: {e}")
            await websocket.send_json({"event": "error", "message": str(e)})

    try:
        # Run receive and transcribe concurrently
        receive_task = asyncio.create_task(receive_audio())
        transcribe_task = asyncio.create_task(process_transcript())
        
        await asyncio.gather(receive_task, transcribe_task)
    
    except Exception as e:
        logger.error(f"Connection ended or error: {e}")
    finally:
        session_manager.close_session(session_id)
        audio_stream.close()
        logger.info(f"Session closed: {session_id}")

