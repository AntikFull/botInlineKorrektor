from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.db_service import DBService
from services.sub_service import check_subscription
from config import config
from utils.prompts import STYLES_METADATA, SYSTEM_PROMPTS

router = Router()

# --- Toast Emoji ID (анимированные кастомные эмодзи в стиле TG) ---
EMOJI = {
    "shield":    "5253780051471642059",  # Щит со звёздочкой — встроенные стили
    "gear":      "5253952855185829086",  # Шестерёнки — кастом стили
    "clock":     "5255971360965930740",  # Часы — лимиты
    "plus":      "5256250435055920155",  # +1 — создать
    "back":      "5253911945622332753",  # Свайп-ответ — назад
    "edit":      "5253775593295588000",  # Переводчик/редактор — редактировать имя
    "quote":     "5256230583717079814",  # Цитата — редактировать промпт
    "trash":     "5255831443816327915",  # Корзина — удалить
    "check":     "5255813619702049821",  # Галочка — подтвердить
    "stop":      "5255772095958229697",  # Стоп — отмена
    "flag":      "5253830568876977751",  # Флажок — элемент стиля
    "lock":      "5253647062104287098",  # Замок — заблокировано
    "ok":        "5253617001628181935",  # Ок жест
    "copy":      "5256113064821926998",  # Копировать
    "link":      "5253490441826870592",  # Ссылка
}

# --- FSM Состояния ---
class StyleCreation(StatesGroup):
    waiting_for_name = State()
    waiting_for_prompt = State()

class StyleEditing(StatesGroup):
    waiting_for_new_name = State()
    waiting_for_new_prompt = State()

# --- Хелпер для создания кнопки с Toast Emoji ---
def btn(text: str, callback_data: str, emoji_key: str = None) -> InlineKeyboardButton:
    """Создаёт InlineKeyboardButton с опциональной кастомной иконкой Toast Emoji"""
    kwargs = {"text": text, "callback_data": callback_data}
    if emoji_key and emoji_key in EMOJI:
        kwargs["icon_custom_emoji_id"] = EMOJI[emoji_key]
    return InlineKeyboardButton(**kwargs)

# --- Хелпер для главного меню ---
def get_main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Встроенные стили", "builtin_styles", "shield")],
        [btn("Кастом стили", "settings", "gear")],
        [btn("Мои лимиты", "limits", "clock")]
    ])

# --- Хелпер для клавиатуры отмены ---
def get_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Отмена", "cancel_fsm", "stop")]
    ])

