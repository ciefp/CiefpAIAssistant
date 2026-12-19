import os
import json
import datetime

from .settings import DATA_DIR

CHATS_DIR = os.path.join(DATA_DIR, "chats")
INDEX_FILE = os.path.join(DATA_DIR, "history.json")


def _ensure_dirs():
    os.makedirs(CHATS_DIR, exist_ok=True)


def _now_id():
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def _now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _chat_path(chat_id):
    return os.path.join(CHATS_DIR, chat_id + ".json")


def load_index():
    """Vraća listu metapodataka o svim razgovorima (najnoviji prvi)."""
    try:
        if not os.path.exists(INDEX_FILE):
            return []
        with open(INDEX_FILE, "r") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return []
    except Exception:
        return []


def save_index(index):
    try:
        _ensure_dirs()
        with open(INDEX_FILE, "w") as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def load_chat(chat_id):
    """Vraća listu poruka za dati chat_id."""
    try:
        path = _chat_path(chat_id)
        if not os.path.exists(path):
            return []
        with open(path, "r") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data.get("messages", [])
        return data
    except Exception:
        return []


def save_chat(chat_id, messages):
    """Čuva poruke za dati chat_id i ažurira indeks."""
    try:
        _ensure_dirs()
        with open(_chat_path(chat_id), "w") as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)

        index = load_index()
        found = False
        title = ""
        for m in messages:
            if m.get("role") == "user":
                title = m.get("content", "")[:40]
                break
        for entry in index:
            if entry.get("id") == chat_id:
                entry["title"] = title
                entry["count"] = len(messages)
                entry["updated"] = _now_str()
                found = True
                break
        if not found:
            index.insert(0, {
                "id": chat_id,
                "title": title or "(empty)",
                "created": _now_str(),
                "updated": _now_str(),
                "count": len(messages),
            })
        save_index(index)
        enforce_limits()
        return True
    except Exception:
        return False

def new_session():
    """Pravi novi chat_id za novu sesiju."""
    return new_chat_id()

def new_chat_id():
    """Generiše novi jedinstveni ID razgovora."""
    base = _now_id()
    chat_id = base
    counter = 1
    while os.path.exists(_chat_path(chat_id)):
        chat_id = base + "_" + str(counter)
        counter += 1
    return chat_id


def delete_chat(chat_id):
    """Briše jedan razgovor i uklanja ga iz indeksa."""
    try:
        path = _chat_path(chat_id)
        if os.path.exists(path):
            os.remove(path)
        index = load_index()
        index = [e for e in index if e.get("id") != chat_id]
        save_index(index)
        return True
    except Exception:
        return False


def clear_all():
    """Briše sve razgovore i indeks."""
    try:
        index = load_index()
        for entry in index:
            path = _chat_path(entry.get("id", ""))
            if os.path.exists(path):
                os.remove(path)
        if os.path.exists(INDEX_FILE):
            os.remove(INDEX_FILE)
        return True
    except Exception:
        return False


def enforce_limits():
    """Briše najstarije razgovore ako ih ima više od dozvoljenog."""
    try:
        from .settings import config
        max_chats = config.plugins.ciefpai.max_saved_chats.value
    except Exception:
        max_chats = 20

    index = load_index()
    if len(index) <= max_chats:
        return

    to_delete = index[max_chats:]
    for entry in to_delete:
        chat_id = entry.get("id")
        if not chat_id:
            continue
        path = _chat_path(chat_id)
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception:
            pass

    index = index[:max_chats]
    save_index(index)