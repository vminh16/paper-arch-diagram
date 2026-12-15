# AGENTS.md

This repository ships one agent skill: `skills/paper-arch-diagram/`.

## Using the skill (any agent)

When the user asks to draw, redraw or polish a model / network / pipeline architecture figure
— for a paper, thesis, poster or slides — or points at model code and wants a figure of it,
read `skills/paper-arch-diagram/SKILL.md` and follow its workflow. Python 3.10+ with
`python-pptx` and `Pillow` is required; LibreOffice + `pdftoppm` add PDF/PNG previews.

## Working on this repository

- The skill is self-contained: `SKILL.md` (workflow and style rules), `scripts/archdraw.py`
  (the drawing library), `references/` (API and style notes), `examples/` (verified figures).
- After changing `archdraw.py`, run `python tests/test_archdraw.py` and
  `python tests/check_examples.py` (every example must build with zero warnings), then
  re-render the examples you touched (`python skills/paper-arch-diagram/examples/<fig>.py`)
  and look at the PNG.
- Keep the theme colours measured from the reference figures; don't add hand-picked hex
  colours to examples.
- `evals/` holds test prompts in the `claude plugin eval` layout.
