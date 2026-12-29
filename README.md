# Cricket League Scheduler

A constraint-based scheduler for amateur cricket leagues. It's packaged as a **Claude skill**: a set of instructions plus a Python scheduling engine. It turns a league's format, team groups, grounds and games-per-day limits into a full season schedule covering fixtures, dates, time slots, grounds, home/away, off weeks and umpiring duties. Every schedule is checked against the league's rules before it's delivered.

## Background: Cricket Phoenix

Santohsh Bugatha founded Cricket Phoenix in 2011 and leads it as Founder and President. The league grew from 6 teams in 2012 to 80 teams. Since the COVID-19 pandemic it runs five tournaments a year, each averaging about 60 teams, and plays about 1,500 games a year.

Each tournament schedule runs to about 350 games. It is driven mainly by ground allocation and team requests, with umpiring duties, off weeks and home/away fairness on top. From 2022 to 2025, building one schedule took 20–30 days.

In late 2025, Santohsh set out to automate this scheduling with generative AI, working with Claude (Anthropic) and OpenAI. **This repository is the Claude-built version** of that work. Santohsh owned the rules and the design decisions; Claude drafted the design, wrote and tested the code, and documented it. See [docs/07-generative-ai-usage.md](docs/07-generative-ai-usage.md) and [docs/08-human-oversight-and-decisions.md](docs/08-human-oversight-and-decisions.md).

## Impact (reported by the league)

| Measure | 2022–2025 (manual) | Since mid-2026 (AI-assisted) |
|---|---|---|
| Draft schedule ready | Part of a 20–30 day process | A few hours |
| Schedule validated, reviewed and ready to publish | 20–30 days | 2–3 days |

Across five tournaments a year, that is roughly 100–150 days of scheduling work reduced to about 10–15 days, worked out from the figures above. The 2–3 days include all validations and the human-in-the-loop review.

