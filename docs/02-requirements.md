# 2. Functional and non-functional requirements

Status key: **Built** = implemented and exercised in the examples. **Partial** = implemented with caveats. **Not built** = described somewhere but not implemented.

## Functional requirements

| ID | Requirement | Status | Where |
|---|---|---|---|
| F1 | Accept league format: single/double round robin per group, cross-group extra fixtures, or custom fixture list | Built | `League._fixtures` |
| F2 | Accept teams and groups, and reject a team listed in two groups | Built | `League.__init__` |
| F3 | Accept grounds with available days, time slots and blocked dates | Built | `League.__init__`, `week_slots` |
| F4 | Accept season start date and league-wide blocked dates | Built | `week_slots` |
| F5 | Accept games-per-team-per-day limits for each day of the week | Built | `League.limit` |
| F6 | Give each team N off weeks (default 1), with optional fixed off weeks | Partial: an off week can fall after the season ends (defect D2) | `assign_off_weeks` |
| F7 | Umpiring duties per team = games played (with 2 umpires per game) | Built | `assign_umpires` |
| F8 | Umpiring modes: `off_week_first`, `off_week_only`, `any_free`; distinct teams per game | Built | `assign_umpires` |
| F9 | Strict ground rotation: no repeat until every ground is played, if another ground is available | Built (heuristic; reported if not met) | `schedule_attempt`, `repair_grounds`, `main` |
| F10 | Even ground distribution per team and per ground | Built (soft) | scoring and checks |
| F11 | Home/away: first-named team is home; half home, half away (±1) | Built | `balance_home_away` |
| F12 | Special requests: unavailable dates and weeks, preferred and avoided grounds, fixed off week, per-team games-per-day | Built | `League.__init__`, scoring, checks |
| F13 | Locked games (keep given games exactly as they are on a re-run) | Built (tested once during packaging, e09) | `schedule_attempt` |
| F14 | Validate every schedule and report PASS, FAIL, WARN or INFO per rule and per request | Built | `run_checks` |
| F15 | Excel output with 5 sheets, plus JSON output | Built | `write_xlsx`, `build_tables` |
| F16 | Conversational workflow: ask for inputs, ask about anything missing, confirm, run, report failures, deliver | Built as instructions | `SKILL.md` |
| F17 | Knockout stage (reserve dates) | **Not built**: mentioned in SKILL.md only | n/a |
| F18 | Spreadsheet input template | **Not built**: proposed in the first skeleton, replaced by a JSON config | n/a |

## Non-functional requirements

| ID | Requirement | Status / evidence |
|---|---|---|
| N1 | Deterministic and reproducible | Seeded RNG (`--seed`, default 7). Two runs with the same input produced byte-identical JSON during packaging |
| N2 | Explainable output | Checks sheet with a reason for every FAIL or WARN; Team Summary shows games, home/away, duties and ground counts |
| N3 | No guesswork / auditability | SKILL.md: ask for missing inputs, state defaults, never hand-edit rows, never claim a rule is met unless its check passed |
| N4 | Clear input errors | Config errors exit with code 2 and a readable message (6 edge cases verified). A season too short for the fixtures is reported as a FAIL (defect D1, fixed) |
| N5 | Minimal dependencies | Python standard library + `openpyxl` |
| N6 | Run time | Seconds for typical leagues: 1.3 s (12 teams) to about 14 s (16 teams, double round robin) on 2 CPU cores. No formal performance target was set |
| N7 | Privacy | No external calls, no credentials, no personal data needed. Team and ground names only |
| N8 | Easy to change after delivery | Re-run from an updated config; locked games keep earlier weeks fixed |
