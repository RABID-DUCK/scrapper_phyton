import os
import asyncio
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/cars_db")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я помогу найти машину на Carsensor. Просто напиши, что ты ищешь (например: Toyota 2023)")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    
    db = SessionLocal()
    try:
        query = text("SELECT brand, model, year, price, url FROM cars WHERE model ILIKE :val OR brand ILIKE :val LIMIT 3")
        result = db.execute(query, {"val": f"%{user_text}%"}).fetchall()
        
        if not result:
            await update.message.reply_text("К сожалению, по твоему запросу ничего не найдено.")
            return

        response = "Вот что я нашел:\n\n"
        for car in result:
            response += f"🚗 {car.brand} {car.model}\n📅 Год: {car.year}\n💰 Цена: {car.price} 万円\n🔗 {car.url}\n\n"
        
        await update.message.reply_text(response)
    finally:
        db.close()

if __name__ == '__main__':
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    app = ApplicationBuilder().token(token).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    
    print("Бот запущен...")
    app.run_polling()