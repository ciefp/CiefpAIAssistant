import os
import time
import datetime
import re

from enigma import eEPGCache, eServiceReference

ENIGMA2_DIR = "/etc/enigma2"
BOUQUETS_TV_FILE = "/etc/enigma2/bouquets.tv"

# Mapiranje satelita -> satelitski buketi
SATELLITE_BOUQUET_MAP = {
    '80.0E': ['userbouquet.ciefp_80e.tv'],
    '75.0E': ['userbouquet.ciefp_68e.tv'],
    '70.5E': ['userbouquet.ciefp_68e.tv'],
    '68.5E': ['userbouquet.ciefp_68e.tv'],
    '66.0E': ['userbouquet.ciefp_62e.tv'],
    '62.0E': ['userbouquet.ciefp_62e.tv'],
    '54.9E': ['userbouquet.ciefp_55e.tv'],
    '53.0E': ['userbouquet.ciefp_53e.tv'],
    '52.5E': ['userbouquet.ciefp_53e.tv'],
    '52.0E': ['userbouquet.ciefp_52e.tv', 'userbouquet.ciefp_52e_aref.tv'],
    '51.5E': ['userbouquet.ciefp_51e.tv'],
    '46.0E': ['userbouquet.ciefp_46e.tv'],
    '45.0E': ['userbouquet.ciefp_45e.tv', 'userbouquet.ciefp_45e_vivacom.tv'],
    '42.0E': [
        'userbouquet.ciefp_42e_turksat.tv',
        'userbouquet.ciefp_42e_digiturk.tv',
        'userbouquet.ciefp_42e_dsmart.tv',
        'userbouquet.ciefp_42e_tivibu.tv'
    ],
    '39.0E': [
        'userbouquet.ciefp_39e_hellas.tv',
        'userbouquet.ciefp_39e_hellas_sport.tv',
        'userbouquet.ciefp_39e_ert.tv',
        'userbouquet.ciefp_39e_polaris.tv',
        'userbouquet.ciefp_39e_dolce.tv',
        'userbouquet.ciefp_39e_a1bg.tv'
    ],
    '36.0E': ['userbouquet.ciefp_36e.tv'],
    '31.0E': ['userbouquet.ciefp_31e.tv'],
    '28.2E': [
        'userbouquet.ciefp_28e_astra.tv',
        'userbouquet.ciefp_28e_skyuk_icam.tv',
        'userbouquet.ciefp_28e_skyukmovie.tv',
        'userbouquet.ciefp_28e_skyukdocuments.tv',
        'userbouquet.ciefp_28e_skyuksports.tv',
        'userbouquet.ciefp_28e_skyukkids.tv',
        'userbouquet.ciefp_28e_skyukgeneral.tv'
    ],
    '26.0E': ['userbouquet.ciefp_26e_badr.tv', 'userbouquet.ciefp_26e_mbc.tv'],
    '23.5E': [
        'userbouquet.ciefp_23e_astra.tv',
        'userbouquet.ciefp_23e_skylinkgeneral.tv',
        'userbouquet.ciefp_23e_skylink.tv',
        'userbouquet.ciefp_23e_canaldigital.tv',
        'userbouquet.ciefp_23e_sport.tv',
        'userbouquet.ciefp_23e_telekomsrbija.tv'
    ],
    '21.5E': ['userbouquet.ciefp_21e_eutelsat.tv'],
    '19.2E': [
        'userbouquet.ciefp_19e_astra.tv',
        'userbouquet.ciefp_19e_movistarsport.tv',
        'userbouquet.ciefp_19e_movistarmovies.tv',
        'userbouquet.ciefp_19e_movistardocu.tv',
        'userbouquet.ciefp_19e_skyde_icam.tv',
        'userbouquet.ciefp_19e_skydemovies.tv',
        'userbouquet.ciefp_19e_skydedocu.tv',
        'userbouquet.ciefp_19e_skydesport.tv',
        'userbouquet.ciefp_19e_hdplus.tv',
        'userbouquet.ciefp_19e_ORF.tv',
        'userbouquet.ciefp_19e_fta.tv',
        'userbouquet.ciefp_19e_canaldigitaal.tv',
        'userbouquet.ciefp_19e_canalsat.tv'
    ],
    '16.1E': ['userbouquet.ciefp_16e_rtsh.tv'],
    '16.0E': [
        'userbouquet.ciefp_16e_eutelsat.tv',
        'userbouquet.ciefp_16e_oivzagreb.tv',
        'userbouquet.ciefp_16e_maxtv.tv',
        'userbouquet.ciefp_16e_pink.tv',
        'userbouquet.ciefp_16e_antiksat.tv',
        'userbouquet.ciefp_16e_sport.tv',
        'userbouquet.ciefp_16e_totaltv.tv',
        'userbouquet.ciefp_16e_vipnet.tv',
        'userbouquet.ciefp_16e_digitalbania.tv',
        'userbouquet.ciefp_16e_freesatromania.tv'
    ],
    '13.0E': [
        'userbouquet.ciefp_13e_hotbird.tv',
        'userbouquet.ciefp_13e_polandmovies.tv',
        'userbouquet.ciefp_13e_polanddocu.tv',
        'userbouquet.ciefp_13e_polandgeneral.tv',
        'userbouquet.ciefp_13e_polandsport.tv',
        'userbouquet.ciefp_13e_sfi.tv',
        'userbouquet.ciefp_13e_orangefrance.tv',
        'userbouquet.ciefp_13e_raimediaset.tv',
        'userbouquet.ciefp_13e_vivacom.tv',
        'userbouquet.ciefp_13e_skyitaliahd.tv',
        'userbouquet.ciefp_13e_skyitalia_icam.tv',
        'userbouquet.ciefp_13e_novagreece.tv'
    ],
    '10.0E': ['userbouquet.ciefp_10e_eutelsat.tv'],
    '9.0E': [
        'userbouquet.ciefp_9e_eutelsat.tv',
        'userbouquet.ciefp_9e_kabelkiosk.tv',
        'userbouquet.ciefp_9e_cosmote.tv',
        'userbouquet.ciefp_9e_afn.tv',
        'userbouquet.ciefp_9e_mediaset.tv',
        'userbouquet.ciefp_9e_persidera.tv'
    ],
    '7.0E': ['userbouquet.ciefp_7e_eutelsat.tv'],
    '4.8E': [
        'userbouquet.ciefp_5e_fta_powervu.tv',
        'userbouquet.ciefp_5e_ukraina.tv',
        'userbouquet.ciefp_5e_brt_t2mi.tv'
    ],
    '3.0E': ['userbouquet.ciefp_3e_eutelsat.tv'],
    '1.9E': ['userbouquet.ciefp_2e_bulgariasat1.tv', 'userbouquet.ciefp_2e_neosat.tv'],
    '0.8W': [
        'userbouquet.ciefp_08w_thor.tv',
        'userbouquet.ciefp_08w_sport.tv',
        'userbouquet.ciefp_08w_docu.tv',
        'userbouquet.ciefp_08w_music.tv',
        'userbouquet.ciefp_08w_allente_sve_den.tv',
        'userbouquet.ciefp_08w_allente_movie_music.tv',
        'userbouquet.ciefp_08w_directone_svk.tv',
        'userbouquet.ciefp_08w_directone_movies.tv',
        'userbouquet.ciefp_08w_focussat.tv',
        'userbouquet.ciefp_08w_focussat_movies.tv',
        'userbouquet.ciefp_08w_digitv.tv',
        'userbouquet.ciefp_08w_slovaktelekom.tv'
    ],
    '4.0W': ['userbouquet.ciefp_4w_amos.tv'],
    '5.0W': [
        'userbouquet.ciefp_5w_eutelsat.tv',
        'userbouquet.ciefp_5w_rai.tv',
        'userbouquet.ciefp_5w_france_multistream.tv',
        'userbouquet.ciefp_5w_francesat.tv',
    ],
    '7.0W': ['userbouquet.ciefp_7w.tv'],
    '14.0W': ['userbouquet.ciefp_14w.tv'],
    '22.0W': ['userbouquet.ciefp_15w.tv'],
    '24.5W': ['userbouquet.ciefp_15w.tv'],
    '30.0W': [
        'userbouquet.ciefp_30w_hispasat.tv',
        'userbouquet.ciefp_30w_hispasatsport.tv',
        'userbouquet.ciefp_30w_nos.tv',
        'userbouquet.ciefp_30w_meotv.tv',
        'userbouquet.ciefp_30w_abertis.tv'
    ],
    '34.5W': ['userbouquet.ciefp_35w.tv'],
}

