import os

from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap

from .predefined import load_questions, get_active_questions_file


PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(PLUGIN_DIR, "ciefpai.png")


class CiefpAIQuestions(Screen):

    skin = """
    <screen name="CiefpAIQuestions"
        position="0,0"
        size="1920,1080"
        title="Predefined Questions"
        backgroundColor="#101827"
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

        <widget name="list"
            position="50,130"
            size="1300,800"
            font="Regular;28"
            itemHeight="40"
            foregroundColor="#FFFFFF"
            backgroundColor="#17263A"
            scrollbarMode="showOnDemand"
            />

        <widget name="logo"
            pixmap="/usr/lib/enigma2/python/Plugins/Extensions/CiefpAIAssistant/ciefpai.png"
            position="1370,130"
            size="500,800"
            alphatest="on"
            />

        <widget name="help"
            position="50,950"
            size="1820,50"
            font="Regular;24"
            foregroundColor="#A9BCD0"
            backgroundColor="#17263A"
            halign="center"
            />

        <widget name="fileinfo"
            position="50,1010"
            size="1820,40"
            font="Regular;20"
            foregroundColor="#6F8BA8"
            backgroundColor="#17263A"
            halign="center"
            />
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self.session = session

        self["header"] = Label("Predefined Questions")
        self["list"] = MenuList([])
        self["logo"] = Pixmap()
        self["help"] = Label("OK: Select   EXIT: Close")
        self["fileinfo"] = Label("File: " + get_active_questions_file())

        self.questions = []

        self["actions"] = ActionMap(
            ["OkCancelActions"],
            {
                "ok": self.select,
                "cancel": self.close,
            },
            -1
        )

        self.load_logo()
        self.reload()

    def load_logo(self):
        if os.path.isfile(LOGO_PATH):
            try:
                self["logo"].instance.setPixmapFromFile(LOGO_PATH)
            except Exception:
                pass

    def reload(self):
        self.questions = load_questions()
        if not self.questions:
            self["list"].setList(["(No questions in file)"])
        else:
            self["list"].setList(self.questions)
        try:
            self["fileinfo"].setText("File: " + get_active_questions_file())
        except Exception:
            pass

    def select(self):
        if not self.questions:
            self.close(None)
            return
        idx = self["list"].getSelectedIndex()
        if idx < 0 or idx >= len(self.questions):
            self.close(None)
            return
        self.close(self.questions[idx])