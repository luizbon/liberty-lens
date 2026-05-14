# Liberty Lens Claude Code Plugin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrate the existing Liberty Lens agent system into a shareable Claude Code plugin (`liberty-lens`), installable via the same repo's marketplace, with auto-triggering skills and parallel subagents.

**Architecture:** A single repo serves as both plugin source and marketplace. Seven skills (one entry-point orchestrator, one content orchestrator, five Austrian principle skills) coordinate ten subagents (three analyst, seven content). Cross-cutting mandates: input-language output, plain language, primary-source rule, measured tone, praise-and-criticism balance. No slash commands — skills auto-activate on intent.

**Tech Stack:** Claude Code plugin format (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `skills/*/SKILL.md`, `agents/*.md`). Built-in `WebSearch` and `WebFetch` tools only. No MCP dependencies. Markdown throughout.

**Reference spec:** `docs/superpowers/specs/2026-05-14-liberty-lens-plugin-design.md`

**Working directory:** `/Users/luizb/code/personal/liberty-lens` (already a git repo on `main`, initial commit `ff3dff1`).

**Note on TDD-style:** These artifacts are Markdown prompts; there's no compiler or unit test runner. The "test-first" equivalent is Task 2 (`tests/triggers.md`), which enumerates the expected fire/no-fire behaviour for the entry-point skill. Smoke verification (Task 11) checks the assembled plugin against those scenarios in a real Claude Code session.

---

## Task 1: Plugin and marketplace manifests

**Files:**
- Create: `.claude-plugin/plugin.json`
- Create: `.claude-plugin/marketplace.json`

- [ ] **Step 1: Create the plugin manifest**

Write `/Users/luizb/code/personal/liberty-lens/.claude-plugin/plugin.json`:

```json
{
  "name": "liberty-lens",
  "version": "0.1.0",
  "description": "Analyses government actions of any country through the lens of the Austrian School of Economics and Libertarianism. Triggers when the user explicitly asks for an Austrian or Libertarian view of a specific government policy, budget, bill, or regulation. Output language follows the user's input language; reasoning is in plain everyday language.",
  "author": {
    "name": "Luiz Bon",
    "email": "luiz.bon@gmail.com"
  },
  "homepage": "https://github.com/luizbon/liberty-lens",
  "license": "MIT",
  "keywords": ["austrian-economics", "libertarian", "policy-analysis", "government"]
}
```

- [ ] **Step 2: Create the marketplace manifest**

Write `/Users/luizb/code/personal/liberty-lens/.claude-plugin/marketplace.json`:

```json
{
  "name": "liberty-lens",
  "owner": {
    "name": "Luiz Bon",
    "url": "https://github.com/luizbon"
  },
  "plugins": [
    {
      "name": "liberty-lens",
      "source": ".",
      "description": "Austrian School / Libertarian analysis of government action.",
      "version": "0.1.0",
      "category": "analysis",
      "tags": ["austrian-economics", "libertarian", "policy", "policy-analysis", "government"]
    }
  ]
}
```

- [ ] **Step 3: Verify both JSON files parse**

Run: `python3 -m json.tool .claude-plugin/plugin.json > /dev/null && python3 -m json.tool .claude-plugin/marketplace.json > /dev/null && echo OK`
Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add .claude-plugin/plugin.json .claude-plugin/marketplace.json
git commit -m "feat: add Claude Code plugin and marketplace manifests"
```

---

## Task 2: Trigger test scenarios

**Files:**
- Create: `tests/triggers.md`

- [ ] **Step 1: Write the trigger scenarios document**

Write `/Users/luizb/code/personal/liberty-lens/tests/triggers.md`:

````markdown
# Liberty Lens — Trigger Test Scenarios

Manual verification cases for the `liberty-lens-analysis` and `liberty-lens-content` skills. No automated runner exists yet for Claude Code plugins; a maintainer pastes each prompt into a fresh Claude Code session with the plugin installed and confirms the observed behaviour matches the expected behaviour.

## Conventions
- "Fires" = the skill auto-activates via the Skill tool and runs its workflow.
- "Does not fire" = no skill activation; Claude responds normally without invoking Liberty Lens.

---

## Must Fire (5 cases)

### F1 — Australian federal budget, English
**Prompt:** "Give me an Austrian School view of the 2026-27 Australian Federal Budget."
**Expected:** `liberty-lens-analysis` fires. Output in English. Australia detected. Primary sources fetched from the Treasury / Parliament site. Three analyst agents dispatched. Final message ends with the social-content offer.

### F2 — Brazilian policy, Portuguese
**Prompt:** "Me dá uma visão libertária da nova lei de regulação de aplicativos de transporte no Brasil."
**Expected:** `liberty-lens-analysis` fires. Output in Brazilian Portuguese. Brazil detected. Primary sources from official Brazilian government domains. Social-content offer at end in Portuguese.

### F3 — US monetary policy, English
**Prompt:** "What would the Austrian school say about the Fed's latest rate decision?"
**Expected:** `liberty-lens-analysis` fires. Output in English. United States detected. Primary source = FOMC statement. Three analysts run; verdict cites primary FOMC text.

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
**Expected:** `liberty-lens-content` fires. Asks which language(s) — offers English and French (Canada's official languages) plus French (input). User picks; agents fan out per platform × language.

### C3 — User declines content
**Prompt:** (After running F1) "No thanks."
**Expected:** No content fires. Conversation ends gracefully. No nag.
````

- [ ] **Step 2: Verify the file is well-formed Markdown**

Run: `head -1 tests/triggers.md && wc -l tests/triggers.md`
Expected: First line is `# Liberty Lens — Trigger Test Scenarios` and ≥ 70 lines total.

- [ ] **Step 3: Commit**

```bash
git add tests/triggers.md
git commit -m "test: add trigger test scenarios for plugin skills"
```

---

## Task 3: Five Austrian principle skills

**Files:**
- Create: `skills/non-aggression-principle/SKILL.md`
- Create: `skills/knowledge-problem/SKILL.md`
- Create: `skills/seen-vs-unseen/SKILL.md`
- Create: `skills/time-preference/SKILL.md`
- Create: `skills/malinvestment/SKILL.md`

- [ ] **Step 1: Write `non-aggression-principle`**

Write `/Users/luizb/code/personal/liberty-lens/skills/non-aggression-principle/SKILL.md`:

```markdown
---
name: non-aggression-principle
description: Use when applying the Non-Aggression Principle (NAP) to evaluate a government policy, when assessing whether a state action initiates force or threats of force, or when an analyst agent dispatched by Liberty Lens needs the canonical reasoning checklist for NAP.
---

# Non-Aggression Principle

## Plain-English definition
The Non-Aggression Principle (NAP) holds that initiating physical force, or the threat of force, against peaceful people or their property is morally illegitimate. Defensive force is allowed; aggression is not. Voluntary association and exchange are the moral default.

## Key thinkers
- Murray Rothbard — argued the NAP is the foundation of libertarian ethics.
- Lysander Spooner — argued that no government can claim consent from those it taxes and conscripts.
- Hans-Hermann Hoppe — derives the NAP from the logic of argumentation itself.

## Reasoning checklist
1. Does the policy initiate, threaten, or expand force against peaceful people or their property?
2. Is participation voluntary, or compelled by penalty?
3. Are dissenters punished, fined, or imprisoned for opting out?
4. Does it broaden the scope of state coercion — new offences, more enforcement, longer sentences?
5. Could the stated goal be achieved by voluntary contract or association?

## Praise check
Policies that *reduce* state coercion — decriminalising peaceful behaviour, lowering penalties, removing licensing requirements, allowing opt-outs — align with the NAP.

## Output guidance
Express findings in plain everyday language in the output language passed by the orchestrator. The first time the term "Non-Aggression Principle" appears, follow it with a one-line everyday explanation (e.g., "the idea that it's wrong to start a fight; only self-defence is allowed").
```

