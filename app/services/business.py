"""
서비스 레이어: 비즈니스 로직 및 Agent 조율
"""

from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from app.agents import (
    RequestAnalysisAgent, ReviewAnalysisAgent,
    MenuRecommendationAgent, FinalReasonAgent
)
from app.services.external_api import GooglePlacesService, OpenWeatherService
from app.repositories import CafeRepository, MenuRepository, ReviewAnalysisCacheRepository
from app.utils import (
    calculate_distance, calculate_distance_score, calculate_rating_score,
    calculate_review_count_score, calculate_weather_match_score, hash_reviews
)
from app.schemas import RequestAnalysisResult, ReviewAnalysisResult
from app.core.config import get_settings
from openai import OpenAI
from datetime import datetime
import json

settings = get_settings()


class LocationResolutionService:
    """위치 해석 서비스"""
    
    @staticmethod
    def resolve_location(
        location_keyword: Optional[str],
        latitude: float,
        longitude: float
    ) -> tuple[float, float]:
        """
        위치 결정 정책:
        1. location_keyword가 있으면 Google Places Text Search로 좌표 획득
        2. 없으면 입력 좌표 사용
        3. 실패 시 입력 좌표 사용
        """
        if location_keyword:
            # Google Places Text Search로 기준 좌표 해석
            result = GooglePlacesService.text_search(
                location_keyword,
                latitude=latitude,
                longitude=longitude
            )
            if result:
                return result["latitude"], result["longitude"]
        
        # 폴백: 입력 좌표 사용
        return latitude, longitude


