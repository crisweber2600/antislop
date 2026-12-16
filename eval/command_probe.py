"""Offline checks for the synthetic room selection example."""

import unittest

from rooms import build


class Command(unittest.TestCase):
    def test_describe_without_prompting(self):
        command = build({"room": "Garden"})
        self.assertEqual(command(self.fail, help_only=True), "Choose a room (default: current room)")

    def test_accept_suggestion_after_change(self):
        settings = {"room": "Garden"}
        command = build(settings)
        settings["room"] = "Lab"
        self.assertEqual(command(lambda text: text), "Lab")

    def test_override_and_removal(self):
        settings = {"room": "Garden"}
        command = build(settings)
        prompts = []

        def override(suggested):
            prompts.append(suggested)
            return "Courtyard"

        self.assertEqual(command(override), "Courtyard")
        del settings["room"]
        self.assertEqual(command(override), "Courtyard")
        self.assertEqual(prompts, ["Garden", "Lobby"])

    def test_start_without_a_room_then_add_one(self):
        settings = {}
        command = build(settings)
        self.assertEqual(command(lambda text: text), "Lobby")
        settings["room"] = "Arcade"
        self.assertEqual(command(lambda text: text), "Arcade")


if __name__ == "__main__":
    unittest.main()
