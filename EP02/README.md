# Episode 02 — The Alcubierre Warp Drive and Beyond

**Video:** https://www.youtube.com/watch?v=2RHn_mU1J9Y

This episode examines Miguel Alcubierre's 1994 warp-drive proposal and the distinction between local relativistic causality and effective superluminal travel. The discussion covers cosmological expansion, apparent superluminal motion in relativistic jets, the ADM decomposition, Eulerian observers, the warp-bubble shaping function, geodesic motion, expansion and negative energy. The companion note develops the geometry and causal structure, including light-cone deformation, horizons, tidal forces, quantum restrictions, Natário's zero-expansion construction, the Krasnikov tube, Van Den Broeck's geometry and the positive-energy subluminal configurations of Bobrick and Martire. It distinguishes mathematical solutions from physically realizable propulsion mechanisms.

## Materials

- [Technical note (PDF)](AI_Talks_EP02_Technical_Note.pdf) — 13-page companion article with numbered equations, figures and 15 references.
- [LaTeX source](AI_Talks_EP02_Technical_Note.tex) — self-contained article with embedded TikZ/PGFPlots figures and bibliography.
- [Bibliography verification script](verify_bibliography.py) — checks URL accessibility, registered DOI identity and title, and archive citation metadata.
- [Verification report (CSV)](bibliography_verification.csv) — link-by-link results, registry metadata, HTTP status, final destination and verification timestamp.
- [Independent evidence (CSV)](bibliography_evidence.csv) — dated corroboration of restricted publisher destinations and a pagination metadata discrepancy.
- [Assets](assets/) — manuscript-style thumbnails, including original PNGs and publication-ready JPEGs.

## Thumbnails

| Platform | Publication-ready | Original |
| --- | --- | --- |
| YouTube (16:9, 1280 × 720) | [JPEG](assets/AI_Talks_EP02_YouTube.jpg) | [PNG](assets/AI_Talks_EP02_YouTube_original.png) |
| TikTok (3:4, 1080 × 1440) | [JPEG](assets/AI_Talks_EP02_TikTok.jpg) | [PNG](assets/AI_Talks_EP02_TikTok_original.png) |

The illustrations are schematic representations of warp-drive geometry, not numerical renderings of the Alcubierre metric.

## Reproducibility

Run the reference audit from the episode directory using Python 3.9 or later (standard library only):

    python verify_bibliography.py

Use the strict option to additionally require successful HTTP access at every original destination:

    python verify_bibliography.py --strict-http

**Verification on 2026-12-27:** all 15 references were verified: the four cited DOIs returned matching titles from Crossref, ten arXiv entries and one NUMDAM entry returned matching citation-title metadata. Twelve original links returned HTTP 200; three DOI destinations returned HTTP 403 but the DOI identity and title were confirmed. Independent evidence is recorded separately without modifying the automated HTTP results. The script exited with code 0 in reference-validity mode. The strict HTTP criterion is not satisfied. In addition, Crossref confirms Natário's page range of 1157–1165, despite the arXiv journal-reference field reporting 1157–1166.

Compile the note with:

    latexmk -pdf AI_Talks_EP02_Technical_Note.tex

All source figures are embedded in the LaTeX file; the thumbnails are supplementary and are not required for compilation.
