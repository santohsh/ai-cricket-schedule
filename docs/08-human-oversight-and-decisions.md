# 8. Human oversight, architectural decisions and validation

## 8.1 What the human owner did (from the project record)
| When | Human action | Effect |
|---|---|---|
| Kick-off | Defined the business rules: groups, grounds, games per day, off week for umpiring, duties = games played, equal ground distribution, ground rotation, special requests | Became the rule set |
| Before build | **Asked for rules and a skeleton first, before anything was built** | Design review gate before any code |
| Before build | Asked that inputs (format, number of teams and groups, special requests) be requested by upload or typed in, and that the schedule adapt to them | Input-collection step in SKILL.md |
| Build | Chose to **proceed with defaults** on the open questions, to be revisited later | Defaults made explicit and configurable |
| Build | Said to **create but not install** the skill | Delivered as a package for review, not activated |
| Mid-build | **Tightened the ground rule**: "if other grounds are available then the same ground should not repeat" | Rotation changed from soft to strict (FAIL + escalation) |
| Iteration 2 | Added **home/away balance** and the **first-named-team-is-home** convention | New algorithm stage and check |
| Iteration 2 | Required **"no guesswork"** | Explicit principle in SKILL.md: ask, don't assume; script-only decisions; report from checks |

## 8.2 Architectural decisions (ADR-style)

**ADR-1: LLM for conversation, deterministic engine for decisions.**
Context: schedules must be repeatable and auditable, and the organizer required "no guesswork". Decision: Claude collects and confirms inputs and explains results; a seeded Python script makes every scheduling decision. Consequence: the same input gives the same output; the LLM can't make up fixtures.

**ADR-2: Decompose instead of solving one monolithic model.**
Context: the timetabling is hard, but umpiring and home/away have exact solutions once dates are fixed. Decision: heuristic timetabling, then exact min-cost flow and Euler orientation. Consequence: simple code with no solver dependency, and two of the three stages are guaranteed. Trade-off: no global optimum across stages.

**ADR-3: Randomized greedy + restarts + local repair instead of a CP or MILP solver.**
Context: small leagues (tens of teams); the goal was a working tool fast, using only the standard library. Decision: scored greedy construction, many seeded restarts, ground-swap repair. Consequence: runs in seconds, easy to read. Trade-off: no proof of optimality; season length can grow to meet strict rotation.

**ADR-4: Strict ground rotation is worth extra weeks.**
Context: the organizer said a ground should not repeat if another is available. Decision: repeats are a FAIL; the search adds up to 4 weeks before accepting one; selection puts zero repeats ahead of a shorter season. Consequence: the 16-team double round robin came out at 11 weeks, not 10, with zero repeats.

**ADR-5: Open questions become explicit defaults, not hidden assumptions.**
Decision: `umpires_per_game=2`, `umpire_mode=off_week_first`, `off_weeks_per_team=1`, all in config and stated in the confirmation summary.

**ADR-6: Validation independent of construction.**
Decision: `run_checks` recomputes every rule from the final schedule, and every FAIL or WARN carries a reason.

**ADR-7: Config file as the single source of truth.**
Decision: changes are made by editing `league_config.json` and re-running; `locked_games` keeps published weeks fixed.

## 8.3 Validation: what has and hasn't been done
**Done:**
- Automated checks on every run.
- Scenario tests during development (run by Claude).
- Re-run of all scenarios plus 10 edge cases during packaging.
- Determinism verified.

**Not yet done (recommended before claiming production use):**
- Add an anonymized real-season run to this repository, so readers can reproduce the reported result.
- Confirm the defaults with league officials (umpires per game, when teams umpire, number of off weeks).
- Add the proposed automated test suite. (Defects D1 and D2 are fixed.)

The league reports that since mid-2026 a tournament schedule of about 350 games is drafted in a few hours and ready to publish in 2–3 days, including all validations and human review, down from 20–30 days in 2022–2025 (see the README's Impact section). Those real-season inputs and outputs aren't part of this repository, which contains only anonymized and synthetic examples.
