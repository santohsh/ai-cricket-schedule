# 10. Development history

A record of how the project actually unfolded.

**About this repository's commit history.** Versions weren't committed to version control while the project was built. The Git history was rebuilt afterwards from the project record: starting from the final code, every recorded edit was undone in reverse order to recover each earlier version. Each recovered version was then re-run on the original test configs and reproduced the output observed at the time (same season lengths, same ground repeats on the same dates, same request results). Author dates are when the work happened; committer dates are when the history was rebuilt. Names were anonymized in every commit.

| Step | Trigger | What changed | Evidence at the time |
|---|---|---|---|
| 0. Rules & skeleton | Organizer asked for rules and a skeleton before any build | Input list, rule set, folder skeleton, 4 open questions | Approved with "go ahead… I will update later" |
| 1. v1 skill | Go-ahead with defaults; "don't install, just create" | SKILL.md, rules.md, input_schema.md, example config, engine (fixtures, off weeks, greedy construction, min-cost-flow umpiring, checks, xlsx/json) | 12-team run: all PASS except 3 ground-repeat WARNs, about 0.5 s |
| 2. Extra-week search | Ground repeats in v1 | Also try W+1 when the best attempt has repeats | 12-team: 1 repeat remained |
| 3. Joint slot selection | 16-team run: 4 games on an avoided ground | Best (fixture, ground) pair per slot; avoid penalty 60 → 150; avoided grounds left out of rotation | 16-team: one occasional repeat |
| 4. Ground repair | Remaining occasional repeat | Swap-grounds local search within a slot | 16-team: 0 repeats, all PASS (about 11 s) |
| 5. Strict rotation | Organizer: "if other grounds are available the same ground should not repeat" | Rotation check WARN → FAIL; rules text updated | Delivered as package v1 |
| 6. Home/away | Organizer: half home and half away; first-named team is home; "no guesswork" | Euler-orientation balancing; Match/Home/Away columns; balance check; "No guesswork" section in SKILL.md | 8 games → 4/4, 7 games → 4/3 |
| 7. Escalating search | With fewer tries a repeat could still be chosen | Search up to 4 extra weeks; selection puts zero repeats first | 16-team at 100 and 150 tries: 0 repeats |
| 8. Packaging | Portfolio request | Anonymization, 5 recreated scenarios + 10 edge cases, docs, reproduce script | Found D1–D4 (doc 06) |
| 9. Fix D1 and D3 | Reviewer feedback | Search starts at min(estimate, max_weeks); comment corrected | e08 reports a FAIL instead of crashing |
| 10. Fix D2 | Reviewer feedback | Rebuild early-finishing attempts with in-season off weeks; selection ranks off weeks and avoided grounds; new check | All samples pass; 16-team runs about 1 minute |

Run times above are the ones observed in the sandbox at the time. The current figures are in the README.
