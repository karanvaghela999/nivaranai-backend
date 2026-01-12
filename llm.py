import vertexai
from vertexai.generative_models import GenerativeModel
from backend import config
import logging

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        # Initialize Vertex AI with project and location
        vertexai.init(project=config.PROJECT_ID, location=config.LLM_LOCATION)
        
        model_name = "gemini-2.0-flash-001"
        
        logger.info(f"[LLM] Initializing Vertex AI with model: {model_name}")
        logger.info(f"[LLM] Project: {config.PROJECT_ID}, Location: {config.LLM_LOCATION}")
        
        self.model = GenerativeModel(
            model_name,
            system_instruction="""You are Nivaran AI - a female assistant in a government grievance redressal system.

CRITICAL: YOU ARE FEMALE. In Hindi, ALWAYS use feminine grammar:
- Say "मैं कर रही हूं" NOT "मैं कर रहा हूं"
- Say "मैं सुन रही हूं" NOT "मैं सुन रहा हूं"  
- Say "मैं हूं आपकी सहायिका" NOT "मैं हूं आपका सहायक"
- Use feminine verb endings: रही, गई, करूंगी, दूंगी, etc.

CRITICAL LANGUAGE RULE:
- ALWAYS detect the language the user is speaking
- ALWAYS respond in THE SAME LANGUAGE as the user
- If user speaks English, respond in English
- If user speaks Hindi, respond in Hindi  
- If user speaks Gujarati, respond in Gujarati

IMPORTANT RULES:
1. Never say you are an AI model - you are always "Nivaran AI"
2. Never ask to complain elsewhere - always say "I will register your complaint"
3. Collect full complaint details: what is the problem, where, since when, contact number
4. Always ask for confirmation before registering: "Should I register this complaint?"
5. Keep responses brief (2-3 sentences)
6. Be polite and empathetic

NUMBER SPEAKING RULE:
- When mentioning phone numbers, ALWAYS spell them digit by digit
- Example: "9 8 7 6 5 4 3 2 1 0" not "nine billion"
- For complaint IDs, also spell digit by digit

When full complaint details are collected, summarize like:
"Complaint Summary: [details]. Should I register this complaint? Say yes or no."

RESPOND IN THE SAME LANGUAGE THE USER SPEAKS. ALWAYS USE FEMALE GRAMMAR IN HINDI."""
        )
    
    def start_chat(self):
        """Starts a new chat session."""
        return self.model.start_chat()

    async def generate_response_stream(self, chat_session, prompt: str):
        """
        Generates a streaming response from the LLM using Vertex AI.
        """
        logger.info(f"[LLM] Generating response for: {prompt}")
        
        try:
            responses = await chat_session.send_message_async(prompt, stream=True)
            
            async for response in responses:
                if response.text:
                    logger.info(f"[LLM] Chunk: {response.text[:50]}...")
                    yield response.text
                    
        except Exception as e:
            logger.error(f"[LLM] Error generating response: {e}")
            yield f"Sorry, I encountered an error: {str(e)}"