# Tematski buketi (svi sateliti)
THEMATIC_BOUQUETS = {
    "sport": "userbouquet.buket_sport.tv",
    "movies": "userbouquet.buket_movie.tv",
    "kids": "userbouquet.buket_kids.tv",
    "docu": "userbouquet.buket_docu.tv",
    "music": "userbouquet.buket_music.tv",
    "uhd": "userbouquet.buket_uhd.tv",
    "adult": "userbouquet.buket_adult.tv",
    "multistream": "userbouquet.buket_multistream.tv",
    "emu": "userbouquet.buket_emu.tv",
    "exyu": "userbouquet.buket_exyu.tv",
}

# Žanrovski tokeni u nazivima buketa
GENRE_TOKENS = {
    "sport": ("sport",),
    "movies": ("movie",),
    "docu": ("docu",),
    "kids": ("kids",),
    "music": ("music",),
    "adult": ("adult",),
}

# Sat marker regex
SAT_MARKER_REGEX = r'#SERVICE \d+:\d+:[\w\d]+:.*::\| (.+?) \|::'
NUMERIC_SAT_REGEX = r'(\d+\.\d+[EW])'


# ---------- CURRENT SERVICE ----------
def _get_current_service():
    try:
        from Screens.InfoBar import InfoBar
        if InfoBar.instance:
            playing = InfoBar.instance.session.nav.getCurrentlyPlayingServiceReference()
            if playing:
                return playing
            sl = InfoBar.instance.servicelist
            if sl and hasattr(sl, "getCurrent") and callable(sl.getCurrent):
                return sl.getCurrent()
    except Exception:
        pass
    return None