These are the league's own reported results from real tournaments. The real inputs aren't in this repository: its sample leagues go up to 16 teams and 112 games, and its measured figures are the engine run times under [Sample results](#sample-results-from-reproducesh).

## Guide for reviewers

Where to find each part of the work. A 10-minute tour: Background → Impact → architecture image → docs/08 → docs/06 → the commit history.

| What you may want to assess | Where to look |
|---|---|
| Real-world problem and business context | [Background](#background-cricket-phoenix), [docs/01](docs/01-business-problem-and-objectives.md) |
| Business impact | [Impact](#impact-reported-by-the-league) |
| Requirements and rules, traced to the code | [docs/02](docs/02-requirements.md), [docs/03](docs/03-scheduling-rules-and-traceability.md) |
| Solution architecture and data flow | [screenshots/architecture.png](screenshots/architecture.png), [docs/04](docs/04-architecture-and-data-flow.md) |
| Algorithms and optimization | [docs/05](docs/05-algorithms-and-optimization.md): randomized greedy + repair, min-cost flow for umpires, Euler circuits for home/away |
| How generative AI (Claude) was used | [docs/07](docs/07-generative-ai-usage.md) |
| Ownership, decisions and human oversight | [docs/08](docs/08-human-oversight-and-decisions.md): what Santohsh decided, and the architecture decision records |
| Judging the AI's output | [docs/06 §6.6](docs/06-validation-and-testing.md): defects found by testing, then fixed in separate labeled commits |
| Testing and validation | [docs/06](docs/06-validation-and-testing.md), [examples/](examples/), `./reproduce.sh`. There is no automated unit test suite yet |
| Real output | [Screenshots](#screenshots), [examples/outputs/](examples/outputs/) |
| Responsible AI and limitations | [docs/08 §8.3](docs/08-human-oversight-and-decisions.md), [docs/09](docs/09-limitations-and-roadmap.md) |
| How the project evolved | [docs/10](docs/10-development-history.md) and the commit history |

> **Scope note.** This repository holds only what was actually built. Proposed work is marked as such and kept in [docs/09-limitations-and-roadmap.md](docs/09-limitations-and-roadmap.md). Defects found while preparing this repository are documented in docs/06. They were then fixed in separate, labeled commits, so the history shows the original code and each fix.

---

## What it does (existing functionality)

| Capability | How it's done |
|---|---|
| Builds fixtures | Single or double round robin within groups, optional cross-group games, or a custom fixture list |
| Assigns dates, slots and grounds | Randomized greedy construction with scoring, many restarts, and the best attempt kept |
| Strict ground rotation | A team doesn't repeat a ground until it has played on every ground, if another ground is available. A local swap repair runs, and extra weeks are added before a repeat is accepted |
| Balanced grounds | Each team's games and the league's games are spread evenly across grounds |
| Off weeks | Each team gets N off weeks (default 1), spread across the season and always inside it |
| Umpiring | Umpiring duties equal games played. Assigned by a **min-cost network flow** that prefers off-week teams |
| Home/away | First-named team is home. Each team has half its games at home, within 1. Assigned by pairing repeat fixtures and orienting the rest along **Euler circuits** |
| Special requests | Unavailable dates and weeks, preferred and avoided grounds, fixed off week, per-team games-per-day limits, locked games |
| Validation | 10+ automated checks, plus a PASS, FAIL or WARN line for each special request |
| Output | Excel workbook with 5 sheets (Schedule, Team Summary, Ground Summary, Umpiring Duties, Checks), plus JSON |
| AI workflow | `SKILL.md` tells Claude to collect inputs, ask about anything missing ("no guesswork"), confirm, run the engine, report every failed check and deliver |

## Repository layout

```
cricket-league-scheduler/
├── README.md                          ← you are here
├── requirements.txt                   ← Python dependency (openpyxl)
├── reproduce.sh                       ← runs every example (added during packaging)
├── PACKAGING_NOTES.md                 ← what was anonymized, added or left unchanged
├── LICENSE                            ← all rights reserved
├── screenshots/                       ← architecture diagram and rendered Excel output
├── skill/cricket-league-scheduler/    ← the Claude skill, as built in the project
│   ├── SKILL.md                       ← AI workflow instructions
│   ├── references/rules.md            ← full scheduling rules
│   ├── references/input_schema.md     ← config file format
│   ├── templates/league_config_example.json
│   └── scripts/build_schedule.py      ← scheduling engine (851 lines, Python 3)
├── examples/
│   ├── configs/                       ← 5 anonymized sample leagues
│   ├── edge_cases/                    ← 10 edge-case configs
│   └── outputs/                       ← generated .xlsx, .json and console .log for each
└── docs/
    ├── 01-business-problem-and-objectives.md
    ├── 02-requirements.md
    ├── 03-scheduling-rules-and-traceability.md
    ├── 04-architecture-and-data-flow.md
    ├── 05-algorithms-and-optimization.md
    ├── 06-validation-and-testing.md
    ├── 07-generative-ai-usage.md
    ├── 08-human-oversight-and-decisions.md
    ├── 09-limitations-and-roadmap.md
    └── 10-development-history.md
```

## Quick start

Requirements: Python 3 (developed and tested only on Python 3.13; older versions not tested) and `openpyxl` (tested with 3.1.5).

```bash
pip install -r requirements.txt

# run one league
python3 skill/cricket-league-scheduler/scripts/build_schedule.py \
    examples/configs/02_16_teams_double_rr.json \
    --out schedule.xlsx --json schedule.json --tries 300

# regenerate every sample and edge-case output in examples/outputs/
./reproduce.sh
```

Options: `--tries N` (random restarts per season length, default 300), `--seed N` (default 7; the same seed and input give identical output), `--out` (xlsx path), `--json` (JSON path).

Exit codes: `0` means a schedule was written (check the `Checks` sheet for FAIL or WARN lines), and `2` means a config error with a readable message.

### Use as a Claude skill
Add the `skill/cricket-league-scheduler/` folder as a skill in Claude. Then ask for a league schedule. Claude asks for any missing inputs, confirms a summary, runs the engine, and reports the checks.

## Sample results (from `./reproduce.sh`)

Measured on a cloud workspace with 2 CPU cores, `--tries 300`, seed 7.

| Config | Teams / games | Season | All checks | Run time |
|---|---|---|---|---|
| 01 small league | 12 / 30 | 5 weeks | PASS (1 INFO) | 1.7 s |
| 02 double round robin + requests | 16 / 112 | 11 weeks | PASS (1 INFO) | 61.9 s |
| 03 `off_week_only` umpiring | 16 / 112 | 11 weeks | **FAIL**: 50 umpiring slots unfilled (expected, see docs) | 60.5 s |
| 04 one umpire per game | 16 / 112 | 11 weeks | PASS (2 INFO) | 62.3 s |
| 05 odd game counts | 16 / 57 | 6 weeks | PASS (1 INFO) | 4.6 s |

These are the only performance figures in this repo. No benchmarks against other tools were run. Run times rose from about 14 s to about 1 minute for the 16-team leagues after the off-week fix (D2), because the search now also requires every off week to fall inside the season. Full results, including the 10 edge cases, are in [docs/06-validation-and-testing.md](docs/06-validation-and-testing.md).

## Screenshots

The images below show the real output for sample league 02 (16 teams, double round robin, 5 special requests), rendered from the generated Excel workbook.

**Architecture: the AI handles the conversation; the engine makes every decision**

![Solution architecture](screenshots/architecture.png)

**Schedule sheet** (first 30 of 112 games): the first-named team is home, and two umpiring teams are assigned to every game.

![Schedule sheet](screenshots/schedule-sheet.png)

**Team summary:** every team plays 14 games, 7 home and 7 away, umpires 14 games, gets one off week inside the season, and never repeats a ground. Hawks has no games at Ground B, as it requested.

![Team summary sheet](screenshots/team-summary-sheet.png)

**Checks sheet:** every rule and special request, with its result.

![Checks sheet](screenshots/checks-sheet.png)

## Key design ideas

- **Separation of concerns.** The LLM handles the conversation: collecting inputs, turning free-text requests into structured ones, explaining results. A deterministic engine makes every scheduling decision. The skill forbids hand-editing schedule rows.
- **Hard rules versus soft goals.** Hard rules are filters in the construction step. Soft goals are weighted penalties in a scoring function.
- **Exact sub-problems are solved exactly.** Umpire assignment (min-cost flow) and home/away balance (Euler orientation) have clean combinatorial structure and are solved exactly once the fixtures are placed.
- **Validation is independent of construction.** `run_checks` recomputes every rule from the final schedule instead of trusting the construction step's bookkeeping.

## Known limitations (summary)

Details are in [docs/09-limitations-and-roadmap.md](docs/09-limitations-and-roadmap.md).
- Heuristic search: no proof of optimality, and the season can grow by up to 4 weeks to avoid ground repeats.
- Two defects found during packaging (a crash when `max_weeks` is below the estimate, and off weeks falling after the season ends) are fixed; see docs/06.
- The 16-team sample leagues take about 1 minute; larger leagues will take longer. Run time hasn't been optimized.
- Knockout stages and spreadsheet input are mentioned in the design but **not implemented**.
- There's no automated unit test suite. Validation is the built-in checks plus the example runs.

## License
Copyright (c) 2026 Santohsh Bugatha. All rights reserved. The code and documents are shared for viewing and evaluation only. Using, copying, modifying or distributing them requires written permission. See [LICENSE](LICENSE).
