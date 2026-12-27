---
name: research-discovery
description: "Find research topics or application scenarios, investigate prior work and check novelty for target venues. Use for end-to-end ideation or comparing research proposals. Chain Paper Search, Idea Spark and Scoop Check with local hybrid retrieval and citation checks. Route literature-only requests to paper-search and a single prior-art check to scoop-check."
---

# Research Discovery

Compare research questions, their closest prior work and the remaining differences. Use English for research instructions and queries. Preserve paper titles and official wording. Write the report in Korean unless the user requests another language.

## Scope

Recover the field, target venues, year, track, constraints and existing proposals from context. Do not assume equipment or dataset access. Default to five distinct questions and the past five years plus essential earlier studies. Preserve the user's count and input order. Combine variants that make the same claim. Respect limits on external access and identify any stages that could not run.

## Workflow

Follow [the runbook](references/run.md) for files, commands, isolation and recovery. Announce the skills used and explain that each candidate needs a separate run.

1. **Paper Search.** Search the task, failure, mechanism, alternative explanations and terminology from adjacent fields. Preserve the full results. Run [hybrid retrieval](references/run.md#rerank-a-search-pool) on each focused query and report the actual retrieval mode. Inspect paraphrases, citation neighbors and relevant low-ranked work. Keep unavailable sources separate from empty results.
2. **Idea Spark.** Distinguish reported limitations from inferred gaps. For each scenario identify the affected people, setting, failed assumption and why the modality matters. Give each distinct question its own complete Idea Spark run with verified seeds and constraints. Preserve its native validation, revisions, falsifiable hypotheses and negative findings. Record incomplete runs.
3. **Scoop Check.** Run it on each developed claim. Check the original and paraphrased task and mechanism against plausible competing papers. Follow [overlap checks](references/run.md#verify-potential-overlap) and [citation verification](references/run.md#verify-evidence). Explain the remaining difference with a specific passage. Leave novelty unresolved where evidence is insufficient. Never infer novelty from rank, a numerical threshold or a lack of search results.
4. **Venue context.** Follow [venue guidance](references/venue.md). Link the applicable official scope and comparable published examples. Explain which contribution matches each venue and what remains uncertain.

## Delivery

Use the evidence report as a starting point. Present all candidates side by side in input or generation order. For each include the question, mechanism, closest work with links and locations, overlap, remaining difference and venue context. Link the supporting child reports. Summarize coverage, missing evidence and incomplete steps. Keep the comparison descriptive. Do not rank research ideas or infer acceptance odds.