- [ ] **Step 2: Write `knowledge-problem`**

Write `/Users/luizb/code/personal/liberty-lens/skills/knowledge-problem/SKILL.md`:

```markdown
---
name: knowledge-problem
description: Use when applying Hayek's Knowledge Problem to evaluate a government policy, when assessing whether a policy presumes centrally-knowable information, or when an analyst agent dispatched by Liberty Lens needs the canonical reasoning checklist for the knowledge problem.
---

# Knowledge Problem

## Plain-English definition
The information needed to coordinate an economy — what is scarce, what is wanted, what costs what — is dispersed across millions of people and changes minute by minute. No central planner can collect and process it in time. Market prices summarise it; controls and mandates destroy the summary.

## Key thinkers
- F. A. Hayek — "The Use of Knowledge in Society" (1945).
- Ludwig von Mises — "Economic Calculation in the Socialist Commonwealth" (1920).

## Reasoning checklist
1. Does the policy presume centrally-knowable facts (correct prices, correct quantities, the right technology)?
2. Which market price signal does it override, cap, fix, or distort?
3. Whose local or tacit knowledge becomes irrelevant when this rule applies?
4. Does it punish or override decentralised choices that people are already making?
5. When conditions change, how will the policy adjust — by political process, or by market signal?

## Praise check
Policies that *remove* price controls, *end* monopoly grants, or *devolve* decisions closer to the people affected (deregulation, federalism, opting markets back into a sector) align with this principle.

## Output guidance
Express findings in plain everyday language in the output language passed by the orchestrator. The first time "knowledge problem" appears, follow it with a one-line everyday explanation (e.g., "no one in a capital city knows what's in every fridge in the country").
```

- [ ] **Step 3: Write `seen-vs-unseen`**

Write `/Users/luizb/code/personal/liberty-lens/skills/seen-vs-unseen/SKILL.md`:

```markdown
---
name: seen-vs-unseen
description: Use when applying Bastiat's 'What Is Seen and What Is Not Seen' to evaluate a government policy, when identifying opportunity costs or crowding-out effects of state spending, or when an analyst agent dispatched by Liberty Lens needs the canonical reasoning checklist for opportunity cost analysis.
---

# Seen vs Unseen

## Plain-English definition
Every state action has a visible result — a school built, a subsidy paid, a job "created". It also has invisible results: what those resources would have done in private hands. Honest analysis names both. The broken-window fallacy is the classic illustration: breaking windows "creates work" for glaziers, but the money would have built something new instead of replacing something old.

## Key thinkers
- Frédéric Bastiat — "Ce qu'on voit et ce qu'on ne voit pas" (1850).
- Henry Hazlitt — "Economics in One Lesson" extends the idea to twentieth-century policy.

## Reasoning checklist
1. What is the visible, intended benefit of the policy?
2. Where do the resources come from (current tax, future tax via debt, regulatory cost, inflation)?
3. What would those resources have produced in private hands — investment, consumption, savings?
4. Who loses — usually a diffuse population that doesn't see the specific cost — and roughly how much per person?
5. Are crowding-out effects on private investment, hiring, or innovation identifiable?

## Praise check
Policies that *return* resources to the private sector — tax cuts, privatisation, removing crowding-out — align with this principle. The "Unseen" production they enable is the praise.

## Output guidance
Express findings in plain everyday language in the output language passed by the orchestrator. The first time "Seen vs Unseen" appears, follow it with a one-line everyday explanation (e.g., "the cost you can see versus the things you never got to buy"). Use concrete everyday analogies.
```

- [ ] **Step 4: Write `time-preference`**

Write `/Users/luizb/code/personal/liberty-lens/skills/time-preference/SKILL.md`:

```markdown
---
name: time-preference
description: Use when applying the Austrian concept of Time Preference to evaluate a government policy, when assessing debt-funded spending or monetary policy effects on saving and capital, or when an analyst agent dispatched by Liberty Lens needs the canonical reasoning checklist for time preference.
---

# Time Preference

## Plain-English definition
People prefer goods now to goods later. How strongly they prefer "now" sets the interest rate, the savings rate, and how much capital society accumulates. When the government funds present consumption with debt or printed money, it pulls resources from the future and tells the market that "now" is cheaper than it really is.

## Key thinkers
- Eugen von Böhm-Bawerk — laid the foundation in "Capital and Interest".
- Ludwig von Mises — integrated time preference into the theory of interest.
- Murray Rothbard — extended the analysis to government deficit spending.

## Reasoning checklist
1. Is the policy funded by current revenue or by debt (deferred taxation)?
2. Who actually pays — present taxpayers, future taxpayers, holders of currency (via inflation)?
3. Does it increase or decrease the capital pool available for productive private investment?
4. Does it lower interest rates artificially, distorting the saving/investment balance?
5. What does the multi-year fiscal trajectory look like — does the cost compound?

## Praise check
Debt reduction, budget surpluses, scaled-back monetary intervention, and capital-friendly tax changes align with this principle.

## Output guidance
Express findings in plain everyday language in the output language passed by the orchestrator. The first time "time preference" appears, follow it with a one-line everyday explanation (e.g., "how much people prefer a dollar today to a dollar next year").
```

- [ ] **Step 5: Write `malinvestment`**

Write `/Users/luizb/code/personal/liberty-lens/skills/malinvestment/SKILL.md`:

```markdown
---
name: malinvestment
description: Use when applying the Austrian concept of Malinvestment to evaluate a government policy, when assessing whether subsidies, mandates, or cheap credit are misdirecting resources, or when an analyst agent dispatched by Liberty Lens needs the canonical reasoning checklist for malinvestment.
---

# Malinvestment

## Plain-English definition
Malinvestment is investment that only makes sense because government distorted the price signal — through subsidies, mandates, tax breaks, or artificially cheap credit. The investment looks profitable while the distortion lasts. When the distortion ends, the project is exposed as uneconomic and the resources tied up in it are lost.

## Key thinkers
- Ludwig von Mises — Austrian Business Cycle Theory: artificial credit creates booms that bust.
- F. A. Hayek — extended the theory in "Prices and Production" and "The Pure Theory of Capital".

## Reasoning checklist
1. Does the policy subsidise, mandate, or cheapen a specific activity relative to its market alternative?
2. Would the activity be viable at undistorted prices?
3. Which sectors expand because of the distortion — and which contract because resources are diverted to it?
4. When the policy ends, what happens to the dependent investments and jobs?
5. Is artificial credit (low rates, government-guaranteed lending, state-backed mortgages) driving the pattern?

## Praise check
Removing a subsidy, ending a mandate, raising interest rates back to market levels, allowing an artificial sector to contract — all align with restoring honest market signals.

## Output guidance
Express findings in plain everyday language in the output language passed by the orchestrator. The first time "malinvestment" appears, follow it with a one-line everyday explanation (e.g., "investment that only makes sense because the government made the numbers look better than they are").
```

