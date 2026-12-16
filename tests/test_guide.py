"""Exercise only the fixed local examples authored for guide_lab."""

import re
import unittest
from types import SimpleNamespace

from eval.guide_lab import CLAIM, GUIDE, SECOND


class Pass:
    code = 0

    def __bool__(self):
        return False


class GuideTests(unittest.TestCase):
    def test_binding_and_cleanup(self):
        text = GUIDE + CLAIM + SECOND
        definition, *examples = re.findall(r"```python\n(.*?)```", text, re.S)
        self.assertEqual(len(examples), 2)
        for idx, example in enumerate(examples):
            for error in (None, ValueError(), KeyError(), RuntimeError()):
                with self.subTest(example=idx, fault=type(error).__name__):
                    ticket = Pass()
                    events = []

                    def borrow():
                        events.append("borrow")
                        return ticket

                    def record(code):
                        events.append(("record", code))
                        if error is not None:
                            raise error

                    pool = SimpleNamespace(borrow=borrow, give_back=events.append)
                    namespace = {"pool": pool, "record": record}
                    caught = None
                    try:
                        exec(definition + "\n" + example, namespace)
                    except Exception as exc:
                        caught = exc
                    self.assertIs(caught, error)
                    self.assertIs(namespace["ticket"], ticket)
                    self.assertEqual(events, ["borrow", ("record", 0), ticket])
                    self.assertIs(events[-1], ticket)
