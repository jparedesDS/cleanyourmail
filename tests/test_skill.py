from __future__ import annotations

import os
import re
import unittest

from helpers import ROOT, TempDir

from config import load_config
from mail import build_parser

READMES = [
    "README.md", "README.es.md", "README.pt-BR.md", "README.fr.md", "README.de.md",
    "README.it.md", "README.ja.md", "README.zh-CN.md", "README.zh-TW.md", "README.ko.md",
]

DOCS = READMES + [
    "SKILL.md", "PROMPT.md", "PROMPT.es.md",
    "AGENTS.md", "CLAUDE.md", "SECURITY.md", "LICENSE",
    "CHANGELOG.md", "RELEASING.md", "pyproject.toml", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md",
    ".github/workflows/tests.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/bug_report.yml", ".github/ISSUE_TEMPLATE/feature_request.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
    "docs/SAFETY.md", "docs/PROVIDERS.md", "docs/TROUBLESHOOTING.md",
    "docs/UNSUBSCRIBE.md", "docs/FOLDERS.md", "docs/FAQ.md", "docs/TRANSLATIONS.md",
    "docs/VALIDATION.md", "docs/MICROSOFT-OAUTH.md", "docs/BRAND-FAMILY.md", "docs/BRAND-SPECTRUM.md", "docs/BRAND.md",
    "brand/final-family/README.md", "brand/final-spectrum/README.md", "brand/final/README.md",
    "examples/cleanyourmail.toml",
    "assets/banner.png", "assets/social-preview.png",
]