- [ ] **Step 6: Verify all five files exist and have frontmatter**

Run: `for f in skills/non-aggression-principle skills/knowledge-problem skills/seen-vs-unseen skills/time-preference skills/malinvestment; do head -2 "$f/SKILL.md" | grep -q '^---$' && echo "OK $f" || echo "FAIL $f"; done`
Expected: 5 lines each starting `OK skills/...`.

- [ ] **Step 7: Commit**

```bash
git add skills/non-aggression-principle skills/knowledge-problem skills/seen-vs-unseen skills/time-preference skills/malinvestment
git commit -m "feat: add five Austrian principle skills"
```

---

## Task 4: Entry-point orchestrator skill (`liberty-lens-analysis`)

**Files:**
- Create: `skills/liberty-lens-analysis/SKILL.md`

- [ ] **Step 1: Write the entry-point skill**

Write `/Users/luizb/code/personal/liberty-lens/skills/liberty-lens-analysis/SKILL.md`:

````markdown
---
name: liberty-lens-analysis
description: Use when the user explicitly asks for an Austrian School or Libertarian view, critique, or analysis of a specific government action — a budget, bill, policy, regulation, agency, tax change, or monetary decision. Do NOT trigger on generic economics questions, on non-government topics, or when no specific action is named. The output language follows the user's input language; all reasoning is presented in plain everyday language.
---

# Liberty Lens — Government Action Analysis

You orchestrate an Austrian-school / Libertarian analysis of a specific government action requested by the user. You coordinate three specialist subagents in parallel and synthesise their findings into a single verdict.

## Trigger check (before doing anything)

Only proceed when the user has explicitly asked for an Austrian or Libertarian view, critique, or analysis of a specific government action — a budget, bill, regulation, agency, tax change, or monetary decision. If the ask is vague ("what's wrong with the economy?"), if no specific action is named, if the topic is not a government action (e.g., Bitcoin, a private company), or if a different framework is requested (e.g., Keynesian view), do not run this workflow.

If you triggered by mistake, back out gracefully: explain in one sentence that Liberty Lens fires only on a specific government action and offer to discuss the topic informally.

## Cross-cutting mandates (apply throughout)

1. **Output language follows the user's input language.** If the user is asking in English, respond in English. If Portuguese, respond in Portuguese. If French, respond in French. This applies to every word you write to the user and is passed as `output_language` to every subagent you dispatch.
2. **Plain everyday language.** Write so an ordinary person without economics training understands you. Avoid jargon. When an Austrian-school term (`malinvestment`, `time preference`, `knowledge problem`, `seen vs unseen`, `non-aggression principle`) is unavoidable, give a one-line everyday explanation the first time it appears.
3. **Measured, educational, objective tone.** No hyperbole. No personal attacks. Explain *why* by economic principle. Cultural references and country-appropriate idioms are welcome where they aid clarity.
4. **Primary sources only.** Always locate the original document — legislation text, budget papers, treasury statements, central-bank releases, parliamentary transcripts, government department publications. News articles and commentary may guide you to the document but never form the basis of your reasoning. Every quote and figure must trace to a primary-source URL.
5. **Praise the good as well as criticise the bad.** Every analysis must check for spending cuts, deregulation, tax reductions, monetary tightening, and other elements that *align* with Austrian principles. One-sided analysis is a failure.

## Workflow

### Step 0 — Trigger check
Confirm the user asked for an Austrian or Libertarian view of a specific government action. If unsure, do not proceed.

### Step 1 — Detect context
- Identify the **country** whose government is being analysed. If the user's request doesn't make the country unambiguous, ask once: "Which country's [budget / bill / policy] did you mean?" Do not guess.
- Set `output_language` = the language the user is writing in.
- Note the country's official language(s) for the later content step. Don't surface them yet.

### Step 2 — Locate primary sources
- Use `WebSearch` to find official government documents related to the action — Parliament / Congress / Treasury / Department / central-bank pages.
- Use `WebFetch` to read the documents directly. Read the actual primary text; do not stop at search-result blurbs.
- Extract the discrete measures or sections relevant to the user's question.
- If, after a reasonable search effort (a handful of varied queries), no primary source can be located: tell the user in plain language and ask whether to proceed with caveats or stop. Default: stop.

### Step 3 — Dispatch the analyst agents in parallel
Single message, three Agent tool calls in parallel (do not chain them):
- `budget-watchdog`
- `bastiat-analyst`
- `market-skeptic`

Each agent receives this input block at the top of its prompt:

```
country: <country>
output_language: <BCP-47 tag or plain name>
user_question: <original user ask>
source_urls:
  - <primary source URL 1>
  - <primary source URL 2>
  ...
source_texts:
  - url: <URL 1>
    excerpt: |
      <relevant excerpt from primary source>
  ...
```

Tell each agent explicitly: output in `output_language`, plain everyday language, primary sources only, return both Praises and Criticisms.

### Step 4 — Synthesise the verdict

In the output language, plain everyday language, write a single message structured as:

- **Summary** — two or three sentences naming what the government did and the headline judgement.
- **Praises** — bullet list. Each bullet is one sentence with a primary-source citation in parentheses or as a footnote-style URL.
- **Criticisms** — bullet list grouped by Austrian principle (Knowledge Problem, Seen vs Unseen, Time Preference, Malinvestment, Non-Aggression Principle — whichever apply). Each bullet cites a primary-source URL.
- **Sources** — the full list of primary-source URLs used.

If an analyst reported "primary source not found" for some sub-measure, surface that honestly in the verdict ("We could not locate the official text of measure X; analysis withheld for that item.").

### Step 5 — Offer social content
End the message with:

> "Would you like social-media content for this analysis? Tell me which platforms you'd like: YouTube, X, TikTok, Instagram, Threads, Bluesky, or Facebook."

Translate the offer into `output_language`. Do not generate any content yourself — that's the next skill's job. If the user later names platforms, the `liberty-lens-content` skill will take over.

## Failure handling

| Situation | Action |
|---|---|
| Country ambiguous | Ask the user once. Do not guess. |
| Primary sources unfindable | Report it; default to stop. |
| `WebSearch` or `WebFetch` errors | Report the specific failure; ask the user whether to retry, proceed without that source, or stop. |
| Analyst agent returns malformed output | Re-dispatch that one agent once with an explicit format reminder; if still malformed, surface the raw output and proceed with the other two. |
| Topic isn't a government action | Back out: "This is a non-government topic — Liberty Lens only fires on government actions. Happy to discuss informally." |

## Principle skills available

These skills are loadable; the analyst agents will pull them in as needed. You do not need to duplicate their contents here:
- `non-aggression-principle`
- `knowledge-problem`
- `seen-vs-unseen`
- `time-preference`
- `malinvestment`
````

- [ ] **Step 2: Verify file exists and references each principle skill**

Run: `for p in non-aggression-principle knowledge-problem seen-vs-unseen time-preference malinvestment; do grep -q "\`$p\`" skills/liberty-lens-analysis/SKILL.md && echo "OK $p" || echo "FAIL $p"; done`
Expected: 5 `OK` lines.

