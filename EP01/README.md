# Episode 01 — Is Classical Machine Learning Becoming Obsolete?

**Video:** https://www.youtube.com/watch?v=hxrooUrWyNA

This episode examines whether generative AI makes classical statistical learning obsolete. The conversation traces the history of predictive modeling and neural computation, discusses the limitations of an elementary perceptron through XOR, and distinguishes perfect classification from the existence of a finite maximum-likelihood estimator. The companion note develops the geometry of affine separation, proves perceptron convergence and Bishop's Exercise 4.14, and explains the relationship between gradient descent and maximum-margin classification established by Soudry et al.

## Materials

- [Technical note (PDF)](AI_Talks_EP01_Technical_Note.pdf) — revised 12-page article with 40 numbered equations, five figures and 19 references.
- [LaTeX source](AI_Talks_EP01_Technical_Note.tex) — self-contained article with embedded TikZ figures and bibliography.
- [Bibliography verification script](verify_bibliography.py) — extracts URLs from the LaTeX bibliography, tests their HTTP status, and checks DOI identity and title against Crossref or DataCite.
- [Verification report (CSV)](bibliography_verification.csv) — link-by-link results, registry metadata, HTTP status, final destination and verification timestamp.
- [Independent evidence (CSV)](bibliography_evidence.csv) — dated publisher or archive evidence for URLs whose direct HTTP response did not establish accessibility.
- [Assets](assets/) — original and upload-ready YouTube and TikTok thumbnails, plus the five technical figures exported from TikZ as individual PNG files.

## Reproducibility

Run from the episode directory using Python 3.9 or later (standard library only):

    python verify_bibliography.py

The script writes or replaces the CSV and exits nonzero if a reference is not verified. Use the strict option to additionally require successful HTTP access at every destination:

    python verify_bibliography.py --strict-http

Registry validation and HTTP access are separate checks. PASS_DOI_ACCESS_LIMITED means that DOI identity and title were verified but the destination could not be retrieved by the HTTP client. INCONCLUSIVE means that the automated check could not determine validity; it is not evidence of a fabricated reference. Some publishers restrict automated requests. The dated independent evidence is recorded separately and merged into the report without altering the automated HTTP result.

**Verification on 2026-12-25:** all 10 DOI records returned matching titles from Crossref. Of the 19 original links, seven returned a successful HTTP response, eight DOI links had verified metadata but restricted destination access, and four non-DOI links were verified through independent publisher or archival evidence. All 19 references are verified as real; this is not a claim that all 19 links returned HTTP 200. The script exited with code 0 in its reference-validity mode.

Compile the note with:

    latexmk -pdf AI_Talks_EP01_Technical_Note.tex

All source figures are embedded in the LaTeX file; the PNGs are provided for reuse and are not required to compile it.
