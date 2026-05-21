"""
FastAPI 메인 애플리케이션
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.database import init_db
from app.api import router

settings = get_settings()

# FastAPI 앱 초기화
app = FastAPI(
    title=settings.app_name,
    description="사용자 상황과 주변 카페 리뷰 분위기를 분석해 카페와 메뉴를 추천하는 AI Agent API",
    version="1.0.0",
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 포함
app.include_router(router, tags=["Recommendation"])

# 데이터베이스 초기화
@app.on_event("startup")
async def startup_event():
    """앱 시작 시 실행"""
    init_db()
    print("🚀 데이터베이스 초기화 완료")


@app.on_event("shutdown")
async def shutdown_event():
    """앱 종료 시 실행"""
    print("🛑 애플리케이션 종료")


@app.get("/")
async def root():
    """루트 엔드포인트"""
    return {
        "message": "Cafe & Menu Recommendation AI Agent API",
        "docs": "/docs",
        "redoc": "/redoc"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
