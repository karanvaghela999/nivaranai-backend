from backend.llm import LLMService
import uuid

class SessionManager:
    def __init__(self):
        self.sessions = {}
        self.llm_service = LLMService()

    def create_session(self):
        session_id = str(uuid.uuid4())
        chat_session = self.llm_service.start_chat()
        self.sessions[session_id] = {
            "chat_session": chat_session,
            "id": session_id
        }
        return session_id

    def get_session(self, session_id):
        return self.sessions.get(session_id)

    def close_session(self, session_id):
        if session_id in self.sessions:
            del self.sessions[session_id]