class SkillTest(unittest.TestCase):
    def test_no_verified_publisher_claim(self):
        for relative in DOCS:
            if relative == "CHANGELOG.md" or not relative.endswith(".md"):
                continue
            text = (ROOT / relative).read_text(encoding="utf-8").lower()
            with self.subTest(path=relative):
                self.assertNotIn("verified publisher", text)
                self.assertNotIn("editor verificado", text)
                for phrase in (
                    "éditeur vérifié", "verifizierten publisher", "verifizierter herausgeber",
                    "editore verificato", "publisher verificado", "verified-publisher",
                    "publisher-verified", "確認済みの発行元", "已验证的发布者", "已驗證的發行者",
                    "확인된 게시자",
                ):
                    self.assertNotIn(phrase, text)

    def test_faq_outlook_answer_is_not_a_plain_yes(self):
        text = (ROOT / "docs/FAQ.md").read_text(encoding="utf-8")
        heading = "## Does it work with Outlook or Microsoft 365?"
        answer = text.split(heading, 1)[1].strip()
        self.assertFalse(answer.lower().startswith("yes"))

    def test_docs_do_not_send_spam_to_trash(self):
        stale = ("already-junk spam may go to Trash", "or Trash if it is already in Junk",
                 "may send it to Trash", "Junk or Trash", "Junk, Trash")
        for relative in [d for d in DOCS if d.endswith(".md")]:
            text = (ROOT / relative).read_text(encoding="utf-8")
            for phrase in stale:
                with self.subTest(path=relative, phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_docs_do_not_name_the_old_cold_folder(self):
        for relative in READMES + ["SKILL.md", "docs/FOLDERS.md"]:
            text = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(path=relative):
                self.assertNotIn("CleanYourMail/Cold", text)
                self.assertIn("Outreach", text)

    def test_readmes_keep_the_init_command_in_english(self):
        english = re.findall(r"python tools/mail.py init --email \S+", (ROOT / "README.md").read_text(encoding="utf-8"))
        for relative in READMES:
            text = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(path=relative):
                self.assertEqual(
                    re.findall(r"python tools/mail.py init --email \S+", text), english)

    def test_docs_state_the_advertising_age_rule(self):
        for relative in READMES + ["SKILL.md"]:
            text = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(path=relative):
                self.assertIn("policy.min_age_days_bulk", text)
        self.assertNotIn("order now", (ROOT / "docs/SAFETY.md").read_text(encoding="utf-8").split("Known limits")[0])

    def test_safety_lists_known_limits(self):
        text = (ROOT / "docs/SAFETY.md").read_text(encoding="utf-8")
        self.assertIn("## Known limits", text)
        for phrase in ("journal entry", "one hour", "one Microsoft account", "Windows password",
                       "Company address", "Over-protection", "newest unsubscribe header",
                       "Reserved folder names", "Slow DNS", "1143"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text.split("## Known limits", 1)[1])

    def test_every_test_file_sets_the_path_before_tools_imports(self):
        # A4-16: a test file run alone must import helpers (which adds tools/
        # to sys.path) before any tools module.
        tools = {path.stem for path in (ROOT / "tools").glob("*.py")}
        pattern = re.compile(r"^(?:from|import)\s+(\w+)")
        for path in sorted((ROOT / "tests").glob("test_*.py")):
            with self.subTest(path=path.name):
                for line in path.read_text(encoding="utf-8").splitlines():
                    match = pattern.match(line)
                    if not match:
                        continue
                    module = match.group(1)
                    if module == "helpers":
                        break
                    self.assertNotIn(module, tools,
                                     f"{path.name} imports {module} before helpers")

    def test_required_files_exist(self):
        for relative in DOCS:
            with self.subTest(path=relative):
                self.assertTrue((ROOT / relative).is_file(), relative)

    def test_frontmatter(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        front = text.split("---", 2)[1]
        self.assertIn("name: CleanYourMail", front)
        self.assertRegex(front, r"description: Use when ")
        self.assertIn("IMAP", front)

    def test_skill_safety_sections(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8").lower()
        for phrase in (
            "non-negotiable rules",
            "first response",
            "phase 0",
            "phase 6",
            "stop conditions",
            "manual undo",
            "what this skill will not do",
            "prompt injection",
            "never permanently delete",
            "headers only",
            "unsubscribe",
            "gmail",
            "uidvalidity",
            "undo",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_readme_safety_claims(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8").lower()
        for phrase in ("never permanently deletes", "headers only", "undo",
                       "prompt-injection", "gmail", "outlook", "proton"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_readme_languages(self):
        for relative in READMES:
            text = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(path=relative):
                self.assertIn("assets/banner.png", text)
                self.assertIn("docs/SAFETY.md", text)
                self.assertIn("plan.json", text)
                self.assertIn("python tools/mail.py", text)
                for other in READMES:
                    self.assertIn(other, text)

    def test_local_markdown_links_resolve(self):
        link = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
        for relative in DOCS:
            path = ROOT / relative
            if path.suffix.lower() != ".md":
                continue
            text = path.read_text(encoding="utf-8")
            for target in link.findall(text):
                target = target.split("#", 1)[0]
                if not target or target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (path.parent / target).resolve()
                with self.subTest(file=relative, target=target):
                    self.assertTrue(resolved.exists(), f"{relative} -> {target}")

    def test_skill_commands_exist(self):
        parser = build_parser()
        subcommands = set()
        for action in parser._actions:
            if action.__class__.__name__ == "_SubParsersAction":
                subcommands.update(action.choices)
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        used = set(re.findall(r"python tools/mail\.py ([a-z]+)", text))
        self.assertTrue(used)
        self.assertTrue(used <= subcommands, used - subcommands)

    def test_example_config_loads(self):
        old = os.environ.get("CYM_STATE_DIR")
        with TempDir() as temp:
            os.environ["CYM_STATE_DIR"] = str(temp)
            try:
                config = load_config(str(ROOT / "examples" / "cleanyourmail.toml"))
            finally:
                if old is None:
                    os.environ.pop("CYM_STATE_DIR", None)
                else:
                    os.environ["CYM_STATE_DIR"] = old
        self.assertEqual(config.account.email, "you@example.com")
        self.assertEqual(config.folders.root, "CleanYourMail")
        self.assertTrue(config.policy.protect_domains)

    def test_gitignore_covers_state_and_secrets(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in ("state/", "cleanyourmail.toml", "journal.jsonl", "plan*.json",
                        "__pycache__/", "cleanyourmail-oauth*.json",
                        "cleanyourmail-device*.json", ".secrets/", "*.tmp"):
            with self.subTest(pattern=pattern):
                self.assertIn(pattern, text)

    def test_ci_checks_what_the_contributors_run(self):
        # A6-14: compile and lint scripts/ too, and test pushes to release branches.
        text = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
        self.assertIn("python -m compileall -q tools tests scripts", text)
        self.assertIn("python -m ruff check tools tests scripts", text)
        self.assertIn('"release/**"', text)

    def test_version_matches_changelog(self):
        from cym_version import __version__

        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## [{__version__}]", text)

    def test_no_todo_markers(self):
        for relative in DOCS:
            if (ROOT / relative).suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                continue
            text = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(path=relative):
                self.assertNotIn("TODO", text)
                self.assertNotIn("FIXME", text)

    def test_graph_docs_state_headers_only_select(self):
        from graph import HEADER_SELECT

        text = (ROOT / "docs/SAFETY.md").read_text(encoding="utf-8")
        self.assertIn("internetMessageHeaders", text)
        self.assertIn("never `DELETE`", text)
        # The documented field list is the one the client enforces.
        self.assertIn(HEADER_SELECT, text)

    def test_claude_md_lists_graph_modules(self):
        text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("tools/graph.py", text)
        self.assertIn("tools/graph_ids.py", text)


if __name__ == "__main__":
    unittest.main()