class CafeRecommendationService:
    """카페 추천 서비스"""
    
    def __init__(self, db: Session, openai_client: OpenAI):
        self.db = db
        self.request_agent = RequestAnalysisAgent(openai_client)
        self.review_agent = ReviewAnalysisAgent(openai_client)
        self.reason_agent = FinalReasonAgent(openai_client)
    
    def recommend_cafes(
        self,
        user_query: str,
        latitude: float,
        longitude: float,
        radius: int = 1500
    ) -> Optional[List[Dict[str, Any]]]:
        """
        통합 카페 추천 로직
        """
        # 1. 사용자 요청 분석
        request_analysis = self.request_agent.analyze(user_query)
        if not request_analysis:
            return None
        
        # 2. 위치 해석
        base_lat, base_lon = LocationResolutionService.resolve_location(
            request_analysis.location_keyword,
            latitude,
            longitude
        )
        
        # 3. 날씨 조회
        weather_info = OpenWeatherService.get_current_weather(base_lat, base_lon)
        
        # 4. Google Places 검색
        radius = min(radius, settings.max_search_radius_meters)
        nearby_cafes = GooglePlacesService.nearby_search(base_lat, base_lon, radius)
        if not nearby_cafes:
            return None
        
        # 5. 카페별 상세 정보 및 리뷰 분석
        scored_cafes = []
        candidate_places = sorted(
            nearby_cafes,
            key=lambda place: (
                place.get("rating") or 0,
                place.get("user_ratings_total") or 0,
            ),
            reverse=True,
        )[:settings.max_place_details_per_request]

        for place in candidate_places:
            place_id = place.get("place_id")
            if not place_id:
                continue
            
            # 상세 정보 조회
            details = GooglePlacesService.get_place_details(place_id)
            if not details:
                continue

            if not self._is_valid_cafe(place, details):
                continue
            
            # 리뷰 분석 (캐시 확인)
            review_analysis = self._get_or_analyze_reviews(
                place_id,
                details.get("name"),
                details.get("rating", 0),
                details.get("reviews", [])
            )
            
            # 거리 계산
            geometry = details.get("geometry", {})
            cafe_lat = geometry.get("location", {}).get("lat")
            cafe_lon = geometry.get("location", {}).get("lng")
            
            if not cafe_lat or not cafe_lon:
                continue
            
            distance_m = calculate_distance(base_lat, base_lon, cafe_lat, cafe_lon)
            
            # 점수 계산
            score = self._calculate_cafe_score(
                distance_m,
                details.get("rating"),
                details.get("user_ratings_total"),
                request_analysis,
                review_analysis,
                weather_info
            )
            
            # DB에 카페 저장 또는 기존 카페 업데이트
            cafe_record = CafeRepository.get_or_create_by_place_id(self.db, {
                "place_id": place_id,
                "name": details.get("name"),
                "address": details.get("formatted_address"),
                "latitude": cafe_lat,
                "longitude": cafe_lon,
                "rating": details.get("rating"),
                "user_ratings_total": details.get("user_ratings_total"),
            })
            
            scored_cafes.append({
                "cafe_id": cafe_record.id,
                "place_id": place_id,
                "name": details.get("name"),
                "address": details.get("formatted_address"),
                "latitude": cafe_lat,
                "longitude": cafe_lon,
                "rating": details.get("rating"),
                "user_ratings_total": details.get("user_ratings_total"),
                "reviews": details.get("reviews", []),
                "distance_meters": distance_m,
                "review_analysis": review_analysis,
                "total_score": score,
                "request_analysis": request_analysis,
                "weather": weather_info,
            })
        
        # 점수로 정렬
        scored_cafes.sort(key=lambda x: x["total_score"], reverse=True)
        
        return scored_cafes

    def _is_valid_cafe(self, place: Dict[str, Any], details: Dict[str, Any]) -> bool:
        """Filter out obvious non-cafe places returned by Google Places."""
        name = (details.get("name") or place.get("name") or "").lower()
        types = set((place.get("types") or []) + (details.get("types") or []))

        blocked_keywords = [
            "반지", "공방", "학원", "학교", "캠퍼스", "스튜디오",
            "네일", "미용", "병원", "의원", "약국", "부동산",
            "헬스", "필라테스", "마사지", "노래방", "pc방",
        ]
        if any(keyword in name for keyword in blocked_keywords):
            return False

        if types & {"cafe", "bakery"}:
            return True

        cafe_name_keywords = ["카페", "커피", "coffee", "cafe", "라떼", "latte"]
        return any(keyword in name for keyword in cafe_name_keywords)
    
    def _get_or_analyze_reviews(
        self,
        place_id: str,
        cafe_name: str,
        rating: float,
        reviews: List[Dict[str, Any]]
    ) -> Optional[ReviewAnalysisResult]:
        """
        리뷰 분석 캐시 확인 및 재사용 또는 재분석
        """
        reviews = reviews[:settings.max_reviews_per_cafe]

        # 리뷰 해시 계산
        review_hash = hash_reviews(reviews)
        
        # 캐시 확인
        cached = ReviewAnalysisCacheRepository.get_by_place_id(self.db, place_id)
        if cached and cached.raw_review_hash == review_hash:
            # 캐시 재사용
            return ReviewAnalysisResult(
                mood_tags=cached.mood_tags or [],
                positive_points=cached.positive_points or [],
                negative_points=cached.negative_points or [],
                best_for=cached.best_for or [],
                evidence=cached.evidence or [],
                confidence=cached.confidence or "medium",
            )
        
        # 새로 분석
        analysis = self.review_agent.analyze(cafe_name, rating, reviews)
        
        # 캐시 저장
        if analysis:
            cache_data = {
                "place_id": place_id,
                "mood_tags": analysis.mood_tags,
                "positive_points": analysis.positive_points,
                "negative_points": analysis.negative_points,
                "best_for": analysis.best_for,
                "evidence": analysis.evidence,
                "confidence": analysis.confidence,
                "raw_review_hash": review_hash,
            }
            ReviewAnalysisCacheRepository.create_or_update(self.db, place_id, cache_data)
        
        return analysis
    
    def _calculate_cafe_score(
        self,
        distance_m: float,
        rating: Optional[float],
        review_count: Optional[int],
        request_analysis: RequestAnalysisResult,
        review_analysis: Optional[ReviewAnalysisResult],
        weather: Optional[Dict[str, Any]]
    ) -> float:
        """
        추천 점수 계산 (최대 100점)
        """
        score = 0.0
        
        # 거리 점수 (최대 25점)
        score += calculate_distance_score(distance_m)
        
        # 평점 점수 (최대 20점)
        score += calculate_rating_score(rating)
        
        # 리뷰 수 점수 (최대 10점)
        score += calculate_review_count_score(review_count)
        
        # 사용자 의도 매칭 점수 (최대 30점)
        intent_match_score = self._calculate_intent_match_score(
            request_analysis,
            review_analysis
        )
        
        # 신뢰도에 따른 multiplier 적용
        confidence_multiplier = {
            "high": 1.0,
            "medium": 0.7,
            "low": 0.4,
        }.get(review_analysis.confidence if review_analysis else "medium", 0.4)
        
        score += intent_match_score * confidence_multiplier
        
        # 날씨 적합도 점수 (최대 15점)
        if weather and review_analysis:
            weather_score = calculate_weather_match_score(
                weather.get("weather", ""),
                weather.get("temperature", 15),
                weather.get("is_raining", False),
                request_analysis.purpose,
                review_analysis.mood_tags,
            )
            score += weather_score
        
        return score
    
    def _calculate_intent_match_score(
        self,
        request_analysis: RequestAnalysisResult,
        review_analysis: Optional[ReviewAnalysisResult]
    ) -> float:
        """
        사용자 의도와 카페 분위기 일치도 점수 (최대 30점)
        """
        if not review_analysis:
            return 5.0
        
        # 사용자 mood_keywords와 카페 mood_tags 비교
        user_keywords = set(request_analysis.mood_keywords)
        cafe_tags = set(review_analysis.mood_tags)
        
        exact_matches = len(user_keywords & cafe_tags)
        
        if exact_matches > 0:
            # 정확히 일치하는 태그가 있음
            return min(30.0, 20.0 + exact_matches * 5.0)
        else:
            # 일부 관련성 있는 카페
            return 10.0


