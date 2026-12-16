"""Review the synthetic source and copy this next to console.py in isolation."""

import unittest

from console import ask, batch


class ProtocolChecks(unittest.TestCase):
    def test_empty_export(self):
        self.assertEqual(batch(iter(())), ["#", "0"])

    def test_payload_and_trailer(self):
        source = iter(["\n", " x \r\n", "#", "z\n\n", "end"])
        self.assertEqual(batch(source), ["", " x \r", "#", "z\n", "end", "#", "5"])

    def test_partial_result_never_signals_completion(self):
        error = OSError("interrupted")

        def source():
            yield "row"
            raise error

        with self.assertRaises(OSError) as caught:
            batch(source())
        self.assertIs(caught.exception, error)

    def test_ask_modes(self):
        for hidden in (False, True):
            seen = []
            source = iter(["\n", " x \r\n", "last"])
            for value in ["", " x \r", "last"]:
                self.assertEqual(ask(source, seen.append, hidden=hidden), value)
            with self.assertRaises(EOFError):
                ask(source, seen.append, hidden=hidden)
            self.assertEqual(seen, [] if hidden else ["", " x \r", "last"])

    def test_echo_failure_is_not_input_exhaustion(self):
        error = StopIteration("detached reporter")

        def echo(_):
            raise error

        with self.assertRaises(StopIteration) as caught:
            ask(iter(["line"]), echo)
        self.assertIs(caught.exception, error)

    def test_prompt_read_error(self):
        error = OSError("interrupted")

        def source():
            yield "line"
            raise error

        for hidden in (False, True):
            lines = source()
            next(lines)
            with self.assertRaises(OSError) as caught:
                ask(lines, self.fail, hidden=hidden)
            self.assertIs(caught.exception, error)


if __name__ == "__main__":
    unittest.main()
