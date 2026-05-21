"""
OpenAI 클라이언트 초기화 및 관리
"""

from openai import OpenAI
from app.core.config import get_settings

settings = get_settings()


class OpenAIClientManager:
    """OpenAI 클라이언트 싱글톤"""
    _client = None
    
    @classmethod
    def get_client(cls) -> OpenAI:
        """OpenAI 클라이언트 인스턴스 반환"""
        if cls._client is None:
            cls._client = OpenAI(api_key=settings.openai_api_key)
        return cls._client
    
    @classmethod
    def reset_client(cls):
        """클라이언트 리셋 (테스트용)"""
        cls._client = None


def get_openai_client() -> OpenAI:
    """OpenAI 클라이언트 의존성 주입"""
    return OpenAIClientManager.get_client()
