# BriefReady

**BriefReady** turns a vague client message into a structured project brief where every fact is backed by an exact quote from the client, and anything unstated becomes a prioritised question—never a guessed assumption (**evidence or silence**).

* **Live App:** [https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/) *(Free Streamlit apps sleep when idle; if prompted, click **Wake up** and wait a few seconds.)*
* **Repository:** [https://github.com/joshika1412/briefready](https://github.com/joshika1412/briefready)
* **Team:** Myriad — Joshika Sai (Team Lead), Kinjal Parmar, Prajna Priyadarshini

---

## 1. How to Access and Use the Website

1. Open the live app: [https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/)
2. Paste a client request (up to 5,000 characters) into **Paste the client's request**. For a quick test, try:
   > `Hi, I need a modern website for my bakery quickly. It should have a menu and online ordering. I'll send photos later.`
3. Click **Review request** and wait a few seconds for the spinner to finish.
4. Check the **Detected project type** banner at the top and review the side-by-side output:
   * **Left panel (Original request):** Shows the client's message; click **Show in text** on any review card to highlight its exact quote in place.
   * **Right panel (Review):** Lists every **Confirmed**, **Unclear**, and **Missing** item with quotes, reasons, and clarifying questions.
5. Scroll down to edit the **Draft brief** (built strictly from `Confirmed` items; everything else reads `To be confirmed`), **Deliverables checklist**, and **Questions for the client**, then use the top-right **Copy** icon on each box.

<img src="docs/review.png" width="800">

<img src="docs/brief.png" width="800">

<img src="docs/questions.png" width="800">

---

## 2. How BriefReady Works Internally

Every submission runs through a deterministic-first pipeline inside `briefready/pipeline.py` so the AI can **extract** points but can **never** write the brief or invent quotes:

```text
Client Message (max 5,000 chars)
       │
       ▼
1. Project-Type Detection & Rule Scanner (briefready/pipeline.py, rules.py)
   Detects website / app / design / content / other; scans 60 English & Hinglish
   vague terms (data/vague_terms.json) plus open-ended/relative dates.
       │
       ▼
2. Structured Gemini AI Extraction (briefready/extract.py)
   Sends the delimited request to Gemini (temperature = 0, JSON output only)
   to extract Confirmed and Unclear points with exact quotes and decision IDs.
       │
       ▼
3. Code-Based Quote Verification (briefready/verify.py)
   Normalises case, whitespace, Unicode (NFC), and smart quotes; verifies every quote
   is an exact whole-word substring of the input. Failed quotes trigger 1 retry, then drop.
       │
       ▼
4. Missing-Decision Check (briefready/missing.py)
   Compares covered decision IDs against the project-type checklist
   (data/checklists.json); unsettled decisions become Missing items.
       │
       ▼
5. Template Brief & Questions Builder (briefready/brief.py)
   Composes Draft Brief + Deliverables Checklist from Confirmed items only,
   and sorts Unclear + Missing questions by priority.
       │
       ▼
Side-by-Side Streamlit UI (app.py) — Highlight, Edit, and One-Click Copy
```

---

## 3. Repository Structure

```text
briefready/
├── app.py                     # Streamlit UI: input, side-by-side review, highlighting, editable brief & copy boxes
├── sample_response.py         # Fixed bakery sample dictionary used to build and test UI screens independently
├── debug_ai.py                # Standalone script to test Gemini extraction & secrets locally outside Streamlit
├── requirements.txt           # Python dependencies (streamlit, google-genai)
├── .gitignore                 # Excludes .venv/ and .streamlit/secrets.toml so API keys are never committed
├── briefready/                # Core backend package
│   ├── pipeline.py            # Main entry point review(text): orchestrates rules, AI, merge, missing, and brief
│   ├── rules.py               # Deterministic scanner for data/vague_terms.json + open-ended date regexes
│   ├── extract.py             # Gemini API client, retries, backup model failover, and timing logs
│   ├── verify.py              # Schema validation and exact-substring quote verification (find_quote)
│   ├── missing.py             # Loads data/checklists.json and generates prioritised Missing decisions
│   └── brief.py               # Template builder for briefText, deliverables checklist, and ranked questions
├── data/                      # Domain knowledge files
│   ├── vague_terms.json       # 60 English and Hinglish vague terms with reasons, questions, and priorities
│   └── checklists.json        # Weighted decision checklists for website, app, design, content, and other
├── tests/                     # Evaluation assets & unit tests
│   ├── testset.json           # 30 hand-labelled synthetic requests (realistic, one-liners, contradictions, Hinglish, injections)
│   ├── run.py                 # Runs all 30 test cases and reports quote validity, recall, and timing
│   └── test_verify.py         # Unit tests for find_quote and verify_points (partial-word, fake quotes, schema)
└── docs/                      # Project documentation & screenshots
    ├── architecture.md        # Pipeline flow, module responsibilities, and Round 1 to Round 2 stack note
    ├── disclosures.md         # Full disclosure of AI models, libraries, hosting, and AI coding tools
    ├── user-test.md           # Usability test notes and fixes from student/freelancer testers
    ├── evaluation.md          # Evaluation summary against tests/testset.json
    ├── review.png             # Screenshot: side-by-side review and quote highlighting
    ├── brief.png              # Screenshot: editable draft brief and copy box
    └── questions.png          # Screenshot: deliverables checklist and prioritised questions
```

---

## 4. Technical Stack

| Layer | Technology / Library | Role in BriefReady |
| :--- | :--- | :--- |
| **Language** | Python 3.10+ | Unified language across frontend, pipeline, and verification |
| **Frontend UI** | `streamlit` | Side-by-side layout, `st.session_state`, `<mark>` quote highlighting, editable text areas, and copyable `st.code` blocks |
| **AI Extraction** | Google Gemini API (`google-genai`) | Structured JSON extraction using `gemini-3.5-flash-lite` (primary) and `gemini-3.5-flash` (backup) at `temperature=0` |
| **Rule Engine & Verifier** | Python `re`, `unicodedata`, `json`, `html` | Deterministic vague-term scanning, exact-substring quote verification, and XSS-safe HTML escaping |
| **Deployment** | Streamlit Community Cloud | Public hosting connected to `main` with secret management via Streamlit Secrets |

---

## 5. Response Time, Timing Logs, and Debugging

BriefReady may take approximately **5–15 seconds** to process a client request, depending on the complexity of the input and the response time of the Gemini API. This delay occurs because the application sends the request to the AI model for structured extraction, followed by code-based quote verification (with up to one automatic retry if a quote fails validation) and template generation. Because AI processing involves an external API call, response times naturally vary between requests.

To monitor and debug performance, we added `time.perf_counter()` timing logs across the pipeline:
* **`[TIMING] Gemini API (<model>)`** (`briefready/extract.py`): Measures each individual API call latency.
* **`[TIMING] Total extraction`** (`briefready/extract.py`): Measures full extraction including verification and any retry.
* **`[TIMING] Full review`** (`app.py`): Measures end-to-end latency from clicking **Review request** to returning the final dictionary.

**Debugging AI availability:** During deployment testing, the live Streamlit app initially fell back to `rules-only` mode with `RuntimeError: No LLM_API_KEY found` because `.streamlit/secrets.toml` is gitignored locally. We used `debug_ai.py` to verify extraction independently and confirmed the fix by configuring `LLM_API_KEY` directly inside Streamlit Community Cloud's Secrets settings.

---

## 6. Error Handling and Rules-Only Fallback

BriefReady is built so users never hit a crash or blank screen:
* **Empty or oversized input:** Empty submissions trigger a clear warning; inputs over 5,000 characters are truncated cleanly with an on-screen notice (`truncated: True`).
* **Transient API errors & retries:** On temporary HTTP errors (`429`, `500`, `502`, `503`, `504`) or timeouts, `extract.py` retries within a 12-second total budget and automatically fails over from `gemini-3.5-flash-lite` to `gemini-3.5-flash`.
* **Rules-only fallback (`mode: "rules-only"`):** If `LLM_API_KEY` is missing, the API times out, or all retries fail, `pipeline.py` catches the exception, keeps the deterministic `rules.py` and `missing.py` outputs, and displays a visible warning banner (*"AI unavailable, showing rules-only results"*) so the freelancer still gets vague-term flags and checklist questions.
* **Privacy & prompt-injection guardrails:** Requests are processed in memory (never stored), passed inside random per-call `<request_...>` delimiters as data-only input, and never sent to clients automatically.

---

## 7. Local Setup and Deployment

### Run Locally
```bash
# 1. Clone the repository
git clone https://github.com/joshika1412/briefready.git
cd briefready

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

### Configure the Gemini API Key Safely
* **Locally:** Create `.streamlit/secrets.toml` (already listed in `.gitignore`—never commit it) and add:
  ```toml
  LLM_API_KEY = "your-gemini-api-key"
  ```
* **On Streamlit Community Cloud:** Open **Manage app → Settings → Secrets**, paste the same `LLM_API_KEY = "..."` line, save, and reboot the app. Every push to `main` automatically redeploys the live site.

---

## 8. Changes from Round 1 & Round 3 Roadmap

* **What changed from Round 1:** We switched from React + Express (Vercel/Render) to a unified **Python + Streamlit** app on Streamlit Community Cloud so the team could build and deploy faster while keeping the exact same anti-hallucination verifier and fallback design. We added an `other` project-type checklist, scoped the synthetic test set to 30 labelled requests, and deferred the full-text ambiguity heat map and weighted clarity score to keep the core workflow reliable.
* **Committed Round 3 improvements:**
  1. **Visual Requirement Selection:** Provide visual style examples for design-related requirements so clients can pick their preferred style directly instead of describing it in words.
  2. **Reliability Evaluation Dashboard:** Add an in-app evaluation dashboard displaying quote verification rate, false-confirm rate, and recall metrics on the test dataset.
  3. **Interactive Requirement Editing:** Let users edit, correct, or update extracted requirements directly in the app and automatically regenerate the project brief, checklist, and questions.

---

## 9. Team Contributions

| Member | Role & Contributions |
| :--- | :--- |

| **Joshika Sai** (Team Lead) | Streamlit frontend (`app.py`): side-by-side review, quote highlighting, editable brief and copy boxes, project-type banner. Streamlit Cloud deployment. First Gemini integration, quote verifier (`verify.py`) and its unit tests (`tests/test_verify.py`), `debug_ai.py` |
| **Kinjal Parmar** | Rule scanner (`rules.py`), missing-decision check (`missing.py`), brief and question builder (`brief.py`), project-type detection and review pipeline (`pipeline.py`) |
| **Prajna Priyadarshini** | Vague-term lexicon (`data/vague_terms.json`), weighted checklists (`data/checklists.json`), 30-request test set and runner (`tests/`), user testing, and docs (README, architecture, evaluation, user test, disclosures). Also tuned the AI prompt, retries and timeouts in `extract.py` and added relative-date rules in `rules.py` |
=======
| **Joshika Sai** (Team Lead) | Streamlit frontend (`app.py`), side-by-side review, quote highlighting, editable brief/copy controls, Streamlit Cloud deployment, and UI fixes |
| **Kinjal Parmar** | Backend pipeline (`briefready/`), Gemini API integration (`extract.py`), substring verifier (`verify.py`), rules-only fallback, and debugging (`debug_ai.py`) |
| **Prajna Priyadarshini** | Vague-term lexicon (`data/vague_terms.json`), weighted checklists (`data/checklists.json`), 30-request test set (`tests/testset.json`), user testing, README, and disclosures |

