# 3. Scheduling rules and constraints

The authoritative rule text is [`skill/cricket-league-scheduler/references/rules.md`](../skill/cricket-league-scheduler/references/rules.md). It's the file Claude reads when it uses the skill. This page restates the rules and traces each one to where the code **enforces** it and where it is **checked**.

Rule types:
- **Hard (filter)**: a placement that breaks it is never considered.
- **Hard (exact)**: guaranteed by an exact algorithm.
- **Soft (penalty)**: weighted in the score. The best attempt is kept, and any miss is reported.

## Traceability matrix

| # | Rule | Type in code | Enforced in | Checked in `run_checks` |
|---|---|---|---|---|
| 1 | Fixtures come from the format (all pairs × rounds per group, plus cross-group or custom) | Generation | `League._fixtures` | "All fixtures scheduled" |
| 2 | A team plays no more than its games-per-day limit (per-team overrides allowed) | Hard (filter) | `schedule_attempt` | "Games-per-day limits" |
| 3 | No team in two games in the same date and time | Hard (filter) | `schedule_attempt` (`busy`) | "No team double-booked" |
| 4 | The same pair never meets twice on one date | Hard (filter) | `schedule_attempt` (`pairday`) | **Not independently checked** |
| 5 | No games in a team's off week | Hard (filter) | `schedule_attempt` | "No games in off week" |
| 6 | No games on blocked dates, or on a team's unavailable dates and weeks | Hard (filter) | `week_slots`, `team_unavailable` | Per-request checks for unavailable dates and weeks |
| 7 | **Strict ground rotation**: no repeat until all grounds played, if another ground is available. Avoided grounds are left out of that team's rotation | Soft (penalty 100) + swap repair + extra-week search + final selection puts zero repeats first | `schedule_attempt`, `repair_grounds`, `main` | "Ground rotation" (FAIL if any repeat) |
| 8 | Each team's games spread evenly across grounds (±1) | Soft (penalty 3 per prior game on that ground; imbalance ×10 in score) | scoring | "Ground balance per team (±1)" (WARN). Preferred and avoided grounds are excluded from this check |
| 9 | Each ground hosts an even share of games | Soft (ground load term) | scoring | "Ground share of league games": WARN if utilization ratios differ by more than 0.15. Note: rules.md says ±1, but the code checks a 0.15 ratio spread |
| 10 | Preferred ground favored (−8); avoided ground used only if needed (+150) | Soft (penalty) | scoring | Preferred: INFO with count. Avoided: PASS or FAIL |
| 11 | Each team gets N off weeks, spread across the season, inside it | Assigned before construction; an attempt that ends early is rebuilt with off weeks limited to weeks that had games; ranked in selection | `assign_off_weeks`, `schedule_attempt` | "Off weeks inside the season" (FAIL; defect D2 fixed) |
| 12 | Umpiring duties = games played (2 umpires per game) | Exact (min-cost flow; going over quota costs 1000) | `assign_umpires` | "Umpiring duties = games played" (WARN) |
| 13 | With other umpire counts, duties are scaled in proportion | Exact (quota by largest remainder) | `assign_umpires` | INFO note |
| 14 | A team never umpires its own game, or a game at the same time as its own | Hard (no edge in the flow network) | `assign_umpires` | Implied by "Every umpiring slot filled" (FAIL if any unfilled) |
| 15 | The umpiring slots of one game go to different teams (default) | Hard (edge capacity 1) | `assign_umpires` | Not separately checked |
| 16 | Umpiring mode preference: off week (cost 0), then same day and ground (1), then same day other ground (2), then any other free team (3); `off_week_only` and `any_free` change this | Min-cost objective | `assign_umpires` | "When" column in the Umpiring Duties sheet |
| H1 | First-named team is home ("Team A vs Team B": A is home) | Output convention | `build_tables` (Match, Home team, Away team) | n/a |
| H2 | Each team half home, half away (±1 for odd counts) | Hard (exact for unlocked games) | `balance_home_away` | "Home/away balance" |
| H3 | Repeat meetings (double round robin) split home/away evenly | Hard (exact) | `balance_home_away` | Covered by H2 only |
| H4 | Locked games keep their order; `fixed_home_away: true` keeps every fixture's given order | Config | `balance_home_away` | Shown in e09 and e10 |

## Input validation rules (hard stops, exit code 2)
Team in two groups · special request for an unknown team · request naming an unknown ground · unknown request type · unknown umpire mode · a team scheduled against itself · bad day name for a ground. A missing games-per-day limit for a ground's day is **not** a hard stop: it defaults to 1, and an INFO line in the checks says so.

## Defaults (used when the user doesn't specify; SKILL.md says to state them)
2 umpires per game · `off_week_first` · 1 off week per team · different umpiring teams per game · `max_weeks` 40 · `--tries` 300 · `--seed` 7.
