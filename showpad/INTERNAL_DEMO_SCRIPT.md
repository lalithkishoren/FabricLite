# FabricShift Lite — Internal Sales Demo Script

**Audience:** Sutherland internal sales team
**Duration:** 20 minutes demo + 10 minutes Q&A and action items
**Format:** Live screen-share — browser + terminal. **Do not run a slide demo.** Show the working tool.
**Goal of the demo:** Sales leaves (1) believing the tool genuinely works, (2) knowing the 3 lines they need to pitch it, (3) committed to set up the Canon customer demo with Gagan within 1–2 weeks.

---

## 🎯 Frame this differently from the customer demo

This is **not** the Canon demo dry-run. The pitch deck (`output/FabricShift_Accelerator_Pitch.pptx`) is for customers. **In this internal session you barely touch the deck** — open it once to anchor context (slide 5 + slide 8), then live-demo for the rest. Sales people get bored of slides faster than customers do, and they need to *see it run* to sell it confidently.

---

## ⏰ Run of show

| Time | Section | Goal |
|---|---|---|
| 0:00–2:00 | The setup — why this matters | Anchor in the Canon opportunity (594 jobs, $X programme value) |
| 2:00–4:00 | Open the deck — show slides 5 + 8 only | 10-second value anchor before the demo |
| 4:00–9:00 | Live demo #1 — PowerCenter XML conversion | Prove batch-ETL coverage |
| 9:00–13:00 | Live demo #2 — IDMC zip + Function App + 4-stage ADF | Prove the differentiated near-real-time pattern |
| 13:00–16:00 | The HITL + audit-trail walkthrough | The credibility hook |
| 16:00–19:00 | The "but does it really work" smoke test | Demonstrate confidence |
| 19:00–20:00 | The ask | Get them to commit to setting up the customer demo |
| 20:00–30:00 | Q&A + objection handling | Equip them with answers |

---

## 🟦 0:00–2:00 — The setup (no screens, just talking)

Open with this, verbatim if you can:

> *"Canon Medical wants to move 600+ Informatica jobs off PowerCenter and IDMC onto Microsoft Fabric. They've given us 6 representative jobs as a POC. Every vendor pitching them will claim 100% automation. We're going to win this differently — we've already built the tool, we've already proven it on their files, and we can show them code running today. That's what I'm going to show you in the next 20 minutes."*

Then state the one-line wedge:

> *"Source database, target schema, business logic — all unchanged. Only the middleware moves. That sentence removes the biggest objection any migration sale has."*

Don't go further into context. They're sales — they want to see the thing.

---

## 🟦 2:00–4:00 — Two slides only

Open `FabricShift_Accelerator_Pitch.pptx` and jump straight to:

- **Slide 5** (*"Value to the Canon migration"*) — point at the 4 stat cards. 10 seconds each. Don't read them out loud — let the slide do the talking while you say:
  > *"8 of 8 sample mappings converted end-to-end. 65% pattern automation today, honestly calibrated. 594 jobs in the broader programme. And on the IDMC side, we've upgraded their queue-drain behaviour from at-most-once to at-least-once — they're getting a strict reliability improvement on top of the migration."*

- **Slide 8** (*"From a 6-week POC to a 1-week wrap-up"*) — point at the 6 weeks → 1 week numbers.
  > *"The reason we can claim 1-week POC closure now: the tool has already done the engineering work that would have filled the 5 weeks before it."*

Close the deck. **Switch to the browser.** This is the moment.

---

## 🟦 4:00–9:00 — Live demo #1: PowerCenter XML conversion

**Pre-flight:** confirm the server is running on `http://localhost:8000`. If not:
```powershell
cd c:\LalithAI\Canon\showpad
python -m uvicorn web.app:app --port 8000
```

### Demo steps (with talking)

1. **Drag-and-drop** [`Custom_SDE_ECBillingDimension.XML`](docs/Informatica Wf XML/Informatica Wf XML/Custom_SDE_ECBillingDimension.XML) onto the upload zone.

   Say: *"This is a real Informatica PowerCenter XML — same file Canon sent us. I'm uploading it raw, no preprocessing."*

2. **Page loads in ~1 second.** Pause. Let them see it.

   Say: *"That's the entire conversion. Every artifact you see — notebook, ADF pipeline, target DDL, test runner, reconciliation SQL, conversion report — was just generated in that 1 second."*

3. **Point at the mapping dropdown** — show it auto-detected 2 mappings (SDE + SIL pair).

   Say: *"This file contains 2 mappings inside it — Informatica calls these SDE/SIL pairs. The tool found them both and converted both. That's why our coverage number is 8 mappings from 6 files."*

4. **Click "Business Narrative"** panel — show the plain-English description of what the mapping does.

   Say: *"The tool writes this narrative from the actual XML — it's not us hand-authoring marketing copy. When the customer walks into the demo and sees their own mapping described back at them in business terms, that's a trust moment."*

