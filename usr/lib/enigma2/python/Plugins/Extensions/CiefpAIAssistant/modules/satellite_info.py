import os
import re
import xml.etree.ElementTree as ET

ENIGMA2_DIR = "/etc/enigma2"
SATELLITES_XML_PATHS = [
    "/etc/tuxbox/satellites.xml",
    "/etc/enigma2/satellites.xml",
]
LAMEDB_PATH = "/etc/enigma2/lamedb"

POLARIZATION = {"0": "H", "1": "V", "2": "L", "3": "R"}
FEC_INNER = {
    "0": "Auto", "1": "1/2", "2": "2/3", "3": "3/4",
    "4": "5/6", "5": "7/8", "6": "8/9", "7": "3/5",
    "8": "4/5", "9": "9/10",
}
SYSTEM = {"0": "DVB-S", "1": "DVB-S2", "2": "None"}
MODULATION = {
    "0": "Auto", "1": "QPSK", "2": "8PSK",
    "3": "QAM16", "4": "16APSK", "5": "32APSK", "6": "None",
}


# ---------- SATELLITES.XML ----------
def _find_satellites_xml():
    for p in SATELLITES_XML_PATHS:
        if os.path.exists(p):
            return p
    return None


def _parse_satellites_xml():
    """
    Vraća dict:
      {
        '19.2E': {
            'name': 'Astra 1KR/1L/1M/1N',
            'position': 192,
            'transponders': [
                {'frequency': 10832, 'polarization': 'H', 'symbol_rate': 22000,
                 'fec': '5/6', 'system': 'DVB-S2', 'modulation': '8PSK'},
                ...
            ]
        },
        ...
      }
    """
    path = _find_satellites_xml()
    if not path:
        return {}
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except Exception:
        return {}

    sats = {}
    for sat in root.findall("sat"):
        name = sat.get("name", "Unknown")
        pos_raw = sat.get("position", "0")
        try:
            pos_val = int(pos_raw)
        except Exception:
            continue
        if pos_val < 0:
            deg = abs(pos_val) / 10.0
            pos_str = f"{deg:.1f}W"
        elif pos_val > 1800:
            deg = (3600 - pos_val) / 10.0
            pos_str = f"{deg:.1f}W"
        else:
            deg = pos_val / 10.0
            pos_str = f"{deg:.1f}E"

        transponders = []
        for tr in sat.findall("transponder"):
            try:
                freq = int(tr.get("frequency", "0")) // 1000
                sr = int(tr.get("symbol_rate", "0")) // 1000
            except Exception:
                continue
            transponders.append({
                "frequency": freq,
                "polarization": POLARIZATION.get(tr.get("polarization", "0"), "?"),
                "symbol_rate": sr,
                "fec": FEC_INNER.get(tr.get("fec_inner", "0"), "?"),
                "system": SYSTEM.get(tr.get("system", "0"), "?"),
                "modulation": MODULATION.get(tr.get("modulation", "0"), "?"),
            })
        sats[pos_str] = {
            "name": name,
            "position": pos_val,
            "transponders": transponders,
        }
    return sats


# ---------- LAMEDB ----------
def _parse_lamedb():
    """
    Vraća:
      services: dict { 'sid:ns:tsid:onid': {name, type, provider} }
      transponders: dict { 'ns:tsid:freq': {freq, sr, pol, fec, sys, mod, services:[]} }
    """
    services = {}
    transponders = {}
    if not os.path.exists(LAMEDB_PATH):
        return services, transponders
    try:
        with open(LAMEDB_PATH, "r", errors="ignore") as f:
            content = f.read()
    except Exception:
        return services, transponders

    # transponderi
    tr_start = content.find("\ntransponders\n")
    sv_start = content.find("\nservices\n")
    if tr_start != -1:
        tr_end = content.find("\nend\n", tr_start)
        if tr_end != -1:
            block = content[tr_start + 13:tr_end]
            for line in block.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(":")
                if len(parts) >= 7:
                    # format: ns:tsid:onid:? :freq:sr:pol:fec:sys:mod:...
                    try:
                        ns = parts[0]
                        tsid = parts[1]
                        onid = parts[2]
                        # freq, sr, pol, fec, sys, mod su obično na pozicijama 4..9
                        freq = int(parts[4], 16) // 1000 if len(parts) > 4 else 0
                        sr = int(parts[5], 16) // 1000 if len(parts) > 5 else 0
                        pol = POLARIZATION.get(parts[6], "?") if len(parts) > 6 else "?"
                        fec = FEC_INNER.get(parts[7], "?") if len(parts) > 7 else "?"
                        sys = SYSTEM.get(parts[8], "?") if len(parts) > 8 else "?"
                        mod = MODULATION.get(parts[9], "?") if len(parts) > 9 else "?"
                        transponders[f"{ns}:{tsid}"] = {
                            "ns": ns,
                            "tsid": tsid,
                            "onid": onid,
                            "frequency": freq,
                            "symbol_rate": sr,
                            "polarization": pol,
                            "fec": fec,
                            "system": sys,
                            "modulation": mod,
                            "services": [],
                        }
                    except Exception:
                        continue

    # servisi
    if sv_start != -1:
        sv_end = content.find("\nend\n", sv_start)
        if sv_end != -1:
            block = content[sv_start + 10:sv_end]
            lines = block.splitlines()
            i = 0
            while i < len(lines):
                line = lines[i].strip()
                if line and ":" in line and not line.startswith(("p:", "c:")):
                    parts = line.split(":")
                    if len(parts) >= 5:
                        sid = parts[0]
                        ns = parts[1]
                        tsid = parts[2]
                        onid = parts[3]
                        srv_type = parts[4]
                        name = lines[i + 1].strip() if i + 1 < len(lines) else ""
                        provider = "Unknown"
                        if i + 2 < len(lines):
                            m = re.search(r"p:([^,]+)", lines[i + 2])
                            if m:
                                provider = m.group(1).strip()
                        if name and not name.startswith(("p:", "c:")):
                            key = f"{sid}:{ns}:{tsid}:{onid}"
                            services[key] = {
                                "name": name,
                                "type": "Radio" if srv_type in ("2", "a", "A") else "TV",
                                "provider": provider,
                            }
                            tr_key = f"{ns}:{tsid}"
                            if tr_key in transponders:
                                transponders[tr_key]["services"].append(name)
                i += 1

    return services, transponders


