# 9. Known limitations and future enhancements

## 9.1 Known limitations (existing code)

**Defects** (details and suggested fixes in doc 06, §6.6):
- ~~**D1**: crash (exit 1) when `max_weeks` is below the script's own estimate of weeks needed.~~ Fixed.
- ~~**D2**: an off week can fall after the last game.~~ Fixed, with a new check. The fix made 16-team runs about four times slower (about 14 s to about 1 minute).
- ~~**D3**: a code comment understates how many extra weeks the strict-rotation search may add.~~ Fixed.
- **D4**: the ground-share rule text (±1) doesn't match the check (0.15 utilization spread).

**Algorithmic:**
- Heuristic search: there's no proof that the schedule is optimal or the shortest possible. Results depend on `--tries` and `--seed`.
- To meet strict ground rotation, the season can be up to 4 weeks longer than the lower bound.
- Score weights (100, 150, 8, 3, 4, 1.5, 3, 2, …) were tuned by hand on the test scenarios, not calibrated.
- Stages are optimized one after another; umpiring and home/away can't influence the timetable.
- "Home" is a label only. There's no home-ground concept, and home/away doesn't affect ground choice.
- Off weeks are spread by count only. A week can have no team off, which leaves umpiring to teams that are playing.
- Home/away balancing around locked games is a heuristic, and not guaranteed.
- A team that is unavailable on a date also can't umpire that date. This is intended, but not configurable.
- Run time grows with league size and tries (about 14 s for 112 games). Not profiled or optimized.

**Functional gaps:**
- **Knockout stage**: mentioned in SKILL.md (reserve dates) but **not implemented** in the engine.
- **Spreadsheet input template**: proposed in the first skeleton, **not built**. Input is JSON, which Claude writes from whatever the organizer provides.
- No travel, venue-distance, kit or captain-availability modeling.
- No incremental re-planning beyond `locked_games`; a change re-runs the whole schedule.
- No unit tests or CI (doc 06, §6.7).

**Open questions from the original project (still on defaults):**
- The exact meaning of one ground-related requirement from the organizer (treated as an ordinary ground name; that ground is anonymized to "Ground A" here).
- Umpires per game (default 2), and whether umpiring is limited to the off week (default: off week first, then other free slots).

## 9.2 Proposed enhancements (none of these exist yet)

| Priority | Enhancement | Value |
|---|---|---|
| P0 | Fix D4 (align the ground-share rule text and check) | Correctness |
| P0 | `pytest` suite + property-based tests + CI | Regression safety |
| P1 | Optional CP-SAT (OR-Tools) model for timetabling, with the greedy result as a warm start; compare season length and penalties | Provably better or optimal schedules for larger leagues |
| P1 | Knockout stage: reserve slots after the group stage, seeding rules | Covers the full season format |
| P1 | Spreadsheet input template + parser | Organizer-friendly input without JSON |
| P2 | Home grounds per team (home/away tied to venue) | Closer to real league practice |
| P2 | Joint optimization of off weeks and timetable (re-assign off weeks after construction) | Fixes D2 at the root; better umpiring capacity |
| P2 | Calendar export (iCal) and per-team schedule PDFs | Distribution to captains |
| P3 | What-if mode: compare season length vs rotation strictness vs games per day | Decision support for the league committee |
| P3 | Web front end or league-site integration | Self-service for organizers |
