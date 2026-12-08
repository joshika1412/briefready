# Disclosures

This page lists every AI model, library, template, dataset, hosting service and AI coding assistant used to build **BriefReady** (Team: **Myriad**), as the submission integrity rules require.

## 1. AI model used inside the product

| Item | Detail |
|---|---|
| Provider | Google (Gemini API) |
| Models | `gemini-3.5-flash-lite` (main) and `gemini-3.5-flash` (backup, used if the main model is busy or fails), configured in `briefready/extract.py` |
| How it is called | Through Google's Python package `google-genai`, with `temperature=0`, JSON-only output, minimal thinking level, and a 10-second per-attempt timeout (12-second total budget across retries and failover) |
| What it does | Reads a pasted client request and returns `Confirmed` and `Unclear` points, each with an exact quote and the checklist decision it relates to |
| What it never does | It never writes the final brief. The brief, checklist, and questions are built by a fixed template from verified items only |
| Checks on its output | Code checks the JSON schema, then checks that every quote is an exact whole-word substring of the pasted text (ignoring spacing, letter case, Unicode, and curly vs. straight quotes). Unverified items are retried once with the error, then dropped |
| If it is unavailable | The app returns rules-only results (`mode: "rules-only"`) and shows a warning |
| Training or fine-tuning | None. We use the models as provided |
| Data sent | The pasted request text is sent to Google's Gemini API for processing. BriefReady does not store requests in memory or any database |

## 2. Libraries, frameworks and services

| Item | Used for |
|---|---|
| `streamlit` | Web interface (`app.py`) |
| `google-genai` (imported as `google.genai`) | Calling the Gemini API (`briefready/extract.py`) |
| Python standard library (`re`, `json`, `os`, `time`, `secrets`, `html`, `unicodedata`, `pathlib`) | Rule scanner, data loading, key reading, timing, random delimiters, HTML escaping, text normalising |
| Streamlit Community Cloud | Hosting the live app: [https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/) |
| GitHub | Code and commit history: [https://github.com/joshika1412/briefready](https://github.com/joshika1412/briefready) |

## 3. Datasets and templates

- **Datasets:** None from outside the team. The vague-term list (`data/vague_terms.json`), decision checklists (`data/checklists.json`), and 30 test requests (`tests/testset.json`) were written by the team.
- **Test requests:** All 30 are synthetic, written for testing. No private or real client messages were used, stored, or committed.
- **Research before the build window:** Before the build window we read public freelancer discussions to understand common vague wording (findings only, no code and no copied text).

## 4. AI coding and writing assistants used

| Team member | Tools | What they were used for |
|---|---|---|
| **Joshika Sai** | ChatGPT | Helped build `app.py` Streamlit screens and UI layout |
| **Kinjal Parmar** | Claude | Helped build `briefready/` backend modules and verifier tests |
| **Prajna Priyadarshini** | Gemini, Claude | Explained Python/JSON basics; helped draft and review `data/vague_terms.json`, `data/checklists.json`, `tests/testset.json`, `README.md`, and `docs/` |

Every AI-suggested change to a data, code, or test file was read and approved by the team member who owns that file.

## 5. Build window

All code, prompts, and data files for Round 2 were created inside the official Round 2 build window, as shown in the GitHub commit history.
