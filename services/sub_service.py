from aiogram import Bot
from config import config

async def check_subscription(bot: Bot, user_id: int) -> bool:
    """
    Проверяет, подписан ли пользователь на обязательные каналы.
    Каналы перечитываются из .env при каждой проверке (hot-reload).
    """
    channels = config.REQUIRED_CHANNELS
    if not channels:
        return True

    for channel in channels:
        try:
            member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
            if member.status in ["left", "kicked"]:
                return False
        except Exception:
            # Если бот не в канале или канал не найден, считаем что проверка не пройдена
            return False
    return True
