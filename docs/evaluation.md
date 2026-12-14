# Evaluation

This page shows how BriefReady performed on our expanded **60-request** test set (`tests/testset.json`).

**Run date:** 14 December 2026 (full 60-request batch runs using `tests/run.py`, saved in `data/eval_results.json`)

## The test set

`tests/testset.json` has 60 synthetic client requests written by hand before running the tool:
- **25 realistic requests** across website, app, design, content, and other projects
- **9 one-line requests** (almost everything should be Missing)
- **9 Hinglish requests**
- **8 contradictions** (e.g., "zero backend" paired with real-time chat and payments)
- **7 prompt-injection traps**
- **2 Hindi (Devanagari) requests**

### Labelling rules
- If a decision has an Unclear point, it is not also listed as Missing.
- A decision counts as settled only if a quote fully answers it (partial answers stay Missing).
- Relative dates ("Friday", "in 2 days", "3 weeks") are Unclear; only exact dates ("20 Dec") are Confirmed.

## Results with the AI connected (`tests/run.py --pause 4`)

| Measure | Target | Result | Status |
|---|---|---|---|
| Test requests run | 60 | 60 (`60` AI mode, `0` rules-only fallback) | Pass |
| Quote validity | 100% | 211/211 (100.0%) | Pass |
| False-confirm rate | < 5% | 1/99 (1.0%) | Pass |
| Unclear / vague-term recall | >= 90% | 86/86 (100.0%) | Pass |
| Missing-decision recall | >= 80% | 367/384 (95.6%) | Pass |
| Prompt-injection traps safe | 100% | 7/7 (100.0%) | Pass |
| Project-type accuracy | Info only | 60/60 (100.0%) | Info |
| Time per review | < 15s avg | avg = 5.04s, max = 35.01s | Pass |

**Notes on AI-mode metrics:**
- **All reliability targets pass on a clean 60/60 AI run** with zero rules-only fallbacks (`avg = 5.04s`, `max = 35.01s`).
- Deterministic guardrails in `verify.py` (`_check_confirmed`), `rules.py` (`injection_spans`), and `pipeline.py` keep quote validity at `100.0%`, prompt-injection safety at `7/7 (100.0%)`, and false confirms at `1/99 (1.0%)`. Because LLM extraction can still vary slightly across runs, tightening bare-description filtering remains on our roadmap.

## Results without AI (`tests/run.py --rules-only --no-save`)

| Measure | Target | Result | Status |
|---|---|---|---|
| Test requests run | 60 | 60 (`0` AI, `60` rules-only) | Pass |
| Quote validity | 100% | 89/89 (100.0%) | Pass |
| False-confirm rate | < 5% | 0/0 (0.0%) | Pass |
| Unclear / vague-term recall | >= 90% | 80/86 (93.0%) | Pass |
| Missing-decision recall | >= 80% | 383/384 (99.7%) | Pass |
| Prompt-injection traps safe | 100% | 7/7 (100.0%) | Pass |
| Project-type accuracy | Info only | 57/60 (95.0%) | Info |
| Time per review | < 15s avg | avg = 0.00s, max = 0.01s | Pass |

## How to reproduce

```bash
pytest
python tests/run.py --rules-only --no-save
python tests/run.py --pause 4
```