# ---------- ORBITAL POSITION ----------
def _sat_from_ns(ns_hex):
    try:
        raw = ns_hex.upper()
        ns = raw.zfill(8) if len(raw) > 4 else raw + "0000"
        ns_key = ns[:4]
        if ns_key.startswith("EEEE"):
            return "Terrestrial"
        if ns_key.startswith("FFFF"):
            return "Cable"
        ns_val = int(ns_key, 16)
        if ns_val < 0x708:
            return f"{ns_val / 10.0:.1f}E"
        return f"{(3600 - ns_val) / 10.0:.1f}W"
    except Exception:
        return None


def _normalize_satellite(s):
    if not s:
        return None
    s = s.strip().upper().replace("°", "").replace(" ", "")
    if s == "ACTIVE":
        return "active"
    if s in ("TERRESTRIAL", "CABLE", "UNKNOWN"):
        return s.capitalize()
    if s.endswith("E") or s.endswith("W"):
        try:
            num = float(s[:-1])
            return f"{num:.1f}{s[-1]}"
        except Exception:
            return s
    return s


# ---------- PUBLIC API ----------
def list_satellites():
    sats = _parse_satellites_xml()
    if not sats:
        return "No satellites found in satellites.xml."
    lines = ["=== Satellites ===", ""]
    for pos in sorted(sats.keys(), key=lambda x: float(x[:-1]) * (-1 if x.endswith("W") else 1)):
        info = sats[pos]
        lines.append(f"{pos} — {info['name']} ({len(info['transponders'])} transponders)")
    return "\n".join(lines)


def get_transponders(satellite):
    sats = _parse_satellites_xml()
    if not sats:
        return "No satellites.xml found."
    sat = _normalize_satellite(satellite)
    if sat == "active":
        # uzmi iz trenutnog kanala
        try:
            from .epg_search import _get_active_satellite
            sat = _get_active_satellite()
        except Exception:
            sat = None
    if not sat or sat not in sats:
        return "Satellite not found: " + str(satellite)
    info = sats[sat]
    lines = [f"=== Transponders: {sat} ({info['name']}) ===", ""]
    for tr in info["transponders"][:100]:
        lines.append(
            f"{tr['frequency']} MHz  {tr['polarization']}  "
            f"{tr['symbol_rate']} kS/s  FEC {tr['fec']}  "
            f"{tr['system']}  {tr['modulation']}"
        )
    return "\n".join(lines)


def get_services_for_satellite(satellite):
    sat = _normalize_satellite(satellite)
    if sat == "active":
        try:
            from .epg_search import _get_active_satellite
            sat = _get_active_satellite()
        except Exception:
            sat = None
    if not sat:
        return "No active satellite."
    services, transponders = _parse_lamedb()
    lines = [f"=== Services on {sat} ===", ""]
    count = 0
    for tr_key, tr in transponders.items():
        tr_sat = _sat_from_ns(tr["ns"])
        if tr_sat != sat:
            continue
        if not tr["services"]:
            continue
        lines.append(
            f"[{tr['frequency']} MHz {tr['polarization']} {tr['symbol_rate']} kS/s "
            f"FEC {tr['fec']} {tr['system']} {tr['modulation']}]"
        )
        for svc in tr["services"][:50]:
            lines.append("  " + svc)
            count += 1
        if count > 300:
            lines.append("... (truncated)")
            break
    if len(lines) == 2:
        return "No services found for " + sat
    return "\n".join(lines)


def find_service_by_name(name):
    services, transponders = _parse_lamedb()
    kw = (name or "").lower()
    results = []
    for key, svc in services.items():
        if kw and kw in (svc["name"] or "").lower():
            sid, ns, tsid, onid = key.split(":")
            tr_key = f"{ns}:{tsid}"
            tr = transponders.get(tr_key)
            if tr:
                results.append({
                    "name": svc["name"],
                    "type": svc["type"],
                    "provider": svc["provider"],
                    "satellite": _sat_from_ns(ns),
                    "frequency": tr["frequency"],
                    "polarization": tr["polarization"],
                    "symbol_rate": tr["symbol_rate"],
                    "fec": tr["fec"],
                    "system": tr["system"],
                    "modulation": tr["modulation"],
                })
    if not results:
        return "No service found: " + str(name)
    lines = [f"=== Service Search: {name} ===", ""]
    for r in results[:30]:
        lines.append(
            f"{r['name']}  ({r['provider']}, {r['type']})  "
            f"[{r['satellite']}]  "
            f"{r['frequency']} MHz {r['polarization']} {r['symbol_rate']} kS/s "
            f"FEC {r['fec']} {r['system']} {r['modulation']}"
        )
    return "\n".join(lines)


def format_satellite_info(satellite=None, service=None):
    if service:
        return find_service_by_name(service)
    if satellite:
        return get_transponders(satellite)
    return list_satellites()