# --- /start ---
@router.message(CommandStart())
async def cmd_start(message: Message, db_service: DBService):
    user_id = message.from_user.id
    await db_service.create_user(user_id, message.from_user.username)
    
    text = (
        "👋 Привет! Я — **AI Context Master**.\n\n"
        "Я помогу тебе перефразировать текст в любой стиль прямо в любом чате!\n\n"
        "**Как пользоваться:**\n"
        "1. Введи `@ecubzKorBot` в поле ввода сообщения.\n"
        "2. Напиши свой текст.\n"
        "3. Выбери подходящий стиль из списка.\n\n"
        "📢 Канал разработчика: " + config.DEV_CHANNEL_USERNAME + "\n\n"
        "Используй кнопки ниже для настройки."
    )
    
    await message.answer(text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")

# ============================================================
# ВСТРОЕННЫЕ СТИЛИ (только просмотр)
# ============================================================
@router.callback_query(F.data == "builtin_styles")
async def show_builtin_styles(callback: CallbackQuery):
    text = "📋 **Встроенные стили**\n\n"
    text += "Эти стили доступны всем пользователям и не редактируются:\n\n"
    
    for style_id, meta in STYLES_METADATA.items():
        text += f"{meta['title']}\n_{meta['description']}_\n\n"
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Назад", "back_to_menu", "back")]
    ])
    
    await callback.message.answer(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()

# ============================================================
# СОЗДАНИЕ СТИЛЯ
# ============================================================
@router.callback_query(F.data == "create_style")
async def start_create_style(callback: CallbackQuery, state: FSMContext, bot, db_service: DBService):
    is_sub = await check_subscription(bot, callback.from_user.id)
    if not is_sub:
        await callback.message.answer(
            "❌ Создание своих стилей доступно только подписчикам!\n"
            "Подпишись на каналы, чтобы разблокировать."
        )
        await callback.answer()
        return

    # Проверяем лимит на количество стилей (макс. 3)
    custom_styles = await db_service.get_custom_styles(callback.from_user.id)
    if len(custom_styles) >= 3:
        await callback.message.answer(
            "❌ Достигнут лимит: **3 из 3** кастомных стилей.\n"
            "Удалите один из существующих, чтобы создать новый.",
            parse_mode="Markdown"
        )
        await callback.answer()
        return

    await callback.message.answer(
        "✏️ Введите название для нового стиля (например, «Йода» или «Шекспир»):",
        reply_markup=get_cancel_kb()
    )
    await state.set_state(StyleCreation.waiting_for_name)
    await callback.answer()

@router.message(StyleCreation.waiting_for_name)
async def process_style_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.answer(
        "📝 Теперь введите промпт — инструкцию для ИИ.\n\n"
        "Например: «Перефразируй текст как мудрый джедай Йода, меняя порядок слов»",
        reply_markup=get_cancel_kb()
    )
    await state.set_state(StyleCreation.waiting_for_prompt)

@router.message(StyleCreation.waiting_for_prompt)
async def process_style_prompt(message: Message, state: FSMContext, db_service: DBService):
    data = await state.get_data()
    await db_service.add_custom_style(message.from_user.id, data['name'], message.text.strip())
    await message.answer(
        f"✅ Стиль **«{data['name']}»** создан!\n"
        "Теперь он доступен в инлайн-режиме.",
        parse_mode="Markdown"
    )
    await state.clear()

# ============================================================
# ЛИМИТЫ
# ============================================================
@router.callback_query(F.data == "limits")
async def show_limits(callback: CallbackQuery, db_service: DBService, bot):
    user_id = callback.from_user.id
    is_sub = await check_subscription(bot, user_id)
    user = await db_service.get_user(user_id)
    
    limit = 100 if (is_sub or user['is_premium']) else 5
    remaining = max(0, limit - user['daily_usage'])
    
    status = "✅ Подписка активна" if is_sub else "❌ Нет подписки"
    
    await callback.message.answer(
        f"📊 **Ваши лимиты:**\n\n"
        f"Статус: {status}\n"
        f"Осталось сегодня: **{remaining}** из **{limit}**\n\n"
        "💎 Подпишитесь, чтобы получить 100 запросов/день!",
        parse_mode="Markdown"
    )
    await callback.answer()

# ============================================================
# КАСТОМ СТИЛИ — единая панель управления
# ============================================================
@router.callback_query(F.data == "settings")
async def show_custom_styles(callback: CallbackQuery, db_service: DBService, bot):
    user_id = callback.from_user.id
    is_sub = await check_subscription(bot, user_id)
    custom_styles = await db_service.get_custom_styles(user_id)
    
    count = len(custom_styles)
    
    # Формируем кнопки для каждого стиля с иконкой-флажком
    buttons = []
    for s in custom_styles:
        buttons.append([
            btn(f"{s['name']}", f"view_style:{s['id']}", "flag")
        ])
    
    # Кнопка создания (показываем всегда, лимит проверяется при нажатии)
    buttons.append([btn(f"Создать стиль ({count}/3)", "create_style", "plus")])
    buttons.append([btn("Назад", "back_to_menu", "back")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    if count == 0:
        text = (
            "✨ **Кастом стили**\n\n"
            "У вас пока нет своих стилей.\n"
            "Создайте первый — он появится в инлайн-меню!"
        )
    else:
        text = (
            f"✨ **Кастом стили** ({count}/3)\n\n"
            "Нажмите на стиль для редактирования или удаления:"
        )
    
    if not is_sub:
        text += "\n\n🔒 _Создание стилей доступно подписчикам._"
    
    await callback.message.answer(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()

# ============================================================
# ПРОСМОТР ОДНОГО СТИЛЯ (детали + кнопки управления)
# ============================================================
@router.callback_query(F.data.startswith("view_style:"))
async def view_style(callback: CallbackQuery, db_service: DBService):
    style_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id
    
    style = await db_service.get_custom_style(style_id, user_id)
    if not style:
        await callback.message.answer("❌ Стиль не найден.")
        await callback.answer()
        return

    # Обрезаем промпт до 100 символов для превью
    prompt_preview = style['prompt'][:100] + ("..." if len(style['prompt']) > 100 else "")
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("Имя", f"edit_name:{style_id}", "edit"),
            btn("Промпт", f"edit_prompt:{style_id}", "quote")
        ],
        [btn("Удалить", f"delete_style:{style_id}", "trash")],
        [btn("К списку", "settings", "back")]
    ])
    
    await callback.message.answer(
        f"✨ **{style['name']}**\n\n"
        f"📝 Промпт:\n`{prompt_preview}`",
        reply_markup=kb,
        parse_mode="Markdown"
    )
    await callback.answer()

# ============================================================
# УДАЛЕНИЕ СТИЛЯ
# ============================================================
@router.callback_query(F.data.startswith("delete_style:"))
async def confirm_delete_style(callback: CallbackQuery, db_service: DBService):
    style_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id
    
    style = await db_service.get_custom_style(style_id, user_id)
    if not style:
        await callback.message.answer("❌ Стиль не найден.")
        await callback.answer()
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("Да, удалить", f"confirm_delete:{style_id}", "check"),
            btn("Отмена", f"view_style:{style_id}", "stop")
        ]
    ])
    
    await callback.message.answer(
        f"🗑 Вы уверены, что хотите удалить стиль **«{style['name']}»**?\n"
        "Это действие нельзя отменить.",
        reply_markup=kb,
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("confirm_delete:"))
async def do_delete_style(callback: CallbackQuery, db_service: DBService):
    style_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id
    
    await db_service.delete_custom_style(style_id, user_id)
    
    await callback.message.answer("✅ Стиль удалён.")
    await callback.answer()

