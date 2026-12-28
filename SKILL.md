---
name: deckstitch
description: Create and review editable PowerPoint presentations with the complete ref-to-pptx reference analysis, staged slide planning, pilot gates, typography screening, native PowerPoint export and render reviews. Use this skill for any Deckstitch, PPT authoring, design-reference, slide-revision or template workflow.
---

# Deckstitch

Deckstitch includes the complete MIT-licensed `ref-to-pptx` skill at a fixed, checksummed version. Use [its original complete instructions](deckstitch/skills/ref-to-pptx/SKILL.md) as the workflow source of truth. Follow its applicable references, checklists, scripts, stage gates and current local runtime requirements. The bundled instructions are preserved verbatim with original attribution and their upstream workflow fingerprint. Run [the integrity check](scripts/verify_parity.py) before production.

The original entry point covers reference inspection and independent analysis, explicit per-page plans, staged pilot and expansion, blind offline font screening, SVG and HTML geometry checks, PPT Master conversion, actual PPTX rendering, image and template permissions, recorded page-specific reviews, revision history and final delivery. Match every step the original workflow applies to this job. Keep its passing, pending, revision and review-archive rules intact.

## Running the original workflow in Deckstitch

Use `python start.py workflow` to run an upstream utility in its original environment. Add the original script path and arguments afterward. Work paths are resolved from the bundled upstream installation, so pass absolute paths for materials and project outputs. Its generated projects live in the work directory chosen for the current task.

```powershell
python start.py workflow scripts/setup.py --check
python start.py workflow scripts/inspect_reference.py "C:\\project\\reference.pptx" --out "C:\\project\\authoring\\private\\reference-evidence.json"
python start.py workflow scripts/authoring_gate.py check outline --plan "C:\\project\\authoring\\plan.json"
python start.py workflow scripts/build_html.py --spec "C:\\project\\authoring\\pilot\\deck.json" --out "C:\\project\\work\\pilot"
python start.py workflow scripts/render_check.cjs --out "C:\\project\\work\\pilot"
python start.py workflow scripts/export_pptx.py --out "C:\\project\\work\\pilot" --pptx "C:\\project\\work\\pilot\\reviewed.pptx"
python start.py workflow scripts/review_gate.py finalize --out "C:\\project\\work\\pilot"
```

To use an `.mjs` renderer, invoke its original entry with the bundled npm installation. Pass any flags required by that entry point.

## Editor

The Deckstitch browser editor and Markdown/CLI tools supplement the bundled original. Use them when helpful. A quick export does not replace the original planning, source evidence, stage approvals, independent review or actual-output gates when these apply.

```sh
python start.py
python start.py outline deckstitch/examples/shore.md
```

## Source and attribution

The complete source and offline resources are in [deckstitch/skills/ref-to-pptx](deckstitch/skills/ref-to-pptx). See [THIRD_PARTY.md](THIRD_PARTY.md) for the upstream commit, MIT license and separate rights for templates, diagrams, research PDFs, branding and font data. Preserve upstream attribution if reproducing, modifying, redistributing or publishing this component. Review author, source, permission and output scope for all user and third-party material independently.
