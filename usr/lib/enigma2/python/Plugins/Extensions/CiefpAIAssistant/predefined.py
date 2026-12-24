import os

from .settings import DATA_DIR, config

DEFAULT_QUESTIONS_SR = [
    "Kakvo je vreme danas?",
    "Prognoza za sutra?",
    "Koliko imam slobodnog prostora na disku?",
    "Koja je temperatura risivera?",
    "Koliki je uptime sistema?",
    "Koje su sistemske informacije risivera?",
    "Koliko memorije je trenutno slobodno?",
    "Koja je verzija OpenATV image-a?",
    "Koji je kernel verzija na risiveru?",
    "Koje su informacije o geolokaciji?",
    "Koje frekvencije koristi Astra 19.2E?",
    "Koje frekvencije koristi Astra 23.5E?",
    "Koliko transpondera ima 23.5E?",
    "Koji kanali su na 16.0E?",
    "Koji kanali su na 23.5E?",
    "Zašto mi se Enigma2 restartovao?",
    "Pretraži logove za reč ciefp",
    "Prikaži poslednje linije debug loga",
    "Proveri zadnji enigma2_crash.log i prikaži grešku",
    "Pronađi fajl i pokušaj da nađeš rešenje",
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
    "Preporuči mi dobru sci-fi seriju za gledanje",
    "Koji su najpopularniji sci-fi filmovi trenutno?",
    "Koje sci-fi serije su trenutno popularne?",
    "Koje serije su trenutno popularne na Apple TV+?",
    "Koje serije su trenutno popularne na Netflix-u?",
    "Šta se dešava u svetu danas?",
    "Najnovije sportske vesti",
]

DEFAULT_QUESTIONS_EN = [
    "What is the weather like today?",
    "What is the forecast for tomorrow?",
    "How much free disk space do I have?",
    "What is the receiver's temperature?",
    "What is the system uptime?",
    "What is the system information for the receiver?",
    "How much memory is currently free?",
    "What version of the OpenATV image is installed?",
    "What is the kernel version on the receiver?",
    "What is the geolocation information?",
    "Which frequencies does Astra 19.2E use?",
    "Which frequencies does Astra 23.5E use?",
    "How many transponders does 23.5E have?",
    "Which channels are on 16.0E?",
    "Which channels are on 23.5E?",
    "Why did Enigma2 restart?",
    "Search the logs for the word \"ciefp\"",
    "Show the last lines of the debug log",
    "Check the latest enigma2_crash.log and display the error",
    "Find the file and try to find a solution",
    "Which groups and thematic bouquets do I have?",
    "Show all sports channels",
    "Show all movie channels",
    "Show the EPG for sports on 23.5E",
    "Show the EPG for movies on 19.2E",
    "Show the EPG for sports on 16.0E",
    "How do I scan for channels on a new satellite?",
    "What do the parameters frequency, polarization, SR, and FEC mean?",
    "How do I configure a DiSEqC switch?",
    "Why do some channels not work on a specific frequency?",
    "How do I perform a blind scan?",
    "How do I add an M3U playlist to Enigma2?",
    "Why do IPTV channels stutter or fail to work?",
    "How do I set up the EPG for IPTV channels?",
    "Which plugin is the best for IPTV?",
    "How can I reduce latency in IPTV streams?",
    "Which football matches are scheduled for today?",
    "What are the most popular movies right now?",
    "Which TV series are currently popular?",
    "Recommend a good movie for tonight",
    "Recommend a good TV series to watch",
    "Recommend a good sci-fi series to watch",
    "What are the most popular sci-fi movies right now?",
    "Which sci-fi series are currently popular?",
    "Which TV series are currently popular on Apple TV+?",
    "Which TV series are currently popular on Netflix?",
    "What is happening in the world today?",
    "Latest sports news",
]

DEFAULT_QUESTIONS_TR = [
    "Bugün hava nasıl?",
    "Yarın için hava tahmini nedir?",
    "Diskte ne kadar boş alanım var?",
    "Alıcının sıcaklığı kaç derece?",
    "Sistemin çalışma süresi ne kadar?",
    "Alıcının sistem bilgileri neler?",
    "Şu anda ne kadar boş bellek var?",
    "OpenATV imaj sürümü nedir?",
    "Alıcıdaki kernel sürümü nedir?",
    "Coğrafi konum bilgileri neler?",
    "Astra 19.2E hangi frekansları kullanıyor?",
    "Astra 23.5E hangi frekansları kullanıyor?",
    "23.5E'de kaç transponder var?",
    "16.0E'de hangi kanallar var?",
    "23.5E'de hangi kanallar var?",
    "Enigma2 neden yeniden başladı?",
    "Loglarda \"ciefp\" kelimesini ara",
    "Son debug log satırlarını göster",
    "Son enigma2_crash.log dosyasını kontrol et ve hatayı göster",
    "Dosyayı bul ve bir çözüm bulmaya çalış",
    "Hangi gruplar ve tematik buketler var?",
    "Tüm spor kanallarını göster",
    "Tüm film kanallarını göster",
    "23.5E'de spor için EPG göster",
    "19.2E'de filmler için EPG göster",
    "16.0E'de spor için EPG göster",
    "Yeni bir uyduda kanalları nasıl tararım?",
    "Frekans, polarizasyon, SR ve FEC parametreleri ne anlama gelir?",
    "DiSEqC anahtarını nasıl yapılandırırım?",
    "Bazı kanallar neden belirli bir frekansta çalışmıyor?",
    "Blind scan nasıl yapılır?",
    "Enigma2'ye M3U listesi nasıl eklenir?",
    "IPTV kanalları neden takılıyor veya çalışmıyor?",
    "IPTV kanalları için EPG nasıl ayarlanır?",
    "IPTV için en iyi plugin hangisi?",
    "IPTV akışlarında gecikmeyi nasıl azaltabilirim?",
    "Bugün hangi futbol maçları var?",
    "Şu anda en popüler filmler hangileri?",
    "Şu anda hangi diziler popüler?",
    "Bu akşam için iyi bir film öner",
    "İzlenecek iyi bir dizi öner",
    "İzlenecek iyi bir bilim kurgu dizisi öner",
    "Şu anda en popüler bilim kurgu filmleri hangileri?",
    "Şu anda hangi bilim kurgu dizileri popüler?",
    "Şu anda Apple TV+'da hangi diziler popüler?",
    "Şu anda Netflix'te hangi diziler popüler?",
    "Bugün dünyada neler oluyor?",
    "En son spor haberleri",
]


def ensure_question_files():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
    except Exception:
        return
    files = {
        "predefined_questions_sr.txt": DEFAULT_QUESTIONS_SR,
        "predefined_questions_en.txt": DEFAULT_QUESTIONS_EN,
        "predefined_questions_tr.txt": DEFAULT_QUESTIONS_TR,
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
            "tr": "Türkçe",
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