import os

from Components.config import (
    config,
    ConfigSubsection,
    ConfigText,
    ConfigYesNo,
    ConfigSelection,
    ConfigInteger
)

DATA_DIR = "/etc/enigma2/CiefpAiAssistant"
API_KEY_FILE = os.path.join(DATA_DIR, "groqapikey.txt")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")


def _available_question_files():
    """Skenira DATA_DIR za predefined_questions_*.txt fajlove."""
    choices = []
    lang_names = {
        "sr": "Srpski",
        "en": "English",
        "hr": "Hrvatski",
        "bs": "Bosanski",
        "de": "Deutsch",
        "fr": "Français",
        "es": "Español",
        "it": "Italiano",
        "ru": "Русский",
        "ar": "العربية",
    }
    if os.path.isdir(DATA_DIR):
        for fn in sorted(os.listdir(DATA_DIR)):
            if fn.startswith("predefined_questions_") and fn.endswith(".txt"):
                lang = fn[len("predefined_questions_"):-4]
                display = lang_names.get(lang, lang.upper())
                choices.append((fn, display))
    if not choices:
        choices = [("predefined_questions_sr.txt", "Srpski")]
    return choices


config.plugins.ciefpai = ConfigSubsection()

config.plugins.ciefpai.api_key = ConfigText(
    default="",
    fixed_size=False
)
config.plugins.ciefpai.model = ConfigSelection(
    default="openai/gpt-oss-120b",
    choices=[
        ("openai/gpt-oss-120b", "GPT OSS 120B"),
        ("qwen/qwen3.8-27b", "Qwen 3.8 27B"),
        ("openai/gpt-oss-20b", "GPT OSS 20B"),
        ("llama-3.1-8b-instant", "Llama 3.1 8B Instant"),
    ]
)

config.plugins.ciefpai.fallback_enabled = ConfigYesNo(
    default=True
)

config.plugins.ciefpai.fallback_model = ConfigSelection(
    default="qwen/qwen3.8-27b",
    choices=[
        ("qwen/qwen3.8-27b", "Qwen 3.8 27B"),
        ("openai/gpt-oss-20b", "GPT OSS 20B"),
        ("llama-3.1-8b-instant", "Llama 3.1 8B Instant"),
    ]
)

config.plugins.ciefpai.language = ConfigSelection(
    default="auto",
    choices=[
        ("auto", "Auto (detect from question)"),
        ("sr", "Srpski"),
        ("hr", "Hrvatski"),
        ("bs", "Bosanski"),
        ("en", "English"),
        ("de", "Deutsch"),
        ("tr", "Türkçe"),
    ]
)

config.plugins.ciefpai.history = ConfigYesNo(
    default=True
)

config.plugins.ciefpai.max_tokens = ConfigInteger(
    default=1024,
    limits=(128, 4096)
)

config.plugins.ciefpai.max_messages_per_chat = ConfigInteger(
    default=40,
    limits=(10, 200)
)

config.plugins.ciefpai.max_saved_chats = ConfigInteger(
    default=20,
    limits=(1, 100)
)

config.plugins.ciefpai.questions_file = ConfigSelection(
    default=_available_question_files()[0][0],
    choices=_available_question_files()
)

config.plugins.ciefpai.weather_location = ConfigText(
    default="Belgrade",
    fixed_size=False
)

config.plugins.ciefpai.weather_use_ip = ConfigYesNo(
    default=True
)