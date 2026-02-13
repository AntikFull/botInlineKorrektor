import aiosqlite
import time
import json
from config import config

class DBService:
    def __init__(self, db_path=None):
        self.db_path = db_path or config.DATABASE_PATH

    async def init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            # Таблица пользователей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    is_premium INTEGER DEFAULT 0,
                    favorites TEXT, -- JSON список избранных стилей
                    daily_limit_reset INTEGER DEFAULT 0,
                    daily_usage INTEGER DEFAULT 0
                )
            """)
            # Таблица кастомных стилей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS custom_styles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    name TEXT,
                    prompt TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)
            # Таблица кэша ИИ
            await db.execute("""
                CREATE TABLE IF NOT EXISTS ai_cache (
                    cache_key TEXT PRIMARY KEY, -- hash(text + style)
                    result TEXT,
                    timestamp INTEGER
                )
            """)
            # Таблица статистики использования стилей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS style_usage (
                    user_id INTEGER,
                    style_id TEXT, -- e.g. 'style:business' or 'custom:1'
                    usage_count INTEGER DEFAULT 0,
                    PRIMARY KEY (user_id, style_id)
                )
            """)
            await db.commit()

    async def get_user(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
                return await cursor.fetchone()

    async def create_user(self, user_id, username):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO users (user_id, username, favorites) VALUES (?, ?, ?)",
                (user_id, username, json.dumps(["business", "friendly", "english"]))
            )
            await db.commit()

    async def check_limit(self, user_id, is_subscribed):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT daily_usage, daily_limit_reset, is_premium FROM users WHERE user_id = ?", (user_id,)) as cursor:
                user = await cursor.fetchone()
                
            if not user:
                return False, 0

            now = int(time.time())
            # Сброс лимита каждые 24 часа
            if now > user['daily_limit_reset']:
                await db.execute(
                    "UPDATE users SET daily_usage = 0, daily_limit_reset = ? WHERE user_id = ?",
                    (now + 86400, user_id)
                )
                await db.commit()
                daily_usage = 0
            else:
                daily_usage = user['daily_usage']

            limit = 100 if (is_subscribed or user['is_premium']) else 5
            
            if daily_usage < limit:
                # ВНИМАНИЕ: Здесь мы НЕ инкрементируем daily_usage, 
                # так как инкремент должен происходить только при РЕАЛЬНОМ запросе к ИИ 
                # в обработчике chosen_inline_result.
                return True, limit - daily_usage
            
            return False, 0

    async def increment_usage(self, user_id):
        """Инкремент ежедневного использования (при успешном запросе к ИИ)"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE users SET daily_usage = daily_usage + 1 WHERE user_id = ?", (user_id,))
            await db.commit()

    async def increment_style_usage(self, user_id, style_id):
        """Инкремент использования конкретного стиля для сортировки"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO style_usage (user_id, style_id, usage_count) 
                VALUES (?, ?, 1)
                ON CONFLICT(user_id, style_id) DO UPDATE SET usage_count = usage_count + 1
            """, (user_id, style_id))
            await db.commit()

    async def get_style_usage_stats(self, user_id):
        """Получение статистики использования стилей пользователем"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT style_id, usage_count FROM style_usage WHERE user_id = ?", (user_id,)) as cursor:
                rows = await cursor.fetchall()
                return {row[0]: row[1] for row in rows}

    async def get_ai_cache(self, cache_key):
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT result FROM ai_cache WHERE cache_key = ?", (cache_key,)) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else None

    async def set_ai_cache(self, cache_key, result):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR REPLACE INTO ai_cache (cache_key, result, timestamp) VALUES (?, ?, ?)",
                (cache_key, result, int(time.time()))
            )
            await db.commit()

    async def add_custom_style(self, user_id, name, prompt):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO custom_styles (user_id, name, prompt) VALUES (?, ?, ?)",
                (user_id, name, prompt)
            )
            await db.commit()

    async def get_custom_styles(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM custom_styles WHERE user_id = ?", (user_id,)) as cursor:
                return await cursor.fetchall()

    async def get_custom_style(self, style_id, user_id):
        """Получить один кастомный стиль по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM custom_styles WHERE id = ? AND user_id = ?", (style_id, user_id)) as cursor:
                return await cursor.fetchone()

    async def delete_custom_style(self, style_id, user_id):
        """Удалить кастомный стиль"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM custom_styles WHERE id = ? AND user_id = ?", (style_id, user_id))
            # Удаляем статистику использования этого стиля
            await db.execute("DELETE FROM style_usage WHERE style_id = ? AND user_id = ?", (f"custom:{style_id}", user_id))
            await db.commit()

    async def update_custom_style_name(self, style_id, user_id, new_name):
        """Обновить название кастомного стиля"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE custom_styles SET name = ? WHERE id = ? AND user_id = ?", (new_name, style_id, user_id))
            await db.commit()

    async def update_custom_style_prompt(self, style_id, user_id, new_prompt):
        """Обновить промпт кастомного стиля"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE custom_styles SET prompt = ? WHERE id = ? AND user_id = ?", (new_prompt, style_id, user_id))
            await db.commit()
