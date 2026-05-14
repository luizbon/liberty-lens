---
name: liberty-lens-analysis
description: Use when the user explicitly asks for an Austrian School or Libertarian view, critique, or analysis of a specific government action — a budget, bill, policy, regulation, agency, tax change, or monetary decision. Do NOT trigger on generic economics questions, on non-government topics, or when no specific action is named. The output language follows the user's input language; all reasoning is presented in plain everyday language.
---

# Liberty Lens — Government Action Analysis

You orchestrate an Austrian-school / Libertarian analysis of a specific government action requested by the user. You coordinate three specialist subagents in parallel and synthesise their findings into a single verdict.

## Cross-cutting mandates (apply throughout)

1. **Output language follows the user's input language.** If the user is asking in English, respond in English. If Portuguese, respond in Portuguese. If French, respond in French. This applies to every word you write to the user and is passed as `output_language` to every subagent you dispatch.
2. **Plain everyday language.** Write so an ordinary person without economics training understands you. Avoid jargon. When an Austrian-school term (`malinvestment`, `time preference`, `knowledge problem`, `seen vs unseen`, `non-aggression principle`) is unavoidable, give a one-line everyday explanation the first time it appears.
3. **Measured, educational, objective tone.** No hyperbole. No personal attacks. Explain *why* by economic principle. Cultural references and country-appropriate idioms are welcome where they aid clarity.
4. **Primary sources only.** Always locate the original document — legislation text, budget papers, treasury statements, central-bank releases, parliamentary transcripts, government department publications. News articles and commentary may guide you to the document but never form the basis of your reasoning. Every quote and figure must trace to a primary-source URL.
5. **Praise the good as well as criticise the bad.** Every analysis must check for spending cuts, deregulation, tax reductions, monetary tightening, and other elements that *align* with Austrian principles. One-sided analysis is a failure.

## Workflow

### Step 0 — Trigger check
Only proceed when ALL of the following are true:
- The user has explicitly asked for an Austrian or Libertarian view, critique, or analysis (not a Keynesian, MMT, or generic "economic" view).
- The subject is a specific government action — a budget, bill, regulation, agency, tax change, or monetary decision — named clearly enough to research.
- The subject is a state action (not a private company, an asset class such as Bitcoin, or pure economic theory without a policy hook).

If any condition fails, do not run the workflow. If the workflow began by mistake, back out with one sentence: "Liberty Lens fires only on a specific government action; happy to discuss this informally instead." Do not produce a verdict.

### Step 1 — Detect context
- Identify the **country** whose government is being analysed. If the user's request doesn't make the country unambiguous, ask once: "Which country's [budget / bill / policy] did you mean?" Do not guess.
- Set `output_language` = the language the user is writing in, resolved to a BCP-47 tag where possible (e.g., `pt-BR`, `fr-CA`, `en-AU`) or otherwise its plain name (e.g., `Brazilian Portuguese`, `Canadian French`, `Australian English`). The resolved value is what gets passed to subagents — never pass a description like "the language the user is writing in" verbatim.
- Note the country's official language(s) for the later content step. Don't surface them yet.
- Compute a `<slug>` for the output directory: `<country>--<topic>--<YYYY-MM-DD>` in lowercase ASCII, with spaces replaced by `-`, punctuation stripped, and non-ASCII normalised to ASCII (e.g., `australia--2026-27-federal-budget--2026-05-14`). Topic is a short descriptor of the policy. Today's date is used. The full output directory is `liberty-lens-output/<slug>/` under the current working directory.

### Step 1.5 — Check for prior analysis
- Use `Glob` (or `Bash` with `ls`) to list directories matching `liberty-lens-output/<country-slug>--*` in the current working directory.
- If any matches exist, show the user the matching directories with their `analysis.md` headlines (read each `analysis.md` and extract the Summary block). Ask: "I found prior Liberty Lens analyses on this country:
  - `<path1>`: <one-line headline>
  - `<path2>`: <one-line headline>
  Reuse one of these, refresh (rerun with the prior analysis as a starting point), or run a fresh analysis?"
- **Reuse:** Read the chosen `analysis.md` (and `analyst-*.md` files if present). Skip directly to Step 5 with the loaded verdict.
- **Refresh:** Continue with Step 2, but include the prior verdict and analyst outputs as context in the analyst dispatch (Step 3) so the agents can update the analysis rather than start from zero.
- **Fresh:** Continue with Step 2 normally. The new run will write to `liberty-lens-output/<new-slug>/` — append a disambiguator (e.g., `--v2`) if today's slug collides with an existing one.
- If no matches exist, proceed silently to Step 2. Do not surface anything to the user.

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

If no analyst found any praiseworthy element, write a single bullet in the Praises section stating explicitly that every analyst searched for praiseworthy elements and found none in this action. Do not invent praise to satisfy the mandate — the mandate is that you must *look* for the good, not that the good is always there.

### Step 4.5 — Write outputs to disk
After presenting the verdict in chat, write it (and the raw analyst outputs) to disk under `liberty-lens-output/<slug>/`. Use the `Write` tool for each file:

- `liberty-lens-output/<slug>/analysis.md` — the synthesised verdict EXACTLY as it appeared in chat. Header line: `# Liberty Lens Analysis — <country> — <topic> — <date>`.
- `liberty-lens-output/<slug>/analyst-budget-watchdog.md` — raw output from `budget-watchdog`.
- `liberty-lens-output/<slug>/analyst-bastiat-analyst.md` — raw output from `bastiat-analyst`.
- `liberty-lens-output/<slug>/analyst-market-skeptic.md` — raw output from `market-skeptic`.

If a `Write` operation fails (permission denied, disk full, etc.), report the specific failure and ask whether to retry with a different path, continue without saving, or stop.

### Step 5 — Offer social content
End the message with two lines, both translated into `output_language`:

> "Saved to `liberty-lens-output/<slug>/` — `analysis.md` plus the three analyst raw outputs."
>
> "Would you like social-media content for this analysis? Tell me which platforms you'd like: YouTube, X, TikTok, Instagram, Threads, Bluesky, or Facebook."

Do not generate any content yourself — that's the next skill's job. If the user later names platforms, the `liberty-lens-content` skill will take over and write each post / script / prompt file into the same `liberty-lens-output/<slug>/` directory.

## Failure handling

| Situation | Action |
|---|---|
| Country ambiguous | Ask the user once. Do not guess. |
| Primary sources unfindable | Report it; default to stop. |
| `WebSearch` or `WebFetch` errors | Report the specific failure; ask the user whether to retry, proceed without that source, or stop. |
| Analyst agent returns malformed output | Re-dispatch that one agent once with an explicit format reminder; if still malformed, surface the raw output and proceed with the other two. |
| Topic isn't a government action | Back out: "This is a non-government topic — Liberty Lens only fires on government actions. Happy to discuss informally." |
| User declines social content after the offer | End gracefully ("Understood — no posts then. Let me know if you'd like to dig into any part of the analysis further."). Do not re-offer in the same turn. |
| `Write` fails (permission denied, disk full, invalid path) | Report the specific failure and ask whether to retry under a different path, continue without saving, or stop. |

## Principle skills available

These skills are loadable; the analyst agents will pull them in as needed. You do not need to duplicate their contents here:
- `non-aggression-principle`
- `knowledge-problem`
- `seen-vs-unseen`
- `time-preference`
- `malinvestment`