def _get_active_satellite():
    ref = _get_current_service()
    if not ref:
        return None
    try:
        return _get_satellite_from_ref(ref.toString())
    except Exception:
        return None


# ---------- SATELLITE PARSING ----------
def _satellite_from_namespace(ns_hex):
    try:
        raw = ns_hex.upper()
        namespace = raw.zfill(8) if len(raw) > 4 else raw + "0000"
        ns_key = namespace[:4]
        if ns_key.startswith("EEEE"):
            return "Terrestrial"
        if ns_key.startswith("FFFF"):
            return "Cable"
        ns_val = int(ns_key, 16)
        if ns_val < 0x708:
            deg = ns_val / 10.0
            return f"{deg:.1f}E"
        deg = (3600 - ns_val) / 10.0
        return f"{deg:.1f}W"
    except Exception:
        return None


def _get_satellite_from_ref(raw_line):
    if not raw_line:
        return None
    s = raw_line.strip()
    if s.startswith("#SERVICE"):
        s = s[9:].strip()
    parts = s.split(":")
    if len(parts) < 7:
        return None
    return _satellite_from_namespace(parts[6])


def _normalize_satellite_name(s):
    if not s:
        return None
    s = s.strip().upper().replace("°", "").replace(" ", "")
    if s in ("TERRESTRIAL", "CABLE", "UNKNOWN"):
        return s.capitalize()
    if s.endswith("E") or s.endswith("W"):
        try:
            num = float(s[:-1])
            return f"{num:.1f}{s[-1]}"
        except Exception:
            return s
    return s


# ---------- MARKER / GROUP PARSING ----------
def _clean_group_name(desc):
    if not desc:
        return None
    s = desc.strip()
    s = re.sub(r'^[:\|\s]+', '', s)
    s = re.sub(r'[:\|\s]+$', '', s)
    return s.strip() or None


def _is_marker_line(line):
    if not line or not line.startswith("#SERVICE"):
        return False
    s = line[9:].strip()
    parts = s.split(":")
    return len(parts) >= 2 and parts[1] == "64"


