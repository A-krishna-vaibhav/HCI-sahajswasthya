# Term paper — LaTeX source (Overleaf)

Open in Overleaf: **New Project → Upload Project**, choose the zip of this folder, then
**Menu → Settings → Compiler → XeLaTeX** and press Recompile.

| File | Contents |
|---|---|
| `main.tex` | Preamble, title page and document structure |
| `sections/abstract.tex` | Abstract and keywords |
| `sections/body.tex` | Sections 1–8, tables and figures |
| `sections/references.tex` | 30 references (IEEE style, numbered by first citation) |
| `sections/appendices.tex` | Appendices A–C |
| `figures/` | All figures (PNG) |
| `fonts/` | Noto Serif Telugu and Devanagari for the Telugu and Hindi text |

Format: A4, 1-inch margins, Times (TeX Gyre Termes) 12 pt, 1.5 line spacing.
Local build: `latexmk -xelatex main.tex`
