# 5. Scheduling algorithms and optimization techniques used

Everything here describes code in `build_schedule.py`. No solver library (CP-SAT, MILP, etc.) is used; it's plain Python.

## 5.1 Overall strategy: decomposition
The problem is split into three stages, each handled by a method suited to it:

1. **Timetabling** (which fixture goes in which date, time and ground): hard combinatorial, so it's handled by a **randomized greedy construction with restarts and local repair**.
2. **Umpire assignment** (given the timetable): a transportation-style problem, solved **exactly** by **min-cost flow**.
3. **Home/away orientation** (given the timetable): solved **exactly** by **Euler-circuit orientation**.

Stages 2 and 3 don't change dates or grounds, so they can't break stage-1 rules.

## 5.2 Fixture generation
Round robin: `itertools.combinations` over each group's teams, repeated `rounds` times, plus any `cross_group_fixtures`. Custom: the given list. Self-fixtures and unknown teams are rejected.

## 5.3 Season-length search
`estimate_weeks` gives a lower bound, capped at `max_weeks`: the larger of total fixtures ÷ slots per week, and the most fixtures any team has ÷ that team's weekly capacity. Off weeks are added on top. `main` then:

1. For W = estimate upward to `max_weeks`: run 40 attempts. If any attempt schedules every fixture, run the remaining `tries − 40` at that W. If the best score still includes a ground repeat, also run `tries/2` attempts at W+1.
2. **Strict rotation escalation**: if no complete attempt is free of repeats, run `tries` more attempts at W+1, W+2, W+3 and W+4, stopping as soon as one is found.
3. Sort attempts by (unscheduled count, repeat count, off weeks outside the season, avoided-ground games, score). The escalation in step 2 stops only when an attempt meets all of these.

## 5.4 One construction attempt (`schedule_attempt`)
1. Assign off weeks (5.5).
2. Shuffle the fixture list (seeded RNG) and place any locked games.
3. For each week → date → time slot, while open grounds and fixtures remain, pick the **best (fixture, ground) pair across all open grounds in that slot**:
   - **Filters (hard):** both teams are outside their off week, available that date, under their daily limit, and not busy at that time; the pair hasn't met that date.
   - **Score (lower is better):**

| Term | Weight | Purpose |
|---|---|---|
| ground already in team's current rotation | +100 per team | strict rotation |
| avoided ground | +150 per team | special request |
| preferred ground | −8 per team | special request |
| prior games by team on this ground | +3 each | per-team ground balance |
| team's remaining fixtures | −4 each | schedule teams with most left first |
| team's games played so far | +1.5 each | keep teams level |
| team already playing that day | −3 | fill the games-per-day quota (e.g. 2 + 2) |
| ground load (games ÷ slots so far) | +2 × ratio | league-wide ground share |
| random noise | 0–2 | diversity across restarts |

   Choosing jointly across grounds (instead of ground by ground) was added during development because filling one ground at a time let early grounds take fixtures that fit later grounds better.
4. **Ground repair** (`repair_grounds`): for every pair of unlocked games in the same date and time, swap their grounds if that lowers `100 × repeats + 150 × avoided uses + 10 × imbalance`. Up to 4 passes. Swapping within one slot changes no other constraint, so it's always safe.
5. **Attempt score**: `10000 × unscheduled + 100 × repeats + 10 × imbalance + 20 × weeks used + 150 × avoided-ground games`.

## 5.5 Off-week assignment
Fixed off weeks first. Then each team, in shuffled order, takes the week with the lowest `10 × teams already off + 4 × same-group teams off + 3 if the team is unavailable that week + noise`. This spreads umpiring capacity across weeks. Weeks are chosen from 1..W. If the construction finishes before week W, the attempt is rebuilt once more (up to 3 times) with off weeks drawn only from the weeks that had games, keeping the same horizon W. An off week still outside the season adds 1000 to the score and fails a check. (This is the fix for defect D2.)

## 5.6 Umpire assignment: min-cost flow
Network: **source → team → game → sink**.
- source → team: capacity = quota (games played × umpires per game ÷ 2, rounded by largest remainder so the total is exact), cost 0. Plus an overflow edge with unlimited capacity at **cost 1000**, so every slot can be filled while any deviation from quota is kept as small as possible.
- team → game: added only if the team is eligible (not playing in the game, not playing at the same time, available that date). Capacity 1 when umpiring teams must differ. Cost 0 for an off-week team, 1 for a team playing the same day at the same ground, 2 for the same day at another ground, 3 otherwise (`any_free`: all 0; `off_week_only`: only off-week edges).
- game → sink: capacity = umpires needed.

Solved by **successive shortest augmenting paths using SPFA** (a Bellman-Ford variant, which handles the negative-cost reverse edges). With 2 umpires per game, total quota equals total demand, so the solution meets "duties = games played" exactly whenever the eligibility graph allows it.

The top 8 timetables get umpires assigned, and the final pick uses `score + 500 × unfilled slots + 30 × quota deviation`, after unscheduled count, repeat count, off weeks outside the season and avoided-ground games.

## 5.7 Home/away: Euler orientation
1. For each pair that meets k times, orient ⌊k/2⌋×2 of those meetings alternately (A home, then B home). Every repeat pairing is then split evenly.
2. Leftover games form a multigraph. Odd-degree teams are joined to a dummy node so every degree is even. **Hierholzer's algorithm** walks Euler circuits, and each game is oriented in the direction it's walked. On a circuit, every team is entered as often as it's left, so after removing dummy edges, each team's |home − away| ≤ 1. This is guaranteed, not heuristic.
3. Locked games keep their order. A local pass flips unlocked games when that lowers the imbalance around them. This step is a heuristic.

## 5.8 Determinism
Every random choice uses one `random.Random(seed)`, so the same input and seed give identical output. Verified during packaging (byte-identical JSON).

## 5.9 Complexity (informal)
Construction is about O(slots × fixtures × grounds) per attempt, times `tries` (and more when the season-length search escalates). The repair pass re-evaluates the whole schedule for each candidate swap. Measured run times are in the README. No profiling or optimization of run time was done.
