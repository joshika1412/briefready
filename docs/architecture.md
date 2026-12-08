# Architecture Note

BriefReady is a **Python + Streamlit** web app (`app.py`) backed by a deterministic-first review pipeline (`briefready/pipeline.py`).

## 1. Pipeline Flow

```text
Paste Request (empty rejected; >5,000 chars truncated with truncated: True)
  └─▶ 1. Detect project type & scan rules (pipeline.py, rules.py)
  └─▶ 2. Extract Confirmed / Unclear points via Gemini JSON API (extract.py)
  └─▶ 3. Verify whole-word quotes in code; retry once max via extract.py (verify.py)
  └─▶ 4. Attach checklist questions & flag Missing decisions (pipeline.py, missing.py)
  └─▶ 5. Build Confirmed-only brief, checklist & ranked questions (brief.py)
  └─▶ Side-by-Side Streamlit UI with quote highlighting & copy boxes (app.py)
```

## 2. Module Responsibilities

| Module | Responsibility |
| :--- | :--- |
| `app.py` | Rejects empty input, caps input at `max_chars=5000`, displays a visible warning banner in `rules-only` mode, renders side-by-side layout with `html.escape` quote highlighting, and provides editable copy boxes |
| `briefready/pipeline.py` | Orchestrates `review(text)`, truncates requests exceeding 5,000 characters (`truncated: True`), resolves the project type from a valid manual selection or automatically detects it using keyword scoring, merges AI + rules, attaches questions, and handles fallback |
| `briefready/rules.py` | Scans 60 English/Hinglish terms (`data/vague_terms.json`) and open-ended/relative dates, ignoring non-vague contexts like *"clean duplicates"* |
| `briefready/extract.py` | Calls `gemini-3.5-flash-lite` (backup `gemini-3.5-flash`) at `temperature=0` with JSON-only output, random `<request_...>` delimiters, and a 12s total budget; manages at most one retry after verification feedback from `verify.py` |
| `briefready/verify.py` | Validates JSON schema and computes whole-word `(start, end)` spans matching the request after Unicode (`NFC`), whitespace, case, and smart-quote normalization |
| `briefready/missing.py` | Compares covered `decisionId`s against `data/checklists.json` and sorts unsettled `Missing` decisions by `priority` and `weight` |
| `briefready/brief.py` | Composes `briefText` and `checklist` from `Confirmed` items only (marking open fields `To be confirmed`) and sorts deduplicated client questions |

## 3. Core Design Decisions
* **AI extracts; templates write:** The LLM never writes the final brief, preventing hallucinated prose.
* **Quotes verified in code:** Every quote must match a whole-word substring of the request after Unicode (`NFC`), whitespace, case, and smart-quote normalization; spans are computed in Python, never by the AI.
* **Checklists define what's missing:** Unsettled decisions come from fixed per-project checklists and are sorted by priority and weight, not AI guesses.
* **Prompt-injection mitigation & fallback:** Pasted text is wrapped in random per-call `<request_...>` delimiters to separate user content from instructions. If `LLM_API_KEY` is missing, the 12s budget expires, or the API fails, `pipeline.py` falls back to `rules-only` mode and the Streamlit UI displays a visible warning banner.

## 4. Stack Change from Round 1
In Round 1, we proposed React + Tailwind (Vercel) and Node.js/Express (Render/Railway). In Round 2, we moved to a unified **Python + Streamlit** app on **Streamlit Community Cloud** because the team works in Python and could ship faster—while keeping the verifier, checklist, and fallback design completely unchanged.
