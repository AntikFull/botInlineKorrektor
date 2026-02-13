import os
from dotenv import load_dotenv

class Config:
    """
    Конфигурация с автоматической перезагрузкой при изменении .env.
    Проверяет дату модификации файла при каждом обращении к динамическим значениям.
    """
    def __init__(self):
        self._env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
        self._mtime = 0
        self._load()

    def _load(self):
        """Загрузить/перезагрузить значения из .env"""
        load_dotenv(self._env_path, override=True)
        try:
            self._mtime = os.path.getmtime(self._env_path)
        except OSError:
            self._mtime = 0

        # Статические (не меняются при hot-reload, нужен полный перезапуск)
        self._bot_token = os.getenv("BOT_TOKEN")
        self._database_path = os.getenv("DATABASE_PATH", "database.db")

        # Динамические (подхватываются на лету)
        self._pollinations_api_key = os.getenv("POLLINATIONS_API_KEY")
        self._pollinations_model = os.getenv("POLLINATIONS_MODEL", "openai")
        self._required_channels = [
            c.strip() for c in os.getenv("REQUIRED_CHANNELS", "").split(",") if c.strip()
        ]
        self._dev_channel_username = os.getenv("DEV_CHANNEL_USERNAME", "@eCubzBio")

    def _check_reload(self):
        """Проверяет, изменился ли .env, и перезагружает при необходимости"""
        try:
            current_mtime = os.path.getmtime(self._env_path)
            if current_mtime != self._mtime:
                old_model = self._pollinations_model
                old_channels = self._required_channels.copy()
                self._load()
                print(f"[CONFIG] .env перезагружен автоматически")
                if old_channels != self._required_channels:
                    print(f"[CONFIG] REQUIRED_CHANNELS: {old_channels} -> {self._required_channels}")
                if old_model != self._pollinations_model:
                    print(f"[CONFIG] POLLINATIONS_MODEL: {old_model} -> {self._pollinations_model}")
        except OSError:
            pass

    # --- Статические свойства (не триггерят перезагрузку) ---
    @property
    def BOT_TOKEN(self):
        return self._bot_token

    @property
    def DATABASE_PATH(self):
        return self._database_path

    # --- Динамические свойства (проверяют .env при каждом обращении) ---
    @property
    def POLLINATIONS_API_KEY(self):
        self._check_reload()
        return self._pollinations_api_key

    @property
    def POLLINATIONS_MODEL(self):
        self._check_reload()
        return self._pollinations_model

    @property
    def REQUIRED_CHANNELS(self):
        self._check_reload()
        return self._required_channels

    @property
    def DEV_CHANNEL_USERNAME(self):
        self._check_reload()
        return self._dev_channel_username


# Глобальный экземпляр конфигурации
config = Config()
