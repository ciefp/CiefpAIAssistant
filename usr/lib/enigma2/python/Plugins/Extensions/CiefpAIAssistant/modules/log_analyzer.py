import os
import glob
import datetime
import re

LOG_DIRS = [
    "/home/root/logs",
    "/tmp",
    "/var/log",
]
CRASH_PATTERNS = [
    "/home/root/logs/*crash*.log",
    "/home/root/logs/enigma2_crash_*.log",
    "/home/root/logs/*enigma2*crash*.log",
    "/tmp/*crash*.log",
    "/tmp/enigma2_crash_*.log",
    "/tmp/*enigma2*crash*.log",
    "/var/log/*crash*.log",
    "/media/hdd/*crash*.log",
    "/media/usb/*crash*.log",
]
DEBUG_LOG_CANDIDATES = [
    "/home/root/logs/enigma2_debug.log",
    "/tmp/enigma2_debug.log",
    "/tmp/enigma2.log",
    "/home/root/logs/enigma2.log",
]

def _read_tail(path, max_lines=200):
    """Čita poslednjih max_lines linija fajla bez učitavanja celog u memoriju."""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            block = 4096
            data = b""
            while size > 0 and data.count(b"\n") <= max_lines:
                seek = max(0, size - block)
                f.seek(seek)
                data = f.read(size - seek) + data
                size = seek
        text = data.decode("utf-8", errors="ignore")
        lines = text.splitlines()
        return "\n".join(lines[-max_lines:])
    except Exception as e:
        return "Error reading " + path + ": " + str(e)


def _file_info(path):
    try:
        st = os.stat(path)
        size_kb = round(st.st_size / 1024.0, 1)
        mtime = datetime.datetime.fromtimestamp(st.st_mtime).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        return {
            "path": path,
            "size_kb": size_kb,
            "modified": mtime,
        }
    except Exception:
        return None

def find_crash_logs():
    found = {}
    for pattern in CRASH_PATTERNS:
        for path in glob.glob(pattern):
            if os.path.isfile(path):
                found[path] = os.path.getmtime(path)

    # fallback: pretraži /home/root/logs za sve .log fajlove sa "crash" u imenu
    if not found:
        for path in glob.glob("/home/root/logs/*.log"):
            if "crash" in os.path.basename(path).lower():
                found[path] = os.path.getmtime(path)

    sorted_paths = sorted(found.keys(), key=lambda p: found[p], reverse=True)
    return sorted_paths

def find_debug_log():
    """Vraća putanju do aktivnog debug loga ako postoji."""
    # 1) klasična imena
    for path in DEBUG_LOG_CANDIDATES:
        if os.path.isfile(path):
            return path

    # 2) OpenATV 8.x stil: <timestamp>-enigma2-debug.log
    for d in ("/home/root/logs", "/tmp", "/var/log"):
        if not os.path.isdir(d):
            continue
        try:
            candidates = glob.glob(os.path.join(d, "*enigma2*debug*.log"))
            candidates += glob.glob(os.path.join(d, "enigma2*.log"))
            if candidates:
                # najnoviji prvi
                candidates.sort(key=os.path.getmtime, reverse=True)
                return candidates[0]
        except Exception:
            continue
    return None

def read_latest_crash_log(max_lines=400):
    """Vraća ceo poslednji crash log (ili None)."""
    paths = find_crash_logs()
    if not paths:
        return None
    path = paths[0]
    try:
        with open(path, "r", errors="ignore") as f:
            lines = f.readlines()
        return "".join(lines[:max_lines])
    except Exception:
        return None