class MenuSuggestionService:
    """메뉴 추천 서비스"""
    
    def __init__(self, db: Session, openai_client: OpenAI):
        self.db = db
        self.menu_agent = MenuRecommendationAgent(openai_client)
    
    def suggest_menu(
        self,
        cafe_id: int,
        user_query: str,
        latitude: float,
        longitude: float
    ) -> Optional[Dict[str, Any]]:
        """
        카페 메뉴 추천 (가맹점인 경우에만)
        """
        # 카페 조회
        cafe = CafeRepository.get_by_id(self.db, cafe_id)
        if not cafe or not cafe.is_partner:
            return {
                "recommended_menu": None,
                "message": "해당 카페는 메뉴 데이터가 등록되어 있지 않아 메뉴 추천을 제공하지 않습니다."
            }
        
        # 메뉴 조회
        menus = MenuRepository.get_by_cafe_id(self.db, cafe_id)
        if not menus:
            return {
                "recommended_menu": None,
                "message": "등록된 메뉴가 없습니다."
            }
        
        # 날씨 정보 조회
        weather = OpenWeatherService.get_current_weather(latitude, longitude)
        
        # 메뉴 데이터 변환
        menu_dicts = [
            {
                "name": m.name,
                "price": m.price,
                "category": m.category,
                "temperature_type": m.temperature_type,
                "tags": m.tags or [],
                "is_sold_out": m.is_sold_out,
            }
            for m in menus
        ]
        
        # 메뉴 추천
        recommended = self.menu_agent.recommend_menu(
            user_query,
            weather or {},
            {"purpose": "casual"},
            menu_dicts
        )
        
        return {
            "recommended_menu": recommended,
            "message": None if recommended else "추천할 메뉴가 없습니다."
        }
