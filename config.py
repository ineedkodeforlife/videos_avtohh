"""Все настройки пайплайна в одном месте."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

# --- ключи (берутся из .env) ---
def _key(name: str) -> str | None:
    v = (os.getenv(name) or "").strip()
    return None if v in ("", "...") else v   # «...» — незаполненная заглушка из .env.example


GROQ_API_KEY = _key("GROQ_API_KEY")
ELEVEN_API_KEY = _key("ELEVENLABS_API_KEY")
ELEVEN_VOICE_ID = _key("ELEVENLABS_VOICE_ID")
ELEVEN_VOICE_ID_F = _key("ELEVENLABS_VOICE_ID_F")   # женский голос для ответов; нет — всё читает основной
YANDEX_API_KEY = _key("YANDEX_API_KEY")
TELEGRAM_BOT_TOKEN = _key("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = _key("TELEGRAM_CHAT_ID")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "")
if not REDDIT_USER_AGENT.isascii() or not REDDIT_USER_AGENT:   # HTTP-заголовок с кириллицей не отправится
    REDDIT_USER_AGENT = "script:reddit-stories:0.1 (by u/yourname)"

CACHE_DIR = ROOT / "cache"  # кеш RSS-лент: у Reddit лимит около запроса в минуту
CACHE_HOURS = 6

# --- LLM для адаптации (Groq) ---
# qwen на живых постах переводит заметно чище gpt-oss: без опечаток и выдуманных деталей, числа пишет словами
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
# у каждой модели свой дневной лимит токенов: кончился у первой — берём следующую
NVIDIA_API_KEY = _key("NVIDIA_API_KEY")
MODELS = {
    "groq": LLM_MODEL,
    "nemotron": "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "glm": os.getenv("GLM_MODEL", "z-ai/glm-5.3-flash"),
    "minimax": os.getenv("MINIMAX_MODEL", "minimaxai/minimax-m3.1-flash"),
}
VIDEO_MODEL = os.getenv("VIDEO_MODEL") or "duo"
LLM_MODELS = [MODELS["nemotron"], MODELS["groq"]] if VIDEO_MODEL == "duo" else [MODELS[VIDEO_MODEL]]
if VIDEO_MODEL == "groq" and LLM_MODEL != "openai/gpt-oss-20b":
    LLM_MODELS.append("openai/gpt-oss-20b")


def nvidia(model):
    return model.startswith(("z-ai/", "minimaxai/", "nvidia/"))


def api_key(model):
    return NVIDIA_API_KEY if nvidia(model) else GROQ_API_KEY


LLM_TEMPERATURE = 0.4       # выше — живее язык, но больше опечаток и выдумок
LLM_REASONING = "low"       # сколько модель gpt-oss «думает» перед ответом: low / medium / high
MIN_LLM_SCORE = 8           # обсуждения, которые сама модель оценила ниже, не берём

# --- озвучка ---
# Есть ключ и голос ElevenLabs в .env — озвучивает ElevenLabs, иначе бесплатный Edge TTS.
# голоса по полу: "m" читает вопрос и концовку, ответы — голос по полу автора комментария
EDGE_VOICES = {"m": "ru-RU-DmitryNeural", "f": "ru-RU-SvetlanaNeural"}
NARRATOR = "m"
EDGE_RATE = "+12%"
ELEVEN_MODEL = "eleven_multilingual_v2"
# Yandex SpeechKit (нужен YANDEX_API_KEY в .env): голос и амплуа для каждого пола.
# Список голосов и амплуа: aistudio.yandex.ru/docs/ru/speechkit/tts/voices
YANDEX_VOICES = {"m": ("alexander", "good"), "f": ("lera", "friendly")}
YANDEX_SPEED = 1.1
YANDEX_MAX_CHARS = 240      # запрос длиннее 250 символов Яндекс не принимает; каждый запрос стоит около 16 копеек
VOICE_SETTINGS = {
    "stability": 0.45,
    "similarity_boost": 0.8,
    "style": 0.25,
    "use_speaker_boost": True,
    "speed": 1.1,           # TikTok-нарратив обычно чуть быстрее обычной речи
}
# после озвучки: паузы диктора ужимаются, а вся дорожка немного ускоряется
MAX_PAUSE = 0.18            # паузы длиннее этого (в секундах) режутся до этого значения
SILENCE_DB = -35            # всё, что тише, считается паузой
SPEED = 1.08                # во сколько раз ускорить готовую озвучку (1 — не ускорять)

# --- звук ---
MUSIC_DIR = ROOT / "music"  # свои треки (mp3/wav/m4a/ogg): для ролика берётся случайный файл
# в music/ пусто — трек подбирается сам: случайный запрос, лицензия CC0, каталог Openverse; пустой список — без музыки
MUSIC_QUERIES = ["lofi loop", "chill lofi", "lofi beat", "chill beat", "lofi piano"]
MUSIC_SECONDS = (15, 300)   # мин. и макс. длина трека; короткий зацикливается
MUSIC_SKIP_WORDS = ["vocal", "voice", "speech", "fx", "sfx", "horror", "scary", "glitch", "noise",
                    "sad", "melanchol", "somber", "dark", "drama"]   # ролики лёгкие — грустное не берём
MUSIC_VOLUME = 0.10         # громкость музыки относительно голоса
POP_VOLUME = 0.5            # громкость щелчка при появлении комментария (0 — без щелчков)

# --- видео ---
W, H, FPS = 1080, 1920, 30
BACKGROUNDS_DIR = ROOT / "backgrounds"
# в backgrounds/ пусто и в .env есть PIXABAY_API_KEY — фон склеивается из клипов Pixabay по одному из запросов
PIXABAY_API_KEY = _key("PIXABAY_API_KEY")
# поиск Pixabay неточный, поэтому берутся только видео, у которых все слова запроса есть в тегах;
# эти запросы проверены: по ним много съёмок растекающейся краски и чернил
STOCK_QUERIES = ["ink in water", "liquid paint", "motion paint", "soap bubbles", "acrylic paint", "fluid art",
                 "ink drops", "bubbles macro", "oil bubbles", "smoke abstract", "abstract liquid"]
# клипы с этими тегами не берём: это съёмки людей, природы и быта, а не «залипательная» абстракция
STOCK_SKIP_TAGS = ["man", "woman", "people", "person", "girl", "boy", "child", "worker", "painter",
                   "house", "roof", "building", "city", "street", "nature", "forest", "river", "lake",
                   "beach", "winter", "snow", "landscape", "sky", "animal", "kitchen", "car"]
# недавно использованные клипы: пока есть свежие, эти в ролик не идут; файл хранится в репозитории
STOCK_USED_FILE = ROOT / 'out' / "stock_used.json"
STOCK_USED_KEEP = 600                # сколько последних клипов помнить (на ролик уходит около пяти)
STOCK_DIM = 0.78                     # яркость стокового фона (1 — как есть): на светлом фоне белые карточки теряются
STOCK_CLIP_SECONDS = 8               # сколько секунд брать от каждого клипа
STOCK_MAX_STRETCH = 1.8              # горизонтальные клипы обрезаются по центру и растягиваются; сильнее — уже мыльно
FONTS_DIR = ROOT / "fonts"
FONT_NAME = "DejaVu Sans"   # шрифт из папки fonts/
SUB_FONT_SIZE = 88
WORDS_PER_CHUNK = 4                  # сколько слов показывать одновременно
MAX_CHUNK_CHARS = 26                 # макс. длина фразы на экране (в две строки)
LINE_CHARS = 13                      # фраза длиннее — переносим на вторую строку
HIGHLIGHT = "&H0000E6FF&"            # цвет произносимого слова, формат ASS: &H00BBGGRR& (тут жёлтый)
# фон, когда в backgrounds/ нет видео: aurora / bokeh / warp / random
BACKGROUND_STYLE = "random"
MAX_SECONDS = 55                     # ролик строго не длиннее этого
MAX_WORDS = 155                      # сценарий длиннее — просим модель сократить (после обрезки пауз это около 50 с)
MIN_WORDS = 60                       # обсуждение короче — ролик выйдет секунд на пятнадцать, не берём
MAX_SPEEDUP = 1.3                    # во сколько раз можно ускорить озвучку, чтобы уложиться

TITLE_SECONDS = 3
OUT_DIR = ROOT / "out"
STATE = ROOT / "used.json"
CTA = os.getenv("PROFILE_CTA", "Другие разборы и бот для откликов — в профиле.")

# mixed = one sketch followed by one practical episode. classic keeps previous graphics.
SHOW_STYLE = os.getenv("SHOW_STYLE") or "mixed"
if SHOW_STYLE not in ("mixed", "sketch", "tips", "classic"):
    raise ValueError("SHOW_STYLE: mixed, sketch, tips, classic")
