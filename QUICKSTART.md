"""
빠른 시작 가이드
"""

# 1. 환경 설정
## .env 파일 생성 및 API 키 입력
cp .env.example .env

# .env 파일 내용 예시:
# OPENAI_API_KEY=sk-...
# GOOGLE_PLACES_API_KEY=AIzaSy...
# OPENWEATHER_API_KEY=...
# DATABASE_URL=postgresql://user:password@localhost/cafe_recommend_ai


# 2. PostgreSQL 설정
## PostgreSQL 서버 실행 (또는 Docker 사용)
docker run --name postgres -e POSTGRES_PASSWORD=password -d -p 5432:5432 postgres:14

## 데이터베이스 생성
psql -U postgres -c "CREATE DATABASE cafe_recommend_ai;"


# 3. Python 환경 설정
## 가상 환경 생성
python -m venv venv

## 가상 환경 활성화 (Windows)
venv\Scripts\activate

## 가상 환경 활성화 (Linux/Mac)
source venv/bin/activate

## 의존성 설치
pip install -r requirements.txt


# 4. 서버 실행
python -m uvicorn app.main:app --reload

# 또는 포트 변경
python -m uvicorn app.main:app --reload --port 8001


# 5. Swagger UI에서 테스트
## 브라우저에서 다음 URL 접속:
http://localhost:8000/docs

## 테스트 요청 예시:
POST /recommend
{
  "user_query": "강남역 근처에서 비 오는 날 혼자 작업하기 좋은 카페 추천해줘",
  "latitude": 37.4979,
  "longitude": 127.0276,
  "radius": 1500
}


# 6. 샘플 데이터 로드 (선택사항)
python app/seed/__init__.py


# 트러블슈팅

## PostgreSQL 연결 실패
# - PostgreSQL 서버가 실행 중인지 확인
# - DATABASE_URL이 올바른지 확인
# - 방화벽 설정 확인

## OpenAI API 오류
# - API 키가 유효한지 확인
# - 할당량이 남아있는지 확인
# - 네트워크 연결 확인

## 포트 이미 사용 중
python -m uvicorn app.main:app --port 8001

## 모듈 import 오류
# - Python 경로가 올바른지 확인
# - 모든 __init__.py 파일이 존재하는지 확인
"""
