# 6. Validation logic, test cases and edge cases

## 6.1 Built-in validation (`run_checks`)
Checks are recomputed from the **final game list**. They don't reuse the construction step's counters, so a bookkeeping bug in construction would still be caught. Results: **PASS**, **FAIL**, **WARN** (soft goal missed) or **INFO**.

| Check | Fails or warns when |
|---|---|
| All fixtures scheduled | any fixture couldn't be placed within `max_weeks` (FAIL; lists them) |
| No team double-booked | a team appears twice in one date and time (FAIL) |
| Games-per-day limits | a team goes over its limit on a date (FAIL) |
| Home/away balance | any team has \|home − away\| > 1 (FAIL) |
| No games in off week | an unlocked game falls in a team's off week (FAIL) |
| Off weeks inside the season | a team's off week falls after the last week with a game (FAIL; added with the D2 fix) |
| Ground rotation | any team repeats a ground before completing its rotation (FAIL; team, ground, date) |
| Ground balance per team (±1) | a team's counts across non-preferred, non-avoided grounds differ by more than 1 (WARN) |
| Ground share of league games | ground utilization ratios differ by more than 0.15 (WARN) |
| Every umpiring slot filled | any game is short of umpires (FAIL) |
| Umpiring duties = games played | any team's duties differ from its target by 1 or more (WARN) |
| Umpiring balance note | umpires per game ≠ 2, so totals can't match exactly (INFO) |
| Per special request | unavailable dates and weeks honored, avoided grounds unused, fixed off week given (PASS or FAIL); preferred-ground count (INFO) |
| Config warnings / manual notes | defaults applied, or notes carried from the config (INFO) |

Not covered by a check: same pair twice on one date (prevented by construction only), distinct umpiring teams per game (prevented by the flow network only), and nothing else.

## 6.2 How testing was done
There's **no automated unit test suite** (pytest or similar) in the project. Testing was scenario-based: run the engine on representative configs and read the checks.
- **During development**, Claude ran these scenarios after every change: the 12-team example, a 16-team double round robin with 4 special requests, `off_week_only` mode, 1 umpire per game, and odd game counts with a cross-group fixture. The results drove three algorithm changes (doc 10).
- **During packaging**, the same 5 scenarios were recreated with anonymized names, and **10 edge cases** were added. All 15 run through `./reproduce.sh`. Every output is in `examples/outputs/` (`.xlsx`, `.json`, `.log`).

## 6.3 Scenario results (after the D1 and D2 fixes, seed 7, `--tries 300`)

| # | Scenario | Expected | Actual | Result |
|---|---|---|---|---|
| 01 | 12 teams, 2 groups, single round robin, 3 grounds × 2 slots, Sat 2 + Sun 2, 2 requests | All checks pass | 30 games, 5 weeks, all PASS, 1 INFO | ✅ |
| 02 | 16 teams, double round robin, 5 requests (unavailable date, preferred and avoided ground, fixed off week, per-team daily limit) | All pass, requests met | 112 games, 11 weeks, all PASS, 0 ground repeats, duties = games for all 16 teams | ✅ |
| 03 | As 02 with `off_week_only` | Shortfall reported, not hidden | 50 umpiring slots unfilled (FAIL). Per-team duties at most 12, some teams 5 | ✅ correctly reported |
| 04 | As 02 with 1 umpire per game | Totals can't match; scaled, with an INFO note | All PASS + INFO note | ✅ |
| 05 | 16 teams, single round robin + 1 cross-group game (odd counts) | Home/away within 1 | 57 games, 6 weeks; e.g. 8 games → 4/4; 7 games → 3/4; all PASS | ✅ |

Why 03 fails: with only off-week teams allowed, a team can umpire at most the games in its own off week, with one slot per game per team. One or two teams off per week can't cover around 20 umpiring slots, so the check correctly reports the gap. This is why `off_week_first` is the default.

## 6.4 Edge cases (added during packaging)

| # | Edge case | Expected | Actual | Result |
|---|---|---|---|---|
| e01 | Team listed in two groups | Clear error | `CONFIG ERROR: Team listed in more than one group: ['Falcons']`, exit 2 | ✅ |
| e02 | Request for unknown team | Clear error | `CONFIG ERROR: Special request for unknown team 'Nobody'`, exit 2 | ✅ |
| e03 | Request names unknown ground | Clear error | `CONFIG ERROR: Request names unknown ground 'Ground Z'`, exit 2 | ✅ |
| e04 | Unknown request type | Clear error | `CONFIG ERROR: Unknown special request type 'wants_lunch'`, exit 2 | ✅ |
| e05 | Invalid umpire mode | Clear error | `CONFIG ERROR: Unknown umpire_mode 'random'`, exit 2 | ✅ |
| e06 | Team scheduled against itself | Clear error | `CONFIG ERROR: Fixture of a team against itself: Owls`, exit 2 | ✅ |
| e07 | No games-per-day limit for Sunday | Default 1, with warning | Schedule built; INFO "No games-per-day limit given for Sun; using 1." | ✅ |
| e08 | `max_weeks: 1` (season too short) | FAIL "All fixtures scheduled" | FAIL lists all 30 fixtures; the single week is every team's off week, so the off-week check also fails. Exit 0. (Before the D1 fix: unhandled `ValueError`, exit 1) | ✅ fixed |
| e09 | Locked game with locked umpires | Kept exactly | Game 1 = Kestrels vs Falcons, Ground A, Sat 08:00, umpires Lions and Tigers; all PASS | ✅ |
| e10 | Custom fixtures + `fixed_home_away: true` | Given order kept | All 4 fixtures keep their given home team. WARN: Hawks (0 games) gets 1 duty because the tiny league leaves no other eligible umpire | ✅ correctly reported |

## 6.5 Other checks done during packaging
- **Determinism:** two runs of scenario 01 produced byte-identical JSON, matching the committed output.
- **Off weeks inside the season:** before the D2 fix, a script compared each team's off week with the last week that has a game. Scenarios 01, 05, e07 and e09 each had 3–4 teams whose off week fell after the final game. After the fix, the new check passes in every scenario except e08, where the season has no weeks at all.

## 6.6 Defects found during packaging

| ID | Defect | Cause | Suggested fix (proposed) |
|---|---|---|---|
| D1 | Crash when `max_weeks` < estimated weeks | `main`'s search loop never runs, so `min()` gets an empty list | **Fixed:** the search starts at `min(estimate, max_weeks)`, so unplaced fixtures are reported by the checks |
| D2 | An off week can fall after the last game | Off weeks are chosen from 1..W before construction; the season may end before week W | **Fixed:** an attempt that ends early is rebuilt with off weeks drawn only from weeks that had games; selection ranks in-season off weeks right after ground rotation; new check. Seasons in samples 01 and 05 grew by one week, and 16-team run time rose from about 14 s to about 1 minute |
| D3 | Code comment says "one or two extra weeks"; the loop allows up to 4 | Comment not updated | **Fixed:** comment corrected |
| D4 | rules.md says each ground's share is within ±1; the check uses a 0.15 utilization-ratio spread | Rule and check written separately | Align the rule text and the check |

## 6.7 Proposed test automation (not built)
A `pytest` suite turning sections 6.3–6.4 into assertions; property-based tests (random leagues → every hard check passes); a regression snapshot of the seeded outputs; and CI on each commit.
