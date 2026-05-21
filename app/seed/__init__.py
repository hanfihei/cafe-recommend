"""
시드 데이터: 테스트용 카페 및 메뉴 샘플
"""

from sqlalchemy.orm import Session
from app.models import Cafe, Menu
from app.core.database import SessionLocal


def seed_sample_data():
    """
    샘플 카페 및 메뉴 데이터 추가
    """
    db = SessionLocal()
    
    try:
        # 가맹점 카페 샘플 데이터
        sample_cafes = [
            {
                "name": "브라운아일렛",
                "address": "서울 강남구 강남대로 12길 15",
                "latitude": 37.4979,
                "longitude": 127.0276,
                "rating": 4.6,
                "user_ratings_total": 342,
                "is_partner": True,
                "place_id": "ChIJN1blFLsB1RURF52e9BDrm9A",
                "mood_tags": ["조용함", "작업하기 좋음", "콘센트 많음"],
                "review_confidence": "high",
                "review_summary": "작업하기 좋은 조용한 카페",
            },
            {
                "name": "스타벅스 강남역점",
                "address": "서울 강남구 테헤란로 10",
                "latitude": 37.4980,
                "longitude": 127.0277,
                "rating": 4.2,
                "user_ratings_total": 512,
                "is_partner": True,
                "place_id": "ChIJN1blFLsB1RURF52e9BDrm9B",
                "mood_tags": ["붐비는", "밝음", "빠른 서빙"],
                "review_confidence": "medium",
                "review_summary": "위치가 좋고 사람이 많은 카페",
            },
            {
                "name": "카페 에스프레소",
                "address": "서울 강남구 논현로 10길 12",
                "latitude": 37.4985,
                "longitude": 127.0280,
                "rating": 4.8,
                "user_ratings_total": 203,
                "is_partner": False,
                "place_id": "ChIJN1blFLsB1RURF52e9BDrm9C",
                "mood_tags": ["고급스러움", "조용함", "커피 맛"],
                "review_confidence": "high",
                "review_summary": "고급스럽고 커피가 맛있는 카페",
            },
        ]
        
        for cafe_data in sample_cafes:
            existing = db.query(Cafe).filter(Cafe.place_id == cafe_data["place_id"]).first()
            if not existing:
                cafe = Cafe(**cafe_data)
                db.add(cafe)
                db.flush()
                
                # 가맹점인 경우 메뉴 추가
                if cafe.is_partner:
                    sample_menus = []
                    
                    if cafe.name == "브라운아일렛":
                        sample_menus = [
                            {"name": "따뜻한 바닐라라떼", "price": 5500, "category": "coffee", "temperature_type": "hot", "tags": ["달달함", "부드러움", "비오는날"]},
                            {"name": "아메리카노", "price": 4500, "category": "coffee", "temperature_type": "both", "tags": ["깔끔함", "카페인"]},
                            {"name": "초콜릿 무스", "price": 7500, "category": "dessert", "temperature_type": "none", "tags": ["달달함", "고소함"]},
                        ]
                    elif cafe.name == "스타벅스 강남역점":
                        sample_menus = [
                            {"name": "카푸치노", "price": 5500, "category": "coffee", "temperature_type": "hot", "tags": ["크리미함", "부드러움"]},
                            {"name": "아이스 아메리카노", "price": 4500, "category": "coffee", "temperature_type": "ice", "tags": ["깔끔함", "시원함"]},
                            {"name": "치즈케이크", "price": 8000, "category": "dessert", "temperature_type": "none", "tags": ["고소함", "달달함"]},
                            {"name": "녹차 프라페", "price": 6500, "category": "ade", "temperature_type": "ice", "tags": ["상큼함", "달달함"]},
                        ]
                    
                    for menu_data in sample_menus:
                        menu_data["cafe_id"] = cafe.id
                        menu = Menu(**menu_data)
                        db.add(menu)
        
        db.commit()
        print("✅ 샘플 데이터 추가 완료")
    
    except Exception as e:
        print(f"❌ 샘플 데이터 추가 실패: {e}")
        db.rollback()
    
    finally:
        db.close()


if __name__ == "__main__":
    seed_sample_data()
