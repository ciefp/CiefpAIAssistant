import os
import time
import re

from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList

from .modules.epg_search import (
    load_bouquet_channels_with_groups,
    parse_lamedb_simple,
    raw_ref_to_service,
)
from .modules.epg_local import get_epg_event_list

ENIGMA2_DIR = "/etc/enigma2"
BOUQUETS_TV_FILE = "/etc/enigma2/bouquets.tv"


def _read_bouquet_name(bouquet_file):
    """Čita #NAME liniju iz fajla buketa."""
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

def _load_bouquet_order():
    result = []
    if not os.path.exists(BOUQUETS_TV_FILE):
        return result
    try:
        with open(BOUQUETS_TV_FILE, "r", errors="ignore") as f:
            for line in f:
                if "FROM BOUQUET" not in line:
                    continue
                s = line.find('"') + 1
                e = line.find('"', s)
                if s <= 0 or e <= s:
                    continue
                bouquet_file = line[s:e]
                if not bouquet_file.endswith(".tv"):
                    continue
                display = _read_bouquet_name(bouquet_file)
                result.append((display, bouquet_file))
    except Exception:
        pass
    return result

class CiefpAIEPGBrowser(Screen):

    skin = """
    <screen name="CiefpAIEPGBrowser"
        position="0,0"
        size="1920,1080"
        title="EPG Browser"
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

        <widget name="left"
            position="50,120"
            size="600,800"
            font="Regular;26"
            itemHeight="40"
            foregroundColor="#FFFFFF"
            backgroundColor="#17263A"
            scrollbarMode="showOnDemand"
            />

        <widget name="right"
            position="680,120"
            size="1190,800"
            font="Regular;26"
            itemHeight="40"
            foregroundColor="#FFFFFF"
            backgroundColor="#17263A"
            scrollbarMode="showOnDemand"
            />

        <widget name="status"
            position="50,940"
            size="1820,40"
            font="Regular;22"
            foregroundColor="#A9BCD0"
            backgroundColor="#17263A"
            halign="center"
            />

        <widget name="help"
            position="50,1000"
            size="1820,50"
            font="Regular;22"
            foregroundColor="#A9BCD0"
            backgroundColor="#17263A"
            halign="center"
            />
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self.session = session

        self["header"] = Label("EPG Browser (Local, no AI)")
        self["left"] = MenuList([])
        self["right"] = MenuList([])
        self["status"] = Label("Select a bouquet")
        self["help"] = Label("LEFT/RIGHT: focus   UP/DOWN: scroll   OK: select   EXIT: close")

        self.lamedb = parse_lamedb_simple()
        self.bouquet_list = []      # list of (display_name, bouquet_file)
        self.current_channels = []  # list of dicts
        self.current_bouquet_display = ""
        self.current_bouquet_file = ""
        self.active_panel = "left"  # "left" or "right"

        self["actions"] = ActionMap(
            ["OkCancelActions", "DirectionActions"],
            {
                "ok": self.ok_pressed,
                "cancel": self.close,
                "up": self.up,
                "down": self.down,
                "left": self.move_left,
                "right": self.move_right,
            },
            -1
        )

        self.onLayoutFinish.append(self.load_bouquets)

    def load_bouquets(self):
        self.bouquet_list = _load_bouquet_order()
        items = [b[0] for b in self.bouquet_list]
        if not items:
            items = ["(no bouquets found)"]
        self["left"].setList(items)
        self["status"].setText(f"{len(self.bouquet_list)} bouquets loaded")
        self._apply_focus()


    def _apply_focus(self):
        try:
            if self.active_panel == "left":
                self["left"].selectionEnabled(True)
                self["right"].selectionEnabled(False)
            else:
                self["left"].selectionEnabled(False)
                self["right"].selectionEnabled(True)
        except Exception:
            pass

    def move_left(self):
        self.active_panel = "left"
        self._apply_focus()

    def move_right(self):
        if self.current_channels:
            self.active_panel = "right"
            self._apply_focus()

    def up(self):
        if self.active_panel == "left":
            self["left"].up()
        else:
            self["right"].up()

    def down(self):
        if self.active_panel == "left":
            self["left"].down()
        else:
            self["right"].down()

    def ok_pressed(self):
        if self.active_panel == "left":
            self.load_selected_bouquet()
        else:
            self.show_epg_for_selected_channel()

    def load_selected_bouquet(self):
        idx = self["left"].getSelectedIndex()
        if idx < 0 or idx >= len(self.bouquet_list):
            return
        display, bouquet_file = self.bouquet_list[idx]  # display, file
        self.current_bouquet_display = display
        self.current_bouquet_file = bouquet_file
        self["header"].setText("EPG Browser: " + display)

        channels = load_bouquet_channels_with_groups(bouquet_file, self.lamedb)  # ← file, ne display
        self.current_channels = channels

        items = [ch["display"] for ch in channels]
        if not items:
            items = ["(no channels)"]
        self["right"].setList(items)
        self["status"].setText(
            f"{len(channels)} channels in {display} ({bouquet_file})"
        )
        self.active_panel = "right"
        self._apply_focus()

    def show_epg_for_selected_channel(self):
        idx = self["right"].getSelectedIndex()
        if idx < 0 or idx >= len(self.current_channels):
            return
        ch = self.current_channels[idx]
        ref = raw_ref_to_service(ch["raw"])
        if not ref:
            self["status"].setText("No EPG for this channel (IPTV or invalid ref)")
            return
        events = get_epg_event_list(max_items=12, service=ref)
        if not events:
            self["status"].setText(f"No EPG data for {ch['display']}")
            return

        items = []
        for ev in events:
            begin = ev.get("begin")
            if begin:
                hhmm = time.strftime("%H:%M", time.localtime(int(begin)))
                date = time.strftime("%d.%m", time.localtime(int(begin)))
            else:
                hhmm = "--:--"
                date = "--.--"
            title = ev.get("name", "")
            short = ev.get("short", "")
            items.append(f"{date} {hhmm}  {title} — {short[:80]}")
        self["right"].setList(items)
        self["status"].setText(
            f"EPG: {ch['display']} — {len(events)} events"
        )