5. **Click the "Main Notebook" tab.** Scroll the PySpark code.

   Say: *"This is the Fabric notebook — production-ready PySpark. Look at the headers: each transformation is labelled, each step is documented. An engineer can read this and understand what's happening in 5 minutes."*

6. **Click the "ADF Pipeline" tab.** Show the JSON.

   Say: *"And this is the Azure Data Factory pipeline that orchestrates it. Trigger config, retry policy, dependencies — all here, all generated."*

7. **Click "Engineer Review" / residual cards.**

   Say: *"This is what other vendors hide. We surface every decision the tool can't make automatically — these are the things an engineer needs to choose. Each one has a recommended default, a rationale, and a place to capture the approver's name. That audit trail goes into the notebook header — Canon's IT governance team will love this."*

---

## 🟦 9:00–13:00 — Live demo #2: IDMC zip + the Function App tab

This is the **differentiated** part. The Canon IDMC migration is what every other vendor will say is "too custom to automate." Show them we did it anyway.

1. **Drag-and-drop** [`M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.DTEMPLATE.zip`](docs/M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/Explore/DW_SMP/M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.DTEMPLATE.zip).

   Say: *"This is a completely different Informatica format — IDMC cloud, not PowerCenter on-prem. Different XML schema, different transformation types, different target. Same tool, no preprocessing."*

