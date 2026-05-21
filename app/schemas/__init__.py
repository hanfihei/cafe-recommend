"""
Pydantic 스키마 정의
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel


# ==================== Request/Response Schemas ====================

class UserRequest(BaseModel):
    """사용자 추천 요청 스키마"""
    user_query: str
    latitude: float
    longitude: float
    radius: int = 1500


class WeatherResponse(BaseModel):
    """날씨 정보 응답"""
    weather: str
    temperature: float
    humidity: float
    is_raining: bool
    recommendation_hint: str


class ReviewSchema(BaseModel):
    """Google Places 리뷰 스키마"""
    rating: float
    text: str


class CafeResponse(BaseModel):
    """카페 정보 응답"""
    place_id: Optional[str]
    name: str
    address: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    rating: Optional[float]
    user_ratings_total: Optional[int]
    reviews: List[ReviewSchema]


class MenuRecommendResponse(BaseModel):
    """메뉴 추천 응답"""
    name: str
    price: int
    reason: str


class DebugInfo(BaseModel):
    """디버깅 정보"""
    total_score: float
    score_breakdown: Dict[str, float]
    matched_tags: List[str]
    review_confidence: str
    evidence: List[str]
    is_partner: bool = False
    provider_status: Dict[str, str] = {"places": "ok", "weather": "ok", "openai": "ok"}


class CafeRecommendationResponse(BaseModel):
    """단일 카페 추천 응답"""
    rank: int
    name: str
    address: Optional[str]
    rating: Optional[float]
    distance_meters: float
    mood_tags: List[str]
    reason: str
    recommended_menu: Optional[MenuRecommendResponse] = None
    debug: DebugInfo


class RecommendationResponse(BaseModel):
    """통합 추천 API 응답"""
    weather: Optional[Dict[str, Any]]
    recommended_cafes: List[CafeRecommendationResponse]


class HealthResponse(BaseModel):
    """헬스 체크 응답"""
    status: str


class ErrorResponse(BaseModel):
    """에러 응답"""
    status_code: int
    provider: str
    reason: str
    retryable: bool


# ==================== Internal Agent Schemas ====================

class MenuPreference(BaseModel):
    """메뉴 선호도"""
    temperature: Optional[str] = None  # hot, ice, both, null
    taste: Optional[str] = None  # sweet, bitter, fresh, creamy
    caffeine: Optional[str] = None  # high, low, none


class RequestAnalysisResult(BaseModel):
    """사용자 요청 분석 결과"""
    location_keyword: Optional[str] = None
    purpose: str  # work, rest, date, dessert, meeting, study, casual
    mood_keywords: List[str]
    preferred_features: List[str]
    avoid_features: List[str]
    weather_sensitive: bool
    menu_preference: MenuPreference


class ReviewAnalysisResult(BaseModel):
    """리뷰 분석 결과"""
    mood_tags: List[str]
    positive_points: List[str]
    negative_points: List[str]
    best_for: List[str]
    evidence: List[Dict[str, Any]]
    confidence: str  # low, medium, high


# ==================== DB Schemas ====================

class CafeSchema(BaseModel):
    """카페 DB 스키마"""
    id: Optional[int] = None
    place_id: Optional[str] = None
    name: str
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = None
    is_partner: bool = False
    review_summary: Optional[str] = None
    mood_tags: Optional[List[str]] = None
    review_confidence: Optional[str] = None
    
    class Config:
        from_attributes = True


class MenuSchema(BaseModel):
    """메뉴 DB 스키마"""
    id: Optional[int] = None
    cafe_id: int
    name: str
    price: Optional[int] = None
    category: Optional[str] = None
    temperature_type: Optional[str] = None
    tags: Optional[List[str]] = None
    is_sold_out: bool = False
    
    class Config:
        from_attributes = True
