from Plugins.Plugin import PluginDescriptor
from .main import CiefpAIMain
from .predefined import ensure_question_files


def main(session, **kwargs):
    ensure_question_files()
    session.open(CiefpAIMain)


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            name="CiefpAI Assistant",
            description="Your Enigma2. Your AI.",
            where=PluginDescriptor.WHERE_PLUGINMENU,
            icon="plugin.png",
            fnc=main
        )
    ]