from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Screens.ChoiceBox import ChoiceBox
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel
from Components.Input import Input
from Components.Pixmap import Pixmap
from enigma import eTimer
import os
import shutil

from enigma import eTimer, eConsoleAppContainer
from Screens.MessageBox import MessageBox
from . import settings
from .settings import config
from .ai_engine import GroqAI
from .history import (
    load_chat, save_chat, new_chat_id, load_index
)
from .settings_screen import CiefpAISettings
from .history_screen import CiefpAIHistory
from .questions_screen import CiefpAIQuestions
from .epg_browser_screen import CiefpAIEPGBrowser
from .predefined import ensure_question_files, refresh_questions_config
try:
    from .crash_log_screen import CiefpAICrashLogScreen
except Exception as e:
    print("[CiefpAI] crash_log_screen import error:", e)
    CiefpAICrashLogScreen = None
import re

PLUGIN_VERSION = "1.4"

UPDATE_VERSION_URL = (
    "https://raw.githubusercontent.com/ciefp/CiefpAIAssistant/main/version.txt"
)
UPDATE_COMMAND = (
    "wget -q --no-check-certificate "
    "https://raw.githubusercontent.com/ciefp/CiefpAIAssistant/main/installer.sh "
    "-O - | /bin/sh"
)

def _clean_markdown(text):
    """
    Uklanja markdown formatiranje iz teksta za lepši prikaz u ScrollLabel.
    - **bold** / __bold__ -> bold
    - *italic* / _italic_ -> italic
    - `code` -> code
    - ```...``` blokovi -> uklonjeni
    - 【...】 reference -> uklonjene
    - markdown tabele | ... | -> ostaju kao tekst (samo se uklone separatori |---|)
    """
    if not text:
        return text
    s = text
    # ukloni ``` blokove
    s = re.sub(r'```[a-zA-Z0-9]*\n?', '', s)
    # ukloni 【...】 reference
    s = re.sub(r'【[^】]*】', '', s)
    # ukloni **bold** i __bold__
    s = re.sub(r'\*\*(.+?)\*\*', r'\1', s)
    s = re.sub(r'__(.+?)__', r'\1', s)
    # ukloni *italic* i _italic_ (ali ne diraj reči sa donjom crtom)
    s = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'\1', s)
    # ukloni `code`
    s = re.sub(r'`(.+?)`', r'\1', s)
    # ukloni markdown tabelarne separatore |---|---|
    s = re.sub(r'\|[\s\-:|]+\|', '', s)
    s = re.sub(r'<br\s*/?>', '\n', s, flags=re.IGNORECASE)
    s = re.sub(r'^\s*\|.*\|\s*$', '', s, flags=re.MULTILINE)
    # ukloni višak praznih linija (3+ -> 2)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s