2. **Point at the new "⚡ Function App" tab** that appears (it didn't appear for the PowerCenter file).

   Say: *"This tab is brand new — it only shows up for IDMC mappings that need a Salesforce writer. The tool detected we needed an Azure Function and emitted one."*

3. **Click "Function App"** — show the full Python code.

   Say: *"This is deployable Azure Function code — `simple-salesforce`, Key Vault auth, batch processing, per-row outcome capture. The Function returns the list of keys it actually wrote to Salesforce, and that list scopes the queue cleanup."*

4. **Click "ADF Pipeline"** — show the 4-stage chain.

   Say: *"This is the operational upgrade. Canon's IDMC today: write to Salesforce, then delete from the Oracle queue. If the Salesforce write silently fails mid-batch, those queue rows get deleted anyway — that's data loss they don't currently see. Our chain: write to Salesforce, get back the list of keys that actually landed, THEN delete only those keys from the queue. Strict improvement over what they have in production."*

   This is the **money line** of the demo. Pause for effect.

5. **Click "Download bundle."** Show the ZIP contents preview if visible, or just say:

   Say: *"Everything we just showed packages into one ZIP — notebook, pipeline, Function App, DDL, recon SQL, test runner. Engineer downloads, reviews, deploys. That's the workflow."*

---

## 🟦 13:00–16:00 — The HITL walkthrough (credibility hook)

Go back to a residual card from demo #1. This is where sales needs the language.

Say: *"Here's the thing other vendors won't show their customers. Look at this residual — it's a multi-match lookup. The tool flagged it because there's an ambiguity it can't resolve without engineer judgment. It suggests a default (first-match), explains why, and asks the engineer to either accept it or override with rationale. If the engineer overrides, an approver name is required."*

Click into the "Generate" button if there's time, or just point at the engineer/approver name fields.

Say: *"Every override is captured into the notebook header. Six months from now, when Canon's audit team asks 'why did we make this decision?' — the answer is sitting in the code. That's not just engineering hygiene, that's enterprise-grade governance, and it's the thing that takes us from 'cool demo' to 'we trust you with the master programme.'"*

---

## 🟦 16:00–19:00 — The "does it really work" smoke test (optional but powerful)

Open a terminal. Run:
```powershell
curl http://localhost:8000/api/health
```
Then show the smoke-test command that the engineering team uses:

```powershell
cd c:/LalithAI/Canon
python -c "
import sys; sys.path.insert(0, 'showpad')
from fastapi.testclient import TestClient
from web.app import app
client = TestClient(app)

with open('docs/M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/Explore/DW_SMP/M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.DTEMPLATE.zip', 'rb') as f:
    r = client.post('/api/upload', files={'file': ('x.zip', f, 'application/zip')})
print('Status:', r.status_code, '| is_idmc:', r.json().get('is_idmc'), '| Function App files:', r.json().get('function_app_file_count'))
"
```

Say: *"This is the engineering smoke test. Same conversion, same artifacts, in a single Python command. It's the kind of repeatable proof we'll run live in front of the Canon engineers. They can't argue with code that just ran in their face."*

If you're not comfortable running terminal commands in front of sales, **skip this section** — the live UI demo is enough.

---

## 🟦 19:00–20:00 — The ask

Close the browser. Eye contact.

Say: *"Three asks:"*

1. *"Set up the Canon customer demo. Suggested attendees: **Gagan as the IT Lead**, Integration Lead, and a Steering Committee delegate. 45 minutes. I'd like this scheduled in the next 1–2 weeks while the POC artifacts are fresh."*

2. *"Help me anchor the conversation on the **full programme, not just the 6 POC mappings**. The 6 are the proof point. The 594 is the prize. Use the email I sent — the value table on slide 5 of the deck is your script."*

3. *"If you're pitching this internally to leadership for budget or staffing, **slide 9 of the deck is the internal economics view** — ~1,750 PD saved across the programme, 12 → 6 months calendar compression. That slide is marked 'INTERNAL · DO NOT SHARE' for a reason."*

---

## 🟦 20:00–30:00 — Q&A + objection prep

Anticipate these. Have answers ready.

### "Does this really work on every Informatica mapping?"

> *"No, and we don't claim it does. The tool handles ~65% of patterns out of the box — joins, filters, lookups, aggregations, target writes. The remaining ~35% — Mapplets, custom Java, complex PL/SQL — are flagged for engineer review with full context. That honesty is the wedge. Every other vendor will claim 100% and lose credibility the first time the customer uploads a Mapplet that breaks."*

### "What if Canon's estate has patterns we haven't seen?"

> *"Pattern library extensions are a known build cost — about 2 PD per new pattern type. We've already done the heavy lift on the common ones. New patterns get added as we hit them in Canon's estate; the customer sees the residual flag in real time and the engineer adds the pattern."*

### "Can a competitor build this in 6 weeks?"

> *"Probably not from scratch, but they'll try. The differentiator isn't just the code — it's the HITL audit trail, the pattern library with rationale, the IDMC at-least-once architecture, and the live conversion we can run in the customer's room. Those took us months to design properly. A competitor showing slides won't beat us showing working code."*

### "What's the win rate on the master programme if we win the POC?"

> *"Very high, conditional on three things: (1) we close the POC operationally clean in the agreed window, (2) Gagan and the Steering Committee see the live conversion working on their estate, (3) we anchor the SOW response on the programme economics — slide 9. The accelerator gives us a price point competitors can't match because they'd be quoting from-scratch effort."*

### "What's the catch?"

> *"Three things, and we say them out loud in every customer conversation: (a) we need Canon to provision their environment — Fabric capacity, Azure, credentials, named POC Lead — without that we can't run. (b) The 'POC operationally complete in 1 week' claim is for deployed-and-smoke-tested, not for full SOW acceptance with 24-month reconciliation and SME sign-off; that's another 2–3 weeks. (c) Pattern coverage is ~65% today; the rest is engineer-reviewed with the tool's help. We never oversell."*

### "What if Canon says they've already started with a different vendor?"

> *"Two questions: (1) what coverage does that vendor claim today? — if 100%, they're either lying or hand-coding it. (2) Can they live-convert one of Canon's mappings in front of them, end-to-end, today? — if not, we're in. Ask for the live demo, that's the leveler."*

### "How do we price this?"

> *"For the POC, hold to SOW v3.2 — ~110 PD blended. For the master programme, the right shape is fixed-price per-mapping with a banded effort model: ~1.1 PD blended for tool-covered patterns, ~2.5 PD for engineer-reviewed residuals. That gives Canon predictability and gives us margin. Programme-level commercial sits with leadership — slide 9 is the input to that conversation."*

---

## 🟧 Pre-demo checklist (do this 10 minutes before)

- [ ] Server running on `http://localhost:8000` — confirm with `curl /api/health`
- [ ] Browser zoomed to ~110% — sales sees small text otherwise
- [ ] Browser tabs cleared except `localhost:8000` and the deck
- [ ] Sample files staged in an easy-to-reach Explorer window:
  - `Custom_SDE_ECBillingDimension.XML` (multi-mapping PC demo)
  - `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.DTEMPLATE.zip` (IDMC demo with Function App)
- [ ] `FabricShift_Accelerator_Pitch.pptx` open in a separate window, on slide 5
- [ ] Notifications off — no Slack pings during the demo
- [ ] Terminal window opened to `c:\LalithAI\Canon\` (for optional smoke test)

---

## 🟥 If something breaks live

| Failure | Recovery line |
|---|---|
| Upload fails | *"This is a live system — let me restart the server real quick. While I do, let me show you the pitch deck slide 5..."* — restart, retry. |
| Browser freezes | *"Refresh, give me 5 seconds."* — F5, re-upload. The session resets but the demo flow is intact. |
| File parses but Function App tab missing on IDMC | Switch to the other IDMC zip (`M_CMSU_ACCOUNTS_INACTIVE_*`). Don't dwell on the failure. |
| The whole tool is down | *"Demo's running on my laptop — let me pull up the smoke-test transcript. The same conversion ran successfully in CI earlier this week."* — Have a screenshot or recording standing by. |

The key rule: **never apologize for the tool failing.** Sales reads apologies as weakness. Move on, recover, end strong.

---

## 🟢 Success looks like

- Two sales reps say *"send me the deck"* (means they want to use it on a customer next week)
- One of them volunteers to set up the Gagan meeting before you have to ask
- Q&A goes 15+ minutes (means they're engaged, not waiting for it to end)
- At least one objection comes up that you didn't prep for — write it down, answer it next time

If the room is silent at the end, you under-pitched. Re-anchor on slide 8 ("we collapsed 6 weeks to 1 week") and ask directly: *"Who can take the Gagan ask?"*
