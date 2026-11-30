from __future__ import annotations

import json
import re
import unittest

from helpers import ROOT

from config import default_state_dir, user_config_path

MANIFEST_DIR = ROOT / ".claude-plugin"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


def load(name: str) -> dict:
    return json.loads((MANIFEST_DIR / name).read_text(encoding="utf-8"))


class PluginTests(unittest.TestCase):
    def test_marketplace_schema(self):
        market = load("marketplace.json")
        plugin = load("plugin.json")
        self.assertTrue(market["name"])
        self.assertTrue(market["owner"]["name"])
        self.assertTrue(market["plugins"])
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual(entry["source"], "./")
        for name in (market["name"], entry["name"], plugin["name"]):
            self.assertRegex(name, NAME_RE)
            self.assertFalse(name.startswith(("claude", "anthropic")))
        # The plugin version follows the CLI version, so installs update only on a release.
        from cym_version import __version__
        self.assertEqual(plugin.get("version"), __version__)
        for data in (market, entry):
            self.assertNotIn("version", data)
        self.assertNotIn("@", json.dumps([market, plugin]))

    def test_skill_is_auto_discoverable(self):
        self.assertTrue((ROOT / "skills" / "cleanyourmail" / "SKILL.md").is_file())

    def test_state_never_under_plugin_root(self):
        for path in (default_state_dir(), user_config_path()):
            self.assertFalse(path.resolve().is_relative_to(ROOT.resolve()), path)


if __name__ == "__main__":
    unittest.main()
