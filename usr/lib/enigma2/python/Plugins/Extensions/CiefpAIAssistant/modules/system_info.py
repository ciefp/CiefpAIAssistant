import os
import platform
import subprocess


def _read_file(path, default=""):
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except Exception:
        return default


def _run(cmd):
    try:
        out = subprocess.check_output(
            cmd, shell=True, stderr=subprocess.DEVNULL
        )
        return out.decode("utf-8", errors="ignore").strip()
    except Exception:
        return ""


def get_enigma_version():
    # OpenATV / OpenPLi / OpenVision
    for path in (
        "/etc/image-version",
        "/etc/os-release",
        "/etc/issue",
    ):
        data = _read_file(path)
        if data:
            return data
    return "Unknown"


def get_kernel():
    return _read_file("/proc/version", "Unknown")


def get_uptime():
    raw = _read_file("/proc/uptime")
    if not raw:
        return "Unknown"
    try:
        seconds = float(raw.split()[0])
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{days}d {hours}h {minutes}m"
    except Exception:
        return "Unknown"


def get_memory():
    raw = _read_file("/proc/meminfo")
    if not raw:
        return "Unknown"
    info = {}
    for line in raw.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            info[k.strip()] = v.strip()
    total = info.get("MemTotal", "")
    free = info.get("MemFree", "")
    avail = info.get("MemAvailable", "")
    return {
        "total": total,
        "free": free,
        "available": avail,
    }


def get_disk():
    result = {}
    for mount in ("/", "/media/hdd", "/media/usb"):
        try:
            st = os.statvfs(mount)
            total = st.f_blocks * st.f_frsize
            free = st.f_bavail * st.f_frsize
            used = total - free
            result[mount] = {
                "total_gb": round(total / (1024 ** 3), 2),
                "used_gb": round(used / (1024 ** 3), 2),
                "free_gb": round(free / (1024 ** 3), 2),
            }
        except Exception:
            continue
    return result


def get_temperature():
    for path in (
        "/sys/class/thermal/thermal_zone0/temp",
        "/proc/stb/fp/temp_sensor_avs",
    ):
        raw = _read_file(path)
        if raw:
            try:
                val = int(raw)
                if val > 1000:
                    val = val / 1000.0
                return f"{val:.1f} °C"
            except Exception:
                pass
    return "Unknown"


def get_satellites_count():
    path = "/etc/enigma2/satellites.xml"
    if not os.path.exists(path):
        return 0
    try:
        with open(path, "r") as f:
            data = f.read()
        return data.count("<sat ")
    except Exception:
        return 0


def get_services_count():
    path = "/etc/enigma2/lamedb"
    if not os.path.exists(path):
        return 0
    try:
        with open(path, "r") as f:
            data = f.read()
        return data.count("\nS ")
    except Exception:
        return 0


def get_system_info():
    return {
        "enigma": get_enigma_version(),
        "kernel": get_kernel(),
        "uptime": get_uptime(),
        "memory": get_memory(),
        "disk": get_disk(),
        "temperature": get_temperature(),
        "satellites": get_satellites_count(),
        "services": get_services_count(),
    }


def format_system_info():
    info = get_system_info()
    lines = []
    lines.append("=== Enigma2 System Information ===")
    lines.append("")
    lines.append("Enigma2 / Image:")
    lines.append(info["enigma"])
    lines.append("")
    lines.append("Kernel:")
    lines.append(info["kernel"])
    lines.append("")
    lines.append("Uptime: " + info["uptime"])
    lines.append("")
    mem = info["memory"]
    if isinstance(mem, dict):
        lines.append("Memory:")
        lines.append("  Total: " + str(mem.get("total", "")))
        lines.append("  Free: " + str(mem.get("free", "")))
        lines.append("  Available: " + str(mem.get("available", "")))
    lines.append("")
    lines.append("Disk:")
    for mount, data in info["disk"].items():
        lines.append(
            f"  {mount}: {data['used_gb']} GB used / "
            f"{data['total_gb']} GB total "
            f"({data['free_gb']} GB free)"
        )
    lines.append("")
    lines.append("Temperature: " + info["temperature"])
    lines.append("Satellites: " + str(info["satellites"]))
    lines.append("Services: " + str(info["services"]))
    return "\n".join(lines)