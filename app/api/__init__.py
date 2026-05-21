"""
API 라우터: FastAPI 엔드포인트
"""

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.openai_client import get_openai_client
from app.core.config import get_settings
from app.schemas import (
    UserRequest, RecommendationResponse, HealthResponse,
    CafeRecommendationResponse, MenuRecommendResponse, WeatherResponse, DebugInfo
)
from app.services.business import CafeRecommendationService, MenuSuggestionService
from app.utils import (
    calculate_distance,
    format_distance,
    get_cafe_dedup_key,
    normalize_cafe_name,
    normalize_mood_tags,
)
from openai import OpenAI
from typing import Optional

router = APIRouter()
settings = get_settings()


def _deduplicate_cafes_by_display_name(scored_cafes):
    """Keep the highest-ranked cafe for each user-facing display name."""
    unique_cafes = []
    seen_names = set()

    for cafe in scored_cafes:
        name_key = get_cafe_dedup_key(cafe["name"])
        if name_key in seen_names:
            continue

        seen_names.add(name_key)
        unique_cafes.append(cafe)

    return unique_cafes


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """헬스 체크 엔드포인트"""
    return {"status": "ok"}


@router.get("/weather/current", response_model=WeatherResponse)
async def get_weather(latitude: float, longitude: float):
    """
    현재 날씨 조회
    
    Query Parameters:
    - latitude: 위도
    - longitude: 경도
    """
    from app.services.external_api import OpenWeatherService
    
    weather = OpenWeatherService.get_current_weather(latitude, longitude)
    if not weather:
        raise HTTPException(status_code=502, detail="날씨 조회 실패")
    
    return weather


@router.post("/recommend", response_model=RecommendationResponse)
async def recommend_cafe_and_menu(
    request: UserRequest,
    db: Session = Depends(get_db),
    openai_client: OpenAI = Depends(get_openai_client)
):
    """
    통합 카페 및 메뉴 추천 API
    
    사용자 요청을 분석하여:
    1. 주변 카페 검색
    2. 리뷰 분석
    3. 점수 계산 및 추천
    4. 가맹점인 경우 메뉴 추천
    """
    try:
        # 카페 추천 서비스 실행
        cafe_service = CafeRecommendationService(db, openai_client)
        scored_cafes = cafe_service.recommend_cafes(
            request.user_query,
            request.latitude,
            request.longitude,
            request.radius
        )
        
        if not scored_cafes:
            raise HTTPException(
                status_code=502,
                detail="카페 검색 실패 또는 추천 가능한 카페 없음"
            )
        scored_cafes = _deduplicate_cafes_by_display_name(scored_cafes)
        
        # 응답 구성
        menu_service = MenuSuggestionService(db, openai_client)
        recommended_cafes = []
        
        for rank, cafe_data in enumerate(scored_cafes[:settings.max_recommendations], start=1):
            # 메뉴 추천
            menu_recommendation = None
            try:
                menu_result = menu_service.suggest_menu(
                    cafe_data.get("cafe_id"),
                    request.user_query,
                    cafe_data.get("latitude", request.latitude),
                    cafe_data.get("longitude", request.longitude)
                )
                menu_recommendation = menu_result.get("recommended_menu")
            except Exception as menu_error:
                print(f"메뉴 추천 실패: {menu_error}")
                pass
            
            # 추천 이유 생성
            reason = cafe_service.reason_agent.generate_reason(
                request.user_query,
                {
                    "name": cafe_data["name"],
                    "address": cafe_data["address"],
                    "rating": cafe_data["rating"],
                },
                {
                    "mood_tags": cafe_data["review_analysis"].mood_tags if cafe_data.get("review_analysis") else [],
                    "positive_points": cafe_data["review_analysis"].positive_points if cafe_data.get("review_analysis") else [],
                },
                cafe_data.get("weather", {})
            )
            
            # 디버그 정보 구성
            review_analysis = cafe_data.get("review_analysis")
            debug = DebugInfo(
                total_score=cafe_data["total_score"],
                score_breakdown={
                    "intent_match_score": 0,  # 실제로는 계산된 값
                    "distance_score": 0,
                    "rating_score": 0,
                    "review_count_score": 0,
                    "weather_match_score": 0,
                },
                matched_tags=review_analysis.mood_tags if review_analysis else [],
                review_confidence=review_analysis.confidence if review_analysis else "unknown",
                evidence=review_analysis.evidence if review_analysis else [],
                is_partner=False,  # DB에서 확인
            )
            
            recommended_cafes.append(
                CafeRecommendationResponse(
                    rank=rank,
                    name=normalize_cafe_name(cafe_data["name"]),
                    address=cafe_data["address"],
                    rating=cafe_data["rating"],
                    distance_meters=cafe_data["distance_meters"],
                    mood_tags=review_analysis.mood_tags if review_analysis else [],
                    reason=reason,
                    recommended_menu=menu_recommendation,
                    debug=debug,
                )
            )
        
        # 날씨 정보 추가
        weather_info = scored_cafes[0].get("weather") if scored_cafes else None
        
        return RecommendationResponse(
            weather=weather_info,
            recommended_cafes=recommended_cafes,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"추천 API 오류: {e}")
        raise HTTPException(
            status_code=500,
            detail="내부 서버 오류"
        )


@router.post("/recommend/cafes")
async def recommend_cafes_only(
    request: UserRequest = Body(
        ...,
        example={
            "user_query": "강남역 인근의 라떼 맛집 추천해줘",
            "latitude": 37.4979,
            "longitude": 127.0276,
            "radius": 1500,
        },
    ),
    db: Session = Depends(get_db),
    openai_client: OpenAI = Depends(get_openai_client)
):
    """
    카페만 추천 (메뉴 제외)
    """
    try:
        cafe_service = CafeRecommendationService(db, openai_client)
        scored_cafes = cafe_service.recommend_cafes(
            request.user_query,
            request.latitude,
            request.longitude,
            request.radius
        )
        
        if not scored_cafes:
            raise HTTPException(status_code=502, detail="카페 검색 실패")
        scored_cafes = _deduplicate_cafes_by_display_name(scored_cafes)
        
        return {
            "recommended_cafes": [
                {
                    "name": normalize_cafe_name(cafe["name"]),
                    "address": cafe["address"],
                    "rating": cafe["rating"],
                    "distance": format_distance(cafe["distance_meters"]),
                    "mood_tags": normalize_mood_tags(
                        cafe["review_analysis"].mood_tags if cafe.get("review_analysis") else []
                    ),
                }
                for cafe in scored_cafes[:settings.max_recommendations]
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"카페 추천 API 오류: {e}")
        raise HTTPException(status_code=500, detail="내부 서버 오류")


@router.post("/recommend/menu")
async def recommend_menu(
    cafe_id: int,
    user_query: str,
    latitude: float,
    longitude: float,
    db: Session = Depends(get_db),
    openai_client: OpenAI = Depends(get_openai_client)
):
    """
    특정 카페의 메뉴 추천
    """
    try:
        menu_service = MenuSuggestionService(db, openai_client)
        result = menu_service.suggest_menu(cafe_id, user_query, latitude, longitude)
        return result
    except Exception as e:
        print(f"메뉴 추천 API 오류: {e}")
        raise HTTPException(status_code=500, detail="내부 서버 오류")