def _detect_group_from_marker(desc):
    if not desc:
        return None, None
    name = _clean_group_name(desc)
    if not name:
        return None, None
    n = name.lower()
    genre = None
    if any(k in n for k in ("sport", "arena sport", "eurosport", "sport klub", "nova sport")):
        genre = "sport"
    elif any(k in n for k in ("movie", "film", "cinema")):
        genre = "movies"
    elif any(k in n for k in ("series", "serije", "serial")):
        genre = "series"
    elif any(k in n for k in ("kids", "deciji", "dečiji", "children")):
        genre = "kids"
    elif any(k in n for k in ("music", "muzika", "muzike")):
        genre = "music"
    elif any(k in n for k in ("docu", "dokument")):
        genre = "docu"
    elif "xxx" in n or "adult" in n:
        genre = "adult"
    elif any(k in n for k in ("news", "info", "vesti")):
        genre = "news"
    return name, genre


# ---------- EVENT HELPERS ----------
def _event_to_dict(event):
    if not event:
        return None
    try:
        return {
            "begin": int(event.getBeginTime()),
            "duration": int(event.getDuration()),
            "name": event.getEventName() or "",
            "short": event.getShortDescription() or "",
            "ext": event.getExtendedDescription() or "",
        }
    except Exception:
        return None


def _fmt_time(ts):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(int(ts)))
    except Exception:
        return str(ts)


def _clean_group_for_display(g):
    if not g:
        return ""
    g = re.sub(r'[•\|\:\s]+', ' ', g).strip()
    return g


def _format_one_event(r):
    try:
        start_dt = time.localtime(int(r["start"]))
        end_dt = time.localtime(int(r["end"]))
    except Exception:
        return "Invalid event time\n"

    date_str = time.strftime("%d.%m.%Y", start_dt)
    start_str = time.strftime("%H:%M", start_dt)
    end_str = time.strftime("%H:%M", end_dt)
    if time.strftime("%d.%m.%Y", start_dt) != time.strftime("%d.%m.%Y", end_dt):
        end_display = time.strftime("%d.%m.%Y %H:%M", end_dt)
    else:
        end_display = end_str

    service = r.get("service", "Unknown channel")
    sat = r.get("satellite", "")
    bouquet = r.get("bouquet", "")
    sat_suffix = f" [{sat}]" if sat else ""
    bouquet_suffix = f" ({bouquet})" if bouquet else ""

    title = r.get("title", "(no title)")
    desc = (r.get("description") or "").strip()

    line1 = "{0}  |  {1} - {2}  |  {3}{4}{5}".format(
        date_str, start_str, end_display, service, sat_suffix, bouquet_suffix
    )
    if len(desc) > 160:
        cut = desc[:160].rfind(". ")
        if cut > 80:
            desc = desc[:cut + 1] + " ..."
        else:
            desc = desc[:160] + " ..."
    line2 = (title + " — " + desc) if desc else title
    return line1 + "\n" + line2 + "\n"


# ---------- LAMEDB PARSING ----------
def parse_lamedb_simple():
    path = "/etc/enigma2/lamedb"
    services = {}
    if not os.path.exists(path):
        return services
    try:
        with open(path, "r", errors="ignore") as f:
            content = f.read()
        s = content.find("\nservices\n")
        e = content.find("\nend\n", s)
        if s == -1 or e == -1:
            return services
        lines = content[s + 10:e].splitlines()
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line and ":" in line and not line.startswith(("p:", "c:")):
                parts = line.split(":")
                if len(parts) >= 5:
                    sid = parts[0]
                    satfreq = parts[1].lower()
                    tsid = parts[2]
                    onid = parts[3]
                    key1 = f"{sid}:{satfreq}:{tsid}:{onid}"
                    key2 = f"{sid.lstrip('0') or '0'}:{satfreq}:{tsid.lstrip('0') or '0'}:{onid.lstrip('0') or '0'}"
                    name = lines[i + 1].strip() if i + 1 < len(lines) else ""
                    if name and not name.startswith(("p:", "c:")):
                        services[key1] = name
                        services[key2] = name
                    i += 2
                    continue
            i += 1
    except Exception:
        pass
    return services


# ---------- BOUQUET PARSING ----------
def _read_bouquet_name(bouquet_file):
    path = os.path.join(ENIGMA2_DIR, bouquet_file)
    if not os.path.exists(path):
        return bouquet_file
    try:
        with open(path, "r", errors="ignore") as f:
            first = f.readline().strip()
        if first.startswith("#NAME"):
            return first.replace("#NAME", "", 1).strip()
    except Exception:
        pass
    return bouquet_file


