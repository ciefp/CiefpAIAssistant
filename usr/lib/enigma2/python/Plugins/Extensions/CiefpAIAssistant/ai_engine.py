import json
import os
import urllib.request
import urllib.error
import threading

from .settings import config, API_KEY_FILE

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
    }
    if lang == "auto":
        lang_instruction = (
            "Detect the language of the user's message and respond "
            "in that same language. If the user writes in Serbian, "
            "respond in Serbian; if in Arabic, respond in Arabic; "
            "if in English, respond in English; etc. "
            "If the language is ambiguous, default to Serbian (Latin script)."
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

    def reload(self):
        self.__init__()

    def ask(self, messages, callback):
        api_key = self.api_key
        model = self.model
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

                answer = self._call_api(
                    api_key, model, max_tokens,
                    conversation, callback
                )
                if answer is None:
                    return

                if isinstance(answer, dict) and answer.get("tool_calls"):
                    message = answer
                    conversation.append(message)

                    for tool_call in message["tool_calls"]:
                        fn_name = tool_call["function"]["name"]
                        raw_args = tool_call["function"].get("arguments", "{}")
                        try:
                            args = json.loads(raw_args) if raw_args else {}
                        except Exception:
                            args = {}
                        tool_result = _execute_tool(fn_name, args)
                        conversation.append({
                            "role": "tool",
                            "tool_call_id": tool_call["id"],
                            "content": tool_result
                        })

                    final = self._call_api(
                        api_key, model, max_tokens,
                        conversation, callback
                    )
                    if final is None:
                        return
                    if isinstance(final, dict) and final.get("content"):
                        callback(final["content"], None)
                    else:
                        callback("(no response)", None)
                else:
                    if isinstance(answer, dict) and answer.get("content"):
                        callback(answer["content"], None)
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

    def _call_api(self, api_key, model, max_tokens, conversation, callback):
        payload = {
            "model": model,
            "messages": conversation,
            "temperature": 0.5,
            "max_tokens": max_tokens,
            "tools": TOOLS + [{"type": "browser_search"}],
            "tool_choice": "auto",
        }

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