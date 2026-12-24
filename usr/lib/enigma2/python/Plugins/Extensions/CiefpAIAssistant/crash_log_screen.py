import os
import time

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel

from .modules.log_analyzer import extract_crash_info, find_crash_logs


class CiefpAICrashLogScreen(Screen):

    skin = """
    <screen name="CiefpAICrashLogScreen"
        position="0,0"
        size="1920,1080"
        title="Crash Log Viewer"
        backgroundColor="#101827"
        flags="wfNoBorder">

        <widget name="header"
            position="50,20"
            size="1820,80"
            font="Regular;38"
            foregroundColor="#FFFFFF"
            backgroundColor="#17263A"
            valign="center"
            halign="left"
            />

        <widget name="content"
            position="50,120"
            size="1820,780"
            font="Regular;24"
            foregroundColor="#FFFFFF"
            backgroundColor="#17263A"
            scrollbarMode="showOnDemand"
            />

        <widget name="help"
            position="50,930"
            size="1820,50"
            font="Regular;22"
            foregroundColor="#A9BCD0"
            backgroundColor="#17263A"
            halign="center"
            />

        <widget name="status"
            position="50,1000"
            size="1820,40"
            font="Regular;22"
            foregroundColor="#45D6A0"
            backgroundColor="#17263A"
            halign="center"
            />
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self.session = session

        self["header"] = Label("Crash Log Viewer")
        self["content"] = ScrollLabel("Loading...")
        self["help"] = Label(
            "RED: Exit   GREEN: Ask AI   YELLOW: Save to file   UP/DOWN/CH+/-: Scroll"
        )
        self["status"] = Label("")

        self.crash_info = None
        self.traceback_text = ""

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "DirectionActions"],
            {
                "red": self.close,
                "green": self.ask_ai,
                "yellow": self.copy_to_clipboard,
                "cancel": self.close,
                "up": self.scroll_up,
                "down": self.scroll_down,
                "pageUp": self.scroll_page_up,
                "pageDown": self.scroll_page_down,
            },
            -1
        )
        self.onLayoutFinish.append(self.load_crash)

    def load_crash(self):
        paths = find_crash_logs()
        if not paths:
            self["content"].setText("No crash log found.\n\nChecked: /home/root/logs, /tmp, /var/log")
            self["status"].setText("No crash logs")
            self["help"].setText("EXIT: Close")
            return
        info = extract_crash_info()
        self.crash_info = info

        if not info or "error" in info:
            err = info.get("error", "Unknown error") if isinstance(info, dict) else "Unknown error"
            self["content"].setText("Error: " + str(err))
            return

        header = info.get("header") or {}
        lines = [
            "File: " + (info.get("path") or "N/A"),
            "",
            "Image: " + str(header.get("imageversion", "N/A")),
            "Model: " + str(header.get("model", "N/A")),
            "Skin: " + str(header.get("skin", "N/A")),
            "Date: " + str(header.get("crashdate", "N/A")),
            "",
            "Error: " + (info.get("error_type") or "N/A") + ": " + (info.get("message") or ""),
            "File: " + (info.get("file") or "N/A"),
            "Line: " + str(info.get("line") or "N/A"),
            "",
            "Traceback:",
            "",
            info.get("traceback") or "(no traceback)",
        ]
        self.traceback_text = "\n".join(lines)
        self["content"].setText(self.traceback_text)
        self["status"].setText("Crash log loaded")

    def ask_ai(self):
        if not self.crash_info or "error" in self.crash_info:
            return

        # Pošalji AI-ju kratak tekst sa crash info
        question = (
            "Analiziraj ovu grešku iz Enigma2 crash loga i objasni:\n"
            "1. Šta je greška\n"
            "2. Gde je greška (fajl, linija)\n"
            "3. Pokušaj da nađeš rešenje\n\n"
            "Crash info:\n"
            + self.traceback_text
        )

        self.close({"action": "ask_ai", "question": question})

    def copy_to_clipboard(self):
        """Sačuva crash info u tekst fajl (umesto clipboard-a)."""
        try:
            from .settings import DATA_DIR
            import os
            os.makedirs(DATA_DIR, exist_ok=True)
            path = os.path.join(DATA_DIR, "last_crash_info.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.traceback_text)
            self["status"].setText("Saved to " + path)
        except Exception as e:
            self["status"].setText("Save failed: " + str(e))

    def scroll_up(self):
        try:
            self["content"].moveUp()
        except Exception:
            self["content"].pageUp()

    def scroll_down(self):
        try:
            self["content"].moveDown()
        except Exception:
            self["content"].pageDown()

    def scroll_page_up(self):
        self["content"].pageUp()

    def scroll_page_down(self):
        self["content"].pageDown()


def main(session):
    session.open(CiefpAICrashLogScreen)