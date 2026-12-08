# User Test

We tested the live BriefReady app ([https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/)) with **3** students who are familiar with projects.

## How we ran it

- **Who:** 3 college students (Prachi, Dona, Pema). First names only, used with their permission.
- **Date and version tested:** 8 December 2026, running in **AI mode** (with `LLM_API_KEY` active).
- **Setting:** Remote over WhatsApp (testers opened the live link on their phones).
- **Task:** Each tester received the same sample client request (*"Hi, I need a modern website for my bakery quickly. It should have a menu and online ordering. I'll send photos later."*) and the live link.
- **Privacy:** Testers only used the synthetic bakery request; no real client or personal data was pasted.

After they finished, we asked:
1. Was anything wrong or confusing?
2. Would you actually send these generated questions to a client?
3. Was anything important missing?

## Results

| Tester | What happened | What they said | What we changed / noted |
|---|---|---|---|
| **Prachi** | Opened the link and ran the bakery request, but initially asked *"Eta ken website"* (wasn't immediately sure what the tool's role was until given context). | *"Everything was good, nice experience, no there is nothing missing there important."* | Noted to add a clearer 1-line intro at the top explaining that a freelancer uses this to review a client message. |
| **Dona** | Pasted the request and reviewed all 9 generated questions, pausing briefly on the wording of Question 8. | *"I think, Q.8 will be little confusing to answer for the client. All the other questions seems right to ask."* | Noted to simplify Q8 (*"What must be ready for you to call the site finished?"*) into plainer client-friendly wording in `data/checklists.json`. |
| **Pema** | Found the UI straightforward to use, though she asked *"Vese yeh kya hai"* and what to do after reading the final question. | *"Nothing was confusing"* and *"Mujhe toh kuch missing nahi lag raha hai"* (nothing important missing); agreed with the 9 questions. | Noted to make the copy/next-step instructions above the output boxes more prominent. |

## Summary

- **Finished the task** (opened link, pasted request, reviewed output): **3 of 3** testers
- **Would send the questions to a client:** **3 of 3** testers (with Dona noting Q8 could be worded simpler)
- **What worked well:** All 3 testers felt the generated questions covered everything important and nothing major was missing.
- **Top UX findings:** First-time users wanted a clearer 1-line explanation of the freelancer-vs-client role at the top of the page, plus simpler phrasing for the "definition of done" question (Q8).

## Limits of this test

This was a small sample of **3** student testers using the same sample prompt, so it highlights first-impression usability issues rather than general accuracy. Accuracy is measured separately in [`evaluation.md`](evaluation.md).
