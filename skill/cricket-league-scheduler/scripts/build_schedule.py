#!/usr/bin/env python3
"""Cricket league scheduler.

Usage:
    python3 build_schedule.py league_config.json --out schedule.xlsx --json schedule.json --tries 300

Reads the league config (see references/input_schema.md), builds fixtures, assigns
off weeks, dates, slots and grounds (randomised greedy with restarts, best kept),
assigns umpires with a min-cost flow, runs all rule checks and writes the result.
"""
import argparse
import datetime as dt
import itertools
import json
import math
import random
import sys
from collections import defaultdict, deque

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def d(s):
    return dt.date.fromisoformat(s)


class ConfigError(Exception):
    pass


# --------------------------------------------------------------------------- config
class League:
    def __init__(self, cfg):
        self.cfg = cfg
        self.name = cfg.get("league_name", "Cricket League")
        self.groups = cfg.get("groups") or {}
        if not self.groups:
            raise ConfigError("No groups/teams given.")
        self.teams = [t for g in self.groups.values() for t in g]
        if len(set(self.teams)) != len(self.teams):
            dupes = sorted({t for t in self.teams if self.teams.count(t) > 1})
            raise ConfigError(f"Team listed in more than one group: {dupes}")
        self.team_group = {t: g for g, ts in self.groups.items() for t in ts}

        self.grounds = cfg.get("grounds") or []
        if not self.grounds:
            raise ConfigError("No grounds given.")
        for g in self.grounds:
            g.setdefault("days", ["Sat", "Sun"])
            g["slots"] = sorted(g.get("slots") or ["08:00"])
            g["_blocked"] = {d(x) for x in g.get("blocked_dates", [])}
            for day in g["days"]:
                if day not in DAYS:
                    raise ConfigError(f"Bad day name '{day}' for ground {g['name']}")
        self.ground_names = [g["name"] for g in self.grounds]

        self.start = d(cfg["season_start"])
        self.blocked = {d(x) for x in cfg.get("blocked_dates", [])}
        self.gpd = cfg.get("games_per_team_per_day") or {}
        self.warnings = []
        for g in self.grounds:
            for day in g["days"]:
                if day not in self.gpd:
                    self.warnings.append(
                        f"No games-per-day limit given for {day}; using 1.")
                    self.gpd[day] = 1
        self.ump_n = int(cfg.get("umpires_per_game", 2))
        self.mode = cfg.get("umpire_mode", "off_week_first")
        if self.mode not in ("off_week_first", "off_week_only", "any_free"):
            raise ConfigError(f"Unknown umpire_mode '{self.mode}'")
        self.distinct = bool(cfg.get("distinct_umpire_teams", True))
        self.off_k = int(cfg.get("off_weeks_per_team", 1))
        self.max_weeks = int(cfg.get("max_weeks", 40))

        # special requests
        self.unavail_dates = defaultdict(set)
        self.unavail_weeks = defaultdict(set)
        self.pref = defaultdict(set)
        self.avoid = defaultdict(set)
        self.fixed_off = defaultdict(list)
        self.limits = defaultdict(dict)
        self.requests = cfg.get("special_requests", [])
        for r in self.requests:
            t = r.get("team")
            if t not in self.team_group:
                raise ConfigError(f"Special request for unknown team '{t}'")
            typ = r.get("type")
            if typ == "unavailable_dates":
                self.unavail_dates[t] |= {d(x) for x in r["dates"]}
            elif typ == "unavailable_weeks":
                self.unavail_weeks[t] |= {int(w) for w in r["weeks"]}
            elif typ == "preferred_grounds":
                self.pref[t] |= set(r["grounds"])
            elif typ == "avoid_grounds":
                self.avoid[t] |= set(r["grounds"])
            elif typ == "off_week":
                self.fixed_off[t] += [int(w) for w in r["weeks"]]
            elif typ == "games_per_day":
                self.limits[t].update(r["limits"])
            else:
                raise ConfigError(f"Unknown special request type '{typ}'")
            for key in ("grounds",):
                for gname in r.get(key, []):
                    if gname not in self.ground_names:
                        raise ConfigError(f"Request names unknown ground '{gname}'")

        self.fixtures = self._fixtures()
        self.locked = cfg.get("locked_games", [])

    def _fixtures(self):
        fmt = self.cfg.get("format", {"type": "round_robin", "rounds": 1})
        out = []
        if fmt.get("type", "round_robin") == "custom":
            pairs = self.cfg.get("custom_fixtures", [])
        else:
            rounds = int(fmt.get("rounds", 1))
            pairs = []
            for ts in self.groups.values():
                for _ in range(rounds):
                    pairs += list(itertools.combinations(ts, 2))
            pairs += [tuple(p) for p in fmt.get("cross_group_fixtures", [])]
        for a, b in pairs:
            for t in (a, b):
                if t not in self.team_group:
                    raise ConfigError(f"Fixture names unknown team '{t}'")
            if a == b:
                raise ConfigError(f"Fixture of a team against itself: {a}")
            out.append((a, b))
        return out

    def week_of(self, date):
        return (date - self.start).days // 7 + 1

    def week_slots(self, w):
        """Slots of 1-based week w: dict date -> dict time -> [ground names]."""
        out = {}
        base = self.start + dt.timedelta(days=7 * (w - 1))
        for off in range(7):
            date = base + dt.timedelta(days=off)
            if date in self.blocked:
                continue
            dn = DAYS[date.weekday()]
            for g in self.grounds:
                if dn in g["days"] and date not in g["_blocked"]:
                    for tm in g["slots"]:
                        out.setdefault(date, {}).setdefault(tm, []).append(g["name"])
        return out

    def limit(self, team, date):
        dn = DAYS[date.weekday()]
        return int(self.limits[team].get(dn, self.gpd.get(dn, 0)))

    def team_unavailable(self, team, date):
        return date in self.unavail_dates[team] or self.week_of(date) in self.unavail_weeks[team]