def load_bouquet_channels_with_groups(bouquet_file, lamedb_services):
    path = bouquet_file if os.path.isabs(bouquet_file) else os.path.join(ENIGMA2_DIR, bouquet_file)
    if not os.path.exists(path):
        return []
    bouquet_display = _read_bouquet_name(bouquet_file)
    channels = []
    current_group_name = None
    current_genre = None
    current_marker_sat = None

    try:
        with open(path, "r", errors="ignore") as f:
            lines = f.readlines()
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line or line.startswith("#NAME"):
                i += 1
                continue

            if _is_marker_line(line):
                desc = None
                if i + 1 < len(lines) and lines[i + 1].strip().startswith("#DESCRIPTION"):
                    desc = lines[i + 1].strip().replace("#DESCRIPTION", "").strip()
                    i += 1
                marker_text = desc or line
                m = re.search(SAT_MARKER_REGEX, line)
                if m:
                    marker_text = m.group(1)
                nm = re.search(NUMERIC_SAT_REGEX, marker_text or "")
                if nm:
                    current_marker_sat = _normalize_satellite_name(nm.group(1))
                name, genre = _detect_group_from_marker(desc)
                if name:
                    current_group_name = name
                    current_genre = genre
                i += 1
                continue

            if line.startswith("#SERVICE"):
                name = None
                if i + 1 < len(lines) and lines[i + 1].strip().startswith("#DESCRIPTION"):
                    name = lines[i + 1].strip().replace("#DESCRIPTION", "").strip()
                    i += 1
                if name is None:
                    parts = line.split(":")
                    if len(parts) >= 11 and parts[10]:
                        name = parts[10]
                    else:
                        if len(parts) >= 10 and parts[1] != "64":
                            try:
                                sid = parts[3]
                                tsid = parts[4]
                                onid = parts[5]
                                satfreq = parts[6].lower()
                                satfreq = f"00{satfreq}" if len(satfreq) == 6 else satfreq.zfill(8)
                                k1 = f"{int(sid, 16):04x}:{satfreq}:{int(tsid, 16):04x}:{int(onid, 16):04x}"
                                k2 = f"{sid.lower()}:{satfreq}:{tsid.lower()}:{onid.lower()}"
                                name = lamedb_services.get(k1) or lamedb_services.get(k2)
                            except Exception:
                                name = None
                if not name:
                    name = line[:60]

                sat = _get_satellite_from_ref(line) or current_marker_sat
                channels.append({
                    "display": name,
                    "raw": line,
                    "group_name": current_group_name,
                    "genre": current_genre,
                    "satellite": sat,
                    "bouquet": bouquet_display,
                })
            i += 1
    except Exception:
        pass
    return channels


def raw_ref_to_service(raw_line):
    if not raw_line:
        return None
    s = raw_line.strip()
    if s.startswith("#SERVICE"):
        s = s[9:].strip()
    if not s or "http" in s.lower() or s.startswith(("4097:", "5001:", "5002:")):
        return None
    try:
        ref = eServiceReference(s)
        if ref.valid():
            return ref
    except Exception:
        pass
    return None


# ---------- BOUQUET SELECTION ----------
def _satellite_bouquet_files(satellite):
    sat = _normalize_satellite_name(satellite)
    if not sat:
        return []
    if sat in SATELLITE_BOUQUET_MAP:
        return list(SATELLITE_BOUQUET_MAP[sat])
    try:
        num = float(sat[:-1])
        key = f"{num:.1f}{sat[-1]}"
        if key in SATELLITE_BOUQUET_MAP:
            return list(SATELLITE_BOUQUET_MAP[key])
    except Exception:
        pass
    return []


def _genre_bouquet_files(genre):
    g = (genre or "").lower().strip()
    if not g:
        return []
    files = set()
    if g in THEMATIC_BOUQUETS:
        files.add(THEMATIC_BOUQUETS[g])
    tokens = GENRE_TOKENS.get(g, ())
    if tokens and os.path.isdir(ENIGMA2_DIR):
        for fn in os.listdir(ENIGMA2_DIR):
            if not fn.startswith("userbouquet.ciefp_") or not fn.endswith(".tv"):
                continue
            if any(t in fn.lower() for t in tokens):
                files.add(fn)
    return sorted(files)


