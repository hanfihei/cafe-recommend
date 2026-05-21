"""Cafe schema compatibility module.

Schemas are currently defined in ``app.schemas.__init__``. Re-export them here
for imports such as ``app.schemas.cafe``.
"""

from app.schemas import (
    CafeRecommendationResponse,
    CafeResponse,
    CafeSchema,
    DebugInfo,
    ErrorResponse,
    HealthResponse,
    MenuPreference,
    MenuRecommendResponse,
    MenuSchema,
    RecommendationResponse,
    RequestAnalysisResult,
    ReviewAnalysisResult,
    ReviewSchema,
    UserRequest,
    WeatherResponse,
)

__all__ = [
    "CafeRecommendationResponse",
    "CafeResponse",
    "CafeSchema",
    "DebugInfo",
    "ErrorResponse",
    "HealthResponse",
    "MenuPreference",
    "MenuRecommendResponse",
    "MenuSchema",
    "RecommendationResponse",
    "RequestAnalysisResult",
    "ReviewAnalysisResult",
    "ReviewSchema",
    "UserRequest",
    "WeatherResponse",
]