# --------------------------------------------------------------------------- off weeks
def assign_off_weeks(L, W, rng):
    off = defaultdict(set)
    count = defaultdict(int)
    gcount = defaultdict(int)
    for t, ws in L.fixed_off.items():
        for w in ws:
            off[t].add(w)
            count[w] += 1
            gcount[(w, L.team_group[t])] += 1
    teams = L.teams[:]
    rng.shuffle(teams)
    for _ in range(L.off_k):
        for t in teams:
            if len(off[t]) >= L.off_k:
                continue
            best = None
            for w in range(1, W + 1):
                if w in off[t]:
                    continue
                s = (count[w] * 10 + gcount[(w, L.team_group[t])] * 4
                     + (3 if w in L.unavail_weeks[t] else 0) + rng.random())
                if best is None or s < best[0]:
                    best = (s, w)
            if best:
                w = best[1]
                off[t].add(w)
                count[w] += 1
                gcount[(w, L.team_group[t])] += 1
    return off


# --------------------------------------------------------------------------- scheduling
class Attempt:
    pass


def build_attempt(L, W, rng, off_horizon=None):
    A = Attempt()
    A.W = W
    A.off = assign_off_weeks(L, off_horizon or W, rng)
    remaining = list(L.fixtures)
    rng.shuffle(remaining)
    rem = defaultdict(int)
    for a, b in remaining:
        rem[a] += 1
        rem[b] += 1
    played = defaultdict(int)
    daycount = defaultdict(int)
    busy = set()
    pairday = set()
    cycle = defaultdict(set)
    tg = defaultdict(lambda: defaultdict(int))
    gtotal = defaultdict(int)
    gcap = defaultdict(int)
    repeats = []
    games = []
    taken = set()
    all_g = set(L.ground_names)

    def place(a, b, date, tm, gname, locked=False, umps=None):
        for t in (a, b):
            if gname in cycle[t]:
                repeats.append((t, gname, date))
                cycle[t] = set()
            cycle[t].add(gname)
            if cycle[t] >= (all_g - L.avoid[t] or all_g):
                cycle[t] = set()
            played[t] += 1
            daycount[(t, date)] += 1
            busy.add((t, date, tm))
            tg[t][gname] += 1
            rem[t] -= 1
        pairday.add((frozenset((a, b)), date))
        gtotal[gname] += 1
        taken.add((date, tm, gname))
        games.append({"date": date, "time": tm, "ground": gname, "team1": a, "team2": b,
                      "locked": locked, "umpires": list(umps or [])})

    # locked games first
    for lg in sorted(L.locked, key=lambda x: (x["date"], x["time"])):
        a, b = lg["team1"], lg["team2"]
        key = next((i for i, p in enumerate(remaining) if set(p) == {a, b}), None)
        if key is not None:
            remaining.pop(key)
        place(a, b, d(lg["date"]), lg["time"], lg["ground"], True, lg.get("umpires"))

    for w in range(1, W + 1):
        slots = L.week_slots(w)
        for date in sorted(slots):
            for tm in sorted(slots[date]):
                gl = slots[date][tm]
                for gname in gl:
                    gcap[gname] += 1
                open_g = [g for g in gl if (date, tm, g) not in taken]
                # pick the best (fixture, ground) pair across all grounds of this slot, repeat
                while open_g and remaining:
                    best = None
                    for i, (a, b) in enumerate(remaining):
                        ok = True
                        for t in (a, b):
                            if (w in A.off[t] or L.team_unavailable(t, date)
                                    or daycount[(t, date)] >= L.limit(t, date)
                                    or (t, date, tm) in busy):
                                ok = False
                                break
                        if not ok or (frozenset((a, b)), date) in pairday:
                            continue
                        base = 0.0
                        for t in (a, b):
                            base -= 4 * rem[t]
                            base += 1.5 * played[t]
                            if daycount[(t, date)] > 0:
                                base -= 3
                        for gname in open_g:
                            s = base + 2 * gtotal[gname] / max(gcap[gname], 1)
                            for t in (a, b):
                                if gname in cycle[t]:
                                    s += 100
                                if gname in L.avoid[t]:
                                    s += 150
                                if gname in L.pref[t]:
                                    s -= 8
                                s += 3 * tg[t][gname]
                            s += rng.random() * 2
                            if best is None or s < best[0]:
                                best = (s, i, gname)
                    if not best:
                        break
                    _, i, gname = best
                    a, b = remaining.pop(i)
                    place(a, b, date, tm, gname)
                    open_g.remove(gname)

    games.sort(key=lambda g: (g["date"], g["time"], g["ground"]))
    repair_grounds(L, games)
    A.games = games
    A.unscheduled = remaining
    ev = eval_grounds(L, games)
    A.repeats = ev["repeats"]
    A.weeks_used = max((L.week_of(g["date"]) for g in games), default=0)
    A.gcap = dict(gcap)
    A.avoid_used = ev["avoid"]
    A.score = (len(remaining) * 10000 + len(ev["repeats"]) * 100 + ev["imb"] * 10
               + A.weeks_used * 20 + ev["avoid"] * 150)
    return A