def _satellite_genre_files(satellite, genre):
    g = (genre or "").lower().strip()
    tokens = GENRE_TOKENS.get(g, ())
    if not tokens:
        return []
    sat_files = _satellite_bouquet_files(satellite)
    return [f for f in sat_files if any(t in f.lower() for t in tokens)]


def _satellite_non_genre_files(satellite, genre):
    """Svi satelitski buketi za satelit OSIM žanrovskog buketa."""
    g = (genre or "").lower().strip()
    tokens = GENRE_TOKENS.get(g, ())
    sat_files = _satellite_bouquet_files(satellite)
    return [f for f in sat_files if not any(t in f.lower() for t in tokens)]


# ---------- SEARCH PRIMITIVE ----------
def _search_channels(channels, keyword, satellite_filter, group_filter,
                     max_results, max_events_per_channel, epg, now,
                     start_ts=None, end_ts=None):
    results = []
    kw = (keyword or "").lower().strip()
    group_kw = (group_filter or "").lower().strip()

    for ch in channels:
        if len(results) >= max_results:
            break
        sat = ch.get("satellite")
        if satellite_filter:
            if not sat or sat.upper() != satellite_filter.upper():
                continue

        if group_kw:
            gname = (ch.get("group_name") or "").lower()
            ggenre = (ch.get("genre") or "").lower()
            if group_kw not in gname and group_kw != ggenre:
                continue

        ref = raw_ref_to_service(ch["raw"])
        if not ref:
            continue

        service_hit = kw and kw in (ch["display"] or "").lower()

        try:
            t = start_ts if start_ts else now
            for _ in range(max_events_per_channel):
                ev = _event_to_dict(epg.lookupEventTime(ref, t, 0))
                if not ev or not ev["name"]:
                    break
                if end_ts is not None and ev["begin"] > end_ts:
                    break
                if start_ts is not None and end_ts is not None:
                    if not (start_ts <= ev["begin"] <= end_ts):
                        t = ev["begin"] + ev["duration"] + 1
                        continue
                haystack = (
                    (ev["name"] or "") + " " +
                    (ev["short"] or "") + " " +
                    (ev["ext"] or "")
                ).lower()
                if (not kw) or service_hit or (kw in haystack):
                    results.append({
                        "service": ch["display"],
                        "bouquet": ch.get("bouquet", ""),
                        "satellite": sat or "",
                        "group": ch.get("group_name") or "",
                        "title": ev["name"],
                        "description": (ev["short"] + " " + ev["ext"]).strip(),
                        "start": ev["begin"],
                        "end": ev["begin"] + ev["duration"],
                    })
                    if len(results) >= max_results:
                        return results
                t = ev["begin"] + ev["duration"] + 1
        except Exception:
            continue
    return results