# ============================================================
# РЕДАКТИРОВАНИЕ ИМЕНИ
# ============================================================
@router.callback_query(F.data.startswith("edit_name:"))
async def start_edit_name(callback: CallbackQuery, state: FSMContext):
    style_id = int(callback.data.split(":")[1])
    await state.update_data(edit_style_id=style_id)
    await callback.message.answer("✏️ Введите новое название стиля:", reply_markup=get_cancel_kb())
    await state.set_state(StyleEditing.waiting_for_new_name)
    await callback.answer()

@router.message(StyleEditing.waiting_for_new_name)
async def process_new_name(message: Message, state: FSMContext, db_service: DBService):
    data = await state.get_data()
    style_id = data['edit_style_id']
    new_name = message.text.strip()
    
    await db_service.update_custom_style_name(style_id, message.from_user.id, new_name)
    await message.answer(f"✅ Название обновлено на **«{new_name}»**.", parse_mode="Markdown")
    await state.clear()

# ============================================================
# РЕДАКТИРОВАНИЕ ПРОМПТА
# ============================================================
@router.callback_query(F.data.startswith("edit_prompt:"))
async def start_edit_prompt(callback: CallbackQuery, state: FSMContext):
    style_id = int(callback.data.split(":")[1])
    await state.update_data(edit_style_id=style_id)
    await callback.message.answer("📝 Введите новый промпт (инструкцию для ИИ):", reply_markup=get_cancel_kb())
    await state.set_state(StyleEditing.waiting_for_new_prompt)
    await callback.answer()

@router.message(StyleEditing.waiting_for_new_prompt)
async def process_new_prompt(message: Message, state: FSMContext, db_service: DBService):
    data = await state.get_data()
    style_id = data['edit_style_id']
    new_prompt = message.text.strip()
    
    await db_service.update_custom_style_prompt(style_id, message.from_user.id, new_prompt)
    await message.answer("✅ Промпт обновлён.")
    await state.clear()

# ============================================================
# ОТМЕНА ВВОДА (сброс FSM)
# ============================================================
@router.callback_query(F.data == "cancel_fsm")
async def cancel_fsm(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("❌ Действие отменено.", reply_markup=get_main_menu_kb())
    await callback.answer()

# ============================================================
# НАЗАД В МЕНЮ
# ============================================================
@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery):
    await callback.message.answer("🏠 Главное меню:", reply_markup=get_main_menu_kb())
    await callback.answer()
