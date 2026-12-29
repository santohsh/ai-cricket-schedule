# Packaging notes

This file says exactly what was done when the project was turned into this repository, so readers can tell original work from packaging work.

## Unchanged from the project
- `skill/cricket-league-scheduler/scripts/build_schedule.py`: as built, until the later fix commits for defects D1–D3 (docs/06 §6.6). Each fix is its own labeled commit.
- The structure and wording of `SKILL.md`, `references/rules.md`, `references/input_schema.md` and `templates/league_config_example.json`, except for the name changes below.

## Anonymized
Names supplied by the league organizer during the project were replaced in the docs, templates and examples:

| Original kind | Replaced with |
|---|---|
| A real ground name used by the organizer | `Ground A` |
| Two team names used in the organizer's examples | `Kestrels`, `Harbour XI` |
| League name tied to the organizer's city | `Example Cricket League 2027` |

The README names Cricket Phoenix and its founder at the repository owner's request. All example data stays anonymized.

Other team names (Falcons, Eagles, Lions, …) and grounds B and C were invented placeholders from the start. The project contained no personal names, emails, phone numbers, addresses, credentials or API keys. Machine-specific file paths were removed from the console logs.

## Added during packaging (not part of the original project)
- `README.md`, everything in `docs/`, this file, `requirements.txt`, `.gitignore`.
- `reproduce.sh`: a small runner for all examples.
- `screenshots/`: the architecture diagram, and three sheets of sample 02's Excel output rendered with LibreOffice.
- `examples/configs/02–05`: recreations of the configs used in the project's test runs, with anonymized names. `01` is the skill's template.
- `examples/edge_cases/e01–e10`: new edge-case configs, written to probe validation.
- `examples/outputs/`: regenerated with the unchanged engine during packaging.

## Commit history
The commits for Dec 15 were rebuilt from the project record, not committed live. See docs/10 for how each version was recovered and checked. The Dec 29 commits are the packaging work.

## Before publishing: for the repository owner
- [x] License: no open-source license; all rights reserved (see `LICENSE`).
- [ ] Add your name and contact details to the README if you want them there.
- [x] Fix D1–D3 in separate, labeled commits. (D4 is still open.)
- [ ] Optional: add an anonymized real-season input and schedule to back up the Impact figure in the README.