def off_weeks_outside(L, A):
    """(team, week) pairs whose off week falls after the last week with a game."""
    return [(t, w) for t in L.teams for w in sorted(A.off[t]) if w > A.weeks_used]


def schedule_attempt(L, W, rng):
    """One attempt whose off weeks all fall inside the season actually played.

    Off weeks are chosen from weeks 1..W before construction, but the greedy can finish
    early, leaving an off week after the last game. When that happens, rebuild with off
    weeks drawn only from the weeks that had games, keeping the same season horizon W.
    If that still fails, keep the attempt and let the score and the checks report it."""
    A = build_attempt(L, W, rng)
    for _ in range(3):
        if A.unscheduled or not off_weeks_outside(L, A):
            break
        B = build_attempt(L, W, rng, off_horizon=A.weeks_used)
        if B.unscheduled:
            break
        A = B
    A.off_outside = off_weeks_outside(L, A)
    A.score += len(A.off_outside) * 1000
    return A


def eval_grounds(L, games):
    """Ground rotation repeats, per-team imbalance and avoided-ground use for a game list."""
    all_g = set(L.ground_names)
    cycle = defaultdict(set)
    tg = defaultdict(lambda: defaultdict(int))
    repeats = []
    avoid = 0
    for g in sorted(games, key=lambda g: (g["date"], g["time"])):
        gn = g["ground"]
        for t in (g["team1"], g["team2"]):
            if gn in cycle[t]:
                repeats.append((t, gn, g["date"]))
                cycle[t] = set()
            cycle[t].add(gn)
            if cycle[t] >= (all_g - L.avoid[t] or all_g):
                cycle[t] = set()
            tg[t][gn] += 1
            if gn in L.avoid[t]:
                avoid += 1
    imb = 0
    for t in L.teams:
        vals = [tg[t][x] for x in L.ground_names if x not in L.avoid[t]]
        if vals and max(vals) - min(vals) > 1:
            imb += max(vals) - min(vals) - 1
    return {"repeats": repeats, "imb": imb, "avoid": avoid}


