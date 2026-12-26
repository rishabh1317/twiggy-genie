from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import func, select

from backend.database import Base, engine, SessionLocal
from backend.models import Restaurant, Dish
from backend.data_loader import restaurants, dishes

def seed():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        restaurant_stmt = insert(Restaurant).values(restaurants)

        restaurant_stmt = restaurant_stmt.on_conflict_do_nothing(
            index_elements=["id"]
        )

        db.execute(restaurant_stmt)

        for i in range(0, len(dishes), 500):
            batch = dishes[i:i+500]

            dish_stmt = insert(Dish).values(batch)

            dish_stmt = dish_stmt.on_conflict_do_nothing(
                index_elements=["id"]
            )

            db.execute(dish_stmt)

        db.commit()

        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        print(f"Restaurants in database: {restaurant_count}")
        print(f"Dishes in database: {dish_count}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

if __name__ == "__main__":
    seed()