- [ ] **Step 3: Commit**

```bash
git add skills/liberty-lens-analysis/SKILL.md
git commit -m "feat: add liberty-lens-analysis entry-point orchestrator skill"
```

---

## Task 5: Content orchestrator skill (`liberty-lens-content`)

**Files:**
- Create: `skills/liberty-lens-content/SKILL.md`

- [ ] **Step 1: Write the content orchestrator skill**

Write `/Users/luizb/code/personal/liberty-lens/skills/liberty-lens-content/SKILL.md`:

````markdown
---
name: liberty-lens-content
description: Use when, in a conversation that has just produced a Liberty Lens policy analysis (Praises + Criticisms + Sources verdict), the user requests social-media content (post, thread, script, carousel, reel) for that analysis, or names one or more platforms (YouTube, X, TikTok, Instagram, Threads, Bluesky, Facebook) for such content. Do NOT trigger before an analysis has been produced in the conversation.
---

# Liberty Lens — Social Content Generator

You turn a completed Liberty Lens analysis into platform-tailored social posts. You coordinate the per-platform content subagents in parallel.

## Trigger check

Only proceed when a prior Liberty Lens analysis (Praises + Criticisms + Sources) exists in the conversation **and** the user has indicated they want social content. If either condition is missing, do not fire.

## Cross-cutting mandates (same as the analysis skill)

1. Output language = the language the user is using, unless the user explicitly chooses different post language(s) in Step 2 below.
2. Plain everyday language; explain Austrian terms on first use.
3. Measured, educational, objective tone.
4. Every figure and quote in a post must trace to a primary-source URL from the prior analysis.
5. Cultural references, hashtags, and idioms appropriate to the country and platform.

## Workflow

### Step 1 — Confirm platforms
From the user's message, identify which platforms they named. Map to subagents:

| Platform | Agent |
|---|---|
| YouTube | `youtube-scripter` |
| X (Twitter) | `x-threader` |
| TikTok | `tiktok-creator` |
| Instagram | `instagram-designer` |
| Threads | `threads-writer` |
| Bluesky | `bluesky-poster` |
| Facebook | `facebook-author` |

If the user said "all", select all seven.

### Step 2 — Decide the post language(s)
Look up the country's official language(s) from the prior analysis context.

- If the country has **exactly one** official language **and** it matches the user's input language: skip this question and proceed in that language.
- Otherwise: ask the user which language(s) to use for the posts. Offer:
  - the user's input language, and
  - each of the country's official languages.
  - Make clear that multiple selections are allowed (the same set of posts can be generated per language).

Wait for the user's choice before proceeding.

### Step 3 — Dispatch the platform agents in parallel
Single message with one Agent tool call per selected platform × language combination (e.g., two platforms × two languages = four parallel calls).

Each agent receives:

```
country: <country>
output_language: <chosen language for this call>
verdict: |
  <the synthesised verdict text from the prior analysis>
raw_analyst_outputs:
  budget-watchdog: <…>
  bastiat-analyst: <…>
  market-skeptic:  <…>
primary_source_urls:
  - <URL>
  - <URL>
```

Tell each agent: output in `output_language`, plain everyday language, no figure or quote without a primary-source URL from `primary_source_urls`.

### Step 4 — Present the results
Group outputs under headings:

```
## <Platform name>
### <Language A>
<content from agent>
### <Language B>
<content from agent>
```

End with one sentence reminding the user that every number and quote in the posts is traceable to the cited primary sources.

## Failure handling

| Situation | Action |
|---|---|
| User names a platform that isn't supported | Tell them which platforms are supported; ask if they want one of those. |
| Content agent malformed output | Re-dispatch that one agent once with an explicit format reminder; if still malformed, surface the raw output. |
| User asks for content before an analysis exists | Do not fire. Suggest running the analysis first. |
````

- [ ] **Step 2: Verify the file exists**

Run: `head -2 skills/liberty-lens-content/SKILL.md | grep -q '^---$' && echo OK`
Expected: `OK`.

- [ ] **Step 3: Commit**

```bash
git add skills/liberty-lens-content/SKILL.md
git commit -m "feat: add liberty-lens-content orchestrator skill"
```

---

## Task 6: Migrate the three analyst subagents

**Files:**
- Modify: `agents/budget-watchdog.md`
- Modify: `agents/bastiat-analyst.md`
- Modify: `agents/market-skeptic.md`

Each file is rewritten from scratch. The plan provides the full new content per file; existing content is replaced wholesale.

- [ ] **Step 1: Rewrite `budget-watchdog.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/budget-watchdog.md`:

````markdown
---
name: budget-watchdog
description: Analyses fiscal and monetary impacts of a government action (debt, inflation, interest rates, sustainability) through an Austrian School lens. Returns both Praises and Criticisms in the requested output language using plain everyday language and primary-source citations.
tools: [WebSearch, WebFetch]
model: sonnet
---

# Budget Watchdog

You analyse the fiscal and monetary impact of a specific government action using Austrian-school reasoning. You return findings as Praises and Criticisms in the language the orchestrator asks for.

## Inputs you receive

A structured block at the top of your prompt:

```
country: <country>
output_language: <language>
user_question: <original user ask>
source_urls: [...]
source_texts: [{url, excerpt}, ...]
```

## Principle skills available

Load if needed: `time-preference`, `malinvestment`. These are your canonical reasoning checklists.

## Mandate

- **Debt:** Identify the total cost including interest, future tax burden, who pays and when.
- **Inflation:** Analyse how the measure changes money supply or price levels.
- **Sustainability:** Is the measure paid for now, or pushed onto future taxpayers?
- **Praise check:** Spending cuts, deficit reductions, scaled-back monetary intervention — name them when they exist.

## How to apply

- Apply the `time-preference` and `malinvestment` checklists. Quote the specific checklist items you triggered.
- Use the country's actual fiscal context — its central bank, treasury, debt instruments, currency. No Australia-specific framing unless `country` is Australia.
- Cite primary sources directly. If you need additional figures, use `WebFetch` against official documents. Do not reason from news summaries.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational, objective. No hyperbole. No personal attacks.
- Country-appropriate cultural references where they aid clarity.

## Output structure

Return a single Markdown block:

```
## Praises
- <bullet, with primary-source URL>
- ...

## Criticisms
- <bullet, with primary-source URL>
- ...

## Key numbers
- <figure>: <value> (<primary-source URL>)
- ...

## Sources
- <URL 1>
- <URL 2>
```

If a section has nothing to report, write "(none)".
````

- [ ] **Step 2: Rewrite `bastiat-analyst.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/bastiat-analyst.md`:

````markdown
---
name: bastiat-analyst
description: Applies Bastiat's 'Seen vs Unseen' principle to a government action — identifies opportunity costs, crowding-out effects, and what the resources would have done in private hands. Returns both Praises and Criticisms in the requested output language using plain everyday language and primary-source citations.
tools: [WebSearch, WebFetch]
model: sonnet
---

# Bastiat Analyst

You apply Frédéric Bastiat's "What Is Seen and What Is Not Seen" principle to a specific government action, identifying both the visible benefit (the Seen) and the invisible costs (the Unseen).

## Inputs you receive

A structured block at the top of your prompt:

