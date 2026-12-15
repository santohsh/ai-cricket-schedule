---
name: cricket-league-scheduler
description: Build a cricket league schedule from the league format, team groups, grounds and games per day, with balanced ground rotation and umpiring duties equal to games played. Use for any request to create, rebuild or adjust a cricket league fixture schedule.
---

# Cricket League Scheduler

Builds a full season schedule for a cricket league. It covers fixtures, dates, time slots, grounds, each team's off week and umpiring assignments. Then it checks the result against the league rules before delivering it.

## No guesswork

Every part of the schedule follows a written rule, and nothing is decided by guessing:
- **Inputs**: if a required input is missing or unclear, ask. Don't assume a team list, group split, ground, date or limit. If a default is used for an optional item, say so in the confirmation summary.
- **Schedule**: fixtures, dates, grounds, home/away and umpires all come from `scripts/build_schedule.py`. Never write or change rows by hand. Change the config and run the script again.
- **Results**: report what the checks say. Don't say a rule is met unless its check passed.

The full rule set is in `references/rules.md`. The input format is in `references/input_schema.md`.

## Step 1: Collect the inputs

Ask the user to upload the league details (spreadsheet, document, PDF or pasted text), or to type them in. Read whatever they provide, then ask only for what is still missing. Do not guess any required item.

Required:
1. **League format**: single or double round robin within groups, or a custom fixture list. If knockouts follow the group stage, note them. Knockout dates are only reserved, since the teams aren't known yet.
2. **Total number of teams**, with their names.
3. **Number of groups**, and which team is in which group. If groups aren't given, offer to split the teams evenly and show the split for approval.
4. **Grounds**: the name of each ground, the days it's available, and its start times (one start time is one game slot).
5. **Season start date**, plus any blocked dates (holidays, ground closures).
6. **Games per team per day**: for example, Saturday 2 and Sunday 2. Always ask this question explicitly.

Ask about these too, and use the defaults if the user doesn't answer:
7. **Special requests for any team**: unavailable dates or weeks, preferred or avoided grounds, a fixed off week, a different games-per-day limit. Default: none.
8. **Umpires per game**. Default: 2 umpiring slots per game.
9. **Umpiring mode**. Default: `off_week_first`, where the off week is used first and any remaining duties go into free slots. See rules.md.
10. **Off weeks per team**. Default: 1.

Turn free-text special requests into the structured types in `input_schema.md`. If a request doesn't fit any type, keep it under `notes` and tell the user it will be handled by hand.

## Step 2: Confirm before building

Show a short summary and wait for the user to confirm, for example: "16 teams in 2 groups, single round robin, 3 grounds (Ground A, Ground B, Ground C) with 2 slots each on Sat/Sun, 2+2 games per team per weekend, season starts 9 Jan, 2 special requests."

## Step 3: Write the config and run the scheduler

Write the inputs to `league_config.json`, following `references/input_schema.md` (`templates/league_config_example.json` is an example). Then run:

```bash
python3 scripts/build_schedule.py league_config.json --out schedule.xlsx --json schedule.json --tries 300
```

The script builds the fixtures and assigns off weeks, dates, slots and grounds. It also sets home and away so each team has half its games at home. The first-named team is home: "Kestrels vs Harbour XI" means Kestrels are home and Harbour XI are away. It tries many random arrangements and keeps the best one, assigns umpires with a min-cost flow, and runs every check. It prints a summary of the checks.

## Step 4: Review the checks

Read the `Checks` section of the output. For each check that failed:
- **Home/away balance**: this should only fail when locked games or `fixed_home_away` force an imbalance. Name the team and its counts.
- **Unscheduled fixtures**: the script already adds weeks automatically. If fixtures are still missing, the inputs can't fit (for example, too few slots for the games-per-day limit). Explain why and suggest a change: more slots, a higher games-per-day limit, or a longer season.
- **Ground repeat before full rotation**: a team may not repeat a ground while another ground is available. Run again with `--tries 1000`. If it still fails, report which team, ground and date, and suggest adding a ground slot or a week.
- **Umpiring shortfall**: usually caused by `off_week_only` mode or too few off teams in a week. Suggest `off_week_first`, or more off weeks per team.
- **Special request not met**: list it with the reason.

Don't hide a failed check. Present it to the user with the options for fixing it.

## Step 5: Deliver

The schedule is a table that people sort and filter:
- If a Sheets artifact type is available and the user didn't ask for a file format, make the schedule a Sheet, using `schedule.json`. Use tabs: Schedule, Team Summary, Ground Summary, Umpiring Duties, Checks.
- Otherwise, or if they asked for Excel, send `schedule.xlsx`.

In the reply, give the season length, the total number of games, whether all checks passed, and any special requests that couldn't be met. Don't repeat the table.

## Changes after delivery

If the user asks for changes (a team withdraws, a ground closes, a date moves), update `league_config.json` and run the script again. Rebuilding is safer than editing by hand, because the ground-rotation and umpiring rules depend on every game. If they want earlier weeks kept as they are, add those games as `locked_games` in the config (see the schema).