def repair_grounds(L, games, rounds=4):
    """Swap grounds between unlocked games in the same date/time slot when it reduces
    ground repeats, avoided-ground use and imbalance."""
    def cost():
        e = eval_grounds(L, games)
        return len(e["repeats"]) * 100 + e["avoid"] * 150 + e["imb"] * 10
    slots = defaultdict(list)
    for g in games:
        if not g["locked"]:
            slots[(g["date"], g["time"])].append(g)
    cur = cost()
    if cur == 0:
        return
    for _ in range(rounds):
        improved = False
        for gl in slots.values():
            for x, y in itertools.combinations(gl, 2):
                x["ground"], y["ground"] = y["ground"], x["ground"]
                c = cost()
                if c < cur:
                    cur = c
                    improved = True
                else:
                    x["ground"], y["ground"] = y["ground"], x["ground"]
        if not improved or cur == 0:
            break


# --------------------------------------------------------------------------- home / away
def balance_home_away(L, games):
    """Orient games so each team has half its games at home (team1) and half away (team2),
    within 1 when a team plays an odd number of games. Repeat meetings of the same pair are
    split evenly home/away first; the rest are oriented along Euler circuits, which gives
    every team |home - away| <= 1. Locked games keep their given order."""
    if L.cfg.get("fixed_home_away"):
        return
    free = [g for g in games if not g["locked"]]
    bypair = defaultdict(list)
    for g in free:
        bypair[tuple(sorted((g["team1"], g["team2"])))].append(g)
    rest = []
    for (a, b), gl in bypair.items():
        gl.sort(key=lambda g: (g["date"], g["time"]))
        k = len(gl) // 2 * 2
        for i, g in enumerate(gl[:k]):
            g["team1"], g["team2"] = (a, b) if i % 2 == 0 else (b, a)
        rest += gl[k:]
    # Euler orientation on remaining games (a dummy node pairs up odd-degree teams)
    DUMMY = None
    adj = defaultdict(list)  # node -> list of edge ids
    edges = []  # [u, v, game or None, used]
    for g in rest:
        u, v = g["team1"], g["team2"]
        edges.append([u, v, g, False])
        adj[u].append(len(edges) - 1)
        adj[v].append(len(edges) - 1)
    for t in [t for t in list(adj) if len(adj[t]) % 2]:
        edges.append([t, DUMMY, None, False])
        adj[t].append(len(edges) - 1)
        adj[DUMMY].append(len(edges) - 1)
    ptr = defaultdict(int)
    for start in list(adj):
        stack = [start]
        while stack:
            u = stack[-1]
            while ptr[u] < len(adj[u]) and edges[adj[u][ptr[u]]][3]:
                ptr[u] += 1
            if ptr[u] == len(adj[u]):
                stack.pop()
                continue
            e = edges[adj[u][ptr[u]]]
            e[3] = True
            v = e[1] if e[0] == u else e[0]
            if e[2] is not None:  # traverse u -> v: u is home
                e[2]["team1"], e[2]["team2"] = u, v
            stack.append(v)
    # local fix pass (matters only when locked games are present)
    def imb():
        h = defaultdict(int)
        for g in games:
            h[g["team1"]] += 1
            h[g["team2"]] -= 1
        return h
    for _ in range(3):
        h = imb()
        changed = False
        for g in free:
            a, b = g["team1"], g["team2"]
            before = max(abs(h[a]) - 1, 0) + max(abs(h[b]) - 1, 0)
            after = max(abs(h[a] - 2) - 1, 0) + max(abs(h[b] + 2) - 1, 0)
            if after < before:
                g["team1"], g["team2"] = b, a
                h[a] -= 2
                h[b] += 2
                changed = True
        if not changed:
            break


