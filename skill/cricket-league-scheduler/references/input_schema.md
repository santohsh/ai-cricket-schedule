# league_config.json

```jsonc
{
  "league_name": "Example Cricket League 2027",
  "format": {
    "type": "round_robin",       // "round_robin" or "custom"
    "rounds": 1,                  // 1 = single, 2 = double round robin
    "cross_group_fixtures": []    // optional extra games: [["Kestrels","Hawks"], ...]
  },
  "custom_fixtures": [],          // when type is "custom": [["TeamA","TeamB"], ...]
  "groups": {
    "A": ["Kestrels", "Falcons", "Eagles", "Hawks"],
    "B": ["Lions", "Tigers", "Panthers", "Jaguars"]
  },
  "grounds": [
    {"name": "Ground A",      "days": ["Sat", "Sun"], "slots": ["08:00", "13:00"]},
    {"name": "Ground B", "days": ["Sat", "Sun"], "slots": ["08:00", "13:00"],
     "blocked_dates": ["2027-02-14"]}
  ],
  "season_start": "2027-01-09",   // first week starts on this date
  "blocked_dates": ["2027-03-27"],// no games league-wide
  "games_per_team_per_day": {"Sat": 2, "Sun": 2},
  "umpires_per_game": 2,
  "umpire_mode": "off_week_first",  // off_week_first | off_week_only | any_free
  "distinct_umpire_teams": true,
  "off_weeks_per_team": 1,
  "max_weeks": 40,                // safety limit on season length
  "fixed_home_away": false,       // true only if the user's fixtures already set home/away
                                  // (team1 = home). Otherwise the script balances it.
  "special_requests": [
    {"team": "Kestrels", "type": "unavailable_dates",  "dates": ["2027-01-16"]},
    {"team": "Falcons",   "type": "unavailable_weeks",  "weeks": [3]},
    {"team": "Eagles",    "type": "preferred_grounds",  "grounds": ["Ground A"]},
    {"team": "Hawks",     "type": "avoid_grounds",      "grounds": ["Ground B"]},
    {"team": "Lions",     "type": "off_week",           "weeks": [2]},
    {"team": "Tigers",    "type": "games_per_day",      "limits": {"Sat": 1, "Sun": 2}}
  ],
  "locked_games": [               // optional: games to keep exactly as they are
    {"date": "2027-01-09", "time": "08:00", "ground": "Ground A",
     "team1": "Kestrels", "team2": "Falcons", "umpires": ["Lions", "Tigers"]}
  ],
  "notes": ["Requests that need manual handling go here"]
}
```

Notes
- Day names: Mon Tue Wed Thu Fri Sat Sun. Dates: YYYY-MM-DD. Times: HH:MM (24 h).
- Weeks are numbered from 1, counting 7-day blocks from `season_start`.
- A team's off week counts as its `unavailable_weeks` for playing, but the team is available to umpire that week.
- Team names must match exactly across groups, requests and locked games.
