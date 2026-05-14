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
