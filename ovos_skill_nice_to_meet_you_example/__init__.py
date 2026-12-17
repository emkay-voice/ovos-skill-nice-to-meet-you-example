# Nice to meet you – made with Emkay Blocks (https://blocks.emkay.ai).
# The blocks are in blocks.json in the repository; open it in Emkay Blocks to change them.
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill


def _face_expression(skill, name, seconds):
    """An expression on Emkay's face for a moment – happy, laughing, a wink … (ovos.face.expression). Inside *Emkay does these expressions* it is one of the steps."""
    from ovos_bus_client.message import Message
    step = {"name": name, "seconds": max(0.3, min(30.0, float(seconds or 2)))}
    building = getattr(skill, "_face_steps_building", None)
    if building is not None:
        building.append(step)
    else:
        skill.bus.emit(Message("ovos.face.expression", step))


def _page_add(skill, node):
    """Put a part on the page being made – or, outside *show a page*, show it on a page of its own."""
    stack = getattr(skill, "_page_stack", None)
    if stack:
        stack[-1].append(node)
    else:
        _page_show(skill, [node])


def _page_begin(skill):
    """Start a page (or a row on it): the parts after this go on it."""
    if getattr(skill, "_page_stack", None) is None:
        skill._page_stack = []
    skill._page_stack.append([])


def _page_end(skill):
    """The parts put on the page (or the row) since _page_begin."""
    stack = getattr(skill, "_page_stack", None)
    return stack.pop() if stack else []


def _page_show(skill, nodes):
    """Show a page made of blocks on the screen (ovos-page/1, as SYSTEM_page). A tap on one of its buttons is as if its words were said."""
    import time
    from ovos_bus_client.message import Message

    def tidy(parts):
        out = []
        for n in parts:
            if n.get("type") == "row":
                n = {**n, "children": tidy(n.get("children") or [])}
            if n.get("type") == "button":
                if out and out[-1].get("type") == "buttons":
                    out[-1]["children"].append(n)
                    continue
                n = {"type": "buttons", "children": [n]}
            out.append(n)
        return out

    flat = []
    for n in nodes:
        flat += (n.get("children") or []) if n.get("type") == "row" else [n]
    skill.gui["page"] = {"format": "ovos-page/1", "align": "top", "children": tidy(nodes)}
    # for a screen that doesn't know pages: the heading and the texts
    skill.gui["title"] = next((n["text"] for n in flat if n.get("type") == "heading"), "")
    skill.gui["text"] = "\n".join(n["text"] for n in flat if n.get("type") in ("text", "big", "markdown"))
    if not getattr(skill, "_page_taps", None):
        skill._page_taps = {"words": "", "at": 0.0}

        def tapped(message):
            if message.msg_type == "gui.interaction":
                if message.data.get("namespace") != skill.skill_id or message.data.get("event") != "say":
                    return
                data = message.data.get("data") or {}
            else:
                data = message.data or {}
            words = str(data.get("utterance") or "").strip()
            last = skill._page_taps
            # the same tap can come both ways (ovos-gui and GUI-1): once is enough
            if not words or (words == last["words"] and time.monotonic() - last["at"] < 1.5):
                return
            last["words"], last["at"] = words, time.monotonic()
            skill.bus.emit(Message("recognizer_loop:utterance", {"utterances": [words], "lang": skill.lang}))

        skill.add_event(f"{skill.skill_id}.say", tapped)
        skill.add_event("gui.interaction", tapped)
    skill.gui.show_page("SYSTEM_page")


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
        _face_expression(self, "happy", 2)
        _page_begin(self)
        try:
            _page_add(self, {"type": "heading", "text": self.load_lang(lang=self.lang).render_dialog("page_1", {"name": self.name_})})
        finally:
            _page_parts = _page_end(self)
        _page_show(self, _page_parts)
        _remember(self, self.name_, "name", "everywhere")

    @intent_handler("what_is_my_name.intent")
    def handle_what_is_my_name(self, message):
        self.name_ = _recall(self, "name", "everywhere")
        if self.name_:
            self.speak_dialog("say_2", {"name": self.name_})
            _face_expression(self, "proud", 2)
        else:
            self.speak_dialog("say_3")
            _face_expression(self, "shy", 2)
