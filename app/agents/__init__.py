"""
AI Agents: OpenAI API를 사용한 자연어 처리 에이전트들
"""

import json
from typing import Optional, Dict, Any, List
from openai import OpenAI
from app.prompts import Prompts
from app.schemas import RequestAnalysisResult, ReviewAnalysisResult, MenuPreference
from app.core.config import get_settings
from app.utils import parse_json_response, repair_json_response

settings = get_settings()


class RequestAnalysisAgent:
    """사용자 요청을 분석해 의도, 위치, 선호도 추출"""
    
    def __init__(self, client: OpenAI):
        self.client = client
    
    def analyze(self, user_query: str) -> Optional[RequestAnalysisResult]:
        """
        사용자 쿼리 분석
        실패 시 규칙 기반 파서로 폴백
        """
        try:
            prompt = Prompts.request_analysis_prompt(user_query)
            
            # OpenAI API 호출
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )
            
            response_text = response.choices[0].message.content
            
            # JSON 파싱 시도
            parsed = parse_json_response(response_text)
            if not parsed:
                parsed = repair_json_response(response_text)
            
            if parsed:
                return self._build_result(parsed)
            
            # 파싱 실패 시 폴백
            return self._fallback_parse(user_query)
        
        except Exception as e:
            print(f"Request Analysis 실패: {e}")
            return self._fallback_parse(user_query)
    
    def _build_result(self, data: Dict[str, Any]) -> RequestAnalysisResult:
        """JSON 파싱 결과를 스키마로 변환"""
        menu_pref = data.get("menu_preference", {})
        
        return RequestAnalysisResult(
            location_keyword=data.get("location_keyword"),
            purpose=data.get("purpose", "casual"),
            mood_keywords=data.get("mood_keywords", []),
            preferred_features=data.get("preferred_features", []),
            avoid_features=data.get("avoid_features", []),
            weather_sensitive=data.get("weather_sensitive", False),
            menu_preference=MenuPreference(
                temperature=menu_pref.get("temperature"),
                taste=menu_pref.get("taste"),
                caffeine=menu_pref.get("caffeine"),
            )
        )
    
    def _fallback_parse(self, user_query: str) -> RequestAnalysisResult:
        """규칙 기반 폴백 파서"""
        # 간단한 키워드 매칭
        mood_keywords = []
        if "조용" in user_query:
            mood_keywords.append("조용함")
        if "밝" in user_query:
            mood_keywords.append("밝음")
        if "분위기" in user_query:
            mood_keywords.append("분위기 좋음")
        
        purpose = "casual"
        if "작업" in user_query or "공부" in user_query:
            purpose = "work"
        elif "데이트" in user_query:
            purpose = "date"
        elif "쉬" in user_query or "휴식" in user_query:
            purpose = "rest"
        
        return RequestAnalysisResult(
            location_keyword=None,
            purpose=purpose,
            mood_keywords=mood_keywords,
            preferred_features=[],
            avoid_features=[],
            weather_sensitive=False,
            menu_preference=MenuPreference()
        )


class ReviewAnalysisAgent:
    """Google Places 리뷰를 분석해 카페 분위기 태그 생성"""
    
    def __init__(self, client: OpenAI):
        self.client = client
    
    def analyze(self, cafe_name: str, rating: float, reviews: List[Dict[str, Any]]) -> Optional[ReviewAnalysisResult]:
        """
        리뷰 분석
        """
        try:
            reviews_json = json.dumps(reviews, ensure_ascii=False, indent=2)
            prompt = Prompts.review_analysis_prompt(cafe_name, rating, reviews_json)
            
            # OpenAI API 호출
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )
            
            response_text = response.choices[0].message.content
            
            # JSON 파싱
            parsed = parse_json_response(response_text)
            if not parsed:
                parsed = repair_json_response(response_text)
            
            if parsed:
                return ReviewAnalysisResult(
                    mood_tags=parsed.get("mood_tags", []),
                    positive_points=parsed.get("positive_points", []),
                    negative_points=parsed.get("negative_points", []),
                    best_for=parsed.get("best_for", []),
                    evidence=parsed.get("evidence", []),
                    confidence=parsed.get("confidence", "medium"),
                )
            
            return self._fallback_analysis(cafe_name, reviews)
        
        except Exception as e:
            print(f"Review Analysis 실패: {e}")
            return self._fallback_analysis(cafe_name, reviews)
    
    def _fallback_analysis(self, cafe_name: str, reviews: List[Dict[str, Any]]) -> ReviewAnalysisResult:
        """폴백 분석"""
        # 리뷰 텍스트에서 간단한 감정 분석
        all_text = " ".join([r.get("text", "") for r in reviews])
        
        mood_tags = []
        if "조용" in all_text:
            mood_tags.append("조용함")
        if "분위기" in all_text:
            mood_tags.append("분위기 좋음")
        if "맛있" in all_text or "커피" in all_text:
            mood_tags.append("음료 맛있음")
        
        return ReviewAnalysisResult(
            mood_tags=mood_tags,
            positive_points=["카페 이용객들의 긍정적 평가 존재"],
            negative_points=[],
            best_for=["일반 카페 방문객"],
            evidence=[],
            confidence="low",
        )


class MenuRecommendationAgent:
    """상황에 맞는 메뉴 추천"""
    
    def __init__(self, client: OpenAI):
        self.client = client
    
    def recommend_menu(
        self,
        user_query: str,
        weather: Dict[str, Any],
        intent: Dict[str, Any],
        menus: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        메뉴 추천
        """
        try:
            weather_json = json.dumps(weather, ensure_ascii=False, indent=2)
            intent_json = json.dumps(intent, ensure_ascii=False, indent=2)
            menus_json = json.dumps(menus, ensure_ascii=False, indent=2)
            
            prompt = Prompts.menu_recommendation_prompt(user_query, weather_json, intent_json, menus_json)
            
            # OpenAI API 호출
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )
            
            response_text = response.choices[0].message.content
            
            # JSON 파싱
            parsed = parse_json_response(response_text)
            if not parsed:
                parsed = repair_json_response(response_text)
            
            if parsed:
                return {
                    "name": parsed.get("name"),
                    "price": parsed.get("price"),
                    "reason": parsed.get("reason"),
                }
            
            return None
        
        except Exception as e:
            print(f"Menu Recommendation 실패: {e}")
            return None


class FinalReasonAgent:
    """추천 이유를 사용자 친화적으로 생성"""
    
    def __init__(self, client: OpenAI):
        self.client = client
    
    def generate_reason(
        self,
        user_query: str,
        cafe_info: Dict[str, Any],
        review_analysis: Dict[str, Any],
        weather: Dict[str, Any]
    ) -> str:
        """
        추천 이유 생성
        """
        try:
            cafe_json = json.dumps(cafe_info, ensure_ascii=False, indent=2)
            review_json = json.dumps(review_analysis, ensure_ascii=False, indent=2)
            weather_json = json.dumps(weather, ensure_ascii=False, indent=2)
            
            prompt = Prompts.final_reason_prompt(user_query, cafe_json, review_json, weather_json)
            
            # OpenAI API 호출
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            print(f"Final Reason 생성 실패: {e}")
            return "이 카페를 추천합니다."