# ---------- SEARCH BY KEYWORD / GROUP ----------
def search_epg_keyword(keyword, max_results=50, max_events_per_channel=6,
                        satellite_filter=None, group_filter=None):
    if satellite_filter == "active":
        satellite_filter = _get_active_satellite()
    if satellite_filter:
        satellite_filter = _normalize_satellite_name(satellite_filter)

    group_kw = (group_filter or "").lower().strip()
    kw = (keyword or "").lower().strip()

    lamedb = parse_lamedb_simple()
    epg = eEPGCache.getInstance()
    now = int(time.time())
    results = []

    # 1) SAMO GRUPA (bez keyword-a)
    if group_kw and not kw:
        bouquet_files = []
        if satellite_filter:
            # satelitsko-žanrovski buketi (npr. ciefp_23e_sport.tv)
            bouquet_files.extend(_satellite_genre_files(satellite_filter, group_kw))
            # tematski buket (marker sekcija za satelit)
            if group_kw in THEMATIC_BOUQUETS:
                bouquet_files.append(THEMATIC_BOUQUETS[group_kw])
        else:
            # svi sateliti: tematski + svi satelitsko-žanrovski
            bouquet_files.extend(_genre_bouquet_files(group_kw))
        seen = set()
        for bf in bouquet_files:
            if bf in seen:
                continue
            seen.add(bf)
            channels = load_bouquet_channels_with_groups(bf, lamedb)
            res = _search_channels(
                channels, "", satellite_filter, group_kw,
                max_results - len(results), max_events_per_channel, epg, now
            )
            results.extend(res)
            if len(results) >= max_results:
                return results
        return results

    # 2) KEYWORD + SATELIT
    if kw and satellite_filter:
        # Ako je keyword žanr, uzmi satelitsko-žanrovske bukete
        genre_from_kw = None
        for g, toks in GENRE_TOKENS.items():
            if kw in toks or kw == g:
                genre_from_kw = g
                break
        if genre_from_kw:
            bouquet_files = _satellite_genre_files(satellite_filter, genre_from_kw)
        else:
            bouquet_files = _satellite_bouquet_files(satellite_filter)
        seen = set()
        for bf in bouquet_files:
            if bf in seen:
                continue
            seen.add(bf)
            channels = load_bouquet_channels_with_groups(bf, lamedb)
            res = _search_channels(
                channels, kw, satellite_filter, group_kw,
                max_results - len(results), max_events_per_channel, epg, now
            )
            results.extend(res)
            if len(results) >= max_results:
                return results
        return results

    # 3) KEYWORD bez satelita
    if kw:
        bouquet_files = []
        # Ako je keyword žanr, tematski + satelitsko-žanrovski
        genre_from_kw = None
        for g, toks in GENRE_TOKENS.items():
            if kw in toks or kw == g:
                genre_from_kw = g
                break
        if genre_from_kw:
            bouquet_files = _genre_bouquet_files(genre_from_kw)
        else:
            if os.path.isdir(ENIGMA2_DIR):
                for fn in sorted(os.listdir(ENIGMA2_DIR)):
                    if (fn.startswith("userbouquet.ciefp_") or fn.startswith("userbouquet.buket_")) and fn.endswith(".tv"):
                        bouquet_files.append(fn)
        seen = set()
        for bf in bouquet_files:
            if bf in seen:
                continue
            seen.add(bf)
            channels = load_bouquet_channels_with_groups(bf, lamedb)
            res = _search_channels(
                channels, kw, None, group_kw,
                max_results - len(results), max_events_per_channel, epg, now
            )
            results.extend(res)
            if len(results) >= max_results:
                return results
        return results

    return results


def format_epg_search(keyword, max_results=50, satellite_filter=None, group_filter=None):
    results = search_epg_keyword(
        keyword, max_results,
        satellite_filter=satellite_filter,
        group_filter=group_filter
    )
    if not results:
        return "No EPG events found."
    header = "=== EPG Search"
    if keyword:
        header += " keyword: " + keyword
    if group_filter:
        header += " group: " + group_filter
    if satellite_filter:
        header += " satellite: " + str(satellite_filter)
    header += " ==="
    lines = [header, ""]
    for r in results:
        lines.append(_format_one_event(r))
    return "\n".join(lines)


# ---------- SEARCH BY TIME RANGE ----------
def search_epg_time_range(start_hour, end_hour, day_offset=0, max_results=50,
                           satellite_filter=None, group_filter=None, keyword=None):
    now_dt = datetime.datetime.now()
    day = now_dt + datetime.timedelta(days=day_offset)
    try:
        start_dt = day.replace(hour=int(start_hour), minute=0, second=0, microsecond=0)
        end_dt = day.replace(hour=int(end_hour), minute=0, second=0, microsecond=0)
        start_ts = int(time.mktime(start_dt.timetuple()))
        end_ts = int(time.mktime(end_dt.timetuple()))
    except Exception:
        return []

    if satellite_filter == "active":
        satellite_filter = _get_active_satellite()
    if satellite_filter:
        satellite_filter = _normalize_satellite_name(satellite_filter)

    group_kw = (group_filter or "").lower().strip()
    kw = (keyword or "").lower().strip()
    lamedb = parse_lamedb_simple()
    epg = eEPGCache.getInstance()
    results = []

    bouquet_files = []
    if group_kw:
        if satellite_filter:
            bouquet_files.extend(_satellite_genre_files(satellite_filter, group_kw))
            if group_kw in THEMATIC_BOUQUETS:
                bouquet_files.append(THEMATIC_BOUQUETS[group_kw])
        else:
            bouquet_files = _genre_bouquet_files(group_kw)
    elif satellite_filter:
        bouquet_files = _satellite_bouquet_files(satellite_filter)
    else:
        if os.path.isdir(ENIGMA2_DIR):
            for fn in sorted(os.listdir(ENIGMA2_DIR)):
                if (fn.startswith("userbouquet.ciefp_") or fn.startswith("userbouquet.buket_")) and fn.endswith(".tv"):
                    bouquet_files.append(fn)

    seen = set()
    for bf in bouquet_files:
        if bf in seen:
            continue
        seen.add(bf)
        channels = load_bouquet_channels_with_groups(bf, lamedb)
        res = _search_channels(
            channels, kw, satellite_filter, group_kw,
            max_results - len(results), 6, epg, int(start_ts),
            start_ts=start_ts, end_ts=end_ts
        )
        results.extend(res)
        if len(results) >= max_results:
            return results

    return results


