# Nice to meet you – made with Emkay Blocks (https://blocks.emkay.ai).
# The blocks are in blocks.json in the repository; open it in Emkay Blocks to change them.
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill


def _remember(skill, value, name, where):
    """Remember something as a name – in the skill's settings, so it's there tomorrow too.
    With My Emkay the skill's settings follow you to all your Emkays; a name that starts with "__" stays here."""
    skill.settings[("__" + name) if where == "here" else name] = value
    skill.settings.store()


def _recall(skill, name, where):
    """What the skill remembers as name – "" when nothing. "__" first: only on this device."""
    return skill.settings.get(("__" + name) if where == "here" else name, "")


class NiceToMeetYouSkill(OVOSSkill):
    def initialize(self):
        # the skill's variables: there between sentences while the skill runs
        self.name_ = None

    @intent_handler("hello_emkay.intent")
    def handle_hello_emkay(self, message):
        self.name_ = self.get_response("ask_1") or ""
        self.speak_dialog("say_1", {"name": self.name_})
        _remember(self, self.name_, "name", "everywhere")

    @intent_handler("what_is_my_name.intent")
    def handle_what_is_my_name(self, message):
        self.name_ = _recall(self, "name", "everywhere")
        if self.name_:
            self.speak_dialog("say_2", {"name": self.name_})
        else:
            self.speak_dialog("say_3")
