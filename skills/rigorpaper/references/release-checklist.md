# Release checklist (phase 7)

Run in order; record each result. Stop and fix on any failure.

## A. Private material and secrets
- `git ls-files` and `git log --all --stat` (unpushed range) contain no venue reviews, credentials (`kaggle.json`,
  `.env`, tokens, keys), personal absolute paths, or e-mails beyond the commit author.
- `git grep -nI -E "(api[_-]?key|token|secret|password|BEGIN .*PRIVATE KEY)"` on the tree is clean or explained.
- Notebook outputs: check for printed credentials and personal paths.
- If private files are in **unpushed** commits: remove them from those commits only (`git filter-branch
  --index-filter 'git rm -r --cached --ignore-unmatch <path>' <first_unpushed>^..HEAD`), confirm the trees of
  code/pre-registration are unchanged, record the old→new hash mapping in EXPERIMENT_LOG, and keep copies in a
  gitignored `private/`. Never rewrite public history or commits the paper cites.

## B. Public tree shows only the present study
- Old studies, internal reviews, rebuttals, submission notes, scratch files and `paper/.before_humanizer/` leave the tree (they remain in history or
  in `private/`). Keep the frozen pre-registration and the experiment log; repoint their links if needed.
- README: title, one-paragraph summary, findings in 3–5 bullets, main table, how to use the method, how to rebuild
  every table (no GPU) and everything (with GPU), layout, data and licence, citation.

## C. Licence and data provenance
- Code licence file. For each dataset: original source and licence (check the DOI/DataCite record or the host page),
  the copy actually used, whether redistribution of splits/labels is allowed, required attribution.

## D. Reproducibility from a fresh clone
- Fresh clone into an empty folder → tests pass → `tables` stage rebuilds every table without large artefacts;
  `git status` clean afterwards.
- Large artefacts (logits, checkpoints) in a release asset with SHA-256 checksums committed in the repo; download
  command in the README tested.

## E. arXiv package
- `scripts/arxiv_check.py build/arxiv.tar.gz <main> --abstract abstract.txt` passes: compiles alone with
  pdflatex+bibtex, `.bbl` named like the main `.tex`, no undefined references, no overfull boxes, abstract ASCII and
  ≤1920 characters, figures included.
- Metadata: title, authors (as they will appear), ASCII abstract, comments ("N pages, M figures; code: URL"), primary
  category and cross-lists, MSC/ACM classes if used, licence choice.
- Check the current arXiv help pages for rules before uploading; they change.

## F. Publish (only within the user's authorisation)
- Push named refs only (`git push origin <branch>:main`), never `--all/--mirror/--tags`; then tag (annotated) and push
  the tag by name; create the release with the arXiv tarball, the PDF and the large artefacts.
- Verify from outside: clone from the remote, `git ls-remote`, download one asset and compare its checksum.

## G. Hand-off to the user
Steps only they can do: arXiv account, endorsement in the category, upload, author approvals, journal submission,
adding the arXiv id to the README after announcement.