def format_epg_time_range(start_hour, end_hour, day_offset=0, max_results=50,
                           satellite_filter=None, group_filter=None, keyword=None):
    results = search_epg_time_range(
        start_hour, end_hour, day_offset, max_results,
        satellite_filter=satellite_filter, group_filter=group_filter, keyword=keyword
    )
    if not results:
        return "No EPG events found in range {0}:00-{1}:00 (day offset {2}).".format(
            start_hour, end_hour, day_offset
        )
    header = "=== EPG Events {0}:00-{1}:00 (day offset {2})".format(
        start_hour, end_hour, day_offset
    )
    if keyword:
        header += " keyword: " + keyword
    if group_filter:
        header += " group: " + group_filter
    if satellite_filter:
        header += " satellite: " + str(satellite_filter)
    header += " ==="
    lines = [header, ""]
    for r in results:
        lines.append(_format_one_event(r))
    return "\n".join(lines)


# ---------- LIST GROUPS / BOUQUETS ----------
def list_groups(satellite_filter=None):
    if satellite_filter == "active":
        satellite_filter = _get_active_satellite()
    if satellite_filter:
        satellite_filter = _normalize_satellite_name(satellite_filter)

    lines = ["=== Available Bouquets ===", ""]
    lines.append("Thematic bouquets:")
    for genre, bf in THEMATIC_BOUQUETS.items():
        path = os.path.join(ENIGMA2_DIR, bf)
        if os.path.exists(path):
            channels = load_bouquet_channels_with_groups(bf, parse_lamedb_simple())
            count = len(channels)
            sats = set(ch["satellite"] for ch in channels if ch["satellite"])
            sat_str = ", ".join(sorted(sats)) if sats else "-"
            if satellite_filter:
                count = sum(1 for ch in channels if (ch["satellite"] or "").upper() == satellite_filter.upper())
            lines.append(f"  [{genre}] {bf} — {count} channels — {sat_str}")
    lines.append("")
    lines.append("Satellite bouquets:")
    for sat, files in SATELLITE_BOUQUET_MAP.items():
        if satellite_filter and sat != satellite_filter:
            continue
        lines.append(f"  {sat}: {len(files)} bouquets")
    lines.append("")
    lines.append("Satellite+genre bouquets:")
    if os.path.isdir(ENIGMA2_DIR):
        for fn in sorted(os.listdir(ENIGMA2_DIR)):
            if fn.startswith("userbouquet.ciefp_") and fn.endswith(".tv"):
                low = fn.lower()
                if any(t in low for t in ("sport", "movie", "docu", "kids", "music")):
                    lines.append(f"  {fn}")
    return "\n".join(lines)


# ---------- EPG SOURCES ----------
def list_epg_sources():
    sources_dir = "/etc/epgimport"
    if not os.path.isdir(sources_dir):
        return "EPG Importer sources directory not found."
    lines = ["=== EPG Importer Sources ===", ""]
    found = False
    for name in sorted(os.listdir(sources_dir)):
        if not name.endswith(".xml"):
            continue
        path = os.path.join(sources_dir, name)
        try:
            with open(path, "r", errors="ignore") as f:
                data = f.read()
            if "<source" in data or "<channel" in data:
                lines.append("File: " + path)
                found = True
        except Exception:
            continue
    if not found:
        lines.append("(no XML source files found)")
    return "\n".join(lines)