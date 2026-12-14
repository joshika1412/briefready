# Disclosures

This page lists every AI model, library, earlier work, dataset, hosting service, and AI coding assistant used to build **BriefReady** (Team: **Myriad**), as required by the CodeAstra India 2026 submission rules.

## 1. Starting Point (Earlier Work)

Round 3 builds directly on our **Round 2 BriefReady codebase** (tagged at the end of Round 2, 9 December 2026), which already included the core Streamlit UI (`app.py`), deterministic rule scanner (`briefready/rules.py`), Gemini extraction (`briefready/extract.py`), whole-word quote verifier (`briefready/verify.py`), missing-decision checker (`briefready/missing.py`), template brief builder (`briefready/brief.py`), and a 30-request test set.

All three Round 3 improvements—Visual Requirement Selection (`briefready/styles.py`, `data/styles.json`, `data/business_profiles.json`, 52 preview images in `assets/previews/`), the Reliability Evaluation Dashboard (`briefready/evaluation.py`, `pages/Reliability.py`, expanded 60-request `tests/testset.json`), and Interactive Requirement Editing (`briefready/edits.py`, `tests/edit_scenarios.json`, inline edit controls in `app.py`)—were built inside the official Round 3 build window (11 Dec 23:59 IST to 14 Dec 23:59 IST), as reflected in the GitHub commit history.

## 2. AI Model Used Inside the Product

| Item | Detail |
|---|---|
| Provider | Google (Gemini API) |
| Models | `gemini-3.5-flash-lite` (main) and `gemini-3.5-flash` (backup, used if the main model is busy or fails), configured in `briefready/extract.py` |
| How it is called | Through Google's Python package `google-genai==3.7.0`, with `temperature=0`, JSON-only output, minimal thinking level, and a 10-second per-attempt timeout (12-second total budget across retries and failover) |
| What it does | Reads a pasted client request and returns `Confirmed` and `Unclear` points, each with an exact quote and the checklist decision it relates to |
| What it never does | It never writes the final brief. The brief, checklist, and questions are built by a fixed template from verified items only |
| Checks on its output | Code checks the JSON schema, verifies that every quote is an exact whole-word substring of the pasted text (ignoring spacing, letter case, Unicode `NFC`, and curly vs. straight quotes, including Devanagari script), and downgrades contradictory exclusions. Unverified items are retried once with the error, then dropped |
| If it is unavailable | The app returns deterministic rules-only results (`mode: "rules-only"`) and shows a visible warning |
| Training or fine-tuning | None. Models are used as provided |
| Data sent | Pasted request text is sent to Google's Gemini API for processing. BriefReady does not store requests in memory or any database |

## 3. Libraries, Frameworks, and Services

| Item | Version / Link | Used for |
|---|---|---|
| `streamlit` | `1.68.0` | Multi-page web interface (`app.py` and `pages/Reliability.py`) |
| `google-genai` | `3.7.0` | Calling the Gemini API (`briefready/extract.py`) |
| `pytest` | `9.2.0` | Running the automated unit test suite (`tests/test_*.py`) |
| Python standard library | Python 3.10+ (`re`, `json`, `os`, `time`, `secrets`, `html`, `unicodedata`, `pathlib`, `copy`) | Rule scanner, data loading, key reading, timing, random delimiters, HTML escaping, text normalising |
| Streamlit Community Cloud | [Live App](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/) | Hosting the live application |
| GitHub | [Repository](https://github.com/joshika1412/briefready) | Source control and commit history |

## 4. Datasets, Assets, and AI Assistants Used During Development

- **Datasets:** None from outside the team. The 134-term vague-word lexicon (`data/vague_terms.json`), 5 project-type checklists (`data/checklists.json`), 8-style visual library (`data/styles.json`), 13 business profiles (`data/business_profiles.json`), 12 edit test scenarios (`tests/edit_scenarios.json`), and 60 labelled test requests (`tests/testset.json`) were authored by the team. All 60 test requests are synthetic—no private or real client messages were used, stored, or committed.
- **Visual Style Preview Images (Round 3):** 52 homepage preview images across 13 business categories (`bakery`, `restaurant`, `clinic`, `fitness`, `photography`, `architecture`, `education`, `fashion`, `beauty`, `realestate`, `shop`, `events`, `tech`; 4 styles each: `clean-minimal`, `modern-bold`, `premium-luxe`, `warm-friendly`) were generated using Google Gemini on 13 December 2026 and manually inspected by the team for legible text, layout accuracy, no real brand logos, and no realistic human faces. No images were scraped or copied from external websites.
- **AI Coding & Writing Assistants:** Google Gemini and Claude were used during development to help draft, review, and debug Python modules, test scenarios, and documentation. Every AI-assisted change was reviewed, tested, and approved by the team member who owns that file before committing.
