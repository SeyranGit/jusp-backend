import logging


# Secrets
SECRET_KEY = "..."


# Open router
OPEN_ROUTER_API_KEY = "..."
OPEN_ROUTER_BASE_URL = "https://openrouter.ai"


# Main server settings
SERVER_HOST = "localhost"
SERVER_PORT = 8080


# Database settings
DB_NAME = "db"
DB_USER = "postgres"
DB_PASSWORD = "pass"
DB_HOST = "localhost"
DB_PORT = 5432


# LLM model settings
LLM_DEFAULT_MODEL = "deepseek/deepseek-r1-0528:free"


# Logging settings
ROOT_LOGGER = "root"
API_V1_LOGGER = "api_v1"
INTEGRATIONS_LOGGER = "integrations"
BASE_LOG_PATH = "app/logs"
LOGFILE_SIZE = 25_000_000
LOG_BACKUP_COUNT = 10
LOGLEVEL = logging.DEBUG
LOGFORMAT = '[%(asctime)s][%(levelname)s] "%(message)s"'
LOGGING = {
  API_V1_LOGGER: [(f"{BASE_LOG_PATH}/api/v1/logs.log", True)],
  INTEGRATIONS_LOGGER: [(f"{BASE_LOG_PATH}/integrations/logs.log", True)],
  ROOT_LOGGER: [
    (f"{BASE_LOG_PATH}/root.log", True),
    (f"{BASE_LOG_PATH}/llm/logs.log", False)
  ]
}


# List of integration managers
INTEGRATION_MANAGERS = {
  "avito": "app.cm.AvitoChannelManager",
}


# Telegram bot
TELEGRAM_EXCEPTION_BOT_TOKEN = "..."
TELEGRAM_CHAT_ID = 0
TELEGRAM_CHAT_THREAD_ID = 0


# Email settings for verification
EMAIL = "...@gmail.com"
EMAIL_PASSWORD = "..."
EMAIL_VERIFICATION_MINUTES = 2
EMAIL_CODE_LENGTH = 6


# Auth settings
AUTH_DELAY = 5

ACCESS_TOKEN_EXP_DAYS = 730
ACCESS_TOKEN_EXP_MINUTES = 0
ACCESS_TOKEN_EXP_SECONDS = 0

REFRESH_TOKEN_EXP_DAYS = 730
REFRESH_TOKEN_EXP_MINUTES = 0
REFRESH_TOKEN_EXP_SECONDS = 0


# Defaults
DEFAULT_CONTEXT_SIZE = 50
DEFAULT_POLLING_INTERVAL = 1
DEFAULT_READ_DELAY = 0
DEFAULT_ANSWER_DELAY = 0


# Avito settings
AVITO_CLIENT_ID = "..."
AVITO_CLIENT_SECRET = "..."
AVITO_REDIRECT_URI = "https://.../api/v1/integrations/input/avito/callback"
AVITO_OAUTH_STATE_LIFE_TIME = 10
AVITO_OAUTH_STATE_DELAY = 0.5
AVITO_OAUTH_URL = "https://avito.ru/oauth?response_type=code&client_id={client_id}&state={state}&scope=messenger:read,messenger:write,user:read"
AVITO_MESSAGE_MAX_SIZE = 1000
AVITO_MESSAGE_SEP_SEARCH_AREA = 200
AVITO_API_CONTEXT_LIMIT = 100
AVITO_DEFAULT_CHAT_TYPES = ["u2u", "u2i"]


from typing import TypedDict
from typing import Literal


class PollerSettings(TypedDict):
  CONTEXT_SIZE: int
  POLLING_INTERVAL: int
  READ_DELAY: int
  ANSWER_DELAY: int
  CHAT_TYPES: list[Literal["u2u", "u2i"]]


class AvitoSettings(TypedDict):
  CLIENT_ID: str
  CLIENT_SECRET: str
  REDIRECT_URI: str
  OAUTH_STATE_LIFE_TIME: int
  POLLER: PollerSettings


AVITO: AvitoSettings  = {
  "CLIENT_ID": "...",
  "CLIENT_SECRET": "...",
  "REDIRECT_URI": "https://.../api/v1/integrations/input/avito/callback",
  "OAUTH_STATE_LIFE_TIME": 10,
  "POLLER": {
    "CONTEXT_SIZE": 50,
    "POLLING_INTERVAL": 1,
    "READ_DELAY": 0,
    "ANSWER_DELAY": 0,
    "CHAT_TYPES": ["u2u", "u2i"]
  }
}
