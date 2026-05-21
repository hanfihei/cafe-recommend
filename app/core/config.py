"""
환경 설정 및 API 키 관리
"""

from pydantic import field_validator
from pydantic_settings import BaseSettings
from functools import lru_cache
from dotenv import load_dotenv
import os

load_dotenv()

MAX_PLACE_DETAILS_PER_REQUEST = int(os.getenv("MAX_PLACE_DETAILS_PER_REQUEST", 5))
MAX_RECOMMENDATIONS = int(os.getenv("MAX_RECOMMENDATIONS", 5))
MAX_REVIEWS_PER_CAFE = int(os.getenv("MAX_REVIEWS_PER_CAFE", 3))
MAX_SEARCH_RADIUS_METERS = int(os.getenv("MAX_SEARCH_RADIUS_METERS", 3000))
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

class Settings(BaseSettings):
    """애플리케이션 설정 클래스"""
    
    # API Keys
    openai_api_key: str
    google_places_api_key: str
    openweather_api_key: str
    
    # Database
    database_url: str = "postgresql://user:password@localhost/cafe_recommend_ai"
    
    # App
    debug: bool = False
    app_name: str = "Cafe & Menu Recommendation AI Agent"
    openai_model: str = OPENAI_MODEL

    # Cost controls
    max_place_details_per_request: int = MAX_PLACE_DETAILS_PER_REQUEST
    max_recommendations: int = MAX_RECOMMENDATIONS
    max_reviews_per_cafe: int = MAX_REVIEWS_PER_CAFE
    max_search_radius_meters: int = MAX_SEARCH_RADIUS_METERS

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value):
        """Accept common deployment labels from system environment variables."""
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "production", "prod"}:
                return False
            if normalized in {"development", "dev"}:
                return True
        return value
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """캐시된 설정 객체 반환"""
    return Settings()
