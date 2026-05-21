"""
외부 API 통합 서비스
Google Places API, OpenWeatherMap API 호출
"""

import requests
import json
from typing import List, Dict, Optional, Any
from app.core.config import get_settings

settings = get_settings()


class GooglePlacesService:
    """Google Places API 통합"""
    
    BASE_URL = "https://maps.googleapis.com/maps/api/place"
    
    @staticmethod
    def text_search(query: str, latitude: Optional[float] = None, longitude: Optional[float] = None) -> Optional[Dict[str, Any]]:
        """
        텍스트 검색으로 위치 기준 좌표 해석
        """
        try:
            url = f"{GooglePlacesService.BASE_URL}/textsearch/json"
            params = {
                "query": query,
                "key": settings.google_places_api_key,
                "language": "ko",
                "region": "kr",
            }
            
            # 바이어스 위치 추가 (선택사항)
            if latitude and longitude:
                params["location"] = f"{latitude},{longitude}"
            
            response = requests.get(url, params=params, timeout=5)
            data = response.json()
            
            if data.get("results") and len(data["results"]) > 0:
                first_result = data["results"][0]
                location = first_result.get("geometry", {}).get("location", {})
                return {
                    "latitude": location.get("lat"),
                    "longitude": location.get("lng"),
                    "place_id": first_result.get("place_id"),
                }
            
            return None
        except Exception as e:
            print(f"Google Places Text Search 실패: {e}")
            return None
    
    @staticmethod
    def nearby_search(latitude: float, longitude: float, radius: int = 1500) -> Optional[List[Dict[str, Any]]]:
        """
        주변 카페 검색
        """
        try:
            url = f"{GooglePlacesService.BASE_URL}/nearbysearch/json"
            params = {
                "location": f"{latitude},{longitude}",
                "radius": radius,
                "type": "cafe",
                "key": settings.google_places_api_key,
                "language": "ko",
                "region": "kr",
            }
            
            response = requests.get(url, params=params, timeout=5)
            data = response.json()
            
            if data.get("results"):
                return data["results"]
            
            return []
        except Exception as e:
            print(f"Google Places Nearby Search 실패: {e}")
            return None
    
    @staticmethod
    def get_place_details(place_id: str) -> Optional[Dict[str, Any]]:
        """
        카페 상세 정보 조회 (리뷰 포함)
        """
        try:
            url = f"{GooglePlacesService.BASE_URL}/details/json"
            params = {
                "place_id": place_id,
                "fields": "name,formatted_address,geometry,rating,user_ratings_total,reviews,types",
                "key": settings.google_places_api_key,
                "language": "ko",
                "region": "kr",
            }
            
            response = requests.get(url, params=params, timeout=5)
            data = response.json()
            
            if data.get("result"):
                return data["result"]
            
            return None
        except Exception as e:
            print(f"Google Places Details 실패: {e}")
            return None


class OpenWeatherService:
    """OpenWeatherMap API 통합"""
    
    BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
    
    @staticmethod
    def get_current_weather(latitude: float, longitude: float) -> Optional[Dict[str, Any]]:
        """
        현재 날씨 조회
        """
        try:
            params = {
                "lat": latitude,
                "lon": longitude,
                "appid": settings.openweather_api_key,
                "units": "metric",  # 섭씨 온도
            }
            
            response = requests.get(OpenWeatherService.BASE_URL, params=params, timeout=5)
            data = response.json()
            
            if response.status_code == 200:
                weather_main = data.get("weather", [{}])[0].get("main", "Unknown").lower()
                main_data = data.get("main", {})
                
                # 날씨별 추천 메시지
                recommendation_hints = {
                    "rain": "비가 오고 기온이 낮아 따뜻한 음료와 실내 분위기가 좋은 카페가 적합합니다.",
                    "clouds": "흐린 날씨 때문에 밝고 따뜻한 분위기의 카페를 추천합니다.",
                    "clear": "맑은 날씨이니 자연광이 좋은 카페에서 시간을 보내기 좋습니다.",
                    "snow": "눈이 오는 날씨이니 따뜻한 음료와 아늑한 분위기의 카페가 적합합니다.",
                    "thunderstorm": "뇌우가 치고 있으니 안전하고 아늑한 카페에서 쉬기 좋습니다.",
                }
                
                return {
                    "weather": weather_main,
                    "temperature": main_data.get("temp"),
                    "humidity": main_data.get("humidity"),
                    "is_raining": weather_main in ["rain", "thunderstorm"],
                    "recommendation_hint": recommendation_hints.get(weather_main, "카페에서 시간을 보내기 좋은 날씨입니다."),
                }
            
            return None
        except Exception as e:
            print(f"OpenWeatherMap 조회 실패: {e}")
            return None