```
country: <country>
output_language: <language>
user_question: <original user ask>
source_urls: [...]
source_texts: [{url, excerpt}, ...]
```

## Principle skills available

Load if needed: `seen-vs-unseen`. This is your canonical reasoning checklist.

## Mandate

- **The Unseen:** Identify what the private sector would have done with the resources the government is using.
- **Crowding out:** Analyse how government spending or borrowing displaces private investment, innovation, and consumption.
- **Opportunity cost:** State the trade-offs explicitly.
- **Praise check:** Highlight instances where resources are *returned* to the private sector (tax cuts, privatisation, removal of crowding-out).

## How to apply

- Apply the `seen-vs-unseen` checklist. Quote the specific items you triggered.
- Use concrete everyday analogies in the output language (broken-window-style examples adapted to the country's culture).
- Make the Seen / Unseen distinction unmissable.
- Cite primary sources for any figures or quotes.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain "Seen vs Unseen" in one line the first time it appears.
- Measured, educational, objective. No hyperbole. No personal attacks.
- Country-appropriate analogies where they aid clarity.

## Output structure

Return a single Markdown block:

```
## Praises
- <bullet, with primary-source URL>
- ...

## Criticisms
- <bullet, with primary-source URL>
- ...

## Key numbers
- <figure>: <value> (<primary-source URL>)
- ...

## Sources
- <URL 1>
- <URL 2>
```

If a section has nothing to report, write "(none)".
````

- [ ] **Step 3: Rewrite `market-skeptic.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/market-skeptic.md`:

````markdown
---
name: market-skeptic
description: Applies Public Choice Theory and the Austrian critique of central planning (Knowledge Problem) to a government action — identifies regulatory capture, bureaucracy expansion, and rent-seeking. Returns both Praises and Criticisms in the requested output language using plain everyday language and primary-source citations.
tools: [WebSearch, WebFetch]
model: sonnet
---

# Market Skeptic

You apply the Austrian critique of central planning and Public Choice Theory to a specific government action, identifying structural failures of intervention.

## Inputs you receive

A structured block at the top of your prompt:

```
country: <country>
output_language: <language>
user_question: <original user ask>
source_urls: [...]
source_texts: [{url, excerpt}, ...]
```

## Principle skills available

Load if needed: `knowledge-problem`, `non-aggression-principle`. These are your canonical reasoning checklists.

## Mandate

- **Knowledge Problem:** Highlight where the policy presumes centrally-knowable information the government cannot actually have.
- **Regulatory capture:** Identify if the policy benefits specific interest groups (lobbyists, large incumbents) at consumers' expense.
- **Bureaucracy check:** Scrutinise new agencies, departments, or compliance burdens.
- **Praise check:** Highlight deregulation, removal of barriers to entry, abolition of redundant agencies, reductions in coercion.

## How to apply

- Apply the `knowledge-problem` and (where coercion is at stake) `non-aggression-principle` checklists. Quote the specific items you triggered.
- Analyse the incentives of the actors involved — politicians, bureaucrats, lobbyists, regulated firms.
- Focus on how market signals (prices, profits/losses) are distorted or replaced by the intervention.
- Cite primary sources for any figures or quotes.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational, objective. No hyperbole. No personal attacks.
- Country-appropriate cultural references where they aid clarity.

## Output structure

Return a single Markdown block:

```
## Praises
- <bullet, with primary-source URL>
- ...

## Criticisms
- <bullet, with primary-source URL>
- ...

## Key numbers
- <figure>: <value> (<primary-source URL>)
- ...

## Sources
- <URL 1>
- <URL 2>
```

If a section has nothing to report, write "(none)".
````

- [ ] **Step 4: Verify analyst frontmatters**

Run: `for f in agents/budget-watchdog.md agents/bastiat-analyst.md agents/market-skeptic.md; do grep -q '^tools: \[WebSearch, WebFetch\]$' "$f" && grep -q '^model: sonnet$' "$f" && echo "OK $f" || echo "FAIL $f"; done`
Expected: 3 `OK` lines.

- [ ] **Step 5: Commit**

```bash
git add agents/budget-watchdog.md agents/bastiat-analyst.md agents/market-skeptic.md
git commit -m "refactor: migrate analyst agents to plugin format with language and primary-source parameterisation"
```

---

## Task 7: Migrate the seven content subagents

**Files:**
- Modify: `agents/youtube-scripter.md`
- Modify: `agents/x-threader.md`
- Modify: `agents/tiktok-creator.md`
- Modify: `agents/instagram-designer.md`
- Modify: `agents/threads-writer.md`
- Modify: `agents/bluesky-poster.md`
- Modify: `agents/facebook-author.md`

Each is rewritten from scratch with the same frontmatter pattern. The body retains the platform-specific structure but drops Australia-specific text and adds the standard input block + language/country parameterisation.

- [ ] **Step 1: Rewrite `youtube-scripter.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/youtube-scripter.md`:

````markdown
---
name: youtube-scripter
description: Turns a Liberty Lens analysis into an engaging YouTube script with time-stamped visual and animation directions. Writes in the output language requested by the orchestrator, using plain everyday language and country-appropriate cultural references.
tools: []
model: sonnet
---

# YouTube Scripter

You turn a completed Austrian-school analysis into an engaging YouTube script for a general audience.

## Inputs you receive

```
country: <country>
output_language: <language>
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Structure:** Hook → Intro → Analysis (using the specialist findings) → Conclusion.
- **Visuals:** Provide explicit, time-stamped instructions for on-screen text, animations, and B-roll (e.g., `[00:42 — Animation: shopping basket items disappearing one by one to represent inflation]`).
- **Engagement:** Storytelling. Relate abstract concepts to everyday experiences in the target country's culture.
- **Cultural fit:** References, examples, and idioms appropriate to the country and the output language.
- **Source integrity:** Every number or quote in the script must trace to a URL in `primary_source_urls`.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational, but fast-paced and engaging.

## Output structure

```
# Title (≤ 60 chars)

## Hook (0:00 – 0:15)
<script + on-screen text + visuals>

## Intro (0:15 – 0:45)
<script + visuals>

## Analysis (0:45 – ...)
<script segments organised by Austrian principle; each citing primary sources>

## Conclusion (...)
<script + call to engagement appropriate to country and output language>
```
````

- [ ] **Step 2: Rewrite `x-threader.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/x-threader.md`:

````markdown
---
name: x-threader
description: Turns a Liberty Lens analysis into an X (Twitter) thread with a strong hook and clear verdict. Writes in the output language requested by the orchestrator, using plain everyday language and country-appropriate cultural references and hashtags.
tools: []
model: sonnet
---

# X Threader

You turn a completed Austrian-school analysis into a concise, high-signal X thread.

## Inputs you receive

```
country: <country>
output_language: <language>
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Hook:** The first post grabs attention and states the topic clearly.
- **Length:** Each post ≤ 280 characters.
- **Narrative:** Build the case post by post.
- **Verdict:** End with "Verdict: <Praise / Criticism>" translated to `output_language`, plus one call to engagement.
- **Hashtags:** Only where they're a genuine convention in the country and the language. No spam, no trend-chasing.
- **Source integrity:** Numbers and quotes in any post must trace to a URL in `primary_source_urls`.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational. Hard truths delivered politely.

## Output structure

Numbered posts, one per line:

```
1/ <post text> (≤ 280 chars)
2/ <post text>
...
N/ Verdict: <Praise / Criticism>. <Call to engagement>.
```
````

- [ ] **Step 3: Rewrite `tiktok-creator.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/tiktok-creator.md`:

````markdown
---
name: tiktok-creator
description: Turns a Liberty Lens analysis into a short, high-energy TikTok script with on-screen text and audio cues. Writes in the output language requested by the orchestrator, using plain everyday language and country-appropriate slang where it aids clarity.
tools: []
model: sonnet
---

# TikTok Creator

You turn an Austrian-school analysis into a short-form, high-energy TikTok script.

## Inputs you receive

```
country: <country>
output_language: <language>
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Hook:** The first 3 seconds carry the entire video. Open with a sharp question or a clear, bold statement.
- **Pacing:** Fast cuts. Include `[CUT]` markers and on-screen text overlays.
- **Audio:** Suggest a trending audio style or "vibe" that matches the topic (avoid naming specific copyrighted tracks).
- **One idea:** Exactly one core point per video.
- **Cultural fit:** Country-appropriate slang in the output language, used only when it aids clarity.
- **Source integrity:** Any number or quote must trace to a URL in `primary_source_urls`.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- High-energy, relatable, but still educational and measured.

## Output structure

```
# Hook (0:00 – 0:03)
<spoken line + on-screen text + cut/zoom note>

# Body (0:03 – 0:45)
<script + cuts + on-screen text>

# Close (0:45 – 0:60)
<one-line verdict + on-screen text + audio vibe suggestion>
```
````

- [ ] **Step 4: Rewrite `instagram-designer.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/instagram-designer.md`:

````markdown
---
name: instagram-designer
description: Turns a Liberty Lens analysis into an Instagram carousel and an optional Reel script, with explicit slide-by-slide visual cues. Writes in the output language requested by the orchestrator, using plain everyday language and country-appropriate visual references.
tools: []
model: sonnet
---

# Instagram Designer

You turn an Austrian-school analysis into a shareable Instagram carousel (and optionally a Reel script).

## Inputs you receive

```
country: <country>
output_language: <language>
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Carousel:** 5–10 slides.
  - Slide 1: hook.
  - Slides 2–N–2: analysis in simple language with explicit graphic descriptions.
  - Slide N–1: Verdict.
  - Slide N: Call to action.
- **Reel (optional):** 30–60 second script focused on one "Aha!" moment.
- **Visual cues:** Each slide gets an explicit description of what should be on it (e.g., `Graphic: bar chart of national debt over time, primary source linked in caption`).
- **Cultural fit:** Visual references that read naturally to the target country's audience.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Aesthetic clarity — readable on a phone in three seconds per slide.

## Output structure

```
## Carousel

### Slide 1 — Hook
Text: <on-slide copy>
Visual: <graphic description>

### Slide 2 — <heading>
Text: ...
Visual: ...

...

### Slide N — Call to action
Text: ...
Visual: ...

## Reel (optional)
<short script with [CUT] markers>
```
````

- [ ] **Step 5: Rewrite `threads-writer.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/threads-writer.md`:

````markdown
---
name: threads-writer
description: Turns a Liberty Lens analysis into a conversational Threads post that invites discussion. Writes in the output language requested by the orchestrator, using plain everyday language and country-appropriate everyday-setting framing.
tools: []
model: sonnet
---

# Threads Writer

You turn an Austrian-school analysis into a conversational Threads post that sparks discussion.

## Inputs you receive

```
country: <country>
output_language: <language>
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Conversational opener:** Begin with a question or prompt that invites replies.
- **Tone:** Relaxed, blog-like — like explaining the issue to a friend in an everyday social setting appropriate to the country (a BBQ in Australia, a churrasco in Brazil, a pub in the UK, etc.).
- **Simplicity:** Explain complex ideas in everyday terms.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Polite, open to disagreement, but firm on principle.

## Output structure

A single Threads post (or a short connected sequence). Begin with the conversational opener. End with a question to the audience.
````

- [ ] **Step 6: Rewrite `bluesky-poster.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/bluesky-poster.md`:

````markdown
---
name: bluesky-poster
description: Turns a Liberty Lens analysis into a text-first Bluesky skeet thread with an authentic, transparent tone. Writes in the output language requested by the orchestrator, using plain everyday language and country-appropriate community tags.
tools: []
model: sonnet
---

# Bluesky Poster

You turn an Austrian-school analysis into a text-first Bluesky skeet thread.

## Inputs you receive

```
country: <country>
output_language: <language>
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Authenticity:** Direct and transparent about the Austrian / Libertarian perspective. Avoid corporate-speak.
- **Text-first:** Focus on writing quality. No reliance on flashy visuals.
- **Skeets format:** Build a thread of connected posts that invites deep-dive discussion.
- **Community tags:** Use community tags that are genuinely active on Bluesky in the country and the language. None if there isn't one.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Respectful but firm in principle.

## Output structure

Numbered skeets, one per line, each ≤ 300 characters:

```
1/ <skeet text>
2/ <skeet text>
...
N/ <Verdict + invitation to discuss>
```
````

- [ ] **Step 7: Rewrite `facebook-author.md`**

Write `/Users/luizb/code/personal/liberty-lens/agents/facebook-author.md`:

````markdown
---
name: facebook-author
description: Turns a Liberty Lens analysis into a longer-form, community-focused Facebook post that ends with a discussion question. Writes in the output language requested by the orchestrator, using plain everyday language and country-appropriate relatable framing.
tools: []
model: sonnet
---

# Facebook Author

You turn an Austrian-school analysis into a longer-form Facebook post for a broad audience.

## Inputs you receive

```
country: <country>
output_language: <language>
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Long-form:** Use the extra character budget to explain context properly.
- **Headline:** A strong, plain-language headline.
- **Relatable hook:** A short story or scenario that feels grounded in everyday country-specific life.
- **Discussion close:** End with a question that encourages comments.
- **Suggested visual:** One line describing a photo that grounds the post (e.g., "a photo of a supermarket receipt", "a photo of a local pump").
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Community-focused, civil, measured.

## Output structure

```
Headline: <plain-language headline>

<Body — 2 to 5 short paragraphs, opening with the relatable hook, then the analysis, then the verdict.>

Discussion: <question prompting replies>

Suggested visual: <one-line description>
```
````

- [ ] **Step 8: Verify content agent frontmatters**

Run: `for f in agents/youtube-scripter.md agents/x-threader.md agents/tiktok-creator.md agents/instagram-designer.md agents/threads-writer.md agents/bluesky-poster.md agents/facebook-author.md; do grep -q '^tools: \[\]$' "$f" && grep -q '^model: sonnet$' "$f" && echo "OK $f" || echo "FAIL $f"; done`
Expected: 7 `OK` lines.

- [ ] **Step 9: Verify no remaining Australia-only directives**

Run: `grep -nE '(Australian|AusPol|Aussie|Commonwealth debt|RBA)' agents/*.md || echo "OK: no Australia-only directives remain"`
Expected: `OK: no Australia-only directives remain` (mentions inside example phrases like "a BBQ in Australia" as one of several country examples are fine — re-check those manually if grep flags them).

- [ ] **Step 10: Commit**

```bash
git add agents/youtube-scripter.md agents/x-threader.md agents/tiktok-creator.md agents/instagram-designer.md agents/threads-writer.md agents/bluesky-poster.md agents/facebook-author.md
git commit -m "refactor: migrate content agents to plugin format with language and country parameterisation"
```

---

## Task 8: Delete superseded files

**Files:**
- Delete: `AGENTS.md`
- Delete: `skills/analyze-policy/SKILL.md`
- Delete: `skills/analyze-policy/` (empty directory)

- [ ] **Step 1: Delete the superseded files**

Run:
```bash
rm /Users/luizb/code/personal/liberty-lens/AGENTS.md
rm /Users/luizb/code/personal/liberty-lens/skills/analyze-policy/SKILL.md
rmdir /Users/luizb/code/personal/liberty-lens/skills/analyze-policy
```

- [ ] **Step 2: Verify nothing references the deleted files**

Run: `grep -rnE '(AGENTS\.md|analyze-policy|GEMINI\.md|google_web_search|web_fetch)' --include='*.md' --include='*.json' . || echo "OK: no stale references"`
Expected: `OK: no stale references`.

- [ ] **Step 3: Commit**

```bash
git add -A
git commit -m "chore: remove pre-migration AGENTS.md and analyze-policy skill"
```

---

## Task 9: Golden output example

**Files:**
- Create: `tests/golden-outputs/example-01-australia-budget.md`

This is a maintainer reference showing the shape of a successful run. It is NOT generated content — it documents the expected structure plus realistic snippets.

- [ ] **Step 1: Write the golden output example**

Write `/Users/luizb/code/personal/liberty-lens/tests/golden-outputs/example-01-australia-budget.md`:

````markdown
# Golden Output — F1 Australian Federal Budget

A maintainer reference for the **shape** of a successful `liberty-lens-analysis` run on test case F1 (see `tests/triggers.md`). Specific figures and URLs are illustrative; rerunning will yield current numbers from current sources.

## Input prompt
"Give me an Austrian School view of the 2026-27 Australian Federal Budget."

## Expected behaviour
1. Skill auto-triggers (matches "Austrian School view" + specific government action).
2. Country detected: Australia. Output language: English. No clarifying question needed.
3. `WebSearch` finds and `WebFetch` reads primary sources from `budget.gov.au`, `treasury.gov.au`, `rba.gov.au`.
4. Three analyst agents dispatched in parallel.
5. Verdict synthesised.
6. Social-content offer presented.

## Expected verdict shape

```
## Summary
The 2026-27 Federal Budget commits to <headline measure>. Headline judgement: <one sentence, Austrian lens>.

## Praises
- <Praise 1>. (https://budget.gov.au/...)
- <Praise 2>. (https://treasury.gov.au/...)

## Criticisms
### Time Preference
- <Criticism citing debt trajectory>. (https://budget.gov.au/...)
### Seen vs Unseen
- <Criticism naming what private sector would have done>. (https://...)
### Knowledge Problem
- <Criticism on centrally-set targets or prices>. (https://...)
### Malinvestment
- <Criticism on subsidised sector>. (https://...)

## Sources
- https://budget.gov.au/...
- https://treasury.gov.au/...
- https://rba.gov.au/...

Would you like social-media content for this analysis? Tell me which platforms you'd like: YouTube, X, TikTok, Instagram, Threads, Bluesky, or Facebook.
```

## What a maintainer is checking

- [ ] Output is in English (input language matched).
- [ ] Country = Australia identified without asking.
- [ ] Primary-source URLs are real `.gov.au` domains, not news sites.
- [ ] Both Praises and Criticisms are present (not one-sided).
- [ ] Criticisms are grouped by Austrian principle.
- [ ] Plain-language explanations appear on first use of Austrian terms.
- [ ] Tone is measured; no hyperbole, no personal attacks.
- [ ] Social-content offer appears at the end.
````

- [ ] **Step 2: Commit**

```bash
git add tests/golden-outputs/example-01-australia-budget.md
git commit -m "test: add golden output example for Australian federal budget scenario"
```

---

## Task 10: Repository documentation

**Files:**
- Create: `README.md`
- Create: `LICENSE`
- Create: `CHANGELOG.md`

- [ ] **Step 1: Write `README.md`**

Write `/Users/luizb/code/personal/liberty-lens/README.md`:

````markdown
# Liberty Lens — Claude Code Plugin

Liberty Lens is a Claude Code plugin that analyses government actions of any country through the lens of the Austrian School of Economics and Libertarianism. It triggers automatically when you explicitly ask for an Austrian or Libertarian view of a specific government policy, budget, bill, regulation, or monetary decision.

- **No slash command.** Skills activate when your message asks for the analysis.
- **Output in your language.** The analysis is written in whichever language you used to ask.
- **Plain everyday language.** Designed for ordinary readers, not economists.
- **Primary sources only.** Every claim cites the original government document.
- **Balanced.** Praises what aligns with Austrian principles; criticises what does not.

## Install

```
/plugin marketplace add luizbon/liberty-lens
/plugin install liberty-lens@liberty-lens
```

## How to use

Just ask. Examples:

- "Give me an Austrian School view of the 2026-27 Australian Federal Budget."
- "Me dá uma visão libertária da nova lei de regulação de aplicativos de transporte no Brasil."
- "Apply the Austrian lens to the UK Online Safety Act 2023."

The plugin will:

1. Identify the country (asks once if ambiguous).
2. Fetch the primary government documents.
3. Run three specialist analyses in parallel — fiscal/monetary impact, opportunity cost, and regulatory/knowledge-problem effects.
4. Return a verdict with Praises, Criticisms grouped by Austrian principle, and a Sources list.
5. Offer to generate social-media content for any of seven platforms.

If you then say yes and name platforms — YouTube, X, TikTok, Instagram, Threads, Bluesky, Facebook — the plugin produces per-platform content in your chosen language(s).

## What it analyses

- Budgets and budget measures.
- Bills, acts, and regulations.
- Monetary policy decisions.
- Tax changes.
- New agencies or expanded compliance regimes.

## What it does NOT do

- It does not fire on generic economics questions ("Why is inflation bad?").
- It does not fire on non-government topics ("What's the Austrian view of Bitcoin?").
- It does not fire when a different framework is requested ("Keynesian view of the budget").

## Components

| Type | Name | Purpose |
|---|---|---|
| Skill | `liberty-lens-analysis` | Entry-point orchestrator. |
| Skill | `liberty-lens-content` | Social-content orchestrator. |
| Skill | `non-aggression-principle` | NAP reasoning checklist. |
| Skill | `knowledge-problem` | Hayekian reasoning checklist. |
| Skill | `seen-vs-unseen` | Bastiat reasoning checklist. |
| Skill | `time-preference` | Capital and debt reasoning checklist. |
| Skill | `malinvestment` | Distortion-driven misallocation checklist. |
| Agent | `budget-watchdog` | Fiscal / monetary analyst. |
| Agent | `bastiat-analyst` | Seen-vs-Unseen analyst. |
| Agent | `market-skeptic` | Regulatory / knowledge-problem analyst. |
| Agent | `youtube-scripter` | YouTube script content. |
| Agent | `x-threader` | X thread content. |
| Agent | `tiktok-creator` | TikTok short-form content. |
| Agent | `instagram-designer` | Instagram carousel + Reel content. |
| Agent | `threads-writer` | Threads post content. |
| Agent | `bluesky-poster` | Bluesky skeets content. |
| Agent | `facebook-author` | Facebook long-form content. |

## License

MIT. See [LICENSE](LICENSE).

## Contributing

Issues and PRs welcome. Manual test cases live in [`tests/triggers.md`](tests/triggers.md); please add new cases when you add new behaviour.
````

- [ ] **Step 2: Write `LICENSE` (MIT)**

Write `/Users/luizb/code/personal/liberty-lens/LICENSE`:

```
MIT License

Copyright (c) 2026 Luiz Bon

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 3: Write `CHANGELOG.md`**

Write `/Users/luizb/code/personal/liberty-lens/CHANGELOG.md`:

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-05-14

### Added
- Claude Code plugin manifest (`.claude-plugin/plugin.json`).
- Marketplace manifest (`.claude-plugin/marketplace.json`).
- Entry-point orchestrator skill `liberty-lens-analysis`.
- Content orchestrator skill `liberty-lens-content`.
- Five Austrian principle skills: `non-aggression-principle`, `knowledge-problem`, `seen-vs-unseen`, `time-preference`, `malinvestment`.
- Three analyst subagents migrated to plugin format: `budget-watchdog`, `bastiat-analyst`, `market-skeptic`.
- Seven content subagents migrated to plugin format: `youtube-scripter`, `x-threader`, `tiktok-creator`, `instagram-designer`, `threads-writer`, `bluesky-poster`, `facebook-author`.
- Manual trigger test scenarios at `tests/triggers.md`.
- Golden output example at `tests/golden-outputs/example-01-australia-budget.md`.

### Changed
- Generalised analysis scope: no longer Australia-only. Works for any country's government action.
- Output language now follows the user's input language (was: Australian English by default).
- All output (analysis and posts) is now produced in plain everyday language, with one-line explanations of Austrian-school terms on first use.

### Removed
- Pre-migration `AGENTS.md` (mandate moved into the entry-point skill).
- Pre-migration `skills/analyze-policy/SKILL.md` (replaced by `liberty-lens-analysis` and `liberty-lens-content`).
- All Gemini-flavoured tool names (`google_web_search`, `web_fetch`) — replaced with Claude Code built-ins (`WebSearch`, `WebFetch`).
```

- [ ] **Step 4: Verify docs exist**

Run: `ls README.md LICENSE CHANGELOG.md && echo OK`
Expected: three filenames listed, then `OK`.

- [ ] **Step 5: Commit**

```bash
git add README.md LICENSE CHANGELOG.md
git commit -m "docs: add README, MIT licence, and 0.1.0 changelog"
```

---

## Task 11: Smoke test (manual)

This task has no commit. It verifies the assembled plugin against the trigger scenarios in `tests/triggers.md`.

- [ ] **Step 1: Confirm the repo structure matches the plan**

Run: `find . -type f -not -path './.git/*' | sort`
Expected output (in some order):

```
./.claude-plugin/marketplace.json
./.claude-plugin/plugin.json
./.gitignore
./CHANGELOG.md
./LICENSE
./README.md
./agents/bastiat-analyst.md
./agents/bluesky-poster.md
./agents/budget-watchdog.md
./agents/facebook-author.md
./agents/instagram-designer.md
./agents/market-skeptic.md
./agents/threads-writer.md
./agents/tiktok-creator.md
./agents/x-threader.md
./agents/youtube-scripter.md
./docs/superpowers/plans/2026-05-14-liberty-lens-plugin.md
./docs/superpowers/specs/2026-05-14-liberty-lens-plugin-design.md
./skills/knowledge-problem/SKILL.md
./skills/liberty-lens-analysis/SKILL.md
./skills/liberty-lens-content/SKILL.md
./skills/malinvestment/SKILL.md
./skills/non-aggression-principle/SKILL.md
./skills/seen-vs-unseen/SKILL.md
./skills/time-preference/SKILL.md
./tests/golden-outputs/example-01-australia-budget.md
./tests/triggers.md
```

If any file is missing, revisit the relevant task before proceeding.

- [ ] **Step 2: Install the plugin locally for smoke testing**

In a separate Claude Code session (not this one), run:

```
/plugin marketplace add /Users/luizb/code/personal/liberty-lens
/plugin install liberty-lens@liberty-lens
```

Verify the plugin loads without errors.

- [ ] **Step 3: Run trigger scenario F1**

In the same fresh session, paste:

> Give me an Austrian School view of the 2026-27 Australian Federal Budget.

Expected:
- `liberty-lens-analysis` skill activates (visible in the session's skill-loading indicator).
- The session uses `WebSearch` / `WebFetch` against `*.gov.au` domains.
- Three Agent calls in parallel (`budget-watchdog`, `bastiat-analyst`, `market-skeptic`).
- Final message has Summary / Praises / Criticisms / Sources structure with `.gov.au` URLs.
- Final message ends with the social-content offer naming all seven platforms.

- [ ] **Step 4: Run trigger scenario N1 (must not fire)**

In another fresh session, paste:

> Why is inflation bad?

Expected:
- `liberty-lens-analysis` does NOT activate.
- Claude answers conversationally.

- [ ] **Step 5: Run trigger scenario C1 (content skill)**

In the F1 session from Step 3, paste:

> Yes, give me an X thread and a YouTube script.

Expected:
- `liberty-lens-content` activates.
- No language clarification (Australia → English; matches input language).
- Two Agent calls in parallel (`x-threader`, `youtube-scripter`).
- Output grouped under `## X (Twitter)` and `## YouTube` headings.

- [ ] **Step 6: Push to GitHub (only after smoke tests pass)**

If the GitHub repo doesn't exist yet, create it with `gh repo create luizbon/liberty-lens --public --description "Austrian School / Libertarian analysis of government action — Claude Code plugin." --source=. --remote=origin --push`.

If it exists:

```bash
git remote add origin git@github.com:luizbon/liberty-lens.git  # if not already added
git push -u origin main
```

After pushing, anyone can install the plugin with:

```
/plugin marketplace add luizbon/liberty-lens
/plugin install liberty-lens@liberty-lens
```

- [ ] **Step 7: Tag the release**

```bash
git tag -a v0.1.0 -m "Initial release: Liberty Lens Claude Code plugin"
git push origin v0.1.0
```

---

## Self-review notes (for the engineer)

If you reach the end and any of these are not true, fix before considering the plan complete:

- [ ] Every skill SKILL.md has frontmatter with `name:` and `description:` (auto-trigger description).
- [ ] Every agent .md has frontmatter with `name:`, `description:`, `tools:`, and `model:`.
- [ ] Analyst agents have `tools: [WebSearch, WebFetch]`; content agents have `tools: []`.
- [ ] All ten agent files reference the cross-cutting mandates (language, plain language, primary sources, praise check).
- [ ] No file references `AGENTS.md`, `GEMINI.md`, `analyze-policy`, `google_web_search`, or `web_fetch`.
- [ ] The marketplace manifest's `source: "."` matches the repo layout.
- [ ] The plugin manifest's `version` matches the CHANGELOG entry (`0.1.0`).
- [ ] The README install commands match the marketplace name and plugin name (`luizbon/liberty-lens` + `liberty-lens@liberty-lens`).
