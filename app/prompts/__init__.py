"""
OpenAI 프롬프트 템플릿 모음
"""


class Prompts:
    """OpenAI API용 프롬프트 템플릿"""
    
    @staticmethod
    def request_analysis_prompt(user_query: str) -> str:
        """
        사용자 자연어 요청을 구조화된 JSON으로 분석하는 프롬프트
        """
        return f"""너는 카페 추천 서비스의 사용자 요청 분석 Agent다.

사용자 문장을 분석해서 아래 JSON 형식으로만 응답해라.
설명 문장은 절대 포함하지 마라. 오직 JSON만 반환하라.

응답 형식:
{{
  "location_keyword": "string or null",
  "purpose": "work, rest, date, dessert, meeting, study, casual 중 하나",
  "mood_keywords": ["string"],
  "preferred_features": ["string"],
  "avoid_features": ["string"],
  "weather_sensitive": boolean,
  "menu_preference": {{
    "temperature": "hot, ice, both, null 중 하나",
    "taste": "sweet, bitter, fresh, creamy, null 중 하나",
    "caffeine": "high, low, none, null 중 하나"
  }}
}}

사용자 문장:
{user_query}"""

    @staticmethod
    def review_analysis_prompt(cafe_name: str, rating: float, reviews_json: str) -> str:
        """
        Google Places 리뷰를 분석해 분위기 태그를 생성하는 프롬프트
        """
        return f"""너는 카페 리뷰 분위기 분석 Agent다.

아래 카페 리뷰들을 분석해서 JSON으로만 응답해라.
각 리뷰는 서로 다른 사람의 의견이므로 리뷰 단위를 유지해서 판단해라.
단순히 모든 리뷰를 하나의 문장처럼 합치지 마라.

응답 형식:
{{
  "mood_tags": ["string"],
  "positive_points": ["string"],
  "negative_points": ["string"],
  "best_for": ["string"],
  "evidence": [{{"tag": "string", "review_count": int, "source": "Google Places review"}}],
  "confidence": "low, medium, high 중 하나"
}}

카페명: {cafe_name}
평점: {rating}

리뷰:
{reviews_json}"""

    @staticmethod
    def menu_recommendation_prompt(user_query: str, weather_json: str, intent_json: str, menus_json: str) -> str:
        """
        상황에 맞는 메뉴를 추천하는 프롬프트
        """
        return f"""너는 카페 메뉴 추천 Agent다.

아래 정보를 바탕으로 메뉴 하나를 추천해라.
반드시 menus 목록에 있는 메뉴 중에서만 골라라.
is_sold_out이 true인 메뉴는 절대 추천하지 마라.

응답은 JSON으로만 해라.

응답 형식:
{{
  "name": "string",
  "price": int,
  "reason": "string"
}}

사용자 요청:
{user_query}

날씨:
{weather_json}

사용자 의도:
{intent_json}

메뉴 목록:
{menus_json}"""

    @staticmethod
    def final_reason_prompt(user_query: str, cafe_json: str, review_analysis_json: str, weather_json: str) -> str:
        """
        추천 이유를 사용자 친화적으로 생성하는 프롬프트
        """
        return f"""너는 카페 추천 결과 설명 Agent다.

아래 데이터를 바탕으로 사용자에게 보여줄 추천 이유를 한 문장으로 작성해라.
과장하지 말고, 제공된 데이터에 근거해서 설명해라.
한국어로만 작성해라.

사용자 요청:
{user_query}

카페 정보:
{cafe_json}

리뷰 분석:
{review_analysis_json}

날씨:
{weather_json}"""
