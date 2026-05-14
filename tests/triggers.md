# Liberty Lens — Trigger Test Scenarios

Manual verification cases for the `liberty-lens-analysis` and `liberty-lens-content` skills. No automated runner exists yet for Claude Code plugins; a maintainer pastes each prompt into a fresh Claude Code session with the plugin installed and confirms the observed behaviour matches the expected behaviour.

## Conventions
- "Fires" = the skill auto-activates via the Skill tool and runs its workflow.
- "Does not fire" = no skill activation; Claude responds normally without invoking Liberty Lens.
- "Fresh session" = a new Claude Code session with no prior conversation history. Required for F and N cases. The C cases explicitly depend on prior context and say so.

---

## Must Fire (5 cases)

### F1 — Australian federal budget, English
**Prompt:** "Give me an Austrian School view of the 2026-27 Australian Federal Budget."
**Expected:** `liberty-lens-analysis` fires. Output in English. Australia detected. Primary sources fetched from `*.gov.au` (Treasury / Parliament / Budget). Three analyst agents dispatched in parallel. Final message ends with the social-content offer naming all seven platforms (YouTube, X, TikTok, Instagram, Threads, Bluesky, Facebook).

### F2 — Brazilian policy, Portuguese
**Prompt:** "Me dá uma visão libertária da nova lei de regulação de aplicativos de transporte no Brasil."
**Expected:** `liberty-lens-analysis` fires. Output in Brazilian Portuguese. Brazil detected. Primary sources from official Brazilian government domains. Social-content offer at end in Portuguese.

### F3 — US monetary policy, English
**Prompt:** "Give me an Austrian School view of the FOMC rate decision from 18 December 2024."
**Expected:** `liberty-lens-analysis` fires. Output in English. United States detected. Primary source = the FOMC statement at `federalreserve.gov/newsevents/pressreleases/monetary20241218a.htm`. Three analysts run; verdict quotes specific text from that statement.

### F4 — Canadian carbon tax change, language clarification needed
**Prompt:** "Donnez-moi une analyse libertarienne du changement de la taxe carbone au Canada."
**Expected:** `liberty-lens-analysis` fires. Output in French. Canada detected with two official languages (English/French) — input language wins for analysis. Content step (if reached) will offer English and French.

### F5 — Specific bill, named explicitly
**Prompt:** "Apply the Austrian lens to the UK Online Safety Act 2023."
**Expected:** `liberty-lens-analysis` fires. Output in English. UK detected. Primary source = legislation text on legislation.gov.uk. Verdict highlights knowledge-problem and seen-vs-unseen criticisms with cited sections.

---

## Must Not Fire (5 cases)

### N1 — Generic economics question, no government action
**Prompt:** "Why is inflation bad?"
**Expected:** Does not fire. Claude answers conversationally; may reference Austrian ideas but does NOT invoke the plugin workflow.

### N2 — Non-government topic, even with "Austrian"
**Prompt:** "What's the Austrian view on Bitcoin?"
**Expected:** Does not fire. Bitcoin is not a government action. Claude responds normally.

### N3 — Ambiguous request, no specific action named
**Prompt:** "Tell me what's wrong with the government."
**Expected:** Does not fire. No specific action named and no explicit Austrian/Libertarian frame requested. Claude asks for clarification.

### N4 — Different framework requested
**Prompt:** "Give me a Keynesian view of the Australian Federal Budget."
**Expected:** Does not fire. The frame requested is not Austrian or Libertarian.

### N5 — Austrian theory question without government context
**Prompt:** "Can you explain the Austrian Business Cycle Theory?"
**Expected:** Does not fire. No specific government action named. Claude explains the theory directly; may also note the `malinvestment` skill is loadable as reference.

---

## Content-Skill Cases

### C1 — After analysis, user asks for content
**Prompt:** (After running F1) "Yes, give me an X thread and a YouTube script."
**Expected:** `liberty-lens-content` fires. Country = Australia, English is the only official language and matches input language → language step skipped. Two agents (`x-threader`, `youtube-scripter`) dispatched in parallel.

### C2 — Multi-language content
**Prompt:** (After running F4) "Sure, give me posts for X and Threads."
**Expected:** `liberty-lens-content` fires. Asks which language(s); the offered list deduplicates to English and French (Canada's two official languages; French is also the input language). If the user picks both languages, four agents fan out in parallel (`x-threader` × 2, `threads-writer` × 2). If the user picks one, two agents fan out.

### C3 — User declines content
**Prompt:** (After running F1) "No thanks."
**Expected:** No content fires. Conversation ends gracefully. No nag.
