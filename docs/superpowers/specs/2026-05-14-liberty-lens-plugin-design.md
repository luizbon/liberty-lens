# Liberty Lens — Claude Code Plugin Design

**Date:** 2026-05-14
**Status:** Approved (pending user review of this spec)
**Author:** Luiz Bon

## 1. Purpose

Package the existing Liberty Lens agent system as a shareable Claude Code plugin distributed via a GitHub-hosted marketplace. The plugin auto-activates (no slash command) when a user explicitly asks for an Austrian School or Libertarian view of a specific government action — budget, bill, regulation, agency, tax change, or monetary decision.

This is a packaging and adaptation effort. The core economic reasoning carries over from the current `analyze-policy` skill and the ten existing agent files. The plugin generalises beyond Australia: it works on any country's government actions and operates in the user's input language.

## 2. Scope

In scope:
- A single Claude Code plugin named `liberty-lens` published from this repo.
- A marketplace manifest at the same repo root so users can install with two commands.
- Seven skills, ten subagents, two manifests, and supporting docs.
- Adapting the existing 10 agent files to Claude Code conventions (tool names, frontmatter, language parameterisation).

Out of scope:
- Bundled MCP servers (the plugin uses Claude Code built-in `WebSearch` and `WebFetch` only).
- Automated test runners (no Claude Code plugin test framework yet — handwritten trigger cases only).
- A separate marketplace repo (one repo serves both roles for now).
- Additional commands beyond auto-triggering skills.

## 3. Decisions log (Q&A from brainstorming)

| # | Decision |
|---|----------|
| 1 | Goal: shareable plugin, superpowers-style (no slash commands, skills auto-trigger). |
| 2 | Trigger: explicit user ask for an Austrian / Libertarian view of a government action. |
| 3 | Skill structure: per-Austrian-principle skills + a separate content skill (heaviest superpowers style). |
| 4 | Both analyst subagents and content subagents retained for parallelism. |
| 5 | Single entry-point orchestrator skill drives the workflow. |
| 6 | Analysis ends by asking about social content; content skill fires only on confirmation + platform list. |
| 7 | Plugin name `liberty-lens`; single repo serves as both plugin source and marketplace. |
| 8 | Tools: built-in `WebSearch` + `WebFetch` only. No MCP dependency. |
| 9 | Output language follows the user's input language. Skill bodies stay in English. |
| 10 | Universal plain-language mandate: ordinary people understand it in their own language. |
| 11 | Primary-source rule: always work from original documents. Never reason from summaries. |

## 4. Repository layout

```
liberty-lens/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json
├── skills/
│   ├── liberty-lens-analysis/SKILL.md
│   ├── liberty-lens-content/SKILL.md
│   ├── non-aggression-principle/SKILL.md
│   ├── knowledge-problem/SKILL.md
│   ├── seen-vs-unseen/SKILL.md
│   ├── time-preference/SKILL.md
│   └── malinvestment/SKILL.md
├── agents/
│   ├── budget-watchdog.md
│   ├── bastiat-analyst.md
│   ├── market-skeptic.md
│   ├── youtube-scripter.md
│   ├── x-threader.md
│   ├── tiktok-creator.md
│   ├── instagram-designer.md
│   ├── threads-writer.md
│   ├── bluesky-poster.md
│   └── facebook-author.md
├── tests/
│   ├── triggers.md
│   └── golden-outputs/
├── docs/
│   └── superpowers/specs/2026-05-14-liberty-lens-plugin-design.md  ← this file
├── README.md
├── CHANGELOG.md
└── LICENSE
```

To be **deleted** during implementation:
- `AGENTS.md` (mandate migrates into the entry-point skill).
- `skills/analyze-policy/SKILL.md` (replaced by `skills/liberty-lens-analysis/SKILL.md`).

## 5. Manifests

### 5.1 `.claude-plugin/plugin.json`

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

### 5.2 `.claude-plugin/marketplace.json`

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

Install path for end users:

```
/plugin marketplace add luizbon/liberty-lens
/plugin install liberty-lens@liberty-lens
```

## 6. Cross-cutting mandates

These apply to every skill and every agent in the plugin. They are stated authoritatively in the entry-point skill (`liberty-lens-analysis/SKILL.md`) and restated as directives in each agent prompt and principle skill.

1. **Output language follows the user's input language.** Skill bodies are written in English (canonical instructions). Output to the user — analysis, verdict, social posts — is produced in whichever language the user has been using. The content skill asks separately about post language when fanning out.
2. **Plain everyday language.** Output is written so ordinary people without economics training understand it. Avoid jargon; explain unavoidable Austrian-school terms in one line the first time they appear. Cultural references and country-appropriate idioms are encouraged where they aid clarity.
3. **Measured, educational, objective tone.** No hyperbole. No personal attacks. Explain *why* by economic principle.
4. **Primary sources only.** Always locate and fetch the original document (legislation text, budget papers, treasury statements, central-bank releases, parliamentary transcripts). News articles and commentary may be used as pointers but never as the basis for reasoning. If a primary source cannot be located, state this and ask the user whether to proceed with caveats or stop.
5. **Praise the good as well as criticise the bad.** Every analyst agent must check for instances where a government action *aligns* with the Austrian principle it is applying (e.g., deregulation, tax cuts, spending reductions). One-sided analysis is a failure mode.

