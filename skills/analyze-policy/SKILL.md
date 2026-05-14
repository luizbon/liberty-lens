# /analyze-policy

Autonomous research and analysis of Australian government actions (budgets, bills, policies) through an Austrian School lens.

## Usage

`/analyze-policy <query>`

Example: `/analyze-policy "2026-27 Federal Budget summary"`

## Workflow

1.  **Research:**
    - Use `google_web_search` and `web_fetch` to identify the official documents and key measures related to the `<query>`.
    - Extract a list of distinct policy items or budget measures.

2.  **Specialist Analysis:**
    - For each major item, invoke the following subagents in parallel to get their unique perspectives:
        - `@budget-watchdog`: Focus on debt and inflation.
        - `@bastiat-analyst`: Focus on opportunity cost (the "Unseen").
        - `@market-skeptic`: Focus on regulatory capture and the knowledge problem.
    - Ensure each subagent identifies both **Praises** and **Criticisms**.

3.  **Social Media Content Creation:**
    - Ask the user which social media platforms they want content for (YouTube, X, TikTok, Instagram, Threads, Bluesky, Facebook).
    - For each selected platform, invoke the corresponding subagent (`@youtube-scripter`, `@x-threader`, etc.) passing the combined specialist analyses.
    - Present the final scripts, threads, and visual guides to the user.

## Instructions

- You must strictly adhere to the Australian English and Educational/Measured tone mandates in `GEMINI.md`.
- Ensure all analyses are grounded in the Austrian School principles defined in `GEMINI.md`.
- When invoking subagents, provide them with the specific text or data extracted from the primary sources.
