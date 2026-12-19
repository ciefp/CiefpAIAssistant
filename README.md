# CiefpAI Assistant

**Your Enigma2. Your AI.**

[![Version](https://img.shields.io/badge/version-1.0-blue.svg)](https://github.com/ciefp/CiefpAIAssistant)
[![License](https://img.shields.io/badge/license-GPLv2-green.svg)](LICENSE)
[![Enigma2](https://img.shields.io/badge/Enigma2-OpenATV%208.x-orange.svg)](https://www.opena.tv)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Last commit](https://img.shields.io/github/last-commit/ciefp/CiefpAIAssistant)](https://github.com/ciefp/CiefpAIAssistant/commits/main)

---

## Table of Contents
- [Description](#description)
- [Requirements](#requirements)
- [Installation](#installation)
- [Groq API key](#groq-api-key)
- [Quick guide](#quick-guide)
- [Settings](#settings)
- [Tools](#tools-tool-calling)
- [Example questions](#example-questions)
- [Screenshots](#screenshots)
- [Troubleshooting](#troubleshooting)
- [Changelog](#changelog)
- [Credits](#credits)
- [Contributing](#contributing)
- [Support](#support)
- [License](#license)

---

## Description

CiefpAI Assistant is an advanced AI assistant for Enigma2 receivers that combines the power of a large language model (Groq openai/gpt-oss-120b) with local data from your receiver. This is my 50th plugin, created in collaboration with artificial intelligence — and that is exactly why it is AI-inspired and built as a true „AI-native“ plugin for the Enigma2 community.

What the plugin can do
Chat with AI assistant — answers in Serbian, English, Croatian, Bosnian, German, and with auto language detection in any other language you ask in.

## Requirements
- Enigma2 receiver (OpenATV 7.x/8.x, OpenPLi, OpenVision, ...)
- Python 3
- Internet connection
- Groq API key (free tier)

## Installation
Via installer.sh (recommended)
On the receiver (SSH):

bash
wget -q "--no-check-certificate" https://raw.githubusercontent.com/ciefp/CiefpAIAssistant/main/installer.sh -O - | /bin/sh
To skip restart (batch installation):

bash
SKIP_REBOOT=1 wget -q "--no-check-certificate" https://raw.githubusercontent.com/ciefp/CiefpAIAssistant/main/installer.sh -O - | /bin/sh
## Groq API key

The plugin uses the Groq API to access the AI model. You need a free API key:
Go to console.groq.com/keys
Sign in (or register)
Click Create API Key
Copy the key (starts with gsk_)

Setting the key
Option 1 — via Settings:
Open the plugin → BLUE: Settings
Groq API Key → enter the key
GREEN: Save

Option 2 — via file:

bash
mkdir -p /etc/enigma2/CiefpAiAssistant
echo "gsk_your_key" > /etc/enigma2/CiefpAiAssistant/groqapikey.txt
chmod 600 /etc/enigma2/CiefpAiAssistant/groqapikey.txt
The plugin automatically reads the key from the file if not set in Settings.


## Quick guide

Install the plugin via installer.sh (or manually).
Create a Groq API key (see above).
Set the key (Settings or file).

Open the plugin from the Plugin Menu.

Ask anything:

Button	Action
OK	Menu (Virtual Keyboard, Predefined Questions, EPG Browser)
GREEN	Send message
YELLOW	New chat (new session)
BLUE	Settings
INFO	History (conversation history)
EXIT	Close
Note: Besides predefined questions, you can also send regular messages via virtual keyboard — the AI will answer any question (about the receiver, programming, movies, sports, general knowledge...).


## Settings

Option	Description
- Groq API Key	API key (or empty if using file)
- AI Model	Model (default: openai/gpt-oss-120b)
- Language	Response language: Auto (detect from question), sr, hr, bs, en, de
- Questions file	Predefined questions file (sr, en, + dynamic)
- Conversation History	Yes/No — save history
- Maximum Tokens	Max tokens for response
- Max Messages per Chat	Messages per chat (default 40)
- Max Saved Chats	Saved chats (default 20)
- Weather Location	City for weather forecast
- Weather Use IP Location	Yes/No — use IP geolocation

## Tools (tool calling)
The plugin has access to local tools that AI calls as needed:

- get_system_info — system information
- get_log_summary — crash logs + debug log
- search_logs — search logs by keyword
- list_log_files — list log files
- get_weather — weather forecast
- search_epg — EPG search by keyword/genre/satellite
- search_epg_time — EPG search by time range
- list_groups — list thematic bouquets
- list_epg_sources — list EPG sources
- browser_search — internet search (real-time information)

## Example questions

System & diagnostics:
- How much free disk space do I have?
- What is the receiver temperature?
- What is the system uptime?
- Why did Enigma2 restart?
- Search logs for ciefp

Weather:
- What is the weather today?
- Forecast for tomorrow in Novi Sad

EPG:
- Show all sport channels
- Show EPG for sport on 23.5E
- Show EPG for movies on 19.2E
- Which groups and thematic bouquets do I have?

Internet (real-time):
- What football matches are on today?
- What are the most popular movies right now?
- Which TV series are currently popular?
- Recommend a good movie for tonight

General knowledge:
- What do you know about the Ashoka series?
- How to create an Enigma2 plugin?
- Explain the difference between Python2 and Python3

## Screenshots
![Logo](https://i.postimg.cc/d1TyX6Bj/ciefpaiassistant-1.jpg)
![Chat](https://i.postimg.cc/NjsrYmY8/ciefpaiassistant-5.jpg)
![EPG Browser](https://i.postimg.cc/66fSTxnc/ciefpaiassistant-3.jpg)
![EPG Browser](https://i.postimg.cc/6qFGtmWp/ciefpaiassistant-4.jpg)
![Predefined Questions](https://i.postimg.cc/mr0x33gM/ciefpaiassistant-2.jpg)
![History](https://i.postimg.cc/ncHLQxWw/ciefpaiassistant-6.jpg)

## Changelog
### v1.0 (2026-12-19)
- Initial release
- Chat with Groq AI (gpt-oss-120b)
- Auto language detection
- Local tools: system info, logs, weather
- EPG search by keyword/group/satellite
- Local EPG Browser (no AI)
- Multi-language predefined questions (sr/en)
- Sessions and history management
- Browser search (internet) support

## Credits
- **Groq** — AI inference (https://groq.com)
- **Open-Meteo** — weather data (https://open-meteo.com)
- **OpenAI** — gpt-oss-120b model
- **Enigma2 community** — for the platform

## Contributing
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

1. Fork the repo
2. Create a branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add some AmazingFeature'`)
4. Push (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## Support
- Open an issue on GitHub: [Issues](https://github.com/ciefp/CiefpAIAssistant/issues)
- Or contact me via GitHub: [@ciefp](https://github.com/ciefp)

## License
GPLv2 — see [LICENSE](LICENSE).

## Author
**ciefp** — [github.com/ciefp](https://github.com/ciefp)

---

**Made with ❤️ by ciefp**