from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Car
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db/cars_db")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def upsert_car(db, car_data):
    db_car = db.query(Car).filter(Car.url == car_data['url']).first()
    if db_car:
        if car_data['price'] > 0:
            for key, value in car_data.items():
                setattr(db_car, key, value)
    else:
        db_car = Car(**car_data)
        db.add(db_car)
    db.commit()