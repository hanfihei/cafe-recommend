"""
데이터베이스 레이어: Repository 패턴
"""

from sqlalchemy.orm import Session
from typing import Optional, List
from app.models import Cafe, Menu, ReviewAnalysisCache
from app.schemas import CafeSchema, MenuSchema


class CafeRepository:
    """카페 데이터 접근"""
    
    @staticmethod
    def get_by_place_id(db: Session, place_id: str) -> Optional[Cafe]:
        """place_id로 카페 조회"""
        return db.query(Cafe).filter(Cafe.place_id == place_id).first()
    
    @staticmethod
    def get_by_id(db: Session, cafe_id: int) -> Optional[Cafe]:
        """ID로 카페 조회"""
        return db.query(Cafe).filter(Cafe.id == cafe_id).first()
    
    @staticmethod
    def create(db: Session, cafe_data: dict) -> Cafe:
        """새 카페 생성"""
        db_cafe = Cafe(**cafe_data)
        db.add(db_cafe)
        db.commit()
        db.refresh(db_cafe)
        return db_cafe
    
    @staticmethod
    def update(db: Session, cafe_id: int, update_data: dict) -> Optional[Cafe]:
        """카페 정보 업데이트"""
        db_cafe = db.query(Cafe).filter(Cafe.id == cafe_id).first()
        if db_cafe:
            for key, value in update_data.items():
                setattr(db_cafe, key, value)
            db.commit()
            db.refresh(db_cafe)
        return db_cafe
    
    @staticmethod
    def get_partners() -> List[Cafe]:
        """가맹점 카페 목록 조회"""
        # 이 메서드는 db 세션이 필요함
        pass
    
    @staticmethod
    def get_or_create_by_place_id(db: Session, cafe_data: dict) -> Cafe:
        """place_id로 카페를 조회하거나 생성"""
        existing = CafeRepository.get_by_place_id(db, cafe_data["place_id"])
        if existing:
            return existing
        return CafeRepository.create(db, cafe_data)


class MenuRepository:
    """메뉴 데이터 접근"""
    
    @staticmethod
    def get_by_cafe_id(db: Session, cafe_id: int) -> List[Menu]:
        """카페의 메뉴 목록 조회"""
        return db.query(Menu).filter(Menu.cafe_id == cafe_id).filter(Menu.is_sold_out == False).all()
    
    @staticmethod
    def get_by_id(db: Session, menu_id: int) -> Optional[Menu]:
        """ID로 메뉴 조회"""
        return db.query(Menu).filter(Menu.id == menu_id).first()
    
    @staticmethod
    def create(db: Session, menu_data: dict) -> Menu:
        """새 메뉴 생성"""
        db_menu = Menu(**menu_data)
        db.add(db_menu)
        db.commit()
        db.refresh(db_menu)
        return db_menu
    
    @staticmethod
    def create_batch(db: Session, cafe_id: int, menus: List[dict]) -> List[Menu]:
        """일괄 메뉴 생성"""
        created_menus = []
        for menu_data in menus:
            menu_data["cafe_id"] = cafe_id
            db_menu = Menu(**menu_data)
            db.add(db_menu)
            created_menus.append(db_menu)
        db.commit()
        return created_menus


class ReviewAnalysisCacheRepository:
    """리뷰 분석 캐시 데이터 접근"""
    
    @staticmethod
    def get_by_place_id(db: Session, place_id: str) -> Optional[ReviewAnalysisCache]:
        """place_id로 캐시 조회"""
        return db.query(ReviewAnalysisCache).filter(ReviewAnalysisCache.place_id == place_id).first()
    
    @staticmethod
    def create(db: Session, cache_data: dict) -> ReviewAnalysisCache:
        """새 캐시 생성"""
        db_cache = ReviewAnalysisCache(**cache_data)
        db.add(db_cache)
        db.commit()
        db.refresh(db_cache)
        return db_cache
    
    @staticmethod
    def update(db: Session, place_id: str, update_data: dict) -> Optional[ReviewAnalysisCache]:
        """캐시 업데이트"""
        db_cache = db.query(ReviewAnalysisCache).filter(ReviewAnalysisCache.place_id == place_id).first()
        if db_cache:
            for key, value in update_data.items():
                setattr(db_cache, key, value)
            db.commit()
            db.refresh(db_cache)
        return db_cache
    
    @staticmethod
    def create_or_update(db: Session, place_id: str, cache_data: dict) -> ReviewAnalysisCache:
        """캐시 생성 또는 업데이트"""
        existing = ReviewAnalysisCacheRepository.get_by_place_id(db, place_id)
        if existing:
            return ReviewAnalysisCacheRepository.update(db, place_id, cache_data)
        else:
            cache_data["place_id"] = place_id
            return ReviewAnalysisCacheRepository.create(db, cache_data)
