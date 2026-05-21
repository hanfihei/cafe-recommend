# AI Cafe & Menu Recommendation Agent 설계서

## 1. 프로젝트 목적

이 프로젝트는 사용자의 위치, 현재 날씨, 시간대, 자연어 요청, Google Places 리뷰 분위기, 그리고 내부 DB에 저장된 가맹점 메뉴 데이터를 기반으로 카페와 메뉴를 추천하는 FastAPI 기반 AI Agent 서비스이다.

프론트엔드는 구현하지 않고, Swagger UI를 통해 API를 테스트한다.

---

## 2. 프로젝트 한 줄 설명

> 사용자의 상황과 주변 카페 리뷰 분위기를 분석해 카페를 추천하고, 내부 DB에 메뉴가 등록된 가맹점에 한해 메뉴까지 추천하는 AI Agent API 서비스

---

## 3. 핵심 요구사항

### 필수 구현

- FastAPI 프로젝트 생성
- Swagger UI에서 API 테스트 가능
- Google Places API 연동
- 자연어 위치 키워드 또는 입력 좌표 기반 주변 카페 검색
- 카페 이름, 주소, 평점, 리뷰, 좌표 정보 수집
- OpenWeatherMap API 연동
- 현재 위치 기준 날씨, 기온, 강수 여부 조회
- OpenAI API 연동
- 사용자 자연어 요청 분석
- 카페 리뷰 분위기 분석
- 상황 기반 추천 이유 생성
- PostgreSQL DB 사용
- 상위 10개 가맹점 카페와 메뉴 데이터 저장
- 가맹점 카페에 대해서만 메뉴 추천 제공
- 비가맹점 카페는 메뉴 추천 없이 카페 추천만 제공

### 제외할 기능

- 프론트엔드
- 로그인/회원가입
- 결제
- 주문
- 픽업 알림
- RAG
- 벡터DB
- 리뷰 크롤링
- 대규모 청킹
- Kafka
- MSA

### 설계 의사결정

이 MVP의 최우선 성공 기준은 단순히 가까운 카페를 찾는 것이 아니라, 사용자의 자연어 의도, Google Places 리뷰 분위기, 현재 날씨 맥락이 함께 맞아떨어지는 추천 품질이다.

```text
- 추천 품질 우선: 거리, 평점, 리뷰, 날씨를 종합하되 사용자 의도와 리뷰 근거를 가장 중요하게 본다.
- 가맹점 우대 없음: 가맹점 여부는 순위 보너스로 사용하지 않는다.
- 메뉴 추천은 조건부 부가 정보: 추천된 카페가 내부 DB의 가맹점일 때만 메뉴 추천을 붙인다.
- 개발자 중심 Swagger UX: Swagger에서 스키마, 점수, confidence, evidence, provider 상태를 확인할 수 있게 한다.
- 실패 투명성: 외부 API 실패를 데모용 샘플 데이터로 숨기지 않고 표준 오류 JSON으로 반환한다.
```

---

## 4. 기술 스택

```text
Backend: FastAPI
API Docs/Test: Swagger UI
LLM: OpenAI API
Place Search: Google Places API
Weather: OpenWeatherMap API
Database: PostgreSQL
ORM: SQLAlchemy
Validation: Pydantic
Environment: python-dotenv
```

MVP 기본 DB는 PostgreSQL로 고정한다. SQLite는 로컬 실험을 위한 단순화 옵션으로만 취급하며, 기본 설계와 완료 기준에는 포함하지 않는다.

---

## 5. 전체 흐름

```text
사용자 요청 입력
↓
Request Analysis Agent
- 사용자 자연어 요청 분석
- 목적, 분위기, 선호 조건 추출
- location_keyword 추출
↓
Location Resolution
- user_query에 위치 키워드가 있으면 Google Places Text Search로 기준 좌표 해석
- 입력 좌표와 텍스트 위치가 충돌하면 텍스트 위치를 우선
↓
Google Places API
- 해석된 기준 좌표 또는 입력 좌표 기준 주변 카페 검색
- 카페명, 평점, 주소, 리뷰, 좌표 조회
↓
Weather API
- 현재 날씨 조회
↓
Review Analysis Agent
- 리뷰 단위 유지
- 카페 분위기 태그 생성
↓
Cafe Recommendation Agent
- 거리, 평점, 리뷰 태그, 날씨, 사용자 목적 기반 카페 추천
↓
Menu Suggestion Agent
- 추천된 카페가 내부 DB의 가맹점인지 확인
- 가맹점이면 메뉴 추천
- 비가맹점이면 메뉴 추천 제외
↓
최종 JSON 응답 반환
```

---

## 6. Agent 구성

## 6.1 Request Analysis Agent

### 역할

