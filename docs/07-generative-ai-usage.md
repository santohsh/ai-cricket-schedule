# 7. How generative AI was used

The whole project was built in one Claude.ai project conversation with **Claude (Anthropic)**, which had a code-execution workspace: a Linux sandbox with Python where it could write files, run code and package results. The organizer wrote no code. This section describes what the AI actually did, in order.

## 7.1 Requirements elicitation
- The organizer described the need in a few informal sentences: format, groups, grounds, games per day, an off week for umpiring, duties = games played, equal ground distribution, no ground repeat until all grounds are played, and asking for inputs and special requests.
- Claude restated these as a structured **input list**, a **rule set** (fixtures, grounds, off week and umpiring, checks) and a **skill skeleton** (folder layout and workflow), and **asked for approval before building**, as the organizer had asked.
- Claude raised **4 open questions**: what one ground-related requirement meant, umpires per game, when teams umpire, and output format. It also spotted a feasibility problem: if umpiring happened only in the off week, a team with 8 games would need 8 duties in one week.
- Claude also noted a useful property: with 2 umpires per game, total duties exactly equal total games played, so the organizer's rule can always balance.

## 7.2 Design and code generation
- After the organizer said to go ahead with defaults, Claude wrote `SKILL.md`, `rules.md`, `input_schema.md`, an example config and the engine `build_schedule.py`.
- Claude chose the decomposition (greedy timetabling, then min-cost flow for umpires) and later Euler orientation for home/away.
- Claude converted the open questions into **explicit, configurable defaults** (`umpires_per_game`, `umpire_mode`, `off_weeks_per_team`) instead of fixed assumptions, so the organizer can change them later without code changes.

## 7.3 Test-driven iteration (by the AI, in its sandbox)
Claude ran the engine after each change and changed the algorithm based on the results:
1. First version: the 12-team test passed all checks except 3 ground repeats. **Change:** also search one extra week when repeats remain.
2. 16-team test: 4 games on an avoided ground and occasional repeats. **Change:** pick the best (fixture, ground) pair jointly across a slot; raise the avoided-ground penalty; leave avoided grounds out of the rotation.
3. A repeat still appeared now and then. **Change:** added the ground-swap **repair pass**.
4. After the organizer made rotation **strict**: **Change:** repeats became a FAIL; the search keeps going up to 4 extra weeks; final selection puts zero repeats first.
5. After the organizer added **home/away**: **Change:** Euler-orientation balancing, Match/Home/Away columns, a balance check and Home/Away columns in the summary. Tested on even and odd game counts.

## 7.4 Packaging (this repository)
Claude also put together this repository from the project's record: anonymizing names, recreating the test configs, adding 10 edge cases, re-running everything, writing these docs, and checking each claim against the code. Packaging found 2 real defects (D1, D2). They were documented first, then fixed in separate commits after a reviewer's feedback, with new checks and re-run results.

## 7.5 Where AI was deliberately *not* trusted
- **Scheduling decisions are never made by the LLM.** `SKILL.md` says every fixture, ground, home/away choice and umpire must come from the script, and rows must never be edited by hand.
- **Claims of correctness must come from checks.** The skill says never to report a rule as met unless its check passed.
- **Failures must be surfaced.** The skill says not to hide a failed check, and to present fixes instead.

## 7.6 Lessons for AI-assisted engineering
- Use the LLM for the unstructured edges (requirements, natural-language requests, explanation) and deterministic algorithms for the core.
- Make the AI's assumptions explicit and configurable, so a human can override them.
- Independent validation is what makes AI-written code trustworthy. Here, it caught design gaps during development and real defects during packaging.
- AI-run tests on synthetic data aren't a substitute for domain validation on real league data. That step is still open (doc 08).