# --------------------------------------------------------------------------- umpiring
def min_cost_flow(n, edges, s, t, need):
    """edges: list of [u, v, cap, cost]. Returns (flow, cost, edge flows)."""
    graph = [[] for _ in range(n)]
    E = []  # [to, cap, cost, rev_index]
    for u, v, cap, cost in edges:
        graph[u].append(len(E)); E.append([v, cap, cost])
        graph[v].append(len(E)); E.append([u, 0, -cost])
    flow = cost = 0
    while flow < need:
        dist = [math.inf] * n
        inq = [False] * n
        prev = [-1] * n
        dist[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            inq[u] = False
            for ei in graph[u]:
                v, cap, c = E[ei]
                if cap > 0 and dist[u] + c < dist[v]:
                    dist[v] = dist[u] + c
                    prev[v] = ei
                    if not inq[v]:
                        inq[v] = True
                        q.append(v)
        if dist[t] == math.inf:
            break
        f = need - flow
        v = t
        while v != s:
            ei = prev[v]
            f = min(f, E[ei][1])
            v = E[ei ^ 1][0]
        v = t
        while v != s:
            ei = prev[v]
            E[ei][1] -= f
            E[ei ^ 1][1] += f
            v = E[ei ^ 1][0]
        flow += f
        cost += f * dist[t]
    return flow, cost, E


def assign_umpires(L, A):
    games = A.games
    played = defaultdict(int)
    for g in games:
        played[g["team1"]] += 1
        played[g["team2"]] += 1
    total_need = len(games) * L.ump_n
    # quota: duties equal games played (scaled if umpires_per_game != 2)
    raw = {t: played[t] * L.ump_n / 2 for t in L.teams}
    quota = {t: int(math.floor(raw[t])) for t in L.teams}
    short = total_need - sum(quota.values())
    for t in sorted(L.teams, key=lambda t: raw[t] - quota[t], reverse=True)[:max(short, 0)]:
        quota[t] += 1
    # locked umpires
    for g in games:
        for u in g["umpires"]:
            quota[u] = quota.get(u, 0) - 1
    open_games = [g for g in games if len(g["umpires"]) < L.ump_n]

    T = len(L.teams)
    tidx = {t: i + 1 for i, t in enumerate(L.teams)}
    S, SINK = 0, T + len(open_games) + 1
    edges = []
    for t in L.teams:
        if quota[t] > 0:
            edges.append([S, tidx[t], quota[t], 0])
        edges.append([S, tidx[t], 10 ** 6, 1000])  # extra duties beyond quota: heavy cost
    playing_on = defaultdict(set)  # (team, date) -> grounds
    busy = set()
    for g in games:
        for t in (g["team1"], g["team2"]):
            playing_on[(t, g["date"])].add(g["ground"])
            busy.add((t, g["date"], g["time"]))
    team_edge_pos = []
    for j, g in enumerate(open_games):
        gn = T + 1 + j
        need = L.ump_n - len(g["umpires"])
        edges.append([gn, SINK, need, 0])
        w = L.week_of(g["date"])
        for t in L.teams:
            if t in (g["team1"], g["team2"]) or (t, g["date"], g["time"]) in busy:
                continue
            if g["date"] in L.unavail_dates[t] or (w in L.unavail_weeks[t] and w not in A.off[t]):
                continue
            if L.distinct and t in g["umpires"]:
                continue
            is_off = w in A.off[t]
            if L.mode == "off_week_only" and not is_off:
                continue
            if L.mode == "any_free":
                c = 0
            elif is_off:
                c = 0
            elif g["ground"] in playing_on[(t, g["date"])]:
                c = 1
            elif playing_on[(t, g["date"])]:
                c = 2
            else:
                c = 3
            team_edge_pos.append((len(edges), t, j))
            edges.append([tidx[t], gn, 1 if L.distinct else need, c])
    need_total = sum(L.ump_n - len(g["umpires"]) for g in open_games)
    flow, cost, E = min_cost_flow(SINK + 1, edges, S, SINK, need_total)
    for pos, t, j in team_edge_pos:
        used = E[2 * pos + 1][1]  # reverse edge capacity == flow
        for _ in range(used):
            open_games[j]["umpires"].append(t)
    duties = defaultdict(int)
    for g in games:
        for u in g["umpires"]:
            duties[u] += 1
    A.duties = duties
    A.played = played
    A.ump_unfilled = sum(max(0, L.ump_n - len(g["umpires"])) for g in games)
    A.ump_dev = sum(abs(duties[t] - raw[t]) for t in L.teams)
    A.ump_target = raw


# --------------------------------------------------------------------------- checks
def run_checks(L, A):
    checks = []

    def add(name, ok, detail, level=None):
        checks.append({"check": name, "result": level or ("PASS" if ok else "FAIL"), "details": detail})

    add("All fixtures scheduled", not A.unscheduled,
        f"{len(A.games)} games scheduled" if not A.unscheduled else
        f"{len(A.unscheduled)} not scheduled: " + "; ".join(f"{a} vs {b}" for a, b in A.unscheduled))

    busy = defaultdict(int)
    day = defaultdict(int)
    for g in A.games:
        for t in (g["team1"], g["team2"]):
            busy[(t, g["date"], g["time"])] += 1
            day[(t, g["date"])] += 1
    dbl = [k for k, v in busy.items() if v > 1]
    add("No team double-booked", not dbl, "; ".join(f"{t} {dd} {tm}" for t, dd, tm in dbl) or "OK")
    over = [(t, dd, n) for (t, dd), n in day.items() if n > L.limit(t, dd)]
    add("Games-per-day limits", not over,
        "; ".join(f"{t} plays {n} on {dd} (limit {L.limit(t, dd)})" for t, dd, n in over) or "OK")

    home = defaultdict(int)
    away = defaultdict(int)
    for g in A.games:
        home[g["team1"]] += 1
        away[g["team2"]] += 1
    hb = [f"{t}: {home[t]} home, {away[t]} away" for t in L.teams if abs(home[t] - away[t]) > 1]
    add("Home/away balance (half home, half away)", not hb,
        "; ".join(hb) or "Every team has half its games at home (within 1 when its game count is odd)")

    offp = [(g, t) for g in A.games for t in (g["team1"], g["team2"])
            if L.week_of(g["date"]) in A.off[t] and not g["locked"]]
    add("No games in off week", not offp, "; ".join(f"{t} on {g['date']}" for g, t in offp) or "OK")

    out = off_weeks_outside(L, A)
    add("Off weeks inside the season", not out,
        "; ".join(f"{t}: week {w} (season ends week {A.weeks_used})" for t, w in out) or
        f"Every team's off week falls within weeks 1-{A.weeks_used}")

    add("Ground rotation (no repeat before all grounds played)", not A.repeats,
        "; ".join(f"{t} repeats {gn} on {dd}" for t, gn, dd in A.repeats) or "OK")

    tg = defaultdict(lambda: defaultdict(int))
    gt = defaultdict(int)
    for g in A.games:
        gt[g["ground"]] += 1
        for t in (g["team1"], g["team2"]):
            tg[t][g["ground"]] += 1
    bad = []
    for t in L.teams:
        vals = {gn: tg[t][gn] for gn in L.ground_names if gn not in L.avoid[t] and gn not in L.pref[t]}
        if vals and max(vals.values()) - min(vals.values()) > 1:
            bad.append(f"{t} {dict(vals)}")
    add("Ground balance per team (±1)", not bad, "; ".join(bad) or "OK", None if not bad else "WARN")

    ratios = {gn: gt[gn] / A.gcap.get(gn, 1) for gn in L.ground_names if A.gcap.get(gn)}
    spread = (max(ratios.values()) - min(ratios.values())) if ratios else 0
    add("Ground share of league games", spread <= 0.15,
        ", ".join(f"{gn}: {gt[gn]} games" for gn in L.ground_names),
        None if spread <= 0.15 else "WARN")

    add("Every umpiring slot filled", A.ump_unfilled == 0,
        "OK" if A.ump_unfilled == 0 else f"{A.ump_unfilled} umpiring slots unfilled")
    mism = [f"{t}: played {A.played[t]}, umpires {A.duties[t]}" for t in L.teams
            if abs(A.duties[t] - A.ump_target[t]) >= 1]
    add("Umpiring duties = games played", not mism, "; ".join(mism) or "OK",
        None if not mism else "WARN")
    if L.ump_n != 2:
        add("Umpiring balance note", True,
            f"{L.ump_n} umpires per game: total duties ({len(A.games) * L.ump_n}) cannot equal "
            f"total games played ({2 * len(A.games)}); duties scaled in proportion.", "INFO")

    # special requests
    for r in L.requests:
        t, typ = r["team"], r["type"]
        if typ == "unavailable_dates":
            hit = [g for g in A.games if t in (g["team1"], g["team2"]) and g["date"] in L.unavail_dates[t]]
            add(f"Request: {t} unavailable {', '.join(r['dates'])}", not hit,
                "Met" if not hit else f"{len(hit)} game(s) on those dates")
        elif typ == "unavailable_weeks":
            hit = [g for g in A.games if t in (g["team1"], g["team2"]) and L.week_of(g["date"]) in L.unavail_weeks[t]]
            add(f"Request: {t} unavailable weeks {r['weeks']}", not hit,
                "Met" if not hit else f"{len(hit)} game(s) in those weeks")
        elif typ == "preferred_grounds":
            n = sum(tg[t][gn] for gn in L.pref[t])
            add(f"Request: {t} prefers {', '.join(r['grounds'])}", True,
                f"{n} of {A.played[t]} games on preferred ground(s)", "INFO")
        elif typ == "avoid_grounds":
            n = sum(tg[t][gn] for gn in L.avoid[t])
            add(f"Request: {t} avoids {', '.join(r['grounds'])}", n == 0,
                "Met" if n == 0 else f"{n} game(s) on avoided ground(s)")
        elif typ == "off_week":
            ok = set(r["weeks"]) <= A.off[t]
            add(f"Request: {t} off week {r['weeks']}", ok, "Met" if ok else f"Off weeks are {sorted(A.off[t])}")
        elif typ == "games_per_day":
            add(f"Request: {t} games per day {r['limits']}", True, "Applied as a hard limit", "PASS")
    for n in L.cfg.get("notes", []):
        add("Manual note", True, n, "INFO")
    for wmsg in sorted(set(L.warnings)):
        add("Config warning", True, wmsg, "INFO")
    return checks


# --------------------------------------------------------------------------- output
def build_tables(L, A, checks):
    ump_cols = [f"Umpire {i + 1}" for i in range(L.ump_n)]
    sched_cols = ["Game", "Week", "Date", "Day", "Time", "Ground", "Group", "Match",
                  "Home team", "Away team"] + ump_cols
    sched = []
    for i, g in enumerate(A.games, 1):
        g1, g2 = L.team_group[g["team1"]], L.team_group[g["team2"]]
        u = g["umpires"] + [""] * (L.ump_n - len(g["umpires"]))
        sched.append([i, L.week_of(g["date"]), g["date"].isoformat(), DAYS[g["date"].weekday()],
                      g["time"], g["ground"], g1 if g1 == g2 else f"{g1}/{g2}",
                      f"{g['team1']} vs {g['team2']}", g["team1"], g["team2"]] + u)

    tg = defaultdict(lambda: defaultdict(int))
    for g in A.games:
        for t in (g["team1"], g["team2"]):
            tg[t][g["ground"]] += 1
    rep = defaultdict(int)
    for t, _, _ in A.repeats:
        rep[t] += 1
    hm = defaultdict(int)
    for g in A.games:
        hm[g["team1"]] += 1
    team_cols = ["Team", "Group", "Games played", "Home", "Away", "Umpiring duties", "Difference", "Off week(s)"] + \
                [f"Games at {gn}" for gn in L.ground_names] + ["Ground repeats"]
    team_rows = [[t, L.team_group[t], A.played[t], hm[t], A.played[t] - hm[t], A.duties[t], A.duties[t] - A.played[t] if L.ump_n == 2
                  else round(A.duties[t] - A.ump_target[t], 1),
                  ", ".join(str(w) for w in sorted(A.off[t]))] +
                 [tg[t][gn] for gn in L.ground_names] + [rep[t]] for t in L.teams]

    gt = defaultdict(int)
    for g in A.games:
        gt[g["ground"]] += 1
    ground_rows = []
    for gn in L.ground_names:
        cap = sum(1 for w in range(1, A.weeks_used + 1) for dd, tms in L.week_slots(w).items()
                  for tm, gl in tms.items() if gn in gl)
        ground_rows.append([gn, gt[gn], cap, f"{(gt[gn] / cap * 100) if cap else 0:.0f}%"])

    duty_rows = []
    for i, g in enumerate(A.games, 1):
        for u in g["umpires"]:
            duty_rows.append([u, i, L.week_of(g["date"]), g["date"].isoformat(), g["time"], g["ground"],
                              f"{g['team1']} vs {g['team2']}",
                              "Off week" if L.week_of(g["date"]) in A.off[u] else "Playing week"])
    duty_rows.sort(key=lambda r: (r[0], r[3], r[4]))

    return {
        "Schedule": {"columns": sched_cols, "rows": sched},
        "Team Summary": {"columns": team_cols, "rows": team_rows},
        "Ground Summary": {"columns": ["Ground", "Games", "Slots in season", "Use"], "rows": ground_rows},
        "Umpiring Duties": {"columns": ["Team", "Game", "Week", "Date", "Time", "Ground", "Match", "When"],
                            "rows": duty_rows},
        "Checks": {"columns": ["Check", "Result", "Details"],
                   "rows": [[c["check"], c["result"], c["details"]] for c in checks]},
    }


def write_xlsx(path, title, tables):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    wb.remove(wb.active)
    head_fill = PatternFill("solid", fgColor="1F4E78")
    fills = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "WARN": "FFEB9C", "INFO": "DDEBF7"}
    for name, tbl in tables.items():
        ws = wb.create_sheet(name)
        ws.append(tbl["columns"])
        for r in tbl["rows"]:
            ws.append(r)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = head_fill
            c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.freeze_panes = "A2"
        if tbl["rows"]:
            ws.auto_filter.ref = ws.dimensions
        for i, col in enumerate(tbl["columns"], 1):
            width = max([len(str(col))] + [len(str(r[i - 1])) for r in tbl["rows"][:500]])
            ws.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 8), 70)
        if name == "Checks":
            for row in ws.iter_rows(min_row=2):
                f = fills.get(row[1].value)
                if f:
                    row[1].fill = PatternFill("solid", fgColor=f)
                row[2].alignment = Alignment(wrap_text=True, vertical="top")
    wb.properties.title = title
    wb.save(path)


