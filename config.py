import os
from dotenv import load_dotenv
from pathlib import Path

# Load .env from the backend directory
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

# Google Cloud Configuration
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "nirvana-ai-483819")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

# Speech-to-Text Configuration - Multi-language support
# Using language codes that work with STT V1
STT_LANGUAGE_CODES = ["hi-IN", "en-IN", "gu-IN"]  # Hindi, English (India), Gujarati
STT_PRIMARY_LANGUAGE = "hi-IN"  # Primary language for recognition
STT_MODEL = "long"  # Standard model for better streaming support

# Vertex AI Configuration
LLM_MODEL_NAME = "gemini-2.0-flash-001"
LLM_LOCATION = "us-central1"

# Text-to-Speech Configuration - Chirp 3 HD Gacrux
# Gacrux is a multilingual voice that supports Hindi, English, and Gujarati
TTS_LANGUAGE_CODE = "hi-IN"  # Primary output language
TTS_NAME = "hi-IN-Chirp3-HD-Gacrux"  # Chirp 3 HD Gacrux voice
TTS_GENDER = "FEMALE"  # Gacrux is female voice
