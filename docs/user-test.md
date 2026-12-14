# User Test

## 1. Round 2 Fresh-Eyes User Test (8 December 2026)

We tested the live BriefReady app ([https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://www.google.com/search?q=https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/)) with **3** students familiar with projects.

* **Who:** 3 college students (Prachi, Dona, Pema). First names only, used with their permission.

* **Date and version tested:** 8 December 2026, running in **AI mode** (`LLM_API_KEY` active).

* **Setting:** Remote over WhatsApp (testers opened the live link on their phones).

* **Task:** Each tester received the same synthetic bakery request (*"Hi, I need a modern website for my bakery quickly. It should have a menu and online ordering. I'll send photos later."*) and the live link. No real client or personal data was pasted.

| Tester | What happened | Feedback | What we changed in Round 3 | 
| ----- | ----- | ----- | ----- | 
| **Prachi** | Opened the link and ran the bakery request, but initially asked *"Eta ken website"* (wasn't immediately sure what the tool's role was). | *"Everything was good, nice experience, no there is nothing missing there important."* | Added a clearer 1-line freelancer intro and a 3-step **How to use BriefReady** card at the top of `app.py`. | 
| **Dona** | Pasted the request and reviewed all 9 generated questions, pausing on Question 8. | *"I think, Q.8 will be little confusing to answer for the client. All the other questions seems right to ask."* | Simplified `definition_of_done` in `data/checklists.json` from *"What must be ready for you to call the site finished?"* to *"What do you need to see to be happy that the website is done?"*. | 
| **Pema** | Found the UI straightforward, though she asked *"Vese yeh kya hai"* and what to do after reading the final question. | *"Nothing was confusing"* and *"Mujhe toh kuch missing nahi lag raha hai"*; agreed with the 9 questions. | Added explicit copy/next-step guidance above the output boxes and one-click sample request buttons. | 

### Round 2 Summary

* **Finished the task:** **3 of 3** testers

* **Would send the questions to a client:** **3 of 3** testers (with Dona flagging Q8 for simpler wording)

## 2. Round 3 User Test & End-to-End Verification (14 December 2026)

After shipping all three Round 3 improvements (visual style cards, Reliability dashboard, and inline requirement editing) along with the Round 2 UX fixes, we ran a follow-up test with **3** testers on the live Streamlit Cloud deployment using the synthetic bakery prompt.

* **Who:** 3 testers (Sruti, Rahul, Mousumi). First names only, used with their permission.

### External Tester Feedback (Round 3)

| Tester | What they tested | What they said | Action taken / noted | 
| ----- | ----- | ----- | ----- | 
| **Sruti** | Bakery review flow, style cards, editing points, and copy-paste output. | *"Hey dekha maine! Sab theek chala, style cards aur points edit karne wala part easy hai. Bas edit karne ke baad mujhe laga koi pdf download ya direct share link hoga client ko bhejne ke liye, copy paste thoda manual lagta hai. Baaki bottom wale questions ache hai."* | Noted for post-hackathon roadmap (not built yet): downloadable PDF/DOCX export and direct shareable client link (`README.md` Section 11). | 
| **Rahul** | Mobile review flow, Reliability tab discovery, and review load time. | *"Bro checked on phone, nothing broken flow is clear. Bas left side wala reliability tab pehle dikha nahi mujhe, and review request dabane ke baad 2-3 sec wait karna pada toh laga hang hua."* | **Added a link to the Reliability page on the main page** (right under the How-to box in `app.py`). Noted for post-hackathon roadmap (not built yet): clearer progress cue during the 2–3s AI wait. | 
| **Mousumi** | Style cards, editing/deleting points, and generated client questions. | *"Bhala lagila, nothing confusing. Points edit delete kali thik re kama karuchi. Style cards dekhi jana paduchi client kana chahunchi, au tale jou questions guda asichi seiguda actual client ku pachariba bhalia."* | Confirmed style cards, inline editing, and updated client questions (including Q8) work clearly with zero confusion. | 

### Round 3 Summary

* **Completed full flow without crashes:** **3 of 3** testers

* **Found style cards & inline editing easy to use:** **3 of 3** testers

* **Would send the generated questions to a client:** **3 of 3** testers (none flagged Q8 after the Round 3 rewording)

* **Fixed immediately in Round 3:** Added a direct link to the **Reliability** page under the **How to use BriefReady** box on the main page (from Rahul's feedback).

* **Carried to Post-Hackathon Roadmap:** Downloadable PDF/DOCX brief or direct share link (from Sruti's feedback) and a clearer loading/progress cue during the 2–3s AI call (from Rahul's feedback).

### Team End-to-End Verification Checklist

* **Onboarding & Round 2 Fixes:** Verified the 1-line freelancer intro, 3-step **How to use BriefReady** card, main-page link to **Reliability**, colour-coded legend chips, 4 one-click example buttons, and the reworded `definition_of_done` question (*"What do you need to see to be happy that the website is done?"*).

* **Visual Requirement Selection:** Verified that vague style words (e.g., *"modern"*) display 4 business-matched preview cards (`assets/previews/`), picking a card converts the point to **Confirmed (`chosen by the client`)** and updates the brief, and skipping leaves it as `To be confirmed`.

* **Interactive Requirement Editing:** Verified editing a `Confirmed` point, deleting a point, confirming an `Unclear` point, adding a manual point (`user-provided`), and **Undo all my edits**—without triggering extra AI calls.

* **Reliability Dashboard & Edge Cases:** Verified `/Reliability` matches `data/eval_results.json` (`60/60` AI mode, `60/60` rules-only, all targets passing), empty paste rejection, 5,000-character cap, and prompt-injection filtering (`7/7` safe).

## Limits

External fresh-eyes testing was small-scale (**3** testers in Round 2 and **3** testers in Round 3 using the synthetic bakery prompt), so it captures first-impression usability rather than broad statistical accuracy. Accuracy and regression metrics are measured separately on the 60-request test set in [`evaluation.md`](evaluation.md).
