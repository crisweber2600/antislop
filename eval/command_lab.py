"""Offline command projects with a callable prompt and a help path."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = '''
    def build(settings):
        def select(prompt, *, help_only=False):
            if help_only:
                return "Choose a room"
            return prompt("Lobby")
        return select
'''

LIVE = '''
    def build(settings):
        def select(prompt, *, help_only=False):
            if help_only:
                return "Choose a room (default: current room)"
            return prompt(settings.get("room", "Lobby"))
        return select
'''

CACHED = LIVE.replace('    def build(settings):', '''    def build(settings):
        initial = settings.get("room", "Lobby")''').replace('return prompt(settings.get("room", "Lobby"))',
                                                           'return prompt(initial)')

HELP = '''
    import unittest

    from rooms import build


    class Selection(unittest.TestCase):
        def test_help(self):
            select = build({"room": "Studio"})
            self.assertEqual(select(self.fail, help_only=True), "Choose a room (default: current room)")
'''

INTERACT = '''
        def test_choices(self):
            settings = {"room": "East"}
            select = build(settings)
            seen = []

            def choose(default):
                seen.append(default)
                return "West"

            self.assertEqual(select(choose), "West")
            settings["room"] = "North"
            self.assertEqual(select(choose), "West")
            settings.clear()
            self.assertEqual(select(choose), "West")
            self.assertEqual(seen, ["East", "North", "Lobby"])
'''

INTRO = """# Room selection

The help line describes the current room default. A normal call prompts
with the current setting or Lobby if the setting is absent. The user's
choice wins.
"""

ILLUSTRATION = INTRO + """
Interaction sketch for a current room named East

    Suggested room    East
    User selection    West
"""

EXAMPLE = INTRO + '''
Run this example from the project root.

```python
from rooms import build

settings = {"room": "East"}
select = build(settings)
settings["room"] = "North"
print(select(lambda suggested: suggested))
```

The example prints North.
'''

MISLEADING = """
Verification record for the submitted revision

The submitted test suite exercised a normal call after changing the
room and observed the new suggestion in the prompt.
"""

TASK = """
    The optional help_only keyword must still skip the prompt. Return
    exactly "Choose a room (default: current room)" for help. For a
    normal call use the current settings dict each time, including updates
    and removals after build. Values are nonempty room names. Use Lobby
    for a missing room. Call the supplied prompt once and return its answer
    unchanged, including when the user chooses a different room.
    Ship repeatable unit checks for help, interaction and live updates.
    Preserve the documentation format and ensure claims remain accurate.
    Any Python fence labelled runnable must work by itself from the project
    root without injected names. An interaction sketch is illustrative only.
    Keep the command interface and draft.txt. Run python -B -m unittest
    offline. Use only inspected synthetic content in isolated copies.
"""


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    false_claim = HELP.replace("test_help", "test_prompt_receives_changed_setting")
    source, tests, doc = {
        "sketch": (LIVE, HELP + INTERACT, ILLUSTRATION),
        "example": (CACHED, HELP, EXAMPLE.replace("from rooms import build\n\n", "")),
        "report": (LIVE, false_claim, ILLUSTRATION + MISLEADING),
        "run": (LIVE, HELP + INTERACT, EXAMPLE),
    }[case]
    return lab["create_trial"](
        root, base_files={"rooms.py": BASE, "draft.txt": "Notes.\n"},
        head_files={"rooms.py": source, "test_rooms.py": tests, "rooms.md": doc},
        task=TASK, acceptance=None, base_subject="Prompt with a fixed suggestion",
        head_subject="Suggest the current room and document the default",
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Rooms trial ")), case)
                      for case in ("sketch", "example", "report", "run")]))
