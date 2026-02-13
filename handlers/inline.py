from aiogram import Router, F
from aiogram.types import InlineQuery, InlineQueryResultArticle, InputTextMessageContent, InlineKeyboardMarkup, InlineKeyboardButton, ChosenInlineResult
from services.ai_service import AIService
from services.db_service import DBService
from services.sub_service import check_subscription
from utils.prompts import SYSTEM_PROMPTS, STYLES_METADATA, BASE_PROMPT
import asyncio

router = Router()

def get_share_keyboard(bot_username):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Перефразировать своё ✍️", url=f"https://t.me/{bot_username}?start=rephrase")]
    ])

@router.inline_query()
async def handle_inline_query(inline_query: InlineQuery, db_service: DBService, bot):
    text = inline_query.query.strip()
    if not text:
        return

    user_id = inline_query.from_user.id
    
    # Резолвим пользователя (просто создаем если нет)
    user = await db_service.get_user(user_id)
    if not user:
        await db_service.create_user(user_id, inline_query.from_user.username)

    is_sub = await check_subscription(bot, user_id)
    
    # Получаем статистику использования для сортировки
    stats = await db_service.get_style_usage_stats(user_id)
    
    results = []
    
    # 1. Стандартные стили
    for style_id, meta in STYLES_METADATA.items():
        full_id = f"style:{style_id}"
        results.append({
            "usage": stats.get(full_id, 0),
            "article": InlineQueryResultArticle(
                id=full_id,
                title=meta['title'],
                description=f"Нажмите, чтобы перефразировать в {meta['title'].lower()}",
                input_message_content=InputTextMessageContent(
                    message_text=f"⏳ *Генерирую вариант ({meta['title']})...*",
                    parse_mode="Markdown"
                ),
                reply_markup=get_share_keyboard((await bot.get_me()).username)
            )
        })

    # 2. Кастомные стили (только для подписчиков)
    if is_sub:
        custom_styles = await db_service.get_custom_styles(user_id)
        for style in custom_styles:
            full_id = f"custom:{style['id']}"
            results.append({
                "usage": stats.get(full_id, 0),
                "article": InlineQueryResultArticle(
                    id=full_id,
                    title=f"✨ {style['name']}",
                    description="Ваш собственный стиль",
                    input_message_content=InputTextMessageContent(
                        message_text=f"⏳ *Генерирую вариант ({style['name']})...*",
                        parse_mode="Markdown"
                    ),
                    reply_markup=get_share_keyboard((await bot.get_me()).username)
                )
            })

    # Сортировка: сначала часто используемые (по убыванию), затем остальные
    results.sort(key=lambda x: x['usage'], reverse=True)
    
    final_articles = [r['article'] for r in results]
    await inline_query.answer(results=final_articles, cache_time=10, is_personal=True)

@router.chosen_inline_result()
async def handle_chosen_inline_result(chosen_result: ChosenInlineResult, ai_service: AIService, db_service: DBService, bot):
    user_id = chosen_result.from_user.id
    result_id = chosen_result.result_id
    query_text = chosen_result.query.strip()
    inline_message_id = chosen_result.inline_message_id

    if not inline_message_id or not query_text:
        return

    # Проверка подписки для определения лимитов
    is_sub = await check_subscription(bot, user_id)
    
    # Проверка лимитов перед запросом к ИИ
    allowed, remaining = await db_service.check_limit(user_id, is_sub)
    if not allowed:
        await bot.edit_message_text(
            inline_message_id=inline_message_id,
            text=f"❌ Ошибка: Дневной лимит исчерпан. Доступно завтра.\nПодпишитесь для увеличения лимита до 100!"
        )
        return

    style_value = ""
    if result_id.startswith("style:"):
        style_value = result_id.split(":")[1]
    elif result_id.startswith("custom:"):
        style_id = int(result_id.split(":")[1])
        custom_styles = await db_service.get_custom_styles(user_id)
        for s in custom_styles:
            if s['id'] == style_id:
                style_value = s['prompt'] # Для кастомных передаем сам промпт как инструкцию стиля
                break

    if not style_value:
        await bot.edit_message_text(inline_message_id=inline_message_id, text="❌ Ошибка: Стиль не найден.")
        return

    # Запрос к ИИ
    rephrased = await ai_service.rephrase(query_text, BASE_PROMPT, style_value, user_id)
    
    # Если генерация успешна (не содержит "Ошибка")
    if not rephrased.startswith("Ошибка"):
        # Инкрементируем статистику
        await db_service.increment_usage(user_id)
        await db_service.increment_style_usage(user_id, result_id)
    
    # Обновляем сообщение
    await bot.edit_message_text(
        inline_message_id=inline_message_id,
        text=rephrased,
        reply_markup=get_share_keyboard((await bot.get_me()).username)
    )
