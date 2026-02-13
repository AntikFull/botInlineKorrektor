import aiohttp
import hashlib
from config import config

class AIService:
    def __init__(self, db_service):
        self.api_url = "https://gen.pollinations.ai/v1/chat/completions" 
        self.db = db_service

    @property
    def api_key(self):
        """API-ключ перечитывается из .env при каждом запросе"""
        return config.POLLINATIONS_API_KEY

    @property
    def model(self):
        """Модель перечитывается из .env при каждом запросе"""
        return config.POLLINATIONS_MODEL

    def _generate_cache_key(self, text, style_name):
        return hashlib.md5(f"{text}:{style_name}".encode()).hexdigest()

    async def rephrase(self, text, base_prompt, style_key, user_id=None):
        cache_key = self._generate_cache_key(text, style_key)
        
        # Проверяем кэш
        cached = await self.db.get_ai_cache(cache_key)
        if cached:
            return cached

        # Формализованный ввод согласно рекомендациям
        user_content = f"style={style_key}\ntext={text}"
        
        headers = {
            "Content-Type": "application/json"
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": base_prompt},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.1 # Низкая вариативность для точности
        }

        async with aiohttp.ClientSession() as session:
            for attempt in range(2): # 2 попытки если бот начал "болтать"
                try:
                    async with session.post(self.api_url, headers=headers, json=payload, timeout=30) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            if 'choices' in data and len(data['choices']) > 0:
                                result = data['choices'][0]['message']['content'].strip()
                                
                                # Постобработка: очистка от частого "мусора"
                                result = self._clean_result(result)
                                
                                # Простая проверка на "болтовню"
                                forbidden_indicators = ["я думаю", "вот ваш текст", "готово", "перефразировано"]
                                if any(x in result.lower() for x in forbidden_indicators) and attempt == 0:
                                    print(f"DEBUG: Обнаружена болтовня, перегенерация... (Attempt {attempt})")
                                    # Усиливаем промпт для второй попытки
                                    payload["messages"].append({"role": "user", "content": "ОШИБКА: Ты нарушил правила. Верни ТОЛЬКО текст без лишних слов."})
                                    continue
                                
                                # Сохраняем в кэш только чистый результат
                                await self.db.set_ai_cache(cache_key, result)
                                return result
                            else:
                                return "Ошибка ИИ: Пустой ответ"
                        else:
                            error_text = await resp.text()
                            print(f"DEBUG AI Error: {resp.status} - {error_text[:200]}")
                            return f"Ошибка ИИ: {resp.status}"
                except Exception as e:
                    print(f"DEBUG AI Exception: {str(e)}")
                    return f"Ошибка запроса: {str(e)}"
        
        return "Ошибка: Не удалось получить чистый ответ."

    def _clean_result(self, text):
        """Очистка текста от кавычек и возможных заголовков"""
        text = text.strip()
        # Убираем окружающие кавычки если они есть
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1].strip()
        if text.startswith("'") and text.endswith("'"):
            text = text[1:-1].strip()
        # Убираем префиксы типа "text=" или "Результат:"
        prefixes = ["text=", "результат:", "перефразированный текст:", "output:"]
        for p in prefixes:
            if text.lower().startswith(p):
                text = text[len(p):].strip()
        return text