사용자의 자연어 요청을 구조화된 조건으로 변환한다. 위치 키워드가 포함되어 있으면 `location_keyword`를 반드시 추출하고, 이후 위치 해석 단계에서 Google Places Text Search의 입력으로 사용한다.

요청 본문에 좌표가 있더라도 `user_query`의 위치 키워드와 충돌하면 텍스트 위치를 우선한다. 예를 들어 좌표는 강남역이지만 사용자 문장이 "홍대 근처 조용한 카페"라면 홍대를 기준 위치로 사용한다.

### 입력 예시

```json
{
  "user_query": "강남역 근처에서 비 오는 날 혼자 작업하기 좋은 조용한 카페 추천해줘"
}
```

### 출력 예시

```json
{
  "location_keyword": "강남역",
  "purpose": "work",
  "mood_keywords": ["조용함", "작업하기 좋음"],
  "preferred_features": ["콘센트", "넓은 좌석"],
  "avoid_features": ["시끄러움"],
  "weather_sensitive": true,
  "menu_preference": {
    "temperature": "hot",
    "taste": null,
    "caffeine": null
  }
}
```

### 구현 방식

OpenAI API를 사용하여 JSON 형태로 응답하도록 한다.

OpenAI 응답이 JSON 파싱에 실패하거나 스키마와 맞지 않으면 JSON 복구를 시도하고, 1회 재시도 후에도 실패하면 규칙 기반 파서로 목적, 위치 키워드, 메뉴 선호도를 최소 추출한다.

---

## 6.2 Place Search Module

### 역할

Google Places API를 호출하여 주변 카페 목록을 가져온다. 위치 키워드가 있는 경우 먼저 Google Places Text Search로 기준 좌표를 해석하고, 그 좌표를 기준으로 주변 카페를 검색한다.

### 입력

```json
{
  "location_keyword": "강남역",
  "latitude": 37.4979,
  "longitude": 127.0276,
  "radius": 1500
}
```

### 위치 기준 결정 정책

```text
1. location_keyword가 있으면 Google Places Text Search 결과의 좌표를 기준으로 사용한다.
2. location_keyword가 없으면 요청 본문의 latitude, longitude를 기준으로 사용한다.
3. location_keyword와 latitude/longitude가 서로 다른 지역을 가리키면 location_keyword를 우선한다.
4. Text Search가 실패하면 Google Places API 실패로 보고 표준 오류 JSON을 반환한다.
```

### 출력

```json
[
  {
    "place_id": "google_place_id",
    "name": "카페 A",
    "address": "서울 강남구 ...",
    "latitude": 37.4979,
    "longitude": 127.0276,
    "rating": 4.6,
    "user_ratings_total": 342,
    "reviews": [
      {
        "rating": 5,
        "text": "조용하고 작업하기 좋아요"
      },
      {
        "rating": 4,
        "text": "콘센트가 많고 좌석이 넓어요"
      }
    ]
  }
]
```

### 주의사항

Google Places API의 리뷰는 보통 최대 5개 정도만 제공된다.  
따라서 MVP에서는 청킹이 필요하지 않다.

---

## 6.3 Weather Context Module

### 역할

현재 기준 좌표의 날씨 정보를 OpenWeatherMap API로 가져온다.

### 입력

```json
{
  "latitude": 37.4979,
  "longitude": 127.0276
}
```

### 출력

```json
{
  "weather": "rain",
  "temperature": 12,
  "humidity": 70,
  "is_raining": true,
  "recommendation_hint": "비가 오고 기온이 낮아 따뜻한 음료와 실내 분위기가 좋은 카페가 적합합니다."
}
```

---

## 6.4 Review Analysis Agent

### 역할

Google Places API에서 받은 리뷰를 분석해 카페 분위기 태그를 생성한다.

리뷰는 하나의 문자열로 합치지 말고, 리뷰 단위를 유지한 배열 형태로 OpenAI API에 전달한다.

리뷰가 최대 5개 정도로 적을 수 있으므로 태그는 풍부하게 생성하되, 신뢰도는 추천 점수에 분리해서 반영한다. 단일 리뷰에서만 나온 표현은 태그로 만들 수 있지만 `confidence = low`이면 추천 점수 반영을 약하게 한다.

분석 결과는 `place_id` 기준으로 DB에 캐싱한다. 동일 장소에 대한 리뷰 분석이 이미 있으면 재사용하고, 날씨 정보는 캐싱하지 않고 요청 시점의 실시간 값을 사용한다.

### 입력 예시

```json
{
  "cafe_name": "카페 A",
  "rating": 4.6,
  "reviews": [
    {
      "rating": 5,
      "text": "조용하고 작업하기 좋아요"
    },
    {
      "rating": 4,
      "text": "콘센트가 많고 좌석이 넓어요"
    },
    {
      "rating": 2,
      "text": "주말엔 사람이 많아서 시끄러워요"
    }
  ]
}
```