# --------------------------------------------------------------------------- main
def estimate_weeks(L):
    probe = [L.week_slots(w) for w in range(1, 3)]
    slots = max(1, min(sum(len(gl) for tms in p.values() for gl in tms.values()) for p in probe))
    team_games = defaultdict(int)
    for a, b in L.fixtures:
        team_games[a] += 1
        team_games[b] += 1
    cap = max(1, min(sum(min(L.limit(t, dd), len(tms)) for dd, tms in probe[0].items()) for t in L.teams))
    return max(math.ceil(len(L.fixtures) / slots), max(math.ceil(n / cap) for n in team_games.values())) + L.off_k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--out", default="schedule.xlsx")
    ap.add_argument("--json", default=None)
    ap.add_argument("--tries", type=int, default=300)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    try:
        L = League(json.load(open(args.config)))
    except (ConfigError, KeyError, ValueError) as e:
        print(f"CONFIG ERROR: {e}", file=sys.stderr)
        sys.exit(2)

    rng = random.Random(args.seed)
    # never start above max_weeks: a season too short for every fixture still gets
    # a schedule, with the unplaced fixtures reported by the checks
    W = min(estimate_weeks(L), L.max_weeks)
    best = []
    while W <= L.max_weeks:
        scan = [schedule_attempt(L, W, rng) for _ in range(min(args.tries, 40))]
        if any(not a.unscheduled for a in scan):
            scan += [schedule_attempt(L, W, rng) for _ in range(max(0, args.tries - 40))]
            # one extra week can remove ground repeats; keep whichever scores better
            if W + 1 <= L.max_weeks and min(a.score for a in scan if not a.unscheduled) % 10000 >= 100:
                scan += [schedule_attempt(L, W + 1, rng) for _ in range(args.tries // 2)]
            best = scan
            break
        best = scan
        W += 1
    # strict ground rotation and in-season off weeks: if the best schedule still breaks
    # either, keep searching
    # (up to four extra weeks) before accepting it
    W_used = W
    for extra in (1, 2, 3, 4):
        if any(not a.unscheduled and not a.repeats and not a.off_outside and not a.avoid_used for a in best) \
                or W_used + extra > L.max_weeks:
            break
        best += [schedule_attempt(L, W_used + extra, rng) for _ in range(args.tries)]
    best.sort(key=lambda a: (len(a.unscheduled), len(a.repeats), len(a.off_outside), a.avoid_used, a.score))
    cands = best[:8]
    for a in cands:
        assign_umpires(L, a)
        a.total = a.score + a.ump_unfilled * 500 + a.ump_dev * 30
    A = min(cands, key=lambda a: (len(a.unscheduled), len(a.repeats), len(a.off_outside), a.avoid_used, a.total))
    balance_home_away(L, A.games)
    checks = run_checks(L, A)
    tables = build_tables(L, A, checks)

    if args.out:
        write_xlsx(args.out, L.name, tables)
    if args.json:
        json.dump({"league_name": L.name, "weeks": A.weeks_used, "games": len(A.games),
                   "sheets": tables, "checks": checks}, open(args.json, "w"), indent=1, default=str)

    print(f"{L.name}: {len(L.teams)} teams, {len(L.groups)} groups, {len(L.ground_names)} grounds")
    print(f"Season: {A.weeks_used} weeks, {len(A.games)} games, from {L.start}")
    for c in checks:
        print(f"[{c['result']}] {c['check']}: {c['details']}")
    print(f"Wrote {args.out}" + (f" and {args.json}" if args.json else ""))


if __name__ == "__main__":
    main()
