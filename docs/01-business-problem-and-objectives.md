# 1. Business problem and project objectives

## The problem
Amateur cricket leagues are run by volunteers. Each season someone has to produce a fixture schedule that:

- fits a fixed number of grounds and time slots on weekend days,
- respects how many games a team can play in one day (for example 2 on Saturday and 2 on Sunday),
- is fair about grounds, so no team gets stuck on the worst ground and every team plays on every ground,
- is fair about home and away,
- gives every team an off week, and
- shares umpiring fairly. In this league, teams umpire each other's games, and a team owes as many umpiring duties as games it plays.

Doing this by hand in a spreadsheet takes a long time and mistakes are easy to make: double bookings, a team stuck on one ground, umpiring loads out of balance. It's also hard to redo when a team withdraws or a ground closes.

## Who uses it
- **League organizer / fixtures secretary**: provides the inputs and publishes the schedule.
- **Team captains**: read the schedule and their umpiring duties.

## Objectives (as stated by the organizer during the project)
1. Build a schedule from the **league format, team groups, available grounds and games per day**.
2. **Ask** for the inputs (upload or typed), including any **special requests for a team**, and adjust the schedule to them.
3. **Ask how many games a team plays on each day.**
4. **Give each team an off week** to do umpiring duties.
5. **Umpiring duties = games played**, per team.
6. **Distribute grounds equally**, and don't let a team **repeat a ground until it has played on every ground**, whenever another ground is available.
7. **Balance home and away**: half home and half away, with the first-named team as home ("Team A vs Team B" means Team A is home).
8. **No guesswork**: every decision follows a rule, and missing inputs are asked for, not assumed.

## Success criteria used in the project
A schedule is acceptable when all hard checks pass (all fixtures scheduled, no double booking, daily limits met, no games in off weeks, home/away balanced, no ground repeats, all umpiring slots filled) and every special request is either met or clearly reported as not met.

## Out of scope for the build
Publishing to a league website, notifying teams, results and standings tracking, and knockout scheduling. Knockout was mentioned in the skill instructions but not implemented; see doc 09.
