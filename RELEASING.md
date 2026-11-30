# Releasing CleanYourMail

This is the maintainer checklist. CleanYourMail is distributed as a checkout, not as a wheel.

## Versioning

- **Patch** (`1.1.x`): documentation, CI, website metadata, or a small fix with no behavior change.
- **Minor** (`1.x.0`): new CLI behavior, provider support, or a safety rule that stays backward compatible.
- **Major** (`x.0.0`): an incompatible plan, journal, or configuration format.

The version lives in `tools/cym_version.py`. `CHANGELOG.md` is the source of the release notes.

## Before tagging

- [ ] Update `tools/cym_version.py` and add a `CHANGELOG.md` entry with its comparison link.
- [ ] Run the offline suite:
  ```bash
  python -m compileall -q tools tests
  python -m unittest discover -s tests -v
  python -m ruff check tools tests
  ```
- [ ] Plugin: run `claude plugin validate .`. The manifests in `.claude-plugin/` carry no `version`, so
  every commit counts as an update; decide at release whether to set `version` in both manifests
  (then bump it on every release).
- [ ] Microsoft Graph app ID: `PROJECT_CLIENT_ID` in `tools/oauth_ms.py` must be set before tagging
  2.0.0, and the Outlook row of `docs/VALIDATION.md` must be run with it.
- [ ] When `PROJECT_CLIENT_ID` ships, update every line that still says Outlook/Microsoft sign-in
  "arrives with 2.0", is "in progress", "not released", "not shipped"/"not published yet", or applies
  "until CleanYourMail 2.0 is released". Find them with
  `grep -rniE "arrives with|in progress|not released|not shipped|not published|2\.0 is released"` in both
  repositories (translations: search for `2.0`). As of this checklist:
  - `README.md` and the nine translations (`README.*.md`): the start-here table and the provider table
    ("arrives with CleanYourMail 2.0", translated);
  - `docs/FAQ.md` (the Outlook answer), `docs/MICROSOFT-OAUTH.md` (intro and "Direction"),
    `docs/PROVIDERS.md` (Outlook.com row, Outlook section, Microsoft 365 note), `docs/SAFETY.md` (Graph
    section, OAuth token note), `docs/TROUBLESHOOTING.md` (personal-account note, missing client ID
    entry), `docs/VALIDATION.md` (Outlook through Graph);
  - `CHANGELOG.md` (the 2.0.0 Graph transport entry: "not shipped yet");
  - `skills/cleanyourmail/references/providers/outlook.md` and `microsoft365.md` ("until CleanYourMail
    2.0 is released": a self-hosted application ID is no longer needed);
  - web repo: `index.html`, `es.html`, `pt-BR.html`, `fr.html`, `de.html`, `it.html`, `ja.html`,
    `zh-CN.html`, `zh-TW.html` and `ko.html` (the start-here table, the Outlook provider card and the
    "Does it work with my provider?" FAQ: "arrives with CleanYourMail 2.0", translated).
  Leave the app note ("may not have every CleanYourMail 2.0 feature yet") and the `locked` error alone.
- [ ] `CHANGELOG.md`: the `## [2.0.0] - TBD` heading carries a placeholder date. Replace `TBD` with the
  release date when you tag.
- [ ] Website: merge the web repo branch `release/2.0.0` (for 2.0.0), and update `softwareVersion` in
  `cleanyourmail-web/index.html` and `es.html`.
- [ ] If the JSON-LD block changed, recompute the CSP `sha256` hash in both pages and run the web tests:
  ```bash
  cd cleanyourmail-web
  python -m unittest discover -s tests -v
  ```
- [ ] Check the README command tables against `python tools/mail.py --help` in every translation.
- [ ] Run the provider smoke test in [`docs/VALIDATION.md`](docs/VALIDATION.md) for every provider you claim.
- [ ] Confirm the live website loads both languages and the release badge resolves.
- [ ] Upload `assets/social-preview.png` in **Settings → Social preview** (manual; the API is read-only).
- [ ] Confirm Discussions is enabled if the issue template or `AGENTS.md` links to it.

## Tag and publish

```bash
git tag -a vX.Y.Z -m "CleanYourMail X.Y.Z"
git push origin master
git push origin vX.Y.Z
gh release create vX.Y.Z --title "CleanYourMail X.Y.Z — short title" --notes "Release notes"
```

After publishing, verify the release page, the tag, the README badge, and the website metadata. If the
release changes the CLI, update `docs/VALIDATION.md` with the new tested version.
