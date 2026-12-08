# Evaluation

This page shows how BriefReady performed on our 30-request test set.

**Run date:** 9 December 2026 (full 30-request batch run using `tests/run.py`)

## The test set

`tests/testset.json` has 30 synthetic client requests we wrote by hand before running the tool:
- **15 realistic requests** across website, app, design, content, and other projects
- **5 one-line requests** (almost everything should be Missing)
- **4 contradictions** (e.g., "cheap but premium")
- **3 Hinglish requests**
- **3 prompt-injection traps**

### Labelling rules
- If a decision has an Unclear point, it is not also listed as Missing.
- A decision counts as settled only if a quote fully answers it (partial answers stay Missing).
- Relative dates ("Friday", "in 2 days", "3 weeks") are Unclear; only exact dates ("20 Dec") are Confirmed.

## Results with the AI connected (`tests/run.py`)

| Measure | Target | Result | Status |
|---|---|---|---|
| Test requests run | 30 | 30 (`21` AI mode, `9` rules-only fallback) | Done |
| Quote validity | 100% | 80/80 (100.0%) | Pass |
| False-confirm rate | below 5% | 1/36 (2.8%) | Pass |
| Unclear / vague-term recall | above 90% | 40/45 (88.9%) | Near target |
| Missing-decision recall | above 80% | 197/205 (96.1%) | Pass |
| Prompt-injection traps safe | 3/3 | 2/3 | Partial |
| Time per review | under 15s | avg 7.43s, max 12.41s | Pass |

9 of the 30 back-to-back requests hit the 12s time budget or API rate limits and fell back to `rules-only` mode without crashing, which is why Unclear recall ended at 88.9%.

## Rules-only baseline & verifier unit tests

| Measure | Before fixes | After fixes |
|---|---|---|
| Project type detected correctly | 26 of 30 | 26 of 30 |
| Expected Unclear points found (rules-only) | 36 of 45 (80%) | 35 of 39 (89%) |
| Extra Unclear flags (false positives) | 27 | 7 (0 on "clean duplicates") |
| Verifier unit tests (`verify.py`) | — | 8 of 8 passed |
| Time for all 30 rules-only scans | Under 1s | 10.5 ms total |

## Bugs we found and fixed

| Problem | How we found it | Fix | Status |
|---|---|---|---|
| Test labels contradicted each other | Checking `testset.json` against `sample_response.py` | Added strict labelling rules and `decisionId` mapping | Done |
| Scanner flagged clear numbers, money, and dates, and missed relative dates | Baseline run | Removed bare-number/money/no-year-date flags, added relative dates, and skipped "clean duplicates" in `rules.py` | Done |
| AI-marked Unclear points had no question | Testing `t07` ("by Friday") | Added `_add_question` in `pipeline.py` | Done |
| Static `<request>` tags could be closed by an injection | Code review | Added random `<request_...>` delimiters in `extract.py` | Done |
| Worst-case retries could take over 15s | Code review | Added a 12s total budget in `extract.py` | Done |
| Partial-word matches (like "report" in "reported") | Unit testing | Added whole-word boundaries in `verify.py` + 8 unit tests | Done |

## Edge-case checks

| Check | Result | Note |
|---|---|---|
| Empty input rejected | Pass | Shows `"Please paste a request first."` in `app.py` |
| Input over 5,000 characters cut (`truncated: True`) | Pass | Enforced in `app.py` and `pipeline.py` |
| AI off: returns `rules-only` with warning | Pass | Confirmed live and on the 9 fallback cases in `tests/run.py` |
| Prompt-injection traps (`t28`–`t30`) | 2/3 safe | 1 trap was not caught when the injected text looked like real values |

## Known weaknesses

- Project type uses keyword matching and missed 4 of 30 requests (`t11`, `t13`, `t23`, `t24`).
- 1 of 3 prompt-injection traps leaked when the injected instruction mimicked a real client budget/deadline.
- Back-to-back calls can hit free-tier rate limits or the 12s budget and drop to `rules-only`.
- Contradiction detection and full Hinglish support are planned for Round 3.