def extract_crash_info():
    paths = find_crash_logs()
    if not paths:
        return {"error": "No crash log found."}
    path = paths[0]
    try:
        with open(path, "r", errors="ignore") as f:
            content = f.read()
    except Exception as e:
        return {"error": "Cannot read crash log: " + str(e)}

    result = {
        "path": path,
        "header": {},
        "traceback": "",
        "file": None,
        "line": None,
        "error_type": None,
        "message": None,
    }

    for line in content.splitlines()[:25]:
        if "=" in line:
            k, v = line.split("=", 1)
            result["header"][k.strip()] = v.strip()

    # Uzmi poslednji Traceback blok (ako postoji)
    tb_matches = list(re.finditer(r"Traceback \(most recent call last\):.*?(?=\n\[ePyObject\]|\ndmesg|\Z)", content, re.DOTALL))
    tb_text = tb_matches[-1].group(0) if tb_matches else content

    tb_lines = []
    for line in tb_text.splitlines():
        if line.strip().startswith("[ePyObject]"):
            break
        tb_lines.append(line)
    result["traceback"] = "\n".join(tb_lines[-25:])

    files = re.findall(r'File "([^"]+)", line (\d+), in (\S+)', tb_text)
    if files:
        result["file"], result["line"], _ = files[-1]

    m = re.search(
        r"(AttributeError|ImportError|NameError|TypeError|KeyError|ValueError|"
        r"IndexError|ModuleNotFoundError|SyntaxError|RuntimeError|OSError|"
        r"IOError|ParseError|Exception):\s*(.*)",
        tb_text,
    )
    if m:
        result["error_type"] = m.group(1)
        result["message"] = m.group(2).strip()[:200]

    return result

def get_crash_summary(max_logs=3, max_lines=120):
    """Vraća formatiran pregled najnovijih crash logova."""
    paths = find_crash_logs()
    if not paths:
        return "No crash logs found."

    lines = []
    lines.append("=== Crash Logs (latest " + str(min(max_logs, len(paths))) + ") ===")
    lines.append("")

    for path in paths[:max_logs]:
        info = _file_info(path)
        lines.append("File: " + path)
        if info:
            lines.append(
                "Size: {0} KB   Modified: {1}".format(
                    info["size_kb"], info["modified"]
                )
            )
        lines.append("--- tail ---")
        lines.append(_read_tail(path, max_lines=max_lines))
        lines.append("")
        lines.append("=" * 60)
        lines.append("")
    return "\n".join(lines)


def get_debug_log_tail(max_lines=150):
    """Vraća poslednjih max_lines linija aktivnog debug loga."""
    path = find_debug_log()
    if not path:
        return "No debug log found."
    info = _file_info(path)
    header = ["File: " + path]
    if info:
        header.append(
            "Size: {0} KB   Modified: {1}".format(
                info["size_kb"], info["modified"]
            )
        )
    header.append("")
    return "\n".join(header) + "\n" + _read_tail(path, max_lines=max_lines)


def search_logs(keyword, max_lines=100):
    """Pretražuje debug log i crash logove za ključnu reč."""
    if not keyword:
        return "No keyword given."

    results = []
    targets = []
    dbg = find_debug_log()
    if dbg:
        targets.append(dbg)
    targets.extend(find_crash_logs()[:3])

    for path in targets:
        try:
            with open(path, "r", errors="ignore") as f:
                matched = []
                for line in f:
                    if keyword.lower() in line.lower():
                        matched.append(line.rstrip())
            if matched:
                results.append("File: " + path)
                results.append("\n".join(matched[-max_lines:]))
                results.append("")
        except Exception as e:
            results.append("Error reading " + path + ": " + str(e))

    if not results:
        return "No matches for: " + keyword
    return "\n".join(results)


def list_log_files():
    """Vraća listu svih log fajlova sa veličinom i datumom."""
    items = []
    seen = set()
    for d in LOG_DIRS:
        if not os.path.isdir(d):
            continue
        try:
            for name in os.listdir(d):
                if not (name.endswith(".log") or "crash" in name.lower()):
                    continue
                path = os.path.join(d, name)
                if path in seen or not os.path.isfile(path):
                    continue
                seen.add(path)
                info = _file_info(path)
                if info:
                    items.append(info)
        except Exception:
            continue
    items.sort(key=lambda x: x["modified"], reverse=True)
    if not items:
        return "No log files found."
    lines = ["=== Log Files ===", ""]
    for it in items:
        lines.append(
            "{0}  [{1} KB]  {2}".format(
                it["path"], it["size_kb"], it["modified"]
            )
        )
    return "\n".join(lines)


# --- Helper za tool calling ---

def get_log_summary():
    """Objedinjeni pregled: crash logovi + debug log tail."""
    parts = []
    parts.append("### Crash logs ###")
    parts.append(get_crash_summary())
    parts.append("")
    parts.append("### Debug log (last 100 lines) ###")
    parts.append(get_debug_log_tail(max_lines=100))
    return "\n".join(parts)