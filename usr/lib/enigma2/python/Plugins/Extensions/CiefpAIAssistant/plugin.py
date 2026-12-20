from Plugins.Plugin import PluginDescriptor
from .main import CiefpAIMain
from .predefined import ensure_question_files

PLUGIN_VERSION = "1.1"
PLUGIN_NAME = "CiefpAI Assistant"

def main(session, **kwargs):
    ensure_question_files()
    session.open(CiefpAIMain)


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            name="{0} v{1}".format(PLUGIN_NAME, PLUGIN_VERSION),
            description="Your Enigma2. Your AI.",
            where=PluginDescriptor.WHERE_PLUGINMENU,
            icon="plugin.png",
            fnc=main
        )
    ]