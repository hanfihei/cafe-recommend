"""
카페, 메뉴, 리뷰 분석 캐시 SQLAlchemy 모델
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Cafe(Base):
    """카페 정보 테이블"""
    __tablename__ = "cafes"
    
    id = Column(Integer, primary_key=True, index=True)
    place_id = Column(String(255), unique=True, nullable=True, index=True)
    name = Column(String(255), nullable=False)
    address = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    rating = Column(Float, nullable=True)
    user_ratings_total = Column(Integer, nullable=True)
    is_partner = Column(Boolean, default=False)  # 가맹점 여부
    review_summary = Column(Text, nullable=True)
    mood_tags = Column(JSON, nullable=True)  # JSONB 대신 JSON 사용
    review_confidence = Column(String(20), nullable=True)
    review_analysis_cached_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # 관계
    menus = relationship("Menu", back_populates="cafe", cascade="all, delete-orphan")


class Menu(Base):
    """메뉴 정보 테이블"""
    __tablename__ = "menus"
    
    id = Column(Integer, primary_key=True, index=True)
    cafe_id = Column(Integer, ForeignKey("cafes.id"), nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Integer, nullable=True)
    category = Column(String(100), nullable=True)  # coffee, tea, ade, dessert
    temperature_type = Column(String(50), nullable=True)  # hot, ice, both, none
    tags = Column(JSON, nullable=True)
    is_sold_out = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    
    # 관계
    cafe = relationship("Cafe", back_populates="menus")


class ReviewAnalysisCache(Base):
    """리뷰 분석 결과 캐시 테이블"""
    __tablename__ = "review_analysis_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    place_id = Column(String(255), unique=True, nullable=False, index=True)
    mood_tags = Column(JSON, nullable=True)
    positive_points = Column(JSON, nullable=True)
    negative_points = Column(JSON, nullable=True)
    best_for = Column(JSON, nullable=True)
    evidence = Column(JSON, nullable=True)
    confidence = Column(String(20), nullable=True)
    raw_review_hash = Column(String(255), nullable=True)  # 리뷰 내용 변경 감지용
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