class CiefpAIMain(Screen):

    skin = """
    <screen name="CiefpAIMain"
        position="0,0"
        size="1920,1080"
        title="CiefpAI Assistant"
        backgroundColor="#011a2e"
        flags="wfNoBorder">

        <widget name="header"
            position="50,20"
            size="1820,80"
            font="Regular;42"
            foregroundColor="#FFFFFF"
            backgroundColor="#17263A"
            valign="center"
            halign="left"
            />

        <widget name="status"
            position="1450,105"
            size="420,40"
            font="Regular;23"
            foregroundColor="#45d658"
            backgroundColor="#011a2e"
            halign="right"
            />

        <widget name="chat"
            position="50,155"
            size="1820,730"
            font="Regular;27"
            foregroundColor="#FFFFFF"
            backgroundColor="#17263A"
            scrollbarMode="showOnDemand"
            />

        <widget name="input"
            position="50,905"
            size="1500,85"
            font="Regular;30"
            foregroundColor="#FFFFFF"
            backgroundColor="#24364D"
            />
            
        <widget name="update_status"
            position="1300,1010"
            size="200,45"
            font="Regular;24"
            foregroundColor="#ffcc00"
            backgroundColor="#011a2e"
            halign="right"
            valign="center"
            transparent="1"
            />    

        <widget name="logo"
            pixmap="/usr/lib/enigma2/python/Plugins/Extensions/CiefpAIAssistant/logo.png"
            position="1570,905"
            size="320,150"
            alphatest="on"
            />
            
        <widget name="help"
            position="50,1010"
            size="1250,45"
            font="Regular;24"
            foregroundColor="#03a819"
            backgroundColor="#011a2e"
            halign="center"
            />

    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self.session = session
        ensure_question_files()
        refresh_questions_config()

        self["header"] = Label(
            "CiefpAI Assistant  |  Your Enigma2. Your AI."
        )
        self["status"] = Label("Checking configuration...")

        self["logo"] = Pixmap()
        self["chat"] = ScrollLabel(
            "Welcome to CiefpAI Assistant!\n\n"
            "Enter your question below."
        )
        self["input"] = Input("", maxSize=500)
        self["help"] = Label(
            "OK: Menu   GREEN: Send   "
            "YELLOW: New chat   BLUE: Settings   "
            "INFO/MENU: History   EXIT: Close"
        )
        self["update_status"] = Label("")
        self.version_check_in_progress = False
        self.version_buffer = b""

        self.container = eConsoleAppContainer()
        self.container.appClosed.append(self.command_finished)
        self.container.dataAvail.append(self.version_data_avail)
        
        self.ai = GroqAI()
        self.chat_id = new_chat_id()
        self.messages = []


        self.pending_result = None
        self.busy = False

        self.poll_timer = eTimer()
        self.poll_timer.callback.append(self.check_result)
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "DirectionActions", "InfoActions", "MenuActions"],
            {
                "ok": self.open_choice_menu,
                "green": self.send_message,
                "yellow": self.new_chat,
                "blue": self.open_settings,
                "info": self.open_history,
                "menu": self.open_history,  # ← dodato: MENU takođe otvara History
                "cancel": self.close_screen,
                "up": self.scroll_up,
                "down": self.scroll_down,
                "pageUp": self.scroll_page_up,
                "pageDown": self.scroll_page_down,
            },
            -1
        )

        self.onClose.append(self.__onClose)
        self.onLayoutFinish.append(self._on_layout_finish)

        self.refresh_status()
        self.onLayoutFinish.append(self.check_for_updates)

    def _on_layout_finish(self):
        self.update_chat()

    def refresh_status(self):
        if self.busy:
            self["status"].setText("AI THINKING...")
        elif self.ai.api_key:
            self["status"].setText("AI READY")
        else:
            self["status"].setText("API KEY NOT CONFIGURED")

    # === UPDATE SYSTEM METHODS ===

    def check_for_updates(self):
        """Proveri da li postoji nova verzija plugina."""
        if self.version_check_in_progress:
            return
        self.version_check_in_progress = True
        self.version_buffer = b""
        self.showUpdateStatus("Checking update...")
        try:
            self.container.execute(
                "wget -q --no-check-certificate -O - " + UPDATE_VERSION_URL
            )
        except Exception as e:
            self.version_check_in_progress = False
            self.showUpdateStatus("Update error")
            print("[CiefpAI-UPDATE] Error starting update check:", e)

    def version_data_avail(self, data):
        """Prima podatke od wget komande (version.txt)."""
        if not self.version_check_in_progress:
            return
        self.version_buffer += data

    def command_finished(self, retval):
        """Obradi završetak wget komande za proveru verzije ili update."""
        if not self.version_check_in_progress:
            # Ovo je kraj update komande
            self.update_completed(retval)
            return

        self.version_check_in_progress = False

        if retval == 0:
            try:
                remote_version = self.version_buffer.decode("utf-8").strip()
                print("[CiefpAI-UPDATE] Remote:", remote_version, "Local:", PLUGIN_VERSION)

                if remote_version and remote_version > PLUGIN_VERSION:
                    self.showUpdateStatus(f"Update v{remote_version} available!")
                    self.session.openWithCallback(
                        self.start_update,
                        MessageBox,
                        "New version available!\n\n"
                        "Current: v" + PLUGIN_VERSION + "\n"
                                                        "Available: v" + remote_version + "\n\n"
                                                                                          "Install now?",
                        MessageBox.TYPE_YESNO
                    )
                else:
                    self.showUpdateStatus("Up to date")
            except Exception as e:
                print("[CiefpAI-UPDATE] Error parsing version:", e)
                self.showUpdateStatus("Version error")
        else:
            self.showUpdateStatus("No internet")

    def start_update(self, answer):
        """Pokreni update ako je korisnik potvrdio."""
        if not answer:
            self.showUpdateStatus("Update cancelled")
            return
        try:
            self.showUpdateStatus("Updating...")
            self.container.execute(UPDATE_COMMAND)
        except Exception as e:
            print("[CiefpAI-UPDATE] Error starting update:", e)
            self.showUpdateStatus("Update error")

    def update_completed(self, retval):
        """Obradi završetak update-a."""
        if retval == 0:
            self.session.openWithCallback(
                self.restart_plugin,
                MessageBox,
                "Update successful!\n\nRestart plugin now?",
                MessageBox.TYPE_YESNO
            )
        else:
            self.showUpdateStatus("Update failed")
            self.session.open(
                MessageBox,
                "Update failed! Please try again later.",
                MessageBox.TYPE_ERROR
            )

    def restart_plugin(self, answer):
        """Restartuje plugin ako je korisnik potvrdio."""
        if answer:
            self.close()
            self.session.open(CiefpAIMain)
        else:
            self.showUpdateStatus("Restart needed")

    def showUpdateStatus(self, text=""):
        """Prikazuje tekst u update_status labelu."""
        if "update_status" not in self:
            return
        if text:
            self["update_status"].setText(text)
        else:
            self["update_status"].setText("")

    def open_choice_menu(self):
        if self.busy:
            return
        choices = [
            ("Open Virtual Keyboard", "keyboard"),
            ("Open Predefined Questions", "questions"),
            ("EPG Browser (local, no AI)", "epg_browser"),
            ("Crash Log Viewer (local)", "crash_log"),  # ← NOVO
        ]
        self.session.openWithCallback(
            self.choice_callback,
            ChoiceBox,
            title="CiefpAI Assistant",
            list=choices
        )

    def choice_callback(self, choice):
        if choice is None:
            return
        action = choice[1]
        if action == "keyboard":
            self.open_keyboard()
        elif action == "questions":
            self.open_questions()
        elif action == "epg_browser":
            self.open_epg_browser()
        elif action == "crash_log":
            self.open_crash_log_viewer()

    def open_epg_browser(self):
        if self.busy:
            return
        self.session.open(CiefpAIEPGBrowser)

    def open_questions(self):
        if self.busy:
            return
        self.session.openWithCallback(
            self.questions_callback,
            CiefpAIQuestions
        )

    def questions_callback(self, question=None):
        if not question:
            return
        self["input"].setText(question)

    def open_settings(self):
        if self.busy:
            return
        self.session.openWithCallback(
            self.settings_callback,
            CiefpAISettings
        )

    def settings_callback(self, result):
        self.ai.reload()
        self.refresh_status()

    def open_history(self):
        if self.busy:
            return
        self.session.openWithCallback(
            self.history_callback,
            CiefpAIHistory
        )

    def history_callback(self, result=None):
        if not result:
            return
        if not isinstance(result, tuple) or len(result) != 2:
            return
        chat_id, messages = result
        self.chat_id = chat_id
        self.messages = messages
        self.update_chat()
        self["status"].setText("LOADED FROM HISTORY")

    def open_crash_log_viewer(self):
        if self.busy:
            return
        self.session.openWithCallback(
            self.crash_log_callback,
            CiefpAICrashLogScreen
        )

    def crash_log_callback(self, result=None):
        if not result:
            return
        if isinstance(result, dict) and result.get("action") == "ask_ai":
            question = result.get("question", "")
            if question:
                self["input"].setText(question)
                self.send_message()

    def open_keyboard(self):
        if self.busy:
            return
        self.session.openWithCallback(
            self.keyboard_callback,
            VirtualKeyBoard,
            title="Enter your question",
            text=self["input"].getText()
        )

    def keyboard_callback(self, result):
        if result is not None:
            self["input"].setText(result)

    def send_message(self):
        if self.busy:
            return

        question = self["input"].getText().strip()
        if not question:
            return

        self["input"].setText("")

        self.messages.append({
            "role": "user",
            "content": question
        })
        self.update_chat()

        self.busy = True
        self.refresh_status()

        self.ai.ask(self.messages, self.ai_callback)
        self.poll_timer.start(500, True)

    def ai_callback(self, answer, error):
        self.pending_result = (answer, error)

    def check_result(self):
        if self.pending_result is None:
            if self.busy:
                self.poll_timer.start(500, True)
            return

        answer, error = self.pending_result
        self.pending_result = None
        self.busy = False

        if error:
            self.messages.append({
                "role": "assistant",
                "content": "Error: " + error
            })
            self["status"].setText("AI ERROR")
        else:
            self.messages.append({
                "role": "assistant",
                "content": answer
            })

        max_msgs = config.plugins.ciefpai.max_messages_per_chat.value
        if len(self.messages) > max_msgs:
            self.messages = self.messages[-max_msgs:]

        if config.plugins.ciefpai.history.value:
            if not self.chat_id:
                self.chat_id = new_chat_id()
            save_chat(self.chat_id, self.messages)

        self.update_chat()
        self.refresh_status()

        if not error and getattr(self.ai, "last_was_fallback", False):
            short_name = getattr(self.ai, "last_model_used", "").split("/")[-1]
            if short_name:
                self["status"].setText("FALLBACK: " + short_name)

    def update_chat(self):
        lines = []
        for message in self.messages:
            name = "YOU" if message["role"] == "user" else "CiefpAI"
            content = message["content"]
            if message["role"] != "user":
                content = _clean_markdown(content)
            lines.append(name + ":\n" + content + "\n")
        self["chat"].setText("\n".join(lines))
        try:
            self["chat"].lastPage()
        except Exception:
            pass

    def new_chat(self):
        if self.busy:
            return
        self.messages = []
        self.chat_id = new_chat_id()
        self.update_chat()
        self["status"].setText("NEW CHAT")

    def scroll_up(self):
        self["chat"].pageUp()

    def scroll_down(self):
        self["chat"].pageDown()

    def scroll_page_up(self):
        self["chat"].pageUp()

    def scroll_page_down(self):
        self["chat"].pageDown()

    def close_screen(self):
        self.poll_timer.stop()
        self.close()

    def __onClose(self):
        self.poll_timer.stop()