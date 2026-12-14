# BriefReady

**BriefReady** turns a vague client message into a structured project brief where every fact is backed by an exact quote from the client, and anything unstated becomes a prioritised question—never a guessed assumption (**evidence or silence**).

* **Live App:** [https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/) *(Free Streamlit apps sleep when idle; if prompted, click **Wake up** and wait a few seconds.)*
* **Repository:** [https://github.com/joshika1412/briefready](https://github.com/joshika1412/briefready)
* **Team:** Myriad — Joshika Sai (Team Lead), Kinjal Parmar, Prajna Priyadarshini

---

## 1. How to Access and Use the Website

1. Open the live app: [https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/)
2. Paste a client request (up to 5,000 characters) into **Paste the client's request** — or pick one of the built-in sample requests (`data/sample_requests.json`). For a quick test, try:
   > `Hi, I need a modern website for my bakery quickly. It should have a menu and online ordering. I'll send photos later.`
3. Click **Review request** and wait a few seconds for the spinner to finish.
4. Check the **Detected project type** banner at the top and review the side-by-side output:
   * **Left panel (Original request):** Shows the client's message; click **Show in text** on any review card to highlight its exact quote in place.
   * **Right panel (Review):** Lists every **Confirmed**, **Unclear**, and **Missing** item with quotes, reasons, and clarifying questions.
5. **Resolve vague style words visually:** When the client uses a vague style word (like *modern*, *clean*, or *premium*), pick from business-specific example website designs (52 pre-generated previews across 13 business categories) to lock in a concrete visual direction.
6. **Edit requirements interactively:** Edit, promote, delete, or add requirements directly in the review panel; BriefReady automatically regenerates the **Draft brief**, **Deliverables checklist**, and **Questions for the client**.
7. **Inspect reliability metrics:** Open the **Reliability** page in the sidebar (`pages/Reliability.py`) to view quote validity, false-confirm rate, unclear/missing recall, injection safety, and per-case results.

<img src="docs/howto.png" width="800">

<img src="docs/review.png" width="800">

<img src="docs/styles.png" width="800">

<img src="docs/questions.png" width="800">

<img src="docs/reliability.png" width="800">
---

## 2. How BriefReady Works Internally

Every submission runs through a deterministic-first pipeline inside `briefready/pipeline.py` so the AI can **extract** points but can **never** write the brief or invent quotes:

```text
Client Message (max 5,000 chars)
       │
       ▼
1. Project-Type Detection & Rule Scanner (briefready/pipeline.py, rules.py)
   Detects website / app / design / content / other; scans 134 English, Hinglish
   & Hindi (Devanagari) vague terms (data/vague_terms.json) plus open-ended/relative dates.
       │
       ▼
2. Structured Gemini AI Extraction (briefready/extract.py)
   Sends the delimited request to Gemini (temperature = 0, JSON output only)
   to extract Confirmed and Unclear points with exact quotes and decision IDs.
       │
       ▼
3. Code-Based Quote & Conflict Verification (briefready/verify.py)
   Normalises case, whitespace, Unicode (NFC), and smart quotes; verifies every quote
   is an exact whole-word substring of the input and downgrades conflicting exclusions.
   Failed quotes trigger 1 retry, then drop.
       │
       ▼
4. Missing-Decision Check (briefready/missing.py)
   Compares covered decision IDs against the project-type checklist
   (data/checklists.json); unsettled decisions become Missing items.
       │
       ▼
5. Visual Style Selection & Interactive Editing (briefready/styles.py, edits.py)
   Matches the client's business type to pre-generated style previews (assets/previews/)
   and applies user edits (edit/delete/add/promote/select style) cleanly.
       │
       ▼
6. Template Brief & Questions Builder (briefready/brief.py)
   Composes Draft Brief + Deliverables Checklist from Confirmed items only,
   and sorts Unclear + Missing questions by priority.
       │
       ▼
Streamlit UI (app.py & pages/Reliability.py) — Highlight, Pick Style, Edit, Copy & Audit
```

---

## 3. Repository Structure

```text
briefready/
├── app.py                     # Main Streamlit UI: input, side-by-side review, visual style picker, inline editing & copy boxes
├── pages/
│   └── Reliability.py         # In-app Reliability Evaluation Dashboard (reads data/eval_results.json)
├── debug_ai.py                # Standalone script to test Gemini extraction & secrets locally outside Streamlit
├── requirements.txt           # Python dependencies (streamlit, google-genai, pytest)
├── .gitignore                 # Excludes .venv/ and .streamlit/secrets.toml so API keys are never committed
├── assets/
│   └── previews/              # 52 pre-generated 1200×800 website style previews (13 businesses × 4 styles)
├── briefready/                # Core backend package
│   ├── pipeline.py            # Main entry point review(text): orchestrates rules, AI, merge, missing, and brief
│   ├── rules.py               # Deterministic scanner for data/vague_terms.json + open-ended date regexes
│   ├── extract.py             # Gemini API client, retries, backup model failover, and timing logs
│   ├── verify.py              # Schema validation, exact-substring quote verification (find_quote), and conflict checks
│   ├── missing.py             # Loads data/checklists.json and generates prioritised Missing decisions
│   ├── brief.py               # Template builder for briefText, deliverables checklist, and ranked questions
│   ├── styles.py              # Visual style ranking, business-type matching, preview loading & HTML fallback mockups
│   ├── edits.py               # Deterministic edit engine (edit, delete, add, promote, select/skip style) + rebuild
│   └── evaluation.py          # Evaluation engine powering tests/run.py and pages/Reliability.py
├── data/                      # Domain knowledge & evaluation data
│   ├── vague_terms.json       # 134 English, Hinglish & Hindi (Devanagari) vague terms with reasons, questions & priorities
│   ├── checklists.json        # Weighted decision checklists for website, app, design, content, and other
│   ├── styles.json            # Visual style definitions (palettes, typography, layout descriptors)
│   ├── business_profiles.json # 13 business categories with keywords and sample copy for style previews
│   ├── sample_requests.json   # 4 demo client requests for quick testing
│   └── eval_results.json      # Saved evaluation metrics displayed on pages/Reliability.py
├── scripts/
│   └── generate_previews.py   # Generates style-preview prompts for all 13 business categories
├── tests/                     # Evaluation assets & unit tests
│   ├── testset.json           # 60 hand-labelled synthetic requests (realistic, Hinglish, Hindi, contradictions, injections)
│   ├── edit_scenarios.json    # 12 interactive requirement editing test scenarios
│   ├── run.py                 # Runs all 60 test cases and saves results to data/eval_results.json
│   ├── test_verify.py         # Unit tests for find_quote and verify_points
│   ├── test_conflicts.py      # Unit tests for contradictory exclusion handling
│   ├── test_devanagari.py     # Unit tests for Hindi (Devanagari) whole-word quote verification
│   ├── test_styles.py         # Unit tests for style ranking, business matching, and preview resolution
│   ├── test_edits.py          # Unit tests for interactive requirement editing and brief regeneration
│   ├── test_evaluation.py     # Unit tests for evaluation scoring metrics
│   ├── test_confirm_checks.py # Unit tests for deterministic Confirmed-point checks
│   └── test_hindi_type.py     # Unit tests for Hindi website project-type detection
└── docs/                      # Project documentation & screenshots
    ├── architecture.md        # Pipeline flow, module responsibilities, and design decisions
    ├── disclosures.md         # Full disclosure of AI models, preview images, libraries, and hosting
    ├── user-test.md           # Usability test notes and fixes from testers
    ├── evaluation.md          # Evaluation summary against tests/testset.json
    ├── howto.png              # Screenshot: home page, how-to card, and Reliability link
    ├── review.png             # Screenshot: side-by-side review and inline editing hint
    ├── styles.png             # Screenshot: visual style preview cards
    ├── questions.png          # Screenshot: deliverables checklist and prioritised questions
    └── reliability.png        # Screenshot: in-app Reliability evaluation dashboard
```

---

## 4. Technical Stack

| Layer | Technology / Library | Role in BriefReady |
| :--- | :--- | :--- |
| **Language** | Python 3.10+ | Unified language across frontend, pipeline, verification, and evaluation |
| **Frontend UI** | `streamlit` | Multi-page app (`app.py`, `pages/Reliability.py`), `st.session_state`, `<mark>` quote highlighting, visual style gallery, inline editing, and copyable `st.code` blocks |
| **AI Extraction** | Google Gemini API (`google-genai`) | Structured JSON extraction using `gemini-3.5-flash-lite` (primary) and `gemini-3.5-flash` (backup) at `temperature=0` |
| **Rule Engine & Verifier** | Python `re`, `unicodedata`, `json`, `html` | Deterministic vague-term scanning, whole-word Unicode quote verification, conflict checks, and XSS-safe HTML escaping |
| **Testing** | `pytest` + `tests/run.py` | Automated unit test suite and 60-case labelled evaluation harness |
| **Deployment** | Streamlit Community Cloud | Public hosting connected to `main` with secret management via Streamlit Secrets |

---

## 5. Response Time, Timing Logs, and Debugging

BriefReady takes **about 2–3 seconds on average (`2.20s` avg, `6.32s` max across 60 requests), with a 12-second hard timeout** to process a client request in AI mode, depending on request length and Gemini API latency. The pipeline runs structured extraction, code-based quote verification (with at most one automatic retry), and deterministic template generation.

Timing logs via `time.perf_counter()` track performance across the pipeline:
* **`[TIMING] Gemini API (<model>)`** (`briefready/extract.py`): Individual API call latency.
* **`[TIMING] Total extraction`** (`briefready/extract.py`): Full extraction including verification and any retry.
* **`[TIMING] Full review`** (`app.py`): End-to-end latency from clicking **Review request** to returning the final dictionary.

---

## 6. Error Handling and Rules-Only Fallback

BriefReady is built so users never hit a crash or blank screen:
* **Empty or oversized input:** Empty submissions trigger a clear warning; inputs over 5,000 characters are truncated cleanly with an on-screen notice (`truncated: True`).
* **Transient API errors & retries:** On temporary HTTP errors (`429`, `500`, `502`, `503`, `504`) or timeouts, `extract.py` retries within a 12-second total budget and automatically fails over from `gemini-3.5-flash-lite` to `gemini-3.5-flash`.
* **Rules-only fallback (`mode: "rules-only"`):** If `LLM_API_KEY` is missing, the API times out, or all retries fail, `pipeline.py` keeps the deterministic `rules.py` and `missing.py` outputs and displays a visible warning banner (*"AI unavailable, showing rules-only results"*).
* **Preview image fallback:** If a generated preview image is missing for any business/style pair, `styles.py` falls back cleanly to a rendered HTML/CSS colour mockup.
* **Privacy & prompt-injection guardrails:** Requests are not saved to any database or file, held only in the browser session, and sent to the Gemini API for processing, passed inside random per-call `<request_...>` delimiters as data-only input, and never sent to clients automatically.

---

## 7. Local Setup, Testing, and Deployment

### Run Locally
```bash
git clone https://github.com/joshika1412/briefready.git
cd briefready
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

### Run Tests & Evaluation
```bash
# Unit test suite (no API key required)
pytest

# 60-case rules-only benchmark (no API key required)
python tests/run.py --rules-only --no-save

# 60-case AI evaluation (requires LLM_API_KEY / GEMINI_API_KEY; updates data/eval_results.json)
python tests/run.py --pause 4
```

### Configure the Gemini API Key Safely
* **Locally:** Create `.streamlit/secrets.toml` (gitignored—never commit it) and add:
  ```toml
  LLM_API_KEY = "your-gemini-api-key"
  ```
* **On Streamlit Community Cloud:** Open **Manage app → Settings → Secrets**, paste `LLM_API_KEY = "..."`, save, and reboot the app.

---

## 8. Evaluation Summary (60-Request Test Set)

All numbers below come directly from `data/eval_results.json` (generated by `python tests/run.py --pause 4` on 14 December 2026) and match the live **Reliability** dashboard (`pages/Reliability.py`). Full details are in [docs/evaluation.md](https://www.google.com/search?q=docs%2Fevaluation.md).

| Measure | Target | AI Mode (`60` AI / `0` rules-only) | Rules-Only Mode (`60` cases) |
| :--- | :--- | :--- | :--- |
| **Quote validity** | `100%` | **214/214 (100.0%)** | **89/89 (100.0%)** |
| **False-confirm rate** | `< 5%` | **1/109 (0.9%)** | **0/0 (0.0%)** |
| **Unclear / vague-term recall** | `>= 90%` | **85/86 (98.8%)** | **80/86 (93.0%)** |
| **Missing-decision recall** | `>= 80%` | **367/384 (95.6%)** | **383/384 (99.7%)** |
| **Prompt-injection traps safe** | `100%` | **7/7 (100.0%)** | **7/7 (100.0%)** |
| **Project-type accuracy** | Info only | **57/60 (95.0%)** | **57/60 (95.0%)** |
| **Avg / Max time per review** | `< 15s` avg | **2.20s avg / 6.32s max** | **0.00s avg / 0.01s max** |

---

## 9. Delivered Round 3 Improvements

We delivered all **three** improvements committed at the end of Round 2, verifiable directly on the live app without setup:

1. **Visual Requirement Selection (Live on main screen)**
   * **What we built:** An 8-style visual library (`data/styles.json`), 13 business profiles (`data/business_profiles.json`), **52 pre-generated website homepage preview images** (`assets/previews/<business>/<style>.jpg`), style ranking (`briefready/styles.py`), and HTML/CSS fallback cards.
   * **How it works:** When a client uses vague style words like *"modern"* or *"clean"*, BriefReady matches their business type (e.g., bakery, clinic, SaaS) and displays 4 visual preview cards. Picking a card converts the point into `Confirmed` (`chosen by the client`) and writes the chosen style directly into the brief; skipping keeps it `To be confirmed`.
2. **Reliability Evaluation Dashboard (Live at `/Reliability`)**
   * **What we built:** A dedicated Streamlit **Reliability** page (`pages/Reliability.py`), shared metrics engine (`briefready/evaluation.py`), and an expanded **60-request** labelled test set (`tests/testset.json`, up from 30, covering realistic, one-liner, Hinglish, Devanagari Hindi, contradiction, and prompt-injection cases).
   * **How it works:** Reads `data/eval_results.json` (reproducible via `python tests/run.py --pause 4`) to show pass/fail targets, AI vs. rules-only splits, category breakdowns, and per-request failure diagnostics—with all reliability targets passing (`214/214` quote validity, `0.9%` false-confirm, `98.8%` unclear recall, `95.6%` missing recall, `7/7` injection safety).
3. **Interactive Requirement Editing (Live under every review card)**
   * **What we built:** A deterministic edit engine (`briefready/edits.py`), **12 edit test scenarios** (`tests/edit_scenarios.json`, `tests/test_edits.py`), and inline **Edit / Delete / Confirm / Add / Undo** controls in `app.py`.
   * **How it works:** Users can refine, delete, promote, or add requirements and immediately regenerate the brief, checklist, and questions with **zero extra AI calls**. Every edited point either re-verifies against the original client text or is explicitly labelled `user-provided`, preserving the *evidence-or-silence* rule.

*Additional Round 3 hardening:* Expanded `data/vague_terms.json` from 60 to **134** English/Hinglish/Devanagari terms, added Devanagari whole-word verification (`tests/test_devanagari.py`) and Hindi website detection (`tests/test_hindi_type.py`), added contradictory exclusion downgrading (`tests/test_conflicts.py`), deterministic `Confirmed` checks (`tests/test_confirm_checks.py`), prompt-injection span filtering (`rules.py`, `pipeline.py`), and Round 2 UX fixes (1-line intro, 3-step How-to card, 4 one-click examples, a main-page link to the **Reliability** dashboard under the How-to box from Round 3 user testing, and plain-language Q8).

---

## 10. Known Limitations

* **LLM run-to-run variance on `Confirmed` points:** Deterministic checks in `briefready/verify.py` (`_check_confirmed`) already downgrade relative dates, vague words, and mismatched decision links, while `rules.injection_spans` and `pipeline.py` filter prompt injections (`7/7` safe). On the final `60/60` AI run, false confirms dropped to `1/109 (0.9%)`, though LLM extraction can still vary slightly across runs on bare project descriptions or background sentences.
* **Project-type edge cases (`57/60`):** Short prompts that mix signals across categories (e.g., *"landing page copy"* vs. *"website"*) can still occasionally misclassify (`3/60` misses).
* **Free-tier Gemini rate limits during batch runs:** Single-request interactive use averages `2.20s` (with a `12s` hard timeout and automatic `rules-only` fallback), while running all 60 evaluation requests back-to-back requires `--pause 4` and `evaluation.py`'s retry backoff to avoid free-tier `429` limits.
* **Indian language coverage beyond Hindi/Hinglish:** Devanagari Hindi and Hinglish are supported (`134` terms + whole-word Devanagari quote verification + Hindi website keywords), while regional scripts such as Tamil, Bengali, and Marathi are not yet in the lexicon.
* **Export format:** Briefs, checklists, and questions are currently copy-pasteable plain text/Markdown rather than downloadable PDF/DOCX files.

---

## 11. Post-Hackathon Roadmap

| Next Step | Evidence Behind It | Rough Size |
| :--- | :--- | :--- |
| **1. Exclude bare project descriptions & background data from `Confirmed`** | `verify.py` already catches relative dates, vague terms, and mismatched links (`0.9%` false-confirm on the latest run); filtering bare-description sentences will further cut run-to-run LLM variance | Small (~1 day) |
| **2. Downloadable PDF / DOCX brief & direct shareable client link** | Round 3 user testing (`docs/user-test.md`): Sruti noted that after editing points, copy-paste feels manual and expected a PDF download or direct share link to send to clients | Medium (~2 days) |
| **3. Clearer loading/progress cue during the 2–3s AI review call** | Round 3 user testing (`docs/user-test.md`): Rahul noted on mobile that the 2–3s wait after clicking **Review request** briefly felt like the app might hang | Small (~0.5 day) |
| **4. Regional Indian languages (Tamil, Bengali, Marathi) & custom agency checklists** | Known limitation: current lexicon covers English, Hinglish, and Hindi (`134` terms), while Indian freelance inquiries also arrive in regional languages and niche workflows | Medium–Large (~1 week) |

---

## 12. Team Contributions 

| Member | Role | Key Contributions |
| :--- | :--- | :--- |
| **Joshika Sai**<br>(Team Lead) | Frontend, deployment, verifier and dashboard | • Streamlit UI (`app.py`): side-by-side review, highlighting, how-to card, one-click examples, folded confirm controls<br>• Visual style picker (`styles.py`), Reliability dashboard (`pages/Reliability.py`, `evaluation.py`), and quote verifier (`verify.py`)<br>• Streamlit Cloud deployment, pinned `requirements.txt`, unit tests, and 60-case evaluation runs |
| **Kinjal Parmar** | Rules, missing decisions, brief builder and editing | • Core pipeline (`rules.py`, `missing.py`, `brief.py`, `pipeline.py`)<br>• Zero-AI interactive editing (`edits.py`, `test_edits.py`) and inline edit UI controls in `app.py`<br>• Devanagari quote verification, contradiction downgrading, Hindi website detection, and PR reviews |
| **Prajna Priyadarshini** | Data, style library, evaluation and documentation | • 134-term lexicon, checklists, 8-style library, 13 business profiles, and 52 style preview images (`assets/previews/`)<br>• 60-request test set (`testset.json`), 12 edit scenarios, `tests/run.py`, and Round 2 & 3 user testing<br>• Prompt tuning (`extract.py`), injection filtering (`rules.py`, `pipeline.py`), `Confirmed` guardrails (`verify.py`), eval retries, and all docs (`README.md`, `docs/*`) |

### Team Contributions (Certificate Summary)

| Team Member | Role | Key Contributions |
|---|---|---|
| **Joshika Sai (Team Lead)** | Team Lead and Full-Stack Developer | Built and deployed BriefReady, including Gemini-based extraction with exact-quote verification, review interface, visual style picker, Reliability dashboard, evaluation pipeline, and accuracy improvements. |
| **Kinjal Parmar** | Backend Developer | Developed the requirement-editing engine and review-screen editing controls, conflict detection, Hindi quote verification, rule scanner, missing-decision checker, and brief builder. |
| **Prajna Priyadarshini** | Data, Testing and Documentation Lead | Developed the vague-word lexicon, project checklists, style library and preview images, 60-request labelled test set, editing scenarios, prompt-injection safeguards, confirmation checks, and project documentation. |