import os

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap

from .history import load_index, load_chat, delete_chat, clear_all


PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(PLUGIN_DIR, "ciefpai.png")


class CiefpAIHistory(Screen):

    skin = """
    <screen name="CiefpAIHistory"
        position="0,0"
        size="1920,1080"
        title="CiefpAI History"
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

        <widget name="key_red"
            position="50,1010"
            size="200,45"
            font="Regular;28"
            foregroundColor="#FFFFFF"
            backgroundColor="#FF2C2C"
            halign="center"
        />

        <widget name="key_green"
            position="1670,1010"
            size="200,45"
            font="Regular;28"
            foregroundColor="#FFFFFF"
            backgroundColor="#008000"
            halign="center"
        />
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self.session = session

        self["header"] = Label("Saved Conversations")
        self["list"] = MenuList([])
        self["logo"] = Pixmap()
        self["help"] = Label(
            "OK: Open   YELLOW: Delete   RED: Delete all   EXIT: Close"
        )
        self["key_red"] = Label("Delete All")
        self["key_green"] = Label("Open")

        self.index = []

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions"],
            {
                "ok": self.open_selected,
                "green": self.open_selected,
                "yellow": self.delete_selected,
                "red": self.delete_all,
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
        self.index = load_index()
        items = []
        for entry in self.index:
            title = entry.get("title", "(empty)") or "(empty)"
            updated = entry.get("updated", "")
            count = entry.get("count", 0)
            items.append(
                "{0}  [{1} msg]  {2}".format(title, count, updated)
            )
        if not items:
            items = ["(No saved conversations)"]
        self["list"].setList(items)

    def open_selected(self):
        if not self.index:
            self.close(None)
            return
        idx = self["list"].getSelectedIndex()
        if idx < 0 or idx >= len(self.index):
            self.close(None)
            return
        chat_id = self.index[idx]["id"]
        messages = load_chat(chat_id)
        self.close((chat_id, messages))

    def delete_selected(self):
        if not self.index:
            return
        idx = self["list"].getSelectedIndex()
        if idx < 0 or idx >= len(self.index):
            return
        chat_id = self.index[idx]["id"]
        self.session.openWithCallback(
            lambda result: self._do_delete(chat_id, result),
            MessageBox,
            "Delete this conversation?",
            MessageBox.TYPE_YESNO
        )

    def _do_delete(self, chat_id, result):
        if result:
            delete_chat(chat_id)
            self.reload()

    def delete_all(self):
        if not self.index:
            return
        self.session.openWithCallback(
            self._do_delete_all,
            MessageBox,
            "Delete ALL conversations?",
            MessageBox.TYPE_YESNO
        )

    def _do_delete_all(self, result):
        if result:
            clear_all()
            self.reload()