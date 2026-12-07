"""tests for the pure / safety-critical parts of `hey`. no Ollama or desktop needed.
run:  python3 -m unittest discover -s tests -v
"""
import importlib.machinery
import importlib.util
import os
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_loader = importlib.machinery.SourceFileLoader("hey", os.path.join(ROOT, "hey"))
_spec = importlib.util.spec_from_loader("hey", _loader)
hey = importlib.util.module_from_spec(_spec)
_loader.exec_module(hey)

FAKE_APPS = {
    "discord": ("Discord", ["discord"]),
    "steam": ("Steam", ["steam"]),
    "firefox": ("Firefox", ["firefox"]),
    "konsole": ("Konsole", ["konsole"]),
    "dolphin": ("Dolphin", ["dolphin"]),
    "proton vpn": ("Proton VPN", ["protonvpn-app"]),
    "visual studio code": ("Visual Studio Code", ["code"]),
    "code": ("Visual Studio Code", ["code"]),
}


class ParseDuration(unittest.TestCase):
    def test_minutes(self):
        self.assertEqual(hey.parse_duration("set a timer for 5 minutes"), 5)

    def test_short_units(self):
        self.assertEqual(hey.parse_duration("timer 10m"), 10)
        self.assertEqual(hey.parse_duration("timer 2h"), 120)

    def test_combined(self):
        self.assertEqual(hey.parse_duration("1 hour 30 minutes"), 90)

    def test_seconds(self):
        self.assertAlmostEqual(hey.parse_duration("30 seconds"), 0.5)

    def test_words(self):
        self.assertEqual(hey.parse_duration("remind me in half an hour"), 30)
        self.assertEqual(hey.parse_duration("timer for an hour"), 60)

    def test_decimal(self):
        self.assertEqual(hey.parse_duration("1.5 hours"), 90)

    def test_no_duration(self):
        self.assertIsNone(hey.parse_duration("open firefox"))


class FindApp(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(hey, "_apps", FAKE_APPS)
        patcher.start()
        self.addCleanup(patcher.stop)

    def name(self, q):
        hit = hey.find_app(q)
        return hit[0] if hit else None

    def test_exact(self):
        self.assertEqual(self.name("discord"), "Discord")

    def test_case_insensitive(self):
        self.assertEqual(self.name("DiScOrD"), "Discord")

    def test_prefix(self):
        self.assertEqual(self.name("visual studio"), "Visual Studio Code")

    def test_typo(self):
        self.assertEqual(self.name("proiton vpn"), "Proton VPN")

    def test_extra_words(self):
        self.assertEqual(self.name("the discord app please"), "Discord")

    def test_model_junk_suffix(self):
        self.assertEqual(self.name("discord (or specify another)"), "Discord")

    def test_aliases(self):
        self.assertEqual(self.name("terminal"), "Konsole")
        self.assertEqual(self.name("browser"), "Firefox")
        self.assertEqual(self.name("vscode"), "Visual Studio Code")

    def test_unknown(self):
        self.assertIsNone(self.name("definitely not installed"))

    def test_empty(self):
        self.assertIsNone(self.name(""))
        self.assertIsNone(self.name("()"))


class CloseTarget(unittest.TestCase):
    def test_plain_binary(self):
        self.assertEqual(hey.close_target(["firefox"]), ("proc", "firefox"))

    def test_flatpak(self):
        self.assertEqual(hey.close_target(["flatpak", "run", "--branch=stable", "com.discordapp.Discord"]),
                         ("flatpak", "com.discordapp.Discord"))

    def test_terminal_wrapper(self):
        self.assertEqual(hey.close_target(["konsole", "-e", "btop"]), ("proc", "btop"))

    def test_env_wrapper(self):
        self.assertEqual(hey.close_target(["env", "FOO=1", "someapp"]), ("proc", "someapp"))

    def test_never_close_list(self):
        for p in ("plasmashell", "kwin_wayland", "systemd", "sddm", "hey"):
            self.assertIsNone(hey.close_target([p]), p)

    def test_only_wrappers(self):
        self.assertIsNone(hey.close_target(["xdg-open"]))
        self.assertIsNone(hey.close_target(["bash", "-c"]))

    def test_shell_variable(self):
        self.assertIsNone(hey.close_target(["bash", "-c", "$SOMETHING"]))

    def test_tiny_name(self):
        self.assertIsNone(hey.close_target(["ab"]))


@mock.patch.object(hey, "run")
class Actions(unittest.TestCase):
    def test_volume_clamps(self, run):
        self.assertEqual(hey.volume("150", 0, ""), "volume 100%")
        self.assertEqual(hey.volume("abc", 0, ""), "volume 0%")
        self.assertEqual(hey.volume("40", 0, ""), "volume 40%")
        run.assert_called_with(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "40%"])

    def test_media_rejects_unknown(self, run):
        self.assertIn("bad media command", hey.media("rm -rf /", 0, ""))
        run.assert_not_called()

    def test_sysinfo_unknown(self, run):
        self.assertIn("unknown sysinfo", hey.sysinfo("shutdown", 0, ""))
        run.assert_not_called()

    def test_timer_message_and_clamp(self, run):
        self.assertEqual(hey.timer("stretch", 5, ""), "timer set for 5m 0s")
        self.assertEqual(hey.timer("x", 99999, ""), "timer set for 1440m 0s")
        self.assertEqual(run.call_args_list[0].args[0][-1], "stretch")

    def test_timer_duration_in_arg_is_dropped(self, run):
        hey.timer("5 minutes", 5, "")
        self.assertEqual(run.call_args.args[0][-1], "time's up")

    def test_chat(self, run):
        self.assertEqual(hey.chat("hi", 0, "Paris."), "Paris.")
        self.assertEqual(hey.chat("hi", 0, ""), "hi")

    def test_open_app_unknown(self, run):
        with mock.patch.object(hey, "_apps", FAKE_APPS):
            self.assertIn("couldn't find", hey.open_app("nonexistent thing", 0, ""))
        run.assert_not_called()

    def test_open_url_mislabeled_app(self, run):
        with mock.patch.object(hey, "_apps", FAKE_APPS), \
             mock.patch.object(hey.shutil, "which", return_value="/usr/bin/discord"), \
             mock.patch.object(hey.webbrowser, "open") as wb:
            self.assertEqual(hey.open_url("discord", 0, ""), "opening Discord")
            wb.assert_not_called()


class Whitelist(unittest.TestCase):
    """the model can only pick from ACTIONS, and the prompt/schema must stay in sync with them"""

    def test_schema_matches_actions(self):
        enum = hey.ITEM["properties"]["action"]["enum"]
        self.assertEqual(set(enum), set(hey.ACTIONS))

    def test_prompt_documents_every_action(self):
        for name in hey.ACTIONS:
            self.assertIn(f"{name}:", hey.SYSTEM, f"{name} missing from SYSTEM prompt")

    def test_no_shell_action(self):
        self.assertFalse({"shell", "exec", "run", "bash"} & set(hey.ACTIONS))


if __name__ == "__main__":
    unittest.main()
