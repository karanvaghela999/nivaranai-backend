from pydantic import BaseModel
from typing import Optional

class TranscriptEvent(BaseModel):
    event: str = "transcript"
    text: str
    is_final: bool

class AudioEvent(BaseModel):
    event: str = "audio"
    audio: str # Base64 encoded audio

class ErrorEvent(BaseModel):
    event: str = "error"
    message: str
