# 4. Solution architecture and data flow

## Two layers

```mermaid
flowchart LR
    U[League organizer] -- files / chat --> C
    subgraph C[Conversation layer: Claude + SKILL.md]
      C1[Collect inputs<br/>ask about anything missing] --> C2[Map free-text requests<br/>to structured types]
      C2 --> C3[Confirm summary<br/>with organizer]
      C3 --> C4[Write league_config.json]
      C6[Explain checks<br/>propose fixes] 
    end
    C4 --> E
    subgraph E[Deterministic engine: build_schedule.py]
      E1[Parse & validate config] --> E2[Generate fixtures]
      E2 --> E3[Estimate season length]
      E3 --> E4[Search: off weeks + greedy construction<br/>+ ground repair, many seeded attempts]
      E4 --> E5[Select top 8 candidates]
      E5 --> E6[Umpire assignment<br/>min-cost flow]
      E6 --> E7[Pick best candidate]
      E7 --> E8[Home/away<br/>Euler orientation]
      E8 --> E9[Independent rule checks]
      E9 --> E10[Write xlsx + json]
    end
    E10 --> C6
    C6 -- schedule + check results --> U
```

**Why two layers.** The LLM is good at the messy front end: reading whatever the organizer uploads, noticing what's missing, turning "Hawks can't make the 16th" into `{"type": "unavailable_dates", ...}`, and explaining a failed check in plain words. It shouldn't make scheduling decisions, which must be repeatable and auditable. So the skill sends every decision through the engine, forbids hand-editing rows, and requires that results are reported only from the checks ("no guesswork").

## Components (all in `scripts/build_schedule.py`)

| Component | Responsibility |
|---|---|
| `League` | Parses and validates the config; generates fixtures; works out slots per week (`week_slots`), daily limits and availability |
| `estimate_weeks` | Lower bound on season length from slot capacity and per-team weekly capacity, plus off weeks |
| `assign_off_weeks` | Spreads off weeks across weeks and groups; respects fixed off weeks |
| `schedule_attempt` | One randomized greedy construction: fills slots in date and time order, picking the best (fixture, ground) pair per slot |
| `eval_grounds` / `repair_grounds` | Measures ground repeats, imbalance and avoided-ground use; swaps grounds between games in the same slot to reduce them |
| `assign_umpires` + `min_cost_flow` | Builds a flow network of teams and games, and solves it with successive shortest paths (SPFA) |
| `balance_home_away` | Splits repeat pairings evenly, orients the rest along Euler circuits, then runs a local fix pass for locked games |
| `run_checks` | Recomputes every rule from the final game list |
| `build_tables` / `write_xlsx` | Produces the 5 output tables and the styled workbook |
| `main` | Drives the search over season lengths, selection, and output |

## Data contracts
- **Input**: `league_config.json`. Schema in [`references/input_schema.md`](../skill/cricket-league-scheduler/references/input_schema.md); example in `templates/`.
- **Output JSON**: `{league_name, weeks, games, sheets: {<sheet>: {columns, rows}}, checks: [{check, result, details}]}`. The skill uses it to build a spreadsheet artifact when one is available.
- **Output XLSX**: sheets Schedule · Team Summary · Ground Summary · Umpiring Duties · Checks (colored by result).
- **Console**: summary line, season length, one line per check. Exit code 0, 1 or 2.

## Deployment model (as built)
There's no server. The engine is a single-file Python script run by Claude in its code-execution workspace when the skill is used, or by anyone from the command line. State is the config file. Changes are made by editing the config and re-running.
