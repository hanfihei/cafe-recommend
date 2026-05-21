"""
프로젝트 구조 및 실행 가이드

## 프로젝트 개요
카페와 메뉴를 추천하는 FastAPI 기반 AI Agent 서비스

## 시스템 요구사항
- Python 3.8+
- PostgreSQL 14+
- OpenAI API 키
- Google Places API 키
- OpenWeatherMap API 키

## 설치 및 실행

### 1. 환경 설정
\`\`\`bash
# .env 파일 생성
cp .env.example .env

# .env 파일에 API 키 입력
OPENAI_API_KEY=your_key
GOOGLE_PLACES_API_KEY=your_key
OPENWEATHER_API_KEY=your_key
DATABASE_URL=postgresql://user:password@localhost/cafe_recommend_ai
\`\`\`

### 2. 의존성 설치
\`\`\`bash
pip install -r requirements.txt
\`\`\`

### 3. 데이터베이스 생성
\`\`\`bash
# PostgreSQL에서 데이터베이스 생성
createdb cafe_recommend_ai
\`\`\`

### 4. 서버 실행
\`\`\`bash
python -m uvicorn app.main:app --reload
\`\`\`

서버는 http://localhost:8000에서 실행됩니다.
Swagger UI: http://localhost:8000/docs
ReDoc: http://localhost:8000/redoc

### 5. 샘플 데이터 로드 (선택사항)
\`\`\`bash
python app/seed/__init__.py
\`\`\`

## API 엔드포인트

### 헬스 체크
\`GET /health\`

### 통합 추천
\`POST /recommend\`
요청:
\`\`\`json
{
  "user_query": "강남역 근처에서 비 오는 날 혼자 작업하기 좋은 카페 추천해줘",
  "latitude": 37.4979,
  "longitude": 127.0276,
  "radius": 1500
}
\`\`\`

### 날씨 조회
\`GET /weather/current?latitude=37.4979&longitude=127.0276\`

### 카페만 추천
\`POST /recommend/cafes\`

### 메뉴 추천
\`POST /recommend/menu\`

## 프로젝트 구조

\`\`\`
app/
├── main.py                 # FastAPI 애플리케이션 진입점
├── core/
│   ├── config.py          # 환경 설정
│   ├── database.py        # DB 연결 및 세션
│   └── openai_client.py   # OpenAI 클라이언트
├── api/
│   └── __init__.py        # API 라우터 정의
├── agents/
│   └── __init__.py        # AI Agent 구현
├── services/
│   ├── external_api.py    # 외부 API 호출
│   └── business.py        # 비즈니스 로직
├── repositories/
│   └── __init__.py        # DB 레이어
├── models/
│   └── __init__.py        # SQLAlchemy 모델
├── schemas/
│   └── __init__.py        # Pydantic 스키마
├── prompts/
│   └── __init__.py        # OpenAI 프롬프트
├── utils/
│   └── __init__.py        # 유틸리티 함수
└── seed/
    └── __init__.py        # 샘플 데이터
\`\`\`

## 주요 기능

### 1. 사용자 요청 분석 (Request Analysis Agent)
- 자연어 쿼리를 구조화된 의도로 변환
- 위치 키워드 추출
- 선호도 및 분위기 키워드 추출

### 2. 위치 해석 (Location Resolution)
- Google Places Text Search로 위치 해석
- 좌표 충돌 시 텍스트 위치 우선

### 3. 카페 검색 (Google Places)
- 주변 카페 검색
- 상세 정보 및 리뷰 수집

### 4. 날씨 조회 (OpenWeatherMap)
- 현재 기온, 습도, 강수 여부 조회
- 날씨 기반 추천 메시지 생성

### 5. 리뷰 분석 (Review Analysis Agent)
- Google Places 리뷰 분석
- 분위기 태그 생성
- 신뢰도 판정
- 결과 캐싱 (place_id 기반)

### 6. 카페 추천 (Cafe Recommendation)
- 점수 계산 (거리, 평점, 리뷰 수, 의도 매칭, 날씨)
- 상위 10개 추천

### 7. 메뉴 추천 (Menu Suggestion)
- 가맹점 메뉴만 추천
- 날씨 및 상황 맥락 반영

## 점수 계산 알고리즘

### 거리 점수 (최대 25점)
- 0~300m: 25점
- 301~700m: 20점
- 701~1000m: 15점
- 1001~1500m: 10점
- 1500m 초과: 5점

### 평점 점수 (최대 20점)
- 4.7+: 20점
- 4.5~4.69: 17점
- 4.3~4.49: 14점
- 4.0~4.29: 10점
- <4.0: 5점

### 리뷰 수 점수 (최대 10점)
- 500+: 10점
- 100~499: 8점
- 50~99: 6점
- 10~49: 4점
- <10: 2점

### 사용자 의도 매칭 점수 (최대 30점)
신뢰도 multiplier 적용:
- high: 1.0x
- medium: 0.7x
- low: 0.4x

### 날씨 적합도 점수 (최대 15점)
- 비 오는 날 + 아늑한 분위기: 15점
- 더운 날 + 시원한 분위기: 15점
- 추운 날 + 따뜻한 분위기: 15점
- 일반 상황: 5~10점

## API 응답 형식

### 성공 응답 (200)
\`\`\`json
{
  "weather": {
    "weather": "rain",
    "temperature": 12,
    "humidity": 70,
    "is_raining": true
  },
  "recommended_cafes": [
    {
      "rank": 1,
      "name": "카페 A",
      "address": "서울 강남구 ...",
      "rating": 4.6,
      "distance_meters": 320,
      "mood_tags": ["조용함", "작업하기 좋음"],
      "reason": "조용하고 작업하기 좋은 조건과 잘 일치합니다.",
      "recommended_menu": {
        "name": "따뜻한 바닐라라떼",
        "price": 5500,
        "reason": "비가 오는 날씨에 적합합니다."
      },
      "debug": {
        "total_score": 86.0,
        "score_breakdown": {...},
        "matched_tags": ["조용함"],
        "review_confidence": "medium",
        "evidence": [...],
        "is_partner": true,
        "provider_status": {...}
      }
    }
  ]
}
\`\`\`

### 에러 응답 (400, 502, 500)
\`\`\`json
{
  "status_code": 502,
  "provider": "google_places",
  "reason": "Google Places API 요청 실패",
  "retryable": true
}
\`\`\`

## 트러블슈팅

### OpenAI API 에러
- API 키 확인
- 할당량 확인
- 네트워크 연결 확인

### Google Places API 에러
- API 키 활성화 확인
- Nearby Search, Place Details, Text Search 권한 확인
- 할당량 확인

### 데이터베이스 연결 오류
- PostgreSQL 서버 실행 확인
- 데이터베이스 생성 확인
- DATABASE_URL 확인

## 개발 가이드

### 새로운 Agent 추가
agents/__init__.py에 새 Agent 클래스 추가

### 새로운 API 엔드포인트 추가
api/__init__.py에 새 라우터 함수 추가

### 새로운 DB 모델 추가
models/__init__.py에 SQLAlchemy 모델 추가

## 라이센스
MIT

## 지원
문제가 있으면 이슈를 생성하세요.
\`\`\`
