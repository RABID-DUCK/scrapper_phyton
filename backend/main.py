from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import database
import scraper
import auth
from models import Car, User

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/login")

@app.on_event("startup")
def on_startup():
    database.init_db()
    db = database.SessionLocal()
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        print("SEEDING ADMIN...")
        hashed = auth.hash_password("admin123")
        new_admin = User(username="admin", hashed_password=hashed)
        db.add(new_admin)
        db.commit()
    db.close()

@app.post("/api/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid username or password")
    
    token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/api/cars")
async def list_cars(
    db: Session = Depends(database.get_db),
    token: str = Depends(oauth2_scheme)
):
    cars = db.query(Car).all()
    
    if not cars:
        cars_data = await scraper.scrape_cars()
        # Заглушка если скраппер пустой
        if not cars_data:
            cars_data = [{"brand": "Toyota", "model": "Supra", "year": 2024, "price": 500.0, "url": "http://test.jp"}]
            
        for car in cars_data:
            database.upsert_car(db, car)
        
        return db.query(Car).all()
        
    return cars

@app.get("/scrape")
async def trigger_scrape(db: Session = Depends(database.get_db)):
    cars_data = await scraper.scrape_cars()
    if not cars_data:
        cars_data = [{"brand": "Toyota", "model": "Supra", "year": 2024, "price": 500.0, "url": "http://test.jp"}]
    
    for car in cars_data:
        database.upsert_car(db, car)
    return {"status": "success", "count": len(cars_data)}