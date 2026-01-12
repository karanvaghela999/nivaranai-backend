import asyncio
from google.cloud import speech_v1p1beta1 as speech
from backend import config
import logging
import time

logger = logging.getLogger(__name__)

class AudioStream:
    """Audio buffer for WebSocket chunks."""
    def __init__(self):
        self._buff = asyncio.Queue()
        self.closed = False

    async def write(self, chunk):
        if not self.closed:
            await self._buff.put(chunk)

    def close(self):
        self.closed = True
        try:
            self._buff.put_nowait(None)
        except:
            pass

    async def generator(self):
        while not self.closed:
            try:
                chunk = await asyncio.wait_for(self._buff.get(), timeout=60.0)
                if chunk is None:
                    return
                yield chunk
            except asyncio.TimeoutError:
                continue

class STTService:
    def __init__(self):
        self.language_code = config.STT_PRIMARY_LANGUAGE
        self.alternative_languages = getattr(config, 'STT_LANGUAGE_CODES', [])
        self.client = speech.SpeechAsyncClient()

    async def transcribe_stream(self, audio_generator, on_silence_callback=None):
        """Continuous streaming STT with silence timeout."""
        
        recognition_config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=16000,
            language_code=self.language_code,
            alternative_language_codes=self.alternative_languages[:3],
            enable_automatic_punctuation=True,
        )

        streaming_config = speech.StreamingRecognitionConfig(
            config=recognition_config,
            interim_results=True,
        )

        requests_queue = asyncio.Queue()
        last_transcript = ""
        last_transcript_time = time.time()
        SILENCE_TIMEOUT = 3.0  # 3 seconds silence = finalize
        
        async def request_generator():
            yield speech.StreamingRecognizeRequest(streaming_config=streaming_config)
            logger.info("[STT] Started")
            
            while True:
                try:
                    request = await asyncio.wait_for(requests_queue.get(), timeout=60.0)
                    if request is None:
                        return
                    yield request
                except asyncio.TimeoutError:
                    continue
        
        async def audio_feeder():
            try:
                async for chunk in audio_generator:
                    await requests_queue.put(
                        speech.StreamingRecognizeRequest(audio_content=chunk)
                    )
                await requests_queue.put(None)
            except Exception as e:
                logger.error(f"[STT] Feeder error: {e}")
                await requests_queue.put(None)
        
        async def silence_monitor():
            """Monitor for silence and trigger finalization."""
            nonlocal last_transcript, last_transcript_time
            while True:
                await asyncio.sleep(0.5)
                if last_transcript.strip():
                    silence_duration = time.time() - last_transcript_time
                    if silence_duration >= SILENCE_TIMEOUT:
                        logger.info(f"[STT] Silence timeout - finalizing: '{last_transcript[:50]}...'")
                        if on_silence_callback:
                            await on_silence_callback(last_transcript)
                        last_transcript = ""  # Reset after callback
        
        feeder_task = asyncio.create_task(audio_feeder())
        silence_task = asyncio.create_task(silence_monitor())
        
        try:
            responses = await self.client.streaming_recognize(requests=request_generator())
            
            async for response in responses:
                if not response.results:
                    continue
                
                result = response.results[0]
                if not result.alternatives:
                    continue
                    
                transcript = result.alternatives[0].transcript
                is_final = result.is_final
                
                if transcript.strip():
                    last_transcript = transcript
                    last_transcript_time = time.time()
                    logger.info(f"[STT] '{transcript[:50]}...' (final={is_final})")
                    yield {"text": transcript, "is_final": is_final}
                    
                    if is_final:
                        last_transcript = ""  # Reset on final
                    
        except Exception as e:
            logger.error(f"[STT] Error: {e}")
        finally:
            silence_task.cancel()
            if not feeder_task.done():
                feeder_task.cancel()
