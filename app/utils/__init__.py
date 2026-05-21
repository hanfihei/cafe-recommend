"""
유틸리티 함수들
"""

import json
import re
import hashlib
from math import radians, cos, sin, asin, sqrt
from typing import Any, Dict, Optional, List


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    두 지점 간 거리를 하버사인 공식으로 계산 (미터 단위)
    """
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    km = 6371 * c
    return km * 1000  # 미터 단위로 반환


def calculate_distance_score(distance_meters: float) -> float:
    """
    거리에 따른 점수 계산 (최대 25점)
    """
    if distance_meters <= 300:
        return 25.0
    elif distance_meters <= 700:
        return 20.0
    elif distance_meters <= 1000:
        return 15.0
    elif distance_meters <= 1500:
        return 10.0
    else:
        return 5.0


def calculate_rating_score(rating: Optional[float]) -> float:
    """
    평점에 따른 점수 계산 (최대 20점)
    """
    if rating is None:
        return 5.0
    if rating >= 4.7:
        return 20.0
    elif rating >= 4.5:
        return 17.0
    elif rating >= 4.3:
        return 14.0
    elif rating >= 4.0:
        return 10.0
    else:
        return 5.0


def calculate_review_count_score(count: Optional[int]) -> float:
    """
    리뷰 수에 따른 점수 계산 (최대 10점)
    """
    if count is None or count == 0:
        return 2.0
    if count >= 500:
        return 10.0
    elif count >= 100:
        return 8.0
    elif count >= 50:
        return 6.0
    elif count >= 10:
        return 4.0
    else:
        return 2.0


def calculate_weather_match_score(
    weather: str,
    temperature: float,
    is_raining: bool,
    user_purpose: str,
    mood_tags: List[str]
) -> float:
    """
    날씨와 카페 분위기의 매칭 점수 계산 (최대 15점)
    """
    score = 5.0  # 기본 점수
    
    # 비가 오는 경우
    if is_raining:
        if any(tag in mood_tags for tag in ["아늑함", "실내분위기", "따뜻함"]):
            score += 10.0
    
    # 더운 날씨
    if temperature > 25:
        if any(tag in mood_tags for tag in ["시원함", "쾌적함", "밝음"]):
            score += 10.0
    
    # 추운 날씨
    if temperature < 10:
        if any(tag in mood_tags for tag in ["따뜻함", "아늑함", "조용함"]):
            score += 10.0
    
    return min(score, 15.0)  # 최대 15점


def parse_json_response(response_text: str) -> Optional[Dict[str, Any]]:
    """
    OpenAI 응답에서 JSON 추출 및 파싱
    실패 시 None 반환
    """
    try:
        # 먼저 전체 텍스트를 파싱
        return json.loads(response_text)
    except json.JSONDecodeError:
        # JSON 블록 찾기
        json_pattern = r'\{[\s\S]*\}'
        matches = re.findall(json_pattern, response_text)
        
        if matches:
            try:
                return json.loads(matches[0])
            except json.JSONDecodeError:
                pass
    
    return None


def repair_json_response(response_text: str) -> Optional[Dict[str, Any]]:
    """
    손상된 JSON을 복구하려 시도
    """
    try:
        # 작은따옴표를 큰따옴표로 변환
        fixed = response_text.replace("'", '"')
        return json.loads(fixed)
    except:
        pass
    
    return None


def hash_reviews(reviews: List[Dict[str, Any]]) -> str:
    """
    리뷰 배열을 해시로 변환 (리뷰 변경 감지용)
    """
    review_str = json.dumps(reviews, sort_keys=True)
    return hashlib.md5(review_str.encode()).hexdigest()


def normalize_cafe_name(name: Optional[str]) -> str:
    """
    Google Places에서 내려오는 주요 영문 브랜드명을 한국어 표시명으로 정규화.
    """
    if not name:
        return ""

    normalized_name = " ".join(name.split())
    lower_name = normalized_name.lower()

    brand_map = [
        ("the coffee bean", "커피빈"),
        ("coffee bean", "커피빈"),
        ("starbucks", "스타벅스"),
        ("hollys", "할리스커피"),
        ("ediya", "이디야커피"),
        ("mega coffee", "메가커피"),
        ("compose coffee", "컴포즈커피"),
        ("twosome", "투썸플레이스"),
        ("paik's coffee", "빽다방"),
        ("paiks coffee", "빽다방"),
        ("tom n toms", "탐앤탐스"),
        ("tomntoms", "탐앤탐스"),
        ("angel-in-us", "엔제리너스"),
        ("angelinus", "엔제리너스"),
        ("coffee bay", "커피베이"),
        ("mammoth coffee", "매머드커피"),
        ("paul bassett", "폴바셋"),
        ("blue bottle", "블루보틀"),
    ]

    for keyword, korean_name in brand_map:
        if keyword in lower_name:
            return korean_name

    return normalized_name


def get_cafe_dedup_key(name: Optional[str]) -> str:
    """
    Return a stable key for removing duplicate chain cafes from recommendations.
    Display names may keep branch names, but deduplication should happen by brand.
    """
    display_name = normalize_cafe_name(name)
    lower_name = display_name.lower()

    brand_keywords = [
        ("커피빈", ["커피빈", "the coffee bean", "coffee bean"]),
        ("스타벅스", ["스타벅스", "starbucks"]),
        ("할리스", ["할리스", "hollys"]),
        ("이디야", ["이디야", "ediya"]),
        ("메가커피", ["메가커피", "mega coffee"]),
        ("컴포즈커피", ["컴포즈", "compose coffee"]),
        ("투썸플레이스", ["투썸", "twosome"]),
        ("빽다방", ["빽다방", "paik's coffee", "paiks coffee"]),
        ("탐앤탐스", ["탐앤탐스", "tom n toms", "tomntoms"]),
        ("엔제리너스", ["엔제리너스", "angel-in-us", "angelinus"]),
        ("커피베이", ["커피베이", "coffee bay"]),
        ("매머드커피", ["매머드", "mammoth coffee"]),
        ("폴바셋", ["폴바셋", "paul bassett"]),
        ("블루보틀", ["블루보틀", "blue bottle"]),
    ]

    for brand_key, keywords in brand_keywords:
        if any(keyword in lower_name for keyword in keywords):
            return brand_key

    return display_name.strip().lower()


def format_distance(distance_meters: Optional[float]) -> str:
    """Format a raw meter distance for user-facing API responses."""
    if distance_meters is None:
        return ""

    if distance_meters < 1000:
        return f"약 {round(distance_meters)}m"

    return f"약 {distance_meters / 1000:.1f}km"


def normalize_mood_tags(tags: Optional[List[str]]) -> List[str]:
    """Normalize common English review tags into Korean display tags."""
    if not tags:
        return []

    tag_map = {
        "convenient": "편리함",
        "cozy": "아늑함",
        "relaxing": "편안함",
        "spacious": "넓음",
        "delicious": "맛있음",
        "student-friendly": "학생에게 좋음",
        "casual": "캐주얼함",
        "standard": "무난함",
        "office area": "오피스 상권",
        "fun": "재미있음",
        "kind": "친절함",
        "special": "특별함",
        "stunning": "인상적임",
        "nice": "좋음",
        "polite": "친절함",
        "unique": "독특함",
    }

    normalized_tags = []
    for tag in tags:
        normalized = tag_map.get(str(tag).strip().lower(), str(tag).strip())
        if normalized and normalized not in normalized_tags:
            normalized_tags.append(normalized)

    return normalized_tags
