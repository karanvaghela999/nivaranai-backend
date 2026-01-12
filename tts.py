from google.cloud import texttospeech
from backend import config
import asyncio
import logging

logger = logging.getLogger(__name__)

class TTSService:
    def __init__(self):
        self.client = texttospeech.TextToSpeechAsyncClient()
        self.voice = texttospeech.VoiceSelectionParams(
            language_code=config.TTS_LANGUAGE_CODE,
            name=config.TTS_NAME,
            ssml_gender=getattr(texttospeech.SsmlVoiceGender, config.TTS_GENDER, texttospeech.SsmlVoiceGender.NEUTRAL)
        )
        self.audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3
        )

    async def synthesize(self, text: str) -> bytes:
        """
        Synthesizes text to audio bytes.
        """
        logger.info(f"Synthesizing TTS for text: {text}")
        input_text = texttospeech.SynthesisInput(text=text)
        
        response = await self.client.synthesize_speech(
            request=texttospeech.SynthesizeSpeechRequest(
                input=input_text,
                voice=self.voice,
                audio_config=self.audio_config
            )
        )
        
        return response.audio_content
