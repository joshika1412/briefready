# User Test & Live Verification

## 1. Round 1 Fresh-Eyes User Test (8 December 2026)

We tested the live BriefReady app ([https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/](https://briefready-gbrbvzhtwbyhp2mw7dwx8n.streamlit.app/)) with **3** students familiar with projects.

- **Who:** 3 college students (Prachi, Dona, Pema). First names only, used with their permission.
- **Date and version tested:** 8 December 2026, running in **AI mode** (`LLM_API_KEY` active).
- **Setting:** Remote over WhatsApp (testers opened the live link on their phones).
- **Task:** Each tester received the same synthetic bakery request (*"Hi, I need a modern website for my bakery quickly. It should have a menu and online ordering. I'll send photos later."*) and the live link. No real client or personal data was pasted.

| Tester | What happened | What they said | What we changed in Round 3 |
|---|---|---|---|
| **Prachi** | Opened the link and ran the bakery request, but initially asked *"Eta ken website"* (wasn't immediately sure what the tool's role was). | *"Everything was good, nice experience, no there is nothing missing there important."* | Added a clearer 1-line freelancer intro and a 3-step **How to use BriefReady** card at the top of `app.py`. |
| **Dona** | Pasted the request and reviewed all 9 generated questions, pausing on Question 8. | *"I think, Q.8 will be little confusing to answer for the client. All the other questions seems right to ask."* | Simplified `definition_of_done` in `data/checklists.json` to plain client language (*"What must be ready for you to call the site finished?"*). |
| **Pema** | Found the UI straightforward, though she asked *"Vese yeh kya hai"* and what to do after reading the final question. | *"Nothing was confusing"* and *"Mujhe toh kuch missing nahi lag raha hai"*; agreed with the 9 questions. | Added explicit copy/next-step guidance above the output boxes and one-click sample request buttons. |

### Round 1 Summary
- **Finished the task:** **3 of 3** testers
- **Would send the questions to a client:** **3 of 3** testers (with Dona flagging Q8 for simpler wording)

---

## 2. Round 3 User Test & End-to-End Verification (14 December 2026)

After shipping all three Round 3 improvements (visual style cards, Reliability dashboard, and inline requirement editing) along with the Round 1 UX fixes, we ran a second fresh-eyes test with **3** testers on the live Streamlit Cloud deployment using the synthetic bakery prompt.

### External Tester Feedback (Round 3)
| Tester | What they tested | What they said | Key takeaway / action |
|---|---|---|---|
| **Rahul** | Full Round 3 flow: bakery prompt review, style cards, editing/deleting points, generated questions, and the Reliability tab. | *"Nothing broke for me, though I almost missed the Reliability tab on the left till I read your msg again lol. The style cards make a lot of sense esp when a client just says 'modern' without explaining what they mean. Editing and deleting points worked fine too. And yeah the questions at the bottom actually sound like stuff I'd ask before quoting a price, not generic filler."* | Confirmed style cards, editing, and updated questions work smoothly; noted to surface the **Reliability** tab more prominently from the main page. |
| **Sruti** | Live UI, style cards, point editing, and client questions. | *"UI kaafi clean hai yaar. Waise toh sab smooth chala, bas left side wala reliability tab pehle notice nahi hua mujhe. Baaki style cards aur points edit karne wala feature kaafi intuitive hai, bina soche samajh aa gaya kya karna hai. Aur haan bottom wale questions legit hain, real client ko bhejne layak hain bilkul."* | Confirmed intuitive editing & style cards and client-ready questions; echoed Rahul's feedback on sidebar **Reliability** visibility. |
| **Mousumi** | End-to-end review latency, style cards, deleting/editing points, and question copy flow. | *"Kuch phata toh nahi lol, bas review request click karne ke baad 2-3 sec laga load hone mein toh mujhe laga freeze ho gaya. Style cards wala part mast hai, turant vibe samajh aa jati hai, aur points delete/edit karna bhi simple tha. Neeche jo client questions aaye woh actually kaam ke hain, seedha copy karke bhej sakte hain."* | Confirmed zero crashes, clear style vibes, and simple point editing; noted to add a clearer status/progress message during the 2–3s AI call. |

### Round 3 Summary
- **Completed full flow without crashes:** **3 of 3** testers
- **Found style cards & inline editing intuitive:** **3 of 3** testers
- **Would send the generated questions to a client:** **3 of 3** testers (no tester flagged Q8 after the Round 3 rewording)
- **Top UX polish items for next release:** Link the **Reliability** dashboard from the main page header (noted by Rahul & Sruti) and add a more visible progress message during the 2–3s AI review step (noted by Mousumi).

### Team End-to-End Verification Checklist
- **Onboarding & Round 1 Fixes:** Verified the 1-line freelancer intro, 3-step **How to use BriefReady** card, colour-coded legend chips, 4 one-click example buttons, and the reworded `definition_of_done` question.
- **Visual Requirement Selection:** Verified that vague style words (e.g., *"modern"*) display 4 business-matched preview cards (`assets/previews/`), picking a card converts the point to **Confirmed (`chosen by the client`)** and updates the brief, and skipping leaves it as `To be confirmed`.
- **Interactive Requirement Editing:** Verified editing a `Confirmed` point, deleting a point, confirming an `Unclear` point, adding a manual point (`user-provided`), and **Undo all my edits**—without triggering extra AI calls.
- **Reliability Dashboard & Edge Cases:** Verified `/Reliability` matches `data/eval_results.json` (`60/60` AI mode, `60/60` rules-only), empty paste rejection, 5,000-character cap, and prompt-injection filtering (`7/7` safe).

## Limits

External fresh-eyes testing was small-scale (**3** testers in Round 1 and **3** testers in Round 3 using the synthetic bakery prompt), so it captures first-impression usability rather than broad statistical accuracy. Accuracy and regression metrics are measured separately on the 60-request test set in [`evaluation.md`](evaluation.md).
