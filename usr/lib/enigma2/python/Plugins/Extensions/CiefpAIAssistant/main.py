from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Screens.ChoiceBox import ChoiceBox
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel
from Components.Input import Input
from Components.Pixmap import Pixmap
from enigma import eTimer

from . import settings
from .settings import config
from .ai_engine import GroqAI
from .history import (
    load_chat, save_chat, new_chat_id, load_index
)
from .settings_screen import CiefpAISettings
from .history_screen import CiefpAIHistory
from .history import new_chat_id, save_chat
from .questions_screen import CiefpAIQuestions
from .epg_browser_screen import CiefpAIEPGBrowser
from .predefined import ensure_question_files, refresh_questions_config
import re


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

        <widget name="logo"
            pixmap="/usr/lib/enigma2/python/Plugins/Extensions/CiefpAIAssistant/logo.png"
            position="1570,905"
            size="320,150"
            alphatest="on"
            />
            
        <widget name="help"
            position="50,1010"
            size="1500,45"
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

    def _on_layout_finish(self):
        self.update_chat()

    def refresh_status(self):
        if self.busy:
            self["status"].setText("AI THINKING...")
        elif self.ai.api_key:
            self["status"].setText("AI READY")
        else:
            self["status"].setText("API KEY NOT CONFIGURED")

    def open_choice_menu(self):
        if self.busy:
            return
        choices = [
            ("Open Virtual Keyboard", "keyboard"),
            ("Open Predefined Questions", "questions"),
            ("EPG Browser (local, no AI)", "epg_browser"),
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