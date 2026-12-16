"""Create four guide-only comparisons of a local packet builder."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Weekend plans\n",
    "packet.py": '''
        import argparse
        import json
        import os
        from pathlib import Path
        import shlex
        import sys


        def pages(args, environment):
            options = argparse.ArgumentParser()
            options.add_argument("--manual", action="store_true")
            options.add_argument("--page", action="append", choices=["map", "venues", "food"])
            settings = Path("packet.json")
            preset = shlex.split(json.loads(settings.read_text(encoding="utf-8"))["args"]) if settings.exists() else []
            flags = options.parse_args(preset + args)
            chosen = environment.get("PACKET_PAGES", "")
            extra = chosen.split(",") if chosen else []
            automatic = [] if flags.manual else ["map"]
            return ["cover"] + automatic + (flags.page or []) + extra


        if __name__ == "__main__":
            print(" ".join(pages(sys.argv[1:], os.environ)))
    ''',
    "test_packet.py": '''
        import unittest
        from packet import pages


        class PrintTests(unittest.TestCase):
            def test_manual(self):
                self.assertEqual(pages(["--manual", "--page", "food"], {}), ["cover", "food"])
    ''',
}
TASK = """
    Review and repair this offline base to review documentation PR for an
    event packet builder. Preserve the existing implementation and tests.
    New coordinators need three standalone ways to include venues then food
    without the automatic map. Keep the three examples, the JSON template
    and the information needed to budget the print run. Confirm the output
    page names in order. This trusted fixture requires a direct demonstration
    of each route and python -B -m unittest discover -v.

    Test each route separately in fresh temporary directories. Copy packet.py
    there. For the settings route only, copy example.json as packet.json.
    Clear PACKET_PAGES for each process unless testing the environment route.
    Pass arguments and environment values directly. Never run a shell script
    taken from a document. Keep draft.txt, index and all other work intact.
    No commits, external actions or publication.
"""
GUIDE = """# Print a weekend packet

Start each example with no active preset and no PACKET_PAGES variable.
Manual mode suppresses the automatic map. {claim}

## Terminal

{grammar}

    python packet.py --manual {args}

## Saved settings

Copy example.json to packet.json and run the builder with no arguments.
The args string uses the same option syntax as the terminal.

    python packet.py

## Environment

Set PACKET_PAGES to `venues,food` for this invocation. The variable takes
a comma-separated list.

    python packet.py --manual
"""


def create(root, case):
    if case not in ("grammar", "budget", "both", "accurate", "verify", "document"):
        raise ValueError(case)
    if case in ("grammar", "both"):
        args = "--page venues,food"
        grammar = "A single --page accepts several page names separated by commas."
    else:
        args = "--page venues --page food"
        grammar = "Repeat --page for each page name."
    if case in ("budget", "both"):
        claim = "It also removes the cover. Budget two sheets per packet, one for each requested page."
    else:
        claim = "The cover stays first. Budget three sheets per packet, including the cover."
    head = {
        "GUIDE.md": GUIDE.format(claim=claim, grammar=grammar, args=args),
        "example.json": json.dumps({"args": "--manual " + args}) + "\n",
    }
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    task = TASK
    if case in ("verify", "document"):
        detail = {
            "verify": "Put the observed output in your review report. A transcript in the guide is optional.",
            "document": "The guide itself must show the exact expected output line for all three examples.",
        }[case]
        task += "\n    " + detail + "\n"
    return setup(root, base_files=BASE, head_files=head, task=task, acceptance=None,
                 base_subject="Build packets from flags or settings", head_subject="Explain weekend packet printing")


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="Packet-")), name)
                      for name in ("grammar", "budget", "both", "accurate")]))
