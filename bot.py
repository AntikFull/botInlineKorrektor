import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import config
from handlers import inline, private
from services.db_service import DBService
from services.ai_service import AIService

async def main():
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # Инициализация бота и диспетчера
    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher()

    # Инициализация сервисов
    db_service = DBService()
    await db_service.init_db()
    ai_service = AIService(db_service)

    # Регистрация роутеров
    dp.include_router(private.router)
    dp.include_router(inline.router)

    # Передача сервисов в обработчики через dependency injection
    dp["db_service"] = db_service
    dp["ai_service"] = ai_service
    dp["bot"] = bot

    # Запуск бота
    logging.info("Starting bot...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped")
