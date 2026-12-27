# Execution

Use the paths from the installed SKILL.md. When inspecting an uninstalled checkout, run the installer first. The active agent runs the upstream skills. The local helper creates isolated folders and summarizes recorded evidence in the original order.

## Initialize

In each shell first use the runtime block in the installed research-discovery SKILL.md, then set RD below. Run start once per new investigation and retain the printed absolute path as ROOT. Adjust count to the actual number of candidates.

```bash
RD="$SKILLS/research-discovery"
python3 "$RD/scripts/discovery.py" start --work "$PWD/work" --count 5
```

Resume an existing ROOT only when asked. Preserve prior versions when a candidate changes. Keep the shared .env private. Redact credentials from diagnostics and never copy them into prompts, logs or reports.

## Literature

- Open the installed `$SKILLS/paper-search/SKILL.md`. Use a new directory per query batch under `$ROOT/survey`. Its `scripts/search_papers.py` accepts `--queries 'A|B|C'`, `--start-year`, `--end-year` and `--json ABSOLUTE_PATH`. Omit `--raw` for JSON. Keep each full table and synthesis in that batch's allinone.md.
- Deduplicate by DOI, arXiv ID then normalized title. Compare versions. Record verified direct links, section or table locations, source, search date, terms, date range, counts and exclusions. Recalled titles are leads until verified. Use public search terms for private material.
- Distinguish no hits from unavailable sources. Respect built-in pacing and retries. Log persistent failures and continue viable sources. Never bypass login or anti-bot checks. If a crucial failure changes the proposed scope, explain the trade-off and obtain the user's decision.

## Each candidate

- Open `$SKILLS/idea-spark/SKILL.md` and its host runbook. Set SKILL_DIR to that skill's absolute path and RUN_DIR to a fresh path such as `$ROOT/c01/spark`. Pass the original question, constraints, specific direction and verified seed links in QUERY. Each run does its own retrieval. Never transplant phase0 or replace stage artifacts.
- Follow the complete output of `python3 "$SKILL_DIR/scripts/run.py" next --dir "$RUN_DIR" --query "$QUERY"` through termination, including the child skill's isolated model contexts as permitted by the host and user, validation receipts and retry limits. Resume with next on the original inputs. A draft alone is incomplete. Check DONE for FAILED VALIDATION and distinguish do_not_generate, needs_work and failed validation.
- Open `$SKILLS/scoop-check/SKILL.md`. Enter the matching folder such as `$ROOT/c01/scoop`, set `export CLAUDE_PROJECT_DIR="$PWD"` and `SKILL_DIR="$SKILLS/scoop-check"`. Separate paper-search reports by query. On hosts without Read, Write or WebFetch, use the available file or web tools with the same permissions. Preserve step logs, PDFs and the complete comparison for each candidate.

Follow the host's permission rules for isolated calls. Use the upstream host runbook for context boundaries. If independent model contexts or another required capability are unavailable, mark the affected stage incomplete. Do not simulate an independent result.

## Verify evidence

Keep unresolved references in the search log. Put verified comparisons and every decisive threat in `papers`. Missing decisive evidence must remain visible even if other studies support the claim. Use the published title and identifier for the same version. An illustrative entry follows.

```json
{
  "id": "2211.06308",
  "title": "Sensor Visibility Estimation: Metrics and Methods for Systematic Performance Evaluation and Improvement",
  "decisive": true,
  "access": "full_text",
  "text": "survey/visibility.txt",
  "locator": "Fig. 3",
  "excerpt": "true visible (TV), false visible (FV), true invisible (TI), false invisible (FI).",
  "claim": "The paper distinguishes four visibility outcomes."
}
```

