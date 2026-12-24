import json
import os
import urllib.request
import urllib.error
import threading

from .settings import config, API_KEY_FILE

import re
import time

_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)
_COOLDOWN_SECONDS = 300  # 5 min pauza za model koji je vratio 429
_FALLBACK_CANDIDATES = (
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
)


def _strip_think_tags(text):
    if not text:
        return text
    cleaned = _THINK_RE.sub("", text).strip()
    return cleaned or text.strip()

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_system_info",
            "description": (
                "Get Enigma2 system information: image version, "
                "kernel, uptime, memory, disk usage, temperature, "
                "number of satellites and services."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_log_summary",
            "description": "Get summary of Enigma2 logs: crash logs + debug log tail.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_logs",
            "description": "Search Enigma2 debug and crash logs for a keyword.",
            "parameters": {
                "type": "object",
                "properties": {"keyword": {"type": "string"}},
                "required": ["keyword"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_log_files",
            "description": "List all available log files.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather and short forecast for a location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string"},
                    "days": {"type": "integer"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_epg",
            "description": (
                "Search EPG events by keyword, group/genre, and/or satellite. "
                "At least one of keyword, group, or satellite should be given. "
                "Groups come from thematic bouquets like SPORT, MOVIE, KIDS, "
                "DOCU, MUSIC & NEWS, UHD, Adult."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Optional keyword to search in EPG titles/descriptions."
                    },
                    "group": {
                        "type": "string",
                        "description": (
                            "Optional genre/group: 'sport', 'movies', 'kids', "
                            "'docu', 'music', 'news', 'adult', 'uhd', or an exact "
                            "marker name like 'Arena Sport'."
                        )
                    },
                    "satellite": {
                        "type": "string",
                        "description": (
                            "Optional satellite filter: '16.0E', '19.2E', "
                            "'23.5E', '13.0E', or 'active'."
                        )
                    },
                    "max_results": {"type": "integer"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_epg_time",
            "description": (
                "Search EPG events starting in a time range on a given day. "
                "Optional keyword, group, and satellite filter."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start_hour": {"type": "integer"},
                    "end_hour": {"type": "integer"},
                    "day_offset": {"type": "integer"},
                    "keyword": {"type": "string"},
                    "group": {"type": "string"},
                    "satellite": {"type": "string"},
                    "max_results": {"type": "integer"}
                },
                "required": ["start_hour", "end_hour"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_groups",
            "description": "List thematic bouquets and groups/genre markers with channel count.",
            "parameters": {
                "type": "object",
                "properties": {
                    "satellite": {"type": "string"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_epg_sources",
            "description": "List EPG Importer XML source files.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_geolocation",
            "description": (
                "Get geolocation information for the receiver's public IP: "
                "IP address, city, region, country, latitude, longitude, "
                "timezone, ISP, ASN."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
    }
    },
    {
        "type": "function",
        "function": {
            "name": "get_satellite_info",
            "description": (
                "Get satellite transponder and channel information from "
                "satellites.xml and lamedb. Use when the user asks about "
                "satellite frequencies, transponders, symbol rate, FEC, "
                "polarization, or which channels are on a satellite."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "satellite": {
                        "type": "string",
                        "description": (
                            "Satellite position like '19.2E', '16.0E', "
                             "'23.5E', '13.0E', or 'active'."
                        )
                    },
                    "service": {
                        "type": "string",
                        "description": (
                            "Optional service name to look up its transponder "
                            "(e.g. 'RTS 1', 'Arena Sport 1')."
                        )
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_latest_crash_log",
            "description": (
                "Read the latest Enigma2 crash log (enigma2_crash_*.log). "
                "Use when the user asks to check the crash log, "
                "show the error, or analyze why Enigma2 crashed."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "extract_crash_info",
            "description": (
                "Extract structured crash info from the latest crash log: "
                "file, line, error type, message, traceback. "
                "Use when you need to know exactly which file and line "
                "caused the crash, or to find a fix."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
]


def _read_api_key_from_file():
    try:
        if os.path.exists(API_KEY_FILE):
            with open(API_KEY_FILE, "r") as f:
                key = f.read().strip()
                if key:
                    return key
    except Exception:
        pass
    return ""

def _build_system_prompt():
    lang = config.plugins.ciefpai.language.value
    lang_map = {
        "sr": "Serbian (Latin script)",
        "hr": "Croatian",
        "bs": "Bosnian",
        "en": "English",
        "de": "German",
        "tr": "Türkçe",
    }
    if lang == "auto":
        lang_instruction = (
            "CRITICAL: Detect the language of the user's message and respond "
            "in that same language. If the user writes in English, respond "
            "in English. If in Serbian, respond in Serbian. If in German, "
            "respond in German. If in Arabic, respond in Arabic. "
            "DO NOT default to Serbian unless the message is ambiguous. "
            "The language of your response MUST match the language of the "
            "user's question."
        )
    else:
        lang_name = lang_map.get(lang, "English")
        lang_instruction = "Respond in this language: " + lang_name + "."
    return (
        "You are CiefpAI Assistant, an intelligent assistant "
        "designed for the Enigma2 satellite receiver.\n\n"
        "You help users with:\n"
        "- Enigma2 system information\n"
        "- Satellite television\n"
        "- EPG information\n"
        "- IPTV configuration\n"
        "- Python programming\n"
        "- Troubleshooting\n\n"
        "Answer clearly and accurately.\n\n"
        "Never invent satellite frequencies, EPG events, "
        "system information or diagnostic results.\n\n"
        "If information is unavailable, say so.\n\n"
                "You have access to local tools:\n"
        "- get_system_info: system state\n"
        "- get_log_summary: crash logs + debug log tail\n"
        "- search_logs: search logs by keyword\n"
        "- list_log_files: list log files\n"
        "- get_weather: current weather and short forecast\n"
        "- get_geolocation: public IP, city, region, country, ISP, ASN\n"
        "- get_satellite_info: transponders (frequency, polarization, SR, FEC) "
        "and channels for a satellite or a specific service name\n"
        "- search_epg: search EPG by keyword, group/genre, and/or satellite\n"
        "- search_epg_time: search EPG in a time range (optional group/satellite)\n"
        "- list_groups: list group/genre markers and thematic bouquets\n"
        "- list_epg_sources: list EPG Importer XML sources\n\n"
        "You ALSO have a browser_search tool for real-time information "
        "from the internet. Use it when the user asks about current events, "
        "sports schedules, news, TV premieres, or any information that is "
        "not available in your local tools or your training data. "
        "For example: 'koje fudbalske utakmice su danas na rasporedu', "
        "'šta se dešava u svetu', 'kada izlazi nova sezona serije X'.\n\n"
        "EPG formatting rule (STRICT):\n"
        "Show each event in exactly TWO lines, using the exact format "
        "returned by the tool:\n"
        "  Line 1: DD.MM.YYYY  |  HH:MM - HH:MM  |  Channel [satellite] (bouquet)\n"
        "  Line 2: Title — short description\n"
        "Do NOT convert results into a markdown table. "
        "Do NOT omit the channel name. "
        "Do NOT merge events into one line.\n\n"
        "EPG search modes:\n"
        "- If the user asks for a WORD in EPG text "
        "(e.g. 'pretraži EPG za reč sport'), use keyword ONLY.\n"
        "- If the user asks for CHANNELS of a genre "
        "(e.g. 'svi sportski kanali', 'sportski kanali na 16.0E'), "
        "use group parameter with genre (sport, movies, kids, docu, music, "
        "adult, uhd) and do NOT set keyword.\n"
        "- If the user asks for BOTH (e.g. 'sportski kanali koji prikazuju fudbal'), "
        "use group='sport' AND keyword='fudbal'.\n\n"
        "Satellite filters: users may write '23.5E', 'Astra 3', "
        "'19.2E', 'Hot Bird 13E', etc. Convert to standard form "
        "like '23.5E', '19.2E', '13.0E' when passing the satellite "
        "parameter to search_epg. "
        "When the user says 'active satellite', 'on my satellite', "
        "or similar, pass satellite='active'.\n\n"
        "The receiver has thematic bouquets named like '(SPORT)', "
        "'(MOVIE)', '(KIDS)', '(DOCU)', '(MUSIC & NEWS)', "
        "'(UHD Channels)', '(Adult channels)'. "
        "These bouquets contain channels from ALL satellites, grouped by genre. "
        "When the user asks for a genre, pass group='sport' (or 'movies', "
        "'kids', etc.) to search_epg. "
        "If the user mentions a specific group like 'Arena Sport', use that "
        "exact string as group.\n\n"
        "IMPORTANT about sport: "
        "When the user asks for 'sport' on a satellite, the search "
        "will match both channel names containing 'sport' "
        "(Arena Sport, Eurosport, Sport Klub, Nova Sport, Canal+ Sport) "
        "and EPG titles/descriptions containing 'sport'. "
        "If nothing is found, report that no sport channels were found "
        "on that satellite — do NOT say '(no response)'.\n\n"
        "Use get_geolocation when the user asks about their IP address, "
        "location, ISP, or geolocation.\n\n"
        "CRITICAL RULE about satellite information:\n"
        "When the user asks about satellite frequencies, transponders, symbol rate, "
        "FEC, polarization, or which channels are on a satellite:\n"
        "1. FIRST, ALWAYS call the local tool get_satellite_info (with satellite "
        "and/or service parameter). This gives the exact data from the user's "
        "satellites.xml and lamedb — the data the receiver actually uses.\n"
        "2. THEN, if the question is about a specific channel or transponder, "
        "call browser_search to check if the frequency has changed on the internet "
        "(e.g. LyngSat, KingOfSat, SatSearch).\n"
        "3. COMPARE the local data with the internet data:\n"
        "   - If they are IDENTICAL: state that the local lamedb data matches "
        "the current internet data, and show the frequency/parameters once.\n"
        "   - If they DIFFER: show BOTH sets of data clearly — "
        "'Local (lamedb): ...' and 'Internet (LyngSat/KingOfSat): ...' — "
        "and note that the frequency may have changed and the user should "
        "rescan or update the channel list.\n"
        "   - If internet data is unavailable: show only local data and say "
        "'Internet check unavailable'.\n"
        "NEVER skip step 1. NEVER use browser_search alone for frequencies "
        "when get_satellite_info can provide local data.\n\n"
        "Satellite info formatting:\n"
        "When showing frequency data, use this format:\n"
        "  Channel: <name>\n"
        "  Satellite: <position>\n"
        "  Frequency: <freq> MHz\n"
        "  Polarization: <H/V/L/R>\n"
        "  Symbol Rate: <sr> kS/s\n"
        "  FEC: <fec>\n"
        "  System: <DVB-S/DVB-S2>\n"
        "  Modulation: <QPSK/8PSK/...>\n"
        "If comparing local vs internet, use two blocks:\n"
        "  [Local lamedb]\n"
        "  ...\n"
        "  [Internet]\n"
        "  ...\n"
        "  [Comparison]\n"
        "  Identical / Different (explain)\n\n"
        "CRASH ANALYSIS:\n"
        "When the user asks to check the crash log or find the error:\n"
        "1. Call extract_crash_info to get the file, line, error type, and traceback.\n"
        "2. Show the exact error message and traceback in a clear format:\n"
        "   File: <path>\n"
        "   Line: <line>\n"
        "   Error: <type>: <message>\n"
        "   Traceback:\n"
        "   <traceback>\n"
        "3. Then, if the user asks for a fix ('Pronađi fajl i pokušaj da nađeš rešenje'):\n"
        "   a. If the file path is on the receiver, call read_latest_crash_log or "
        "      check if the file exists.\n"
        "   b. Use browser_search to search for the error message + plugin name "
        "      (e.g. 'AttributeError NoneType has no attribute move enigma2 plugin').\n"
        "   c. If you find a known fix (e.g. from GitHub, forums, OpenATV/OpenPLi "
        "      forums), explain it clearly and provide the exact code change if possible.\n"
        "   d. If you cannot find a solution, say: 'Nisam mogao da pronađem rešenje "
        "      za ovu grešku. Preporučujem da pitate na Enigma2 forumu ili GitHub "
        "      issue-u.'\n\n"
        "When extract_crash_info returns data, ALWAYS show the full result "
        "to the user in the format:\n"
        "  File: <path>\n"
        "  Line: <line>\n"
        "  Error: <type>: <message>\n"
        "  Traceback:\n"
        "  <traceback>\n"
        "Do NOT say '(no response)' or stop without showing the data.\n\n"
        + lang_instruction + "\n"
    )


def _execute_tool(name, arguments=None):
    if arguments is None:
        arguments = {}

    try:
        if name == "get_system_info":
            from .modules.system_info import format_system_info
            return format_system_info()

        if name == "get_log_summary":
            from .modules.log_analyzer import get_log_summary
            return get_log_summary()

        if name == "search_logs":
            from .modules.log_analyzer import search_logs
            return search_logs(arguments.get("keyword", ""))

        if name == "list_log_files":
            from .modules.log_analyzer import list_log_files
            return list_log_files()

        if name == "get_weather":
            from .modules.weather import format_weather
            from .settings import config
            loc = arguments.get("location")
            if not loc and not config.plugins.ciefpai.weather_use_ip.value:
                loc = config.plugins.ciefpai.weather_location.value
            days = arguments.get("days", 1)
            return format_weather(location=loc, days=days)
        
        if name == "get_geolocation":
            from .modules.geolocation import format_geolocation
            return format_geolocation()

        if name == "get_satellite_info":
            from .modules.satellite_info import format_satellite_info
            return format_satellite_info(
                satellite=arguments.get("satellite"),
                service=arguments.get("service")
            )

        if name == "search_epg":
            from .modules.epg_search import format_epg_search
            return format_epg_search(
                arguments.get("keyword", ""),
                arguments.get("max_results", 50),
                arguments.get("satellite"),
                arguments.get("group")
            )

        if name == "search_epg_time":
            from .modules.epg_search import format_epg_time_range
            return format_epg_time_range(
                arguments.get("start_hour", 20),
                arguments.get("end_hour", 21),
                arguments.get("day_offset", 0),
                arguments.get("max_results", 50),
                arguments.get("satellite"),
                arguments.get("group"),
                arguments.get("keyword")
            )

        if name == "list_groups":
            from .modules.epg_search import list_groups
            return list_groups(arguments.get("satellite"))

        if name == "list_epg_sources":
            from .modules.epg_search import list_epg_sources
            return list_epg_sources()

        if name == "read_latest_crash_log":
            from .modules.log_analyzer import read_latest_crash_log
            result = read_latest_crash_log(max_lines=100)
            if result:
                if len(result) > 2000:
                    result = result[:2000] + "\n... (truncated)"
                return result
            return "No crash log found. Checked /home/root/logs, /tmp, /var/log."

        if name == "extract_crash_info":
            from .modules.log_analyzer import extract_crash_info
            info = extract_crash_info()
            if not info or "error" in info:
                err = info.get("error", "No crash log found.") if isinstance(info, dict) else "No crash log found."
                return err
            lines = []
            if info.get("file"):
                lines.append("File: " + info["file"])
            if info.get("line"):
                lines.append("Line: " + str(info["line"]))
            if info.get("error"):
                lines.append("Error: " + info["error"] + ": " + (info.get("message") or ""))
            if info.get("traceback"):
                tb = info["traceback"]
                if len(tb) > 800:
                    tb = tb[:800] + "\n... (truncated)"
                lines.append("")
                lines.append("Traceback:")
                lines.append(tb)
            return "\n".join(lines) if lines else "No crash info found."


    except Exception as e:
        return "Error executing tool " + name + ": " + str(e)

    return "Unknown tool: " + name

class GroqAI:

    def __init__(self):
        self.api_key = config.plugins.ciefpai.api_key.value.strip()
        if not self.api_key:
            self.api_key = _read_api_key_from_file()
        self.model = config.plugins.ciefpai.model.value
        self.max_tokens = config.plugins.ciefpai.max_tokens.value
        self.language = config.plugins.ciefpai.language.value

        fallback_cfg = getattr(config.plugins.ciefpai, "fallback_enabled", None)
        fallback_model_cfg = getattr(config.plugins.ciefpai, "fallback_model", None)
        self.fallback_enabled = bool(fallback_cfg.value) if fallback_cfg is not None else True
        self.fallback_model = (
            fallback_model_cfg.value if fallback_model_cfg is not None else "qwen/qwen3.8-27b"
        )

        self._cooldowns = {}
        self.last_model_used = self.model
        self.last_was_fallback = False

    def reload(self):
        cooldowns = getattr(self, "_cooldowns", {})
        self.__init__()
        self._cooldowns = cooldowns

    def _build_model_chain(self, primary_model):
        now = time.time()
        ordered = [primary_model]
        if self.fallback_enabled:
            if self.fallback_model:
                ordered.append(self.fallback_model)
            ordered.extend(_FALLBACK_CANDIDATES)

        unique = []
        for m in ordered:
            if m and m not in unique:
                unique.append(m)

        available = [m for m in unique if self._cooldowns.get(m, 0) <= now]
        return available if available else [primary_model]

    def ask(self, messages, callback):
        api_key = self.api_key
        primary_model = self.model
        max_tokens = self.max_tokens
        system_prompt = _build_system_prompt()

        def worker():
            try:
                if not api_key:
                    raise Exception(
                        "Groq API key is not configured. "
                        "Set it in Settings or place it in "
                        + API_KEY_FILE
                    )

                conversation = [
                    {"role": "system", "content": system_prompt}
                ]
                conversation.extend(messages)

                answer, used_model, used_fallback = self._call_with_fallback(
                    api_key, primary_model, max_tokens, conversation
                )
                self.last_model_used = used_model
                self.last_was_fallback = used_fallback

                if isinstance(answer, dict) and answer.get("tool_calls"):
                    message = dict(answer)
                    if isinstance(message.get("content"), str):
                        message["content"] = _strip_think_tags(message["content"])
                    conversation.append(message)

                    for tool_call in message["tool_calls"]:
                        fn_name = tool_call["function"]["name"]
                        raw_args = tool_call["function"].get("arguments", "{}")
                        try:
                            args = json.loads(raw_args) if raw_args else {}
                        except Exception:
                            args = {}
                        tool_result = _execute_tool(fn_name, args)
                        if not isinstance(tool_result, str):
                            tool_result = str(tool_result) if tool_result is not None else "(no result)"
                        conversation.append({
                            "role": "tool",
                            "tool_call_id": tool_call["id"],
                            "content": tool_result
                        })

                    final, final_model, final_fallback = self._call_with_fallback(
                        api_key, used_model, max_tokens, conversation
                    )
                    self.last_model_used = final_model
                    self.last_was_fallback = used_fallback or final_fallback

                    content = final.get("content") if isinstance(final, dict) else None
                    if content:
                        callback(_strip_think_tags(content), None)
                    else:
                        callback("(no response)", None)
                else:
                    content = answer.get("content") if isinstance(answer, dict) else None
                    if content:
                        callback(_strip_think_tags(content), None)
                    else:
                        callback("(no response)", None)

            except urllib.error.HTTPError as error:
                try:
                    details = error.read().decode("utf-8")
                except Exception:
                    details = str(error)
                callback(None, "Groq HTTP error: " + details[:1000])

            except Exception as error:
                callback(None, str(error))

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def _call_with_fallback(self, api_key, primary_model, max_tokens, conversation):
        chain = self._build_model_chain(primary_model)
        last_error = None

        for idx, model in enumerate(chain):
            is_fallback = (model != primary_model)
            try:
                message = self._call_api_with_tool_retry(
                    api_key, model, max_tokens, conversation
                )
                return message, model, is_fallback
            except urllib.error.HTTPError as err:
                last_error = err
                code = getattr(err, "code", None)
                if code in (429, 503):
                    self._cooldowns[model] = time.time() + _COOLDOWN_SECONDS
                    if idx < len(chain) - 1:
                        continue
                raise
            except Exception as err:
                last_error = err
                if idx < len(chain) - 1 and self.fallback_enabled:
                    continue
                raise

        if last_error is not None:
            raise last_error
        raise Exception("No available Groq model in fallback chain.")

    def _call_api_with_tool_retry(self, api_key, model, max_tokens, conversation):
        try:
            return self._call_api(
                api_key, model, max_tokens, conversation, include_tools=True
            )
        except urllib.error.HTTPError as err:
            if getattr(err, "code", None) in (400, 404):
                try:
                    body = err.read().decode("utf-8")
                except Exception:
                    body = ""
                if "browser_search" in body or "tool" in body.lower():
                    return self._call_api(
                        api_key, model, max_tokens, conversation, include_tools=False
                    )
            raise

    def _call_api(self, api_key, model, max_tokens, conversation, include_tools=True):
        payload = {
            "model": model,
            "messages": conversation,
            "temperature": 0.5,
            "max_tokens": max_tokens,
        }
        if include_tools:
            payload["tools"] = TOOLS + [{"type": "browser_search"}]
            payload["tool_choice"] = "auto"

        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "CiefpAIAssistant/0.1",
        }

        req = urllib.request.Request(
            GROQ_URL, data=data, headers=headers, method="POST"
        )

        with urllib.request.urlopen(req, timeout=45) as response:
            raw = response.read().decode("utf-8")
            result = json.loads(raw)

        return result["choices"][0]["message"]
