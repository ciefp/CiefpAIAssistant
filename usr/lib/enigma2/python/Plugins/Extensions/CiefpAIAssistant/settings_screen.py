from Screens.Screen import Screen
from Components.ConfigList import ConfigListScreen
from Components.config import (
    getConfigListEntry,
    configfile
)
from Components.ActionMap import ActionMap
from Components.Label import Label

from .settings import config
from .predefined import refresh_questions_config


class CiefpAISettings(Screen, ConfigListScreen):

    skin = """
    <screen name="CiefpAISettings"
        position="center,center"
        size="1200,820"
        title="CiefpAI Settings"
        backgroundColor="#101827">

        <widget name="config"
            position="50,80"
            size="1100,620"
            font="Regular;28"
            backgroundColor="#17263A"
        />

        <widget name="key_red"
            position="50,730"
            size="200,45"
            font="Regular;28"
            foregroundColor="#FFFFFF"
            backgroundColor="#FF2C2C"
            halign="center"
        />

        <widget name="key_green"
            position="950,730"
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

        self["key_red"] = Label("Cancel")
        self["key_green"] = Label("Save")

        self.list = [
            getConfigListEntry("Groq API Key:", config.plugins.ciefpai.api_key),
            getConfigListEntry("AI Model:", config.plugins.ciefpai.model),
            getConfigListEntry("Language:", config.plugins.ciefpai.language),
            getConfigListEntry("Questions file:", config.plugins.ciefpai.questions_file),
            getConfigListEntry("Conversation History:", config.plugins.ciefpai.history),
            getConfigListEntry("Maximum Tokens:", config.plugins.ciefpai.max_tokens),
            getConfigListEntry("Max Messages per Chat:", config.plugins.ciefpai.max_messages_per_chat),
            getConfigListEntry("Max Saved Chats:", config.plugins.ciefpai.max_saved_chats),
            getConfigListEntry("Weather Location:", config.plugins.ciefpai.weather_location),
            getConfigListEntry("Weather Use IP Location:", config.plugins.ciefpai.weather_use_ip),
        ]

        ConfigListScreen.__init__(self, self.list, session=session)

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions"],
            {
                "cancel": self.cancel,
                "red": self.cancel,
                "green": self.save
            },
            -2
        )

    def save(self):
        for entry in self.list:
            entry[1].save()
        refresh_questions_config()
        configfile.save()
        self.close(True)

    def cancel(self):
        for entry in self.list:
            entry[1].cancel()
        self.close(False)