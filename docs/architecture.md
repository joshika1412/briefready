# Architecture Note

BriefReady is a **Python + Streamlit** multi-page web app (`app.py` and `pages/Reliability.py`) backed by a deterministic-first review pipeline (`briefready/pipeline.py`).

## 1. Pipeline Flow

```text
Paste Request (empty rejected; >5,000 chars truncated with truncated: True)
  └─▶ 1. Detect project type & scan rules (pipeline.py, rules.py)
  └─▶ 2. Extract Confirmed / Unclear points via Gemini JSON API (extract.py)
  └─▶ 3. Verify whole-word quotes & conflicting exclusions in code; retry once max (verify.py)
  └─▶ 4. Attach checklist questions & flag Missing decisions (pipeline.py, missing.py)
  └─▶ 5. Match business profile & rank visual style previews (styles.py)
  └─▶ 6. Apply interactive user edits & regenerate outputs (edits.py, brief.py)
  └─▶ Streamlit UI: side-by-side review, style picker, inline edit & Reliability Dashboard
```

## 2. Module Responsibilities

| Module | Responsibility |
| :--- | :--- |
| `app.py` | Rejects empty input, caps input at `max_chars=5000`, displays a visible warning banner in `rules-only` mode, renders side-by-side layout with `html.escape` quote highlighting, hosts the visual style picker and inline requirement editing controls, and provides copyable brief/checklist/question boxes |
| `pages/Reliability.py` | In-app Reliability Evaluation Dashboard reading `data/eval_results.json` to display quote validity, false-confirm rate, unclear/missing recall, injection safety, category breakdowns, and failure diagnostics |
| `briefready/pipeline.py` | Orchestrates `review(text)`, truncates requests exceeding 5,000 characters (`truncated: True`), resolves the project type from manual selection or keyword scoring, merges AI + rules, attaches questions, and handles `rules-only` fallback |
| `briefready/rules.py` | Scans **134** English, Hinglish, and Hindi (Devanagari) vague terms (`data/vague_terms.json`) plus open-ended/relative dates, ignoring non-vague contexts like *"clean duplicates"* |
| `briefready/extract.py` | Calls `gemini-3.5-flash-lite` (backup `gemini-3.5-flash`) at `temperature=0` with JSON-only output, random `<request_...>` delimiters, and a 12s total budget; manages at most one retry after verification feedback from `verify.py` |
| `briefready/verify.py` | Validates JSON schema, computes whole-word `(start, end)` spans matching the request after Unicode (`NFC`), whitespace, case, and smart-quote normalization (including Devanagari boundaries), and downgrades exclusions that contradict requested features from `Confirmed` to `Unclear` |
| `briefready/missing.py` | Compares covered `decisionId`s against `data/checklists.json` and sorts unsettled `Missing` decisions by `priority` and `weight` |
| `briefready/styles.py` | Detects style triggers, ranks visual styles from `data/styles.json`, matches the client's business type via `data/business_profiles.json`, loads pre-generated static previews from `assets/previews/<business>/<style>.jpg` (zero runtime image-generation calls), and falls back to HTML/CSS mockups when no image exists |
| `briefready/edits.py` | Applies deterministic user edits (`edit`, `delete`, `add`, `promote`, `select_style`, `skip_style`), re-verifies edited quotes against the original text, and rebuilds `missing`, `briefText`, `checklist`, and `questions` |
| `briefready/brief.py` | Composes `briefText` and `checklist` from `Confirmed` items only (marking open fields `To be confirmed`) and sorts deduplicated client questions |
| `briefready/evaluation.py` | Runs the 60-case labelled benchmark (`tests/testset.json`), computes reliability metrics, and writes `data/eval_results.json` for `pages/Reliability.py` |

## 3. Core Design Decisions
* **AI extracts; templates write:** The LLM never writes the final brief, preventing hallucinated prose.
* **Quotes verified in code:** Every quote must match a whole-word substring of the request after Unicode (`NFC`), whitespace, case, and smart-quote normalization; spans are computed in Python, never by the AI.
* **Contradictions caught deterministically:** Exclusions such as *"zero backend"* or *"bina backend"* that conflict with requested dynamic features (e.g., real-time chat or payments) are downgraded to `Unclear` with a clarifying question.
* **Static pre-generated visual previews:** All 52 website style previews (`13` businesses × `4` styles) are generated offline and served as static files from `assets/previews/`, keeping runtime latency fast and eliminating image-generation failures during demos.
* **Checklists define what's missing:** Unsettled decisions come from fixed per-project checklists and are sorted by priority and weight, not AI guesses.
* **Prompt-injection mitigation & fallback:** Pasted text is wrapped in random per-call `<request_...>` delimiters to separate user content from instructions. If `LLM_API_KEY` is missing, the 12s budget expires, or the API fails, `pipeline.py` falls back to `rules-only` mode and the UI displays a visible warning banner.

## 4. Stack Evolution from Round 1 to Round 3
In Round 1, we proposed React + Tailwind (Vercel) and Node.js/Express (Render/Railway). In Round 2, we unified on **Python + Streamlit** on **Streamlit Community Cloud** to ship faster without compromising the verifier, checklist, or fallback architecture. In Round 3, we extended the same Python package with `styles.py`, `edits.py`, `evaluation.py`, and the multi-page `pages/Reliability.py` dashboard.