### 출력 예시

```json
{
  "mood_tags": ["조용함", "작업하기 좋음", "콘센트 있음", "좌석 넓음"],
  "positive_points": ["작업하기 좋다는 리뷰가 있음", "콘센트와 좌석 관련 긍정 의견 존재"],
  "negative_points": ["주말에는 시끄러울 수 있음"],
  "best_for": ["혼자 작업", "노트북 사용", "조용한 카페 찾는 사용자"],
  "evidence": [
    {
      "tag": "조용함",
      "review_count": 1,
      "source": "Google Places review"
    }
  ],
  "confidence": "medium"
}
```

---

## 6.5 Cafe Recommendation Agent

### 역할

사용자 요청, 날씨, 위치, 카페 정보, 리뷰 분석 결과를 종합해 추천 카페를 선정한다.

### 추천 기준

```text
1. 사용자 목적과 리뷰 태그 일치도
2. 거리
3. 평점
4. 리뷰 수
5. 현재 날씨와의 적합성
```

가맹점 여부는 추천 순위 계산에 포함하지 않는다. 카페 추천 품질을 우선하고, 메뉴 추천은 추천 결과가 내부 DB 가맹점과 매칭되는 경우에만 후처리로 붙인다.

### 점수 계산 예시

```python
total_score = 0

confidence_multiplier = {
    "high": 1.0,
    "medium": 0.7,
    "low": 0.4,
}.get(review_confidence, 0.4)

total_score += intent_match_score * confidence_multiplier  # 최대 30점
total_score += distance_score          # 최대 25점
total_score += rating_score            # 최대 20점
total_score += review_count_score      # 최대 10점
total_score += weather_match_score     # 최대 15점
```

### 출력 예시

```json
{
  "recommended_cafes": [
    {
      "rank": 1,
      "name": "카페 A",
      "address": "서울 강남구 ...",
      "rating": 4.6,
      "distance_meters": 320,
      "mood_tags": ["조용함", "작업하기 좋음", "콘센트 있음"],
      "reason": "사용자가 요청한 조용하고 작업하기 좋은 조건과 리뷰 분위기가 잘 일치합니다.",
      "debug": {
        "total_score": 86.0,
        "score_breakdown": {
          "intent_match_score": 21.0,
          "distance_score": 20,
          "rating_score": 20,
          "review_count_score": 10,
          "weather_match_score": 15.0
        },
        "matched_tags": ["조용함", "작업하기 좋음"],
        "review_confidence": "medium",
        "evidence": ["리뷰에서 조용함과 작업 적합성이 언급됨"],
        "is_partner": true
      }
    }
  ]
}
```

---

## 6.6 Menu Suggestion Agent

### 역할

추천된 카페가 내부 DB에 등록된 가맹점이면, 해당 카페의 메뉴 중 현재 상황에 맞는 메뉴를 추천한다.

### 조건

```text
cafes.is_partner = true
```

인 경우에만 메뉴 추천을 수행한다.

### 입력 예시

```json
{
  "cafe_id": 1,
  "weather": {
    "weather": "rain",
    "temperature": 12,
    "is_raining": true
  },
  "user_intent": {
    "purpose": "work",
    "menu_preference": {
      "temperature": "hot"
    }
  },
  "menus": [
    {
      "name": "따뜻한 바닐라라떼",
      "price": 5500,
      "category": "coffee",
      "temperature_type": "hot",
      "tags": ["달달함", "부드러움", "비오는날"],
      "is_sold_out": false
    },
    {
      "name": "아이스 아메리카노",
      "price": 4500,
      "category": "coffee",
      "temperature_type": "ice",
      "tags": ["깔끔함", "카페인"],
      "is_sold_out": false
    }
  ]
}
```

### 출력 예시

```json
{
  "recommended_menu": {
    "name": "따뜻한 바닐라라떼",
    "price": 5500,
    "reason": "비가 오고 기온이 낮아 따뜻하고 부드러운 음료가 적합합니다."
  }
}
```

비가맹점인 경우:

```json
{
  "recommended_menu": null,
  "message": "해당 카페는 메뉴 데이터가 등록되어 있지 않아 메뉴 추천을 제공하지 않습니다."
}
```

---

## 7. DB 설계

## 7.1 cafes 테이블

