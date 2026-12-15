# League scheduling rules

Rules marked **hard** are never broken. Rules marked **soft** are met wherever possible, and any miss is reported in the checks.

## Fixtures
1. **Hard.** Fixtures come from the format. In a round robin, every pair of teams in a group plays `rounds` times (1 = single, 2 = double).
2. **Hard.** A team plays no more than its games-per-day limit on any date. Teams can have their own limits through special requests.
3. **Hard.** A team never has two games in the same date and time slot.
4. **Hard.** The same two teams never meet twice on the same date.
5. **Hard.** A team plays no games in its off week.
6. **Hard.** No games are scheduled on blocked dates, or on dates a team has marked unavailable (for that team).

## Home and away
H1. **Hard.** In every fixture, the team named first is the home team and the team named second is the away team. "Kestrels vs Harbour XI" means Kestrels are home and Harbour XI are away. The schedule shows this in the Match, Home team and Away team columns.
H2. **Hard.** Each team plays half its games at home and half away. A team with 6 games has 3 home and 3 away. When a team's game count is odd (7, say), the split is 4 and 3, never wider.
H3. **Hard.** When two teams meet more than once (double round robin), each hosts the other an equal number of times. In a double round robin, each team hosts the other once.
H4. Home/away is calculated by the script, never picked by hand or guessed. Locked games keep their given order, and the other games are balanced around them. Set `fixed_home_away: true` only when the user supplies fixtures with home and away already decided.

## Grounds
7. **Strict.** A team doesn't play on the same ground again until it has played on every ground once. After that, the rotation starts over. If any other ground is available, the same ground is never repeated. The scheduler swaps grounds between games in the same slot, or adds a week, before it allows a repeat. A repeat is allowed only when no other ground can be used, and every repeat is reported in the checks with the team, ground and date. Grounds a team asked to avoid are left out of its rotation.
8. **Soft.** Each team's games are spread evenly across the grounds (within ±1 per ground).
9. **Soft.** Each ground hosts an even share of the league's games, within ±1 per available slot. Grounds with more slots host more games.
10. **Soft.** A preferred ground is favored for that team, and an avoided ground is used for it only if there's no other option.

## Off week and umpiring
11. **Hard.** Each team gets `off_weeks_per_team` off weeks (default 1). Off weeks are spread across the season so that every week has teams available to umpire.
12. **Target.** Each team's umpiring duties equal the number of games it plays. If Kestrels play 5 games, they do 5 umpiring duties.
13. With 2 umpiring slots per game, rule 12 balances exactly: total duties = 2 × games = total games played. With any other number of umpires per game, the totals can't match exactly. In that case each team's duties are kept in proportion to its games, and the check reports the gap.
14. **Hard.** A team never umpires a game it plays in, or a game in the same date and time slot as one of its own games.
15. **Hard (default).** The two umpiring slots of a game go to two different teams. Set `distinct_umpire_teams: false` to allow one team to send both umpires.
16. **Umpiring mode** (which teams are chosen, in order of preference):
    - `off_week_first` (default): teams in their off week first, then teams playing the same day at the same ground, then other teams that are free at that time.
    - `off_week_only`: only teams in their off week. This can leave slots unfilled if few teams are off that week.
    - `any_free`: any team that is free at that time, with no preference.

## Checks run on every schedule
- All fixtures scheduled.
- No team double-booked; no team over its daily limit.
- Home/away balance: each team's home and away counts differ by at most 1.
- Ground rotation (rule 7): number of repeats.
- Ground balance per team (rule 8) and per ground (rule 9).
- Umpiring: every slot filled, and each team's duties compared with its games played.
- Special requests: each one met or listed as not met.
