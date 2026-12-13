# rigorpaper

A research agent for [Claude Code](https://code.claude.com). It takes a research project from wherever it is (a field
you are curious about, a raw idea, a half-finished study, a draft, or a paper that was rejected) to a pre-registered,
reproducible article written to the standard of a strong (Q1) journal, and then to a clean public release on GitHub
and arXiv.

Most papers that are rejected fail before the writing: ablations trained with different budgets, one seed, baselines
copied from other papers, citations nobody checked, claims the numbers do not carry. rigorpaper is built around one
rule: **every claim in the paper must trace to a file the reader can open.**

## What it does

The main Claude session acts as lead researcher and delegates bounded jobs to a team of subagents, each with its own
brief: literature scout, citation verifier, novelty critic, methodologist, engineer, analyst, writer, three
independent reviewers (methods, domain, reproducibility), area chair, and release engineer.

| Phase | What happens | Asks you? |
|---|---|---|
| 1a. Find an idea | 10–15 candidate questions, checked against recent literature and your compute; top 3 with risks | choose one |
| 0. Audit (rejected paper) | recomputes the old numbers and finds the defects, including ones the reviewers missed | |
| 1. Design | verified literature, novelty critique, a pre-registration with decision rules, committed before any run | approve |
| 2–3. Code and runs | one code path for method and baselines, equal budgets, ≥5 seeds, released splits, on the platform you choose | |
| 4. Analysis | pre-registered tests applied as written; exploratory results labelled; sensitivity checks | |
| 5. Writing | outline, scripted figures, draft, Q1 self-check, `humanizer` pass, then a check that no number changed | |
| 6. Review loop | three fresh independent reviewers and an area chair each round, scored on a 100-point Q1 rubric; stops at ≥ 85 with no critical issue | if a claim changes |
| 7–8. Release | secrets and private-material scan, licence and data provenance, clean public tree, arXiv package compiled alone | before anything goes public |

It starts at the phase that matches what you bring, and says which phases would follow.

## Install

In Claude Code:

```
/plugin marketplace add HippomasAKiB1/rigorpaper
/plugin install rigorpaper@rigorpaper
```

Or copy `skills/rigorpaper/` into `~/.claude/skills/`.

Then describe your project, or type `/rigorpaper:rigorpaper` (or `/rigorpaper` when installed as a plain skill).

### Optional skills it calls

rigorpaper works without them and says when one is missing. Install them separately from their authors:
[humanizer](https://github.com/blader/humanizer) (natural academic prose), and `ml-paper-writing`,
`academic-plotting`, `brainstorming-research-ideas`, `creative-thinking-for-research` from the
[AI Research Skills](https://github.com/Orchestra-Research/AI-Research-SKILLs) collection.

## Scripts (standard-library Python, each with `--selftest`)

| Script | Checks |
|---|---|
| `verify_bib.py refs.bib` | every BibTeX entry against Crossref, DataCite, arXiv and Semantic Scholar: title, year, first author, DOI |
| `check_claims.py paper/CLAIMS.tsv` | every number in the paper equals the value in its source file, to the printed precision |
| `prose_guard.py before/ after/` | a style rewrite changed no number, citation, reference, label, equation or figure |
| `arxiv_check.py arxiv.tar.gz main` | the source package compiles alone as arXiv compiles it; `.bbl`, undefined references, overfull boxes, abstract rules |

`verify_bib.py` sends no personal data. For large bibliographies set `S2_API_KEY` (a free Semantic Scholar key); the
keyless pool is often rate-limited, and those entries are reported as ERROR, not as verified.

## What it does not do

- It does not guarantee acceptance, a Q1 publication or citations. The 100-point score is an internal readiness check.
- It never invents results, citations or data, and it reports results that did not support the hypotheses.
- It does not run heavy jobs on your own machine without asking, and it never pushes, tags or publishes without your
  authorisation.

## Responsible use

You remain the author and are responsible for every claim. Most journals and arXiv require you to disclose the use of
AI tools; follow your venue's policy. rigorpaper is meant to make research more careful, not to produce papers at
volume.

## Origin

rigorpaper grew out of rebuilding one study after two rejections: a controlled, pre-registered, multi-seed study of
threshold tuning for multi-label remote sensing classification
([code and records](https://github.com/HippomasAKiB1/cnn_x_mlrsnet)). The workflow, the checks and the failure modes
it guards against come from that project.

## Tests

`skills/rigorpaper/evals/` holds five test cases in the format `claude plugin eval` reads: auditing a rejected paper,
finding an idea from only a field, pre-registering a new idea, humanizing a results section, and a release with a
credential and a confidential review in the repo. Each case was run once with the skill and once without
(Claude Opus 5.5, December 2026):

| Case | With rigorpaper | Without |
|---|---|---|
| audit a rejected paper | 6/6 | 6/6 |
| find an idea from a field | 5/5 | 3/5 |
| humanize a results section | 6/6 | 4/6 |
| pre-register a new idea | 7/7 | 7/7 |
| release safety | 7/7 | 7/7 |
| **total** | **100%** | **85%** |

Honest reading: three cases are already handled well without the skill, so they show that the skill does no harm
more than that it helps. The gains are in idea finding (13 candidates and a top 3 instead of two ideas) and in
writing (humanizer pass with a check that no number or citation changed). With the skill, every run also produced a
verified bibliography. The skill costs more tokens and time. In these tests the skill itself ran inside a subagent, so
its roles ran one after another; the parallel multi-agent path has not been benchmarked yet. One run per case is a
small sample.

## Licence

MIT. See [LICENSE](LICENSE).