1. Retrieve a permitted copy and independently check the source, title, version and context. Use a UTF-8 text extraction under ROOT, for example `pdftotext paper.pdf survey/visibility.txt` from ROOT. The normalized title must occur in the first 8,000 characters. Give a short exact excerpt and the printed section, figure or table label within 1,200 characters of the passage, or `PDF page 4` for the fourth page with form-feed separators. Check page order manually.
2. Use `access` of `abstract` or `metadata` and `decisive` false for background leads. Such records need an ID and matching title. They cannot support a decisive comparison. Require full text for each decisive comparison. If a critical source is inaccessible, report the gap and leave the comparison unresolved.
3. In an online run with at least one recorded citation, execute `python3 "$RD/scripts/evidence.py" "$ROOT/evidence.json"`. This sends public identifiers to Crossref or arXiv, then replaces local `registry` fields with dated checks. Back up previous versions first. `verified` matches the ID and normalized title. `not_found` means missing at this registry. Crossref does not cover all DOIs. Distinguish `invalid` input, `mismatch` and `unavailable` service. Investigate failures and rerun after corrections. Never edit receipts manually.
4. Review the flagged passages yourself. The checker tests proximity and detects changed text files. It cannot verify the source of a local file or whether a passage supports the interpretation. Confirm official and historical URLs manually. Use the report below to identify missing evidence.

## Report

Fill `$ROOT/evidence.json` in place. Each row keeps its original ID. Write concise Korean text for the question, mechanism, overlap, delta and venue context. Record the Idea Spark and Scoop Check outcomes in `spark` and `scoop`. Keep the paths to their outputs. In `search` record the log path, limitations and status (`pending`, `found`, `partial`, `no_hits` or `failed`). Use `partial` for incomplete coverage even if some results were found. Cite the official guidance and accepted examples in the venue context.

Run `python3 "$RD/scripts/discovery.py" report "$ROOT/evidence.json"`. Check each flagged gap and use the linked evidence when writing the integrated report. The helper only summarizes recorded material. Preserve old runs separately.

## Rerank a search pool

Keep the unfiltered Paper Search JSON. Run the local ranker once per focused English query. Do not send user proposals, local text or private reviews to external models. MiniLM runs locally. Only the upstream search requires public query terms.

```sh
python3 "$RD/scripts/retrieve.py" "$ROOT/survey/batch1/papers.json" --query "mmWave radar odometry" > "$ROOT/survey/batch1/odometry.json"
```

- Check `retrieval_mode`. In `hybrid` mode the ranker fuses BM25 and local MiniLM title rankings at depth 100 with reciprocal rank fusion (constant 60). Preserve `original_rank` and `retrieval_ranks.v2`, the baseline title plus abstract order. All retrieved papers remain available. A null rank means outside a component list. Review credible upstream-only hits too. Use the title of a known paper as a positive control.
- For IMWUT literature retrieval with an available research title and genuine proposal abstract, add `--imwut-abstract "$ROOT/survey/query-abstract.txt"`. The ranker combines the two hybrid rankings. Use the actual proposal abstract. Do not generate text for this flag or use a competitor's abstract as a substitute. Evidence for this extension is limited to IMWUT. Do not use it for scenario identification or other venues.
- If local dependencies or verified weights are absent, auto mode falls back to `bm25` with a diagnostic. Report the limitation and never claim the hybrid pass ran. `--mode hybrid` fails explicitly. The IMWUT pass requires working hybrid retrieval. See the [setup instructions](https://github.com/legojeon/research-discovery#install).
- Scores only order papers. Preserve low-ranked leads, follow citations, check alternative sensor terminology, and log sources that failed or rate-limited. Upstream skills retain their own workflows.

## Verify potential overlap

1. Restate the proposed task and distinguishing mechanism without author, project or system names. Search the paraphrase and original terminology. Keep the union of credible threats. If a known paper vanishes, expand the search and log the failure.
2. Read the top result and each plausible competitor. Record the exact evidence for the task and for the mechanism separately. Label an initial match `supported` only when both align. Use `adjacent` for a material difference and `unclear` when evidence is insufficient. Quote only a short identifying passage in local evidence and record a locator. Retain the link to the source. A matching domain alone is insufficient.
3. Check whether a close competitor remains after setting the first match aside. Compare assumptions, datasets, intervention, outcome and failure mode. Give a measurable distinction. No retrieval score or threshold may automatically clear a candidate, claim novelty or trigger rejection.
4. The initial screen identifies candidates for full-text inspection. For decisive comparisons complete [evidence verification](#verify-evidence), retain the Scoop Check comparison and report remaining differences. If material evidence is inaccessible, state what remains unknown.
