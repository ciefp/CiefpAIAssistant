import os

from .settings import DATA_DIR, config

DEFAULT_QUESTIONS_SR = [
    "Kakvo je vreme danas?",
    "Prognoza za sutra u Novom Sadu",
    "Koliko imam slobodnog prostora na disku?",
    "Koja je temperatura risivera?",
    "Koliki je uptime sistema?",
    "Koje su sistemske informacije risivera?",
    "Koliko memorije je trenutno slobodno?",
    "Koja je verzija OpenATV image-a?",
    "Koji je kernel verzija na risiveru?",
    "Zašto mi se Enigma2 restartovao?",
    "Pretraži logove za reč ciefp",
    "Prikaži poslednje linije debug loga",
    "Koje grupe i tematske bukete imam?",
    "Prikaži sve sportske kanale",
    "Prikaži sve filmske kanale",
    "Prikaži EPG za sport 23.5E",
    "Prikaži EPG za filmove 19.2E",
    "Prikaži EPG za sport 16.0E",
    "Kako da pretražim kanale na novom satelitu?",
    "Šta znače parametri frekvencija, polarizacija, SR i FEC?",
    "Kako da podesim DiSEqC prekidač?",
    "Zašto mi neki kanali ne rade na određenoj frekvenciji?",
    "Kako da uradim blind scan?",
    "Kako da dodam M3U listu u Enigma2?",
    "Zašto IPTV kanali seckaju ili ne rade?",
    "Kako da podesim EPG za IPTV kanale?",
    "Koji plugin je najbolji za IPTV?",
    "Kako da smanjim kašnjenje kod IPTV streamova?",
    "Koje fudbalske utakmice su danas na rasporedu?",
    "Koji su najpopularniji filmovi trenutno?",
    "Koje serije su trenutno popularne?",
    "Preporuči mi dobar film za večeras",
    "Preporuči mi dobru seriju za gledanje",
    "Koji su najpopularniji filmovi trenutno?",
    "Koji su najpopularniji novi filmovi trenutno?",
    "Koje serije su trenutno popularne?",
    "Šta se dešava u svetu danas?",
    "Najnovije sportske vesti",
]

DEFAULT_QUESTIONS_EN = [
    "What is the weather like today?",
    "Forecast for tomorrow in Novi Sad",
    "How much free disk space do I have?",
    "What is the receiver's temperature?",
    "What is the system uptime?",
    "What is the system information for the receiver?",
    "How much memory is currently free?",
    "What is the OpenATV image version?",
    "What is the kernel version on the receiver?",
    "Why did Enigma2 restart?",
    "Search logs for the word 'ciefp'",
    "Show the last lines of the debug log",
    "Which groups and thematic bouquets do I have?",
    "Show all sports channels",
    "Show all movie channels",
    "Show EPG for sports on 23.5E",
    "Show EPG for movies on 19.2E",
    "Show EPG for sports on 16.0E",
    "How do I scan for channels on a new satellite?",
    "What do the parameters frequency, polarization, SR, and FEC mean?",
    "How do I configure a DiSEqC switch?",
    "Why do some channels not work on a specific frequency?",
    "How do I perform a blind scan?",
    "How do I add an M3U playlist to Enigma2?",
    "Why are IPTV channels stuttering or not working?",
    "How do I set up the EPG for IPTV channels?",
    "Which plugin is best for IPTV?",
    "How do I reduce latency in IPTV streams?",
    "Which football matches are scheduled for today?",
    "What are the most popular movies right now?",
    "Which TV series are currently popular?",
    "Recommend a good movie for tonight", "Recommend a good series for me to watch",
    "What are the most popular movies right now?",
    "What are the most popular new movies right now?",
    "Which series are popular right now?",
    "What is happening in the world today?",
    "Latest sports news",
]

def ensure_question_files():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
    except Exception:
        return
    files = {
        "predefined_questions_sr.txt": DEFAULT_QUESTIONS_SR,
        "predefined_questions_en.txt": DEFAULT_QUESTIONS_EN,
    }
    for fn, questions in files.items():
        path = os.path.join(DATA_DIR, fn)
        if not os.path.exists(path):
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write("# CiefpAI Predefined Questions\n")
                    f.write("# One question per line. Lines starting with # are ignored.\n\n")
                    for q in questions:
                        f.write(q + "\n")
            except Exception:
                pass


def get_active_questions_file():
    ensure_question_files()
    fn = config.plugins.ciefpai.questions_file.value
    if not fn:
        fn = "predefined_questions_sr.txt"
    return os.path.join(DATA_DIR, fn)


def load_questions():
    path = get_active_questions_file()
    questions = []
    try:
        if not os.path.exists(path):
            return questions
        with open(path, "r", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                questions.append(line)
    except Exception:
        pass
    return questions


def list_question_files():
    ensure_question_files()
    result = []
    if os.path.isdir(DATA_DIR):
        for fn in sorted(os.listdir(DATA_DIR)):
            if fn.startswith("predefined_questions_") and fn.endswith(".txt"):
                lang = fn[len("predefined_questions_"):-4]
                result.append((fn, lang))
    return result


def refresh_questions_config():
    try:
        files = list_question_files()
        if not files:
            return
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
        for fn, lang in files:
            display = lang_names.get(lang, lang.upper())
            choices.append((fn, display))
        cfg = config.plugins.ciefpai.questions_file
        cfg.setChoices(choices)
        if cfg.value not in [c[0] for c in choices]:
            cfg.value = choices[0][0]
    except Exception:
        pass