## 7. Skills

### 7.1 `liberty-lens-analysis` (entry-point orchestrator)

**Trigger description** (frontmatter `description`):

> Use when the user explicitly asks for an Austrian School or Libertarian view, critique, or analysis of a specific government action — a budget, bill, policy, regulation, agency, tax change, or monetary decision. Do NOT trigger on generic economics questions, on non-government topics, or when no specific action is named.

**Workflow**:

```
Step 0 — Trigger check
  Confirm the user asked for an Austrian or Libertarian view of a specific
  government action. If vague, do not fire.

Step 1 — Detect context
  • Identify the country whose government is being analysed. If ambiguous,
    ask the user once.
  • Determine output language = user's input language.
  • Remember the country's official language(s) for the later content step.

Step 2 — Locate primary sources
  • WebSearch to find official documents.
  • WebFetch the documents directly.
  • Extract discrete measures.
  • If primary sources cannot be located, tell the user and ask whether to
    proceed with caveats or stop. Default: stop.

Step 3 — Dispatch analyst agents in parallel
  Single message, three Agent calls in parallel:
    - budget-watchdog
    - bastiat-analyst
    - market-skeptic
  Each receives: { country, output_language, source_texts, source_urls,
                   user_question }.

Step 4 — Synthesise the verdict
  Output structure (in the output language, plain everyday language):
    Summary       (2–3 sentences)
    Praises       (bulleted, each with a primary-source citation)
    Criticisms    (bulleted, grouped by Austrian principle, each cited)
    Sources       (full list of primary-source URLs used)

Step 5 — Offer social content
  End message with the social-content offer, naming all seven platforms.
  Do not generate any content yet.
```

### 7.2 `liberty-lens-content` (content orchestrator)

**Trigger description**:

> Use when, in a conversation that has just produced a Liberty Lens policy analysis, the user requests social-media content (post, thread, script, carousel, reel) for that analysis, or names one or more platforms (YouTube, X, TikTok, Instagram, Threads, Bluesky, Facebook).

**Workflow**:

```
Step 1 — Confirm platforms
  Identify which platforms the user named. If "all", select all seven.

Step 2 — Ask language(s) for the posts
  Present options: the user's input language + the country's official
  language(s). If the country has exactly one official language AND it
  matches the user's input language, skip the question and proceed in
  that language. Otherwise ask the user to choose one or more.

Step 3 — Dispatch platform agents in parallel
  Single message with one Agent call per selected platform × language.
  Each agent receives: { country, output_language, verdict,
                         raw_analyst_outputs, primary_source_urls }.

Step 4 — Present
  Group outputs under clear platform headings, with sub-headings for
  language where multiple were generated.
```

### 7.3 Principle skills (five files)

Each principle skill is small (≈ 80–150 words) and structured identically:

- Frontmatter `description` follows the pattern: "Use when applying [principle] to evaluate a government policy, or when an analyst agent dispatched by Liberty Lens needs the canonical definition and reasoning checklist for [principle]."
- Body sections:
  - **Plain-English definition** (one paragraph).
  - **Key thinkers** (one line each — Mises, Hayek, Rothbard, Bastiat, etc., as appropriate).
  - **Reasoning checklist** (4–6 bullet questions the analyst applies).
  - **Praise check** (1–2 bullet conditions under which a government action *aligns* with this principle).
  - **Output guidance** (one sentence: "Express findings in plain everyday language in the output language passed by the orchestrator. Explain the principle's name on first use.").

The five principles:

| Skill | Owner agent | Core focus |
|---|---|---|
| `non-aggression-principle` | market-skeptic (primarily) | Moral framework against initiated force. |
| `knowledge-problem` | market-skeptic | Central planners cannot aggregate dispersed market information. |
| `seen-vs-unseen` | bastiat-analyst | Opportunity costs and unintended consequences. |
| `time-preference` | budget-watchdog | Capital accumulation, debt-fuelled consumption trade-offs. |
| `malinvestment` | budget-watchdog, market-skeptic | Government distortions (subsidies, artificial rates) misallocating resources. |

(Ownership above is which analyst agent loads which principle skill most often. Skills are independently triggerable — a user can ask about `knowledge-problem` alone without going through the entry-point skill.)

## 8. Subagents

### 8.1 Frontmatter convention (all 10 agents)

```yaml
---
name: <agent-name>
description: <one-line trigger description, includes 'in the output language asked for' and 'plain everyday language'>
tools: [<tool list>]   # Analyst agents: [WebSearch, WebFetch]. Content agents: [].
model: sonnet
---
```

### 8.2 Input parameters (passed in the prompt body, not frontmatter)

Every agent receives a structured input block at the top of its prompt:

```
{ country, output_language, source_texts, source_urls, user_question,
  verdict (content agents only), raw_analyst_outputs (content agents only) }
```

Agents are instructed to honour these explicitly: country drives cultural references, `output_language` is the strict output language, `source_*` is the only material the analyst may reason from.

### 8.3 Analyst agents (3)

| Agent | Mandate | Principle skills it loads |
|---|---|---|
| `budget-watchdog` | Debt, inflation, sustainability, scaled-back monetary intervention (praise). | `time-preference`, `malinvestment` |
| `bastiat-analyst` | Seen vs Unseen, crowding out, opportunity cost, privatisation (praise). | `seen-vs-unseen` |
| `market-skeptic` | Knowledge problem, regulatory capture, bureaucracy, deregulation (praise). | `knowledge-problem`, `non-aggression-principle` |

All three return: `Praises[]`, `Criticisms[]`, `Key numbers (cited)`, `Sources[]`.

### 8.4 Content agents (7)

All accept a verdict + raw analyst outputs and produce platform-appropriate content. Country drives cultural references; output language drives the post language. None of them perform research — they have no tools.

| Agent | Output |
|---|---|
| `youtube-scripter` | Script with Hook / Intro / Analysis / Conclusion + time-stamped visual cues. |
| `x-threader` | Numbered posts ≤ 280 chars, hook first, verdict last, country-appropriate hashtags. |
| `tiktok-creator` | Short script with 3-second hook, quick cuts, on-screen text, audio cue. |
| `instagram-designer` | Carousel (5–10 slides) + optional Reel script, with explicit visual cues. |
| `threads-writer` | Conversational, blog-like post in everyday language, country-appropriate setting. |
| `bluesky-poster` | Skeets thread, text-first, authentic tone, community tags where applicable. |
| `facebook-author` | Long-form post with relatable hook + closing discussion question. |

## 9. Error and edge handling

| Situation | Behaviour |
|---|---|
| Country ambiguous | Ask the user once. Do not guess. |
| Primary sources unfindable | Report it; default action is stop. User may override to proceed with caveats. |
| User asks in language X, requests content in language Y | Content posts in Y; verdict not retranslated unless user asks. |
| User declines social content | End gracefully. No further prompts. |
| Topic isn't a government action (e.g., Bitcoin, an academic question) | Skill must not fire. If it triggers by mistake, back out: "This is a non-government topic — Liberty Lens only fires on government actions." |
| Tools fail (WebSearch down, fetch error) | Report the specific failure; ask whether to retry, proceed without that source, or stop. |
| Analyst agent returns malformed output | Re-dispatch once with explicit format reminder; if still malformed, surface the raw output and continue with the other two analysts. |

## 10. Testing

No automated framework exists for Claude Code plugins yet. The plugin ships with handwritten reference cases for maintainers.

`tests/triggers.md` — 10 prompt scenarios:
- 5 that **must** fire the entry-point skill (varied countries, varied languages, varied government action types — budget, bill, regulation, agency, monetary policy).
- 5 that **must not** fire (generic economics question, non-government topic, ambiguous request, request for a non-Austrian framework, question about Austrian theory without a government action).

`tests/golden-outputs/` — 1–2 worked examples (input prompt + the shape of the expected verdict + an example primary source URL set). Used for regression sanity checks during refactors.

A maintainer runs the tests by manually pasting each prompt into a fresh Claude Code session with the plugin installed, then comparing behaviour against the expected outcome documented in `triggers.md`.

## 11. Migration and implementation order

Suggested implementation order (the implementation plan will refine this):

1. Create `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.
2. Write `skills/liberty-lens-analysis/SKILL.md` (entry-point with mandates).
3. Write the five principle skills.
4. Write `skills/liberty-lens-content/SKILL.md`.
5. Migrate the 10 existing agent files: update frontmatter (tools, model), strip Australia-specific text, add language/country parameterisation, add primary-source directive, add plain-language directive.
6. Delete `AGENTS.md` and `skills/analyze-policy/`.
7. Write `README.md` (install + example usage), `LICENSE` (MIT), `CHANGELOG.md`.
8. Write `tests/triggers.md` and at least one entry in `tests/golden-outputs/`.
9. Initial commit; push to `github.com/luizbon/liberty-lens`.
10. Smoke test: install the plugin in a fresh Claude Code session and run two scenarios from `triggers.md`.

## 12. Open follow-ups (post-v0.1)

Deferred deliberately:
- Cheaper model routing per agent (e.g., Haiku for low-stakes content agents).
- MCP integration documentation for power users who want Exa / Tavily research.
- Multi-language skill-body translations if community demand emerges.
- Additional Austrian-school skills (e.g., Cantillon effects, ABCT) if useful in practice.
- Hooks (e.g., a PreToolUse hook that enforces the primary-source rule programmatically rather than via prompt).