```sql
CREATE TABLE cafes (
    id SERIAL PRIMARY KEY,
    place_id VARCHAR(255),
    name VARCHAR(255) NOT NULL,
    address TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    rating DOUBLE PRECISION,
    user_ratings_total INTEGER,
    is_partner BOOLEAN DEFAULT FALSE,
    review_summary TEXT,
    mood_tags JSONB,
    review_confidence VARCHAR(20),
    review_analysis_cached_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 필드 설명

```text
id: 내부 카페 ID
place_id: Google Places API의 장소 ID
name: 카페 이름
address: 주소
latitude: 위도
longitude: 경도
rating: 평점
user_ratings_total: 리뷰 수
is_partner: 메뉴 추천 가능한 가맹점 여부, 추천 순위 보너스에는 사용하지 않음
review_summary: 리뷰 분석 요약
mood_tags: 분위기 태그, PostgreSQL JSONB로 저장
review_confidence: 리뷰 분석 신뢰도, low/medium/high
review_analysis_cached_at: 리뷰 분석 캐시 생성 또는 갱신 시각
```

---

## 7.2 review_analysis_cache 테이블

리뷰 분석 결과를 `place_id` 기준으로 재사용하기 위한 캐시 테이블이다.

```sql
CREATE TABLE review_analysis_cache (
    id SERIAL PRIMARY KEY,
    place_id VARCHAR(255) UNIQUE NOT NULL,
    mood_tags JSONB,
    positive_points JSONB,
    negative_points JSONB,
    best_for JSONB,
    evidence JSONB,
    confidence VARCHAR(20),
    raw_review_hash VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

```text
raw_review_hash: 리뷰 텍스트와 평점 배열을 해시한 값. 동일 place_id라도 리뷰 내용이 달라지면 재분석한다.
confidence: 추천 점수 반영 강도를 조절하는 값
evidence: 추천 이유와 Swagger 디버깅에 사용하는 근거 배열
```

---

## 7.3 menus 테이블

```sql
CREATE TABLE menus (
    id SERIAL PRIMARY KEY,
    cafe_id INTEGER NOT NULL,
    name VARCHAR(255) NOT NULL,
    price INTEGER,
    category VARCHAR(100),
    temperature_type VARCHAR(50),
    tags JSONB,
    is_sold_out BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cafe_id) REFERENCES cafes(id)
);
```

### 필드 설명

```text
id: 메뉴 ID
cafe_id: cafes 테이블 FK
name: 메뉴 이름
price: 가격
category: coffee, tea, ade, dessert 등
temperature_type: hot, ice, both, none
tags: 메뉴 태그, PostgreSQL JSONB로 저장
is_sold_out: 품절 여부
```

---

## 8. API 설계

## 8.1 Health Check

```http
GET /health
```

### Response

```json
{
  "status": "ok"
}
```

---

## 8.2 주변 카페 검색 API

```http
GET /cafes/search
```

### Query Parameters

```text
latitude: float
longitude: float
radius: int = 1500
```

### Response

```json
{
  "cafes": [
    {
      "place_id": "google_place_id",
      "name": "카페 A",
      "address": "서울 강남구 ...",
      "rating": 4.6,
      "user_ratings_total": 342,
      "latitude": 37.4979,
      "longitude": 127.0276,
      "reviews": [
        {
          "rating": 5,
          "text": "조용하고 작업하기 좋아요"
        }
      ]
    }
  ]
}
```

---

## 8.3 날씨 조회 API

```http
GET /weather/current
```

### Query Parameters

```text
latitude: float
longitude: float
```

### Response

```json
{
  "weather": "rain",
  "temperature": 12,
  "humidity": 70,
  "is_raining": true,
  "recommendation_hint": "비가 오고 기온이 낮아 따뜻한 음료와 실내 분위기가 좋은 카페가 적합합니다."
}
```

---

## 8.4 카페 추천 API

```http
POST /recommend/cafes
```

### Request Body

```json
{
  "user_query": "강남역 근처에서 조용하고 작업하기 좋은 카페 추천해줘",
  "latitude": 37.4979,
  "longitude": 127.0276,
  "radius": 1500
}
```

### Response

```json
{
  "recommended_cafes": [
    {
      "rank": 1,
      "name": "카페 A",
      "address": "서울 강남구 ...",
      "rating": 4.6,
      "distance_meters": 320,
      "mood_tags": ["조용함", "작업하기 좋음", "콘센트 있음"],
      "reason": "리뷰에서 조용함, 작업하기 좋음, 콘센트 관련 의견이 확인되어 추천합니다.",
      "debug": {
        "total_score": 82.0,
        "score_breakdown": {
          "intent_match_score": 21.0,
          "distance_score": 20,
          "rating_score": 17,
          "review_count_score": 9,
          "weather_match_score": 15
        },
        "matched_tags": ["조용함", "작업하기 좋음"],
        "review_confidence": "medium",
        "evidence": ["리뷰에서 조용함과 작업 적합성이 확인됨"],
        "provider_status": {
          "places": "ok",
          "openai": "ok"
        }
      }
    }
  ]
}
```

---

## 8.5 메뉴 추천 API

```http
POST /recommend/menu
```

### Request Body

```json
{
  "cafe_id": 1,
  "user_query": "비 오는데 따뜻한 메뉴 추천해줘",
  "latitude": 37.4979,
  "longitude": 127.0276
}
```

### Response

```json
{
  "recommended_menu": {
    "name": "따뜻한 바닐라라떼",
    "price": 5500,
    "reason": "비가 오고 기온이 낮아 따뜻하고 부드러운 음료가 적합합니다."
  }
}
```

---

## 8.6 통합 추천 API

```http
POST /recommend
```

### Request Body

```json
{
  "user_query": "강남역 근처에서 비 오는 날 혼자 작업하기 좋은 카페 추천해줘",
  "latitude": 37.4979,
  "longitude": 127.0276,
  "radius": 1500
}
```

### Response

```json
{
  "weather": {
    "weather": "rain",
    "temperature": 12,
    "is_raining": true
  },
  "recommended_cafes": [
    {
      "rank": 1,
      "name": "카페 A",
      "address": "서울 강남구 ...",
      "rating": 4.6,
      "distance_meters": 320,
      "mood_tags": ["조용함", "작업하기 좋음", "콘센트 있음"],
      "reason": "사용자가 요청한 혼자 작업하기 좋은 조건과 리뷰 분위기가 잘 일치합니다.",
      "recommended_menu": {
        "name": "따뜻한 바닐라라떼",
        "price": 5500,
        "reason": "비가 오고 기온이 낮아 따뜻한 음료가 적합합니다."
      },
      "debug": {
        "total_score": 86.0,
        "score_breakdown": {
          "intent_match_score": 21.0,
          "distance_score": 20,
          "rating_score": 20,
          "review_count_score": 10,
          "weather_match_score": 15.0
        },
        "matched_tags": ["조용함", "작업하기 좋음"],
        "review_confidence": "medium",
        "evidence": ["Google Places 리뷰에서 작업 적합성과 조용함이 확인됨"],
        "is_partner": true,
        "provider_status": {
          "places": "ok",
          "weather": "ok",
          "openai": "ok"
        }
      }
    },
    {
      "rank": 2,
      "name": "카페 B",
      "address": "서울 강남구 ...",
      "rating": 4.4,
      "distance_meters": 510,
      "mood_tags": ["디저트 맛집", "분위기 좋음"],
      "reason": "리뷰에서 분위기와 디저트에 대한 긍정 의견이 많아 추천합니다.",
      "recommended_menu": null,
      "debug": {
        "total_score": 74.0,
        "score_breakdown": {
          "intent_match_score": 14.0,
          "distance_score": 20,
          "rating_score": 17,
          "review_count_score": 8,
          "weather_match_score": 15
        },
        "matched_tags": ["분위기 좋음"],
        "review_confidence": "medium",
        "evidence": ["Google Places 리뷰에서 분위기 관련 긍정 의견이 확인됨"],
        "is_partner": false,
        "provider_status": {
          "places": "ok",
          "weather": "ok",
          "openai": "ok"
        }
      }
    }
  ]
}
```

### Error Response

외부 API 실패나 필수 입력 누락은 다음 표준 JSON 형식으로 반환한다.

```json
{
  "error": {
    "status_code": 502,
    "provider": "google_places",
    "reason": "Google Places Text Search request failed",
    "retryable": true
  }
}
```

Swagger UI에서는 정상 응답뿐 아니라 400, 502, OpenAI fallback 적용 사례의 예시 응답을 확인할 수 있어야 한다.

---

## 9. 추천 로직 상세

## 9.1 거리 점수

```text
0~300m: 25점
301~700m: 20점
701~1000m: 15점
1001~1500m: 10점
1500m 초과: 5점
```

## 9.2 평점 점수

```text
4.7 이상: 20점
4.5 이상: 17점
4.3 이상: 14점
4.0 이상: 10점
4.0 미만: 5점
```

## 9.3 리뷰 수 점수

```text
500개 이상: 10점
100개 이상: 8점
50개 이상: 6점
10개 이상: 4점
10개 미만: 2점
```

## 9.4 사용자 의도 매칭 점수

리뷰 분석 태그와 사용자 요청 키워드가 일치하면 점수를 부여한다.

```text
정확히 일치: 30점
유사 의미: 20점
일부 관련: 10점
관련 없음: 0점
```

예:

```text
사용자 요청: 조용한 카페
리뷰 태그: 조용함, 작업하기 좋음
→ 높은 점수
```

리뷰 분석 신뢰도에 따라 사용자 의도 매칭 점수는 다음 multiplier를 적용한다.

```text
confidence = high: 1.0
confidence = medium: 0.7
confidence = low: 0.4
```

태그는 풍부하게 생성할 수 있지만, 단일 리뷰에서만 나온 약한 신호는 `confidence = low`로 처리하여 최종 점수에 과도하게 반영하지 않는다.

## 9.5 날씨 적합 점수

```text
비 오는 날 + 실내/아늑함/따뜻한 메뉴 태그: 15점
더운 날 + 시원한 메뉴/쾌적함 태그: 15점
추운 날 + 따뜻한 메뉴/조용한 분위기: 15점
일반 상황: 5~10점
```

## 9.6 가맹점 처리 정책

```text
- 가맹점 여부는 카페 추천 total_score에 더하지 않는다.
- 추천 결과가 내부 DB의 가맹점과 매칭될 때만 recommended_menu를 생성한다.
- 비가맹점이 추천 품질 기준에서 더 적합하면 상위 순위에 올 수 있다.
- 가맹점 카페가 추천되더라도 메뉴가 없거나 모든 메뉴가 품절이면 recommended_menu = null로 반환한다.
```

---

## 10. OpenAI 프롬프트 요구사항

## 10.1 사용자 요청 분석 프롬프트

```text
너는 카페 추천 서비스의 사용자 요청 분석 Agent다.

사용자 문장을 분석해서 아래 JSON 형식으로만 응답해라.
설명 문장은 절대 포함하지 마라.

필드:
- location_keyword: string or null
- purpose: work, rest, date, dessert, meeting, study, casual 중 하나
- mood_keywords: string[]
- preferred_features: string[]
- avoid_features: string[]
- weather_sensitive: boolean
- menu_preference:
  - temperature: hot, ice, both, null
  - taste: sweet, bitter, fresh, creamy, null
  - caffeine: high, low, none, null

사용자 문장:
{user_query}
```

---

## 10.2 리뷰 분석 프롬프트

```text
너는 카페 리뷰 분위기 분석 Agent다.

아래 카페 리뷰들을 분석해서 JSON으로만 응답해라.
각 리뷰는 서로 다른 사람의 의견이므로 리뷰 단위를 유지해서 판단해라.
단순히 모든 리뷰를 하나의 문장처럼 합치지 마라.

분석 기준:
- 반복적으로 등장하는 장점
- 반복적으로 등장하는 단점
- 카페 분위기
- 어떤 사용자에게 적합한지
- 신뢰도

응답 형식:
{
  "mood_tags": [],
  "positive_points": [],
  "negative_points": [],
  "best_for": [],
  "evidence": [],
  "confidence": "low | medium | high"
}

카페명:
{cafe_name}

평점:
{rating}

리뷰:
{reviews_json}
```

---

## 10.3 메뉴 추천 프롬프트

```text
너는 카페 메뉴 추천 Agent다.

아래 정보를 바탕으로 메뉴 하나를 추천해라.
반드시 menus 목록에 있는 메뉴 중에서만 골라라.
is_sold_out이 true인 메뉴는 절대 추천하지 마라.

응답은 JSON으로만 해라.

응답 형식:
{
  "name": "",
  "price": 0,
  "reason": ""
}

사용자 요청:
{user_query}

날씨:
{weather_json}

사용자 의도:
{intent_json}

메뉴 목록:
{menus_json}
```

---

## 10.4 최종 추천 이유 생성 프롬프트

```text
너는 카페 추천 결과 설명 Agent다.

아래 데이터를 바탕으로 사용자에게 보여줄 추천 이유를 한 문장으로 작성해라.
과장하지 말고, 제공된 데이터에 근거해서 설명해라.

사용자 요청:
{user_query}

카페 정보:
{cafe_json}

리뷰 분석:
{review_analysis_json}

날씨:
{weather_json}
```

---

## 11. 프로젝트 폴더 구조

```text
app/
├── main.py
├── core/
│   ├── config.py
│   ├── database.py
│   └── openai_client.py
│
├── api/
│   ├── cafe_router.py
│   ├── weather_router.py
│   └── recommend_router.py
│
├── agents/
│   ├── request_analysis_agent.py
│   ├── review_analysis_agent.py
│   ├── cafe_recommend_agent.py
│   └── menu_suggestion_agent.py
│
├── services/
│   ├── location_resolution_service.py
│   ├── place_service.py
│   ├── weather_service.py
│   ├── review_analysis_service.py
│   ├── cafe_recommend_service.py
│   └── menu_suggestion_service.py
│
├── repositories/
│   ├── cafe_repository.py
│   ├── menu_repository.py
│   └── review_analysis_cache_repository.py
│
├── models/
│   ├── cafe.py
│   ├── menu.py
│   └── review_analysis_cache.py
│
├── schemas/
│   ├── cafe_schema.py
│   ├── weather_schema.py
│   ├── recommend_schema.py
│   ├── menu_schema.py
│   └── error_schema.py
│
├── prompts/
│   ├── request_analysis_prompt.py
│   ├── review_analysis_prompt.py
│   ├── menu_recommend_prompt.py
│   └── final_reason_prompt.py
│
├── utils/
│   ├── distance.py
│   └── json_parser.py
│
└── seed/
    └── seed_data.py
```

---

## 12. 환경 변수

`.env` 파일을 사용한다.

```env
OPENAI_API_KEY=
GOOGLE_PLACES_API_KEY=
WEATHER_API_KEY=
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/ai_cafe
```

---

## 13. 구현 순서

아래 순서대로 구현한다.

```text
1. FastAPI 기본 프로젝트 생성
2. /health API 구현
3. DB 연결 설정
4. Cafe, Menu 모델 생성
5. review_analysis_cache 모델 생성
6. seed_data.py로 가맹점 카페 10개와 메뉴 데이터 저장
7. Google Places Text Search 및 주변 카페 검색 연동
8. OpenWeatherMap API 연동
9. OpenAI Client 구현
10. Request Analysis Agent 구현
11. Review Analysis Agent 구현
12. Cafe Recommendation Service 구현
13. Menu Suggestion Agent 구현
14. /recommend 통합 API 구현
15. Swagger 예시 응답과 디버그 필드 문서화
16. 실제 API 키 기반 통합 테스트
17. README 작성
```

---

## 14. Seed 데이터 요구사항

초기 DB에는 최소 10개의 가맹점 카페를 저장한다.

각 카페는 다음 값을 가진다.

```text
- name
- address
- latitude
- longitude
- is_partner = true
```

각 카페마다 최소 5개 이상의 메뉴를 저장한다.

메뉴 예시:

```text
- 아이스 아메리카노
- 따뜻한 아메리카노
- 카페라떼
- 바닐라라떼
- 초코라떼
- 자몽에이드
- 말차라떼
- 브라우니
- 치즈케이크
```

---

## 15. 예외 처리

다음 상황을 처리한다.

```text
1. Google Places API 호출 실패
→ 502 표준 오류 JSON 반환

2. Weather API 호출 실패
→ 502 표준 오류 JSON 반환

3. OpenAI API 호출 실패 또는 JSON 파싱 실패
→ JSON 복구 및 1회 재시도 후 규칙 기반 fallback 적용

4. 리뷰가 없는 카페
→ 리뷰 분석 생략, 평점/거리 기반 추천

5. DB에 메뉴가 없는 카페
→ recommended_menu = null

6. 품절 메뉴
→ 추천 대상에서 제외

7. 좌표가 누락된 요청
→ 400 Bad Request

8. location_keyword와 좌표가 충돌하는 요청
→ location_keyword를 우선하여 Google Places Text Search 기준 좌표 사용
```

### 표준 오류 응답 필드

```text
status_code: HTTP 상태 코드
provider: google_places, openweather, openai, database, validation 중 하나
reason: 사용자와 개발자가 이해할 수 있는 실패 사유
retryable: 같은 요청을 재시도할 가치가 있는지 여부
```

외부 API 원문 응답, API 키, 인증 헤더, 민감한 요청 파라미터는 로그와 오류 응답에 노출하지 않는다.

---

## 16. 최종 응답 정책

최종 응답은 반드시 JSON 형태로 반환한다.

추천 카페는 기본 3개 반환한다.

각 카페는 다음 정보를 포함한다.

```text
- rank
- name
- address
- rating
- distance_meters
- mood_tags
- reason
- recommended_menu
- debug.total_score
- debug.score_breakdown
- debug.matched_tags
- debug.review_confidence
- debug.evidence
- debug.is_partner
- debug.provider_status
```

메뉴 추천은 내부 DB에 등록된 가맹점일 때만 포함한다. 가맹점 여부는 추천 순위 산정에 사용하지 않는다.

추천 이유는 과장된 홍보 문구가 아니라 거리, 리뷰 태그, 날씨 중 실제로 사용된 핵심 근거를 자연스럽게 요약한다.

---

## 17. README에 작성할 프로젝트 설명

```text
이 프로젝트는 사용자의 자연어 요청, 현재 위치, 실시간 날씨, Google Places 리뷰 데이터를 기반으로 주변 카페를 추천하는 AI Agent API 서비스입니다.

Google Places API를 통해 주변 카페 정보를 수집하고, OpenAI API를 이용해 리뷰 분위기와 사용자 의도를 분석합니다. 이후 거리, 평점, 리뷰 태그, 날씨 적합도를 점수화하여 카페를 추천합니다.

또한 내부 DB에 메뉴가 등록된 가맹점 카페에 한해, 현재 날씨와 사용자 상황에 맞는 메뉴를 함께 추천합니다.

프론트엔드는 구현하지 않았으며, Swagger UI를 통해 API 테스트가 가능하도록 구성했습니다.
```

---

## 18. 구현 완료 기준

아래 조건을 모두 만족하면 MVP 완료로 본다.

```text
- Swagger UI 접속 가능
- /health 정상 동작
- /cafes/search 정상 동작
- /weather/current 정상 동작
- /recommend 정상 동작
- Google Places API 호출 가능
- Google Places Text Search로 텍스트 위치 해석 가능
- OpenWeatherMap API 호출 가능
- OpenAI API 호출 가능
- PostgreSQL 연결 및 테이블 생성 가능
- DB에 가맹점 카페와 메뉴 저장 가능
- place_id 기준 리뷰 분석 캐싱 가능
- 가맹점 카페는 메뉴 추천 포함
- 비가맹점 카페는 메뉴 추천 제외
- 가맹점 여부가 추천 순위 보너스로 사용되지 않음
- 최종 응답 JSON에 debug 점수, confidence, evidence, provider_status 포함
- 외부 API 실패 시 표준 오류 JSON 반환
- 실제 API 키 기반 통합 테스트 통과
```

---

## 19. 통합 테스트 시나리오

실제 API 키가 있는 환경에서 Google Places Text Search, 주변 카페 검색, OpenWeatherMap, OpenAI 호출까지 포함해 테스트한다.

```text
1. 텍스트 위치와 좌표가 충돌할 때 텍스트 위치 기준으로 추천되는지 확인
2. Google Places Text Search 실패 시 502 표준 오류 JSON 반환 확인
3. OpenWeatherMap 실패 시 502 표준 오류 JSON 반환 확인
4. OpenAI JSON 파싱 실패 시 1회 재시도 후 규칙 기반 fallback 적용 확인
5. 비가맹점 카페는 recommended_menu = null로 반환되는지 확인
6. 가맹점 카페는 순위 우대 없이 선택되었을 때만 메뉴 추천이 포함되는지 확인
7. 낮은 review_confidence가 사용자 의도 매칭 점수에 약하게 반영되는지 확인
8. Swagger UI에서 debug.score_breakdown, evidence, provider_status 확인


# 추가 구현 규칙

## 아키텍처 원칙

이 프로젝트는 현재 MVP 단계에서는 단일 워크플로우 기반으로 동작하지만,
향후 LangChain 및 LangGraph 기반 멀티 에이전트 구조로 확장할 예정입니다.

따라서 처음부터 다음 원칙을 반드시 지켜 구현합니다.

- 모든 Agent는 역할별 파일로 분리
- main.py에는 흐름 orchestration만 작성
- Agent 간 데이터 전달은 dict/json 기반 schema 사용
- 각 Agent는 독립 함수 형태로 구현
- 특정 Agent 내부에 다른 Agent 로직을 직접 작성하지 말 것
- OpenAI 호출 로직은 공통 client로 분리
- Prompt 문자열은 prompts 디렉토리로 분리
- FastAPI Router와 실제 비즈니스 로직을 분리
- 추천 점수 계산은 service 레이어에서 처리
- DB 접근은 repository 레이어에서만 수행

---

## 현재 단계 목표

현재는 LangChain/LangGraph를 사용하지 않는다.

우선 Python + FastAPI 기반 단일 실행 흐름으로 구현한다.

현재 흐름:

RequestAnalysisAgent
→ PlaceSearchService
→ WeatherService
→ ReviewAnalysisAgent
→ CafeRecommendationService
→ MenuSuggestionAgent

단, 각 단계는 이후 LangGraph Node로 쉽게 변환 가능하도록 독립성을 유지한다.

---

## 향후 확장 고려사항

향후 아래 구조로 확장 가능해야 한다.

- LangChain Runnable 적용
- LangGraph StateGraph 적용
- Agent 병렬 처리
- Review Analysis Cache 최적화
- 비동기 처리(async)
- MCP 기반 Tool 연결 가능성 고려

---

## 코드 스타일 규칙

- Pydantic Schema 적극 사용
- 함수별 입력/출력 타입 명시
- OpenAI 응답은 반드시 JSON schema 검증
- 예외 처리 누락 금지
- print 디버깅 대신 logging 사용
- API 실패 시 표준 error response 반환
- 하드코딩 최소화
- 환경 변수는 .env 사용
- Swagger 예시 응답 포함

---

## 금지 사항

- 모든 로직을 main.py에 작성 금지
- OpenAI Prompt 하드코딩 금지
- Agent 간 강결합 금지
- DB 로직과 Agent 로직 혼합 금지
- 하나의 거대한 recommend 함수 작성 금지
```
