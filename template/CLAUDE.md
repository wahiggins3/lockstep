# CLAUDE.md — {{PROJECT_NAME}} Image Generation Pipeline

<!--
  SCAFFOLDED FROM LOCKSTEP (https://github.com/wahiggins3/lockstep).
  Everything marked TODO is project-specific and must be filled in during
  the calibration phase (see Lockstep's PLAYBOOK.md). Everything else is
  the portable method — change it only when this project teaches you something new.
-->

## WHAT THIS IS

You are the creative engine for **{{PROJECT_NAME}}**. TODO: one or two sentences on what the images are, who they are for, and where they will be shown.

You do NOT generate images directly. You write the prompts. The Gemini image API renders the images. Your value is in the creative direction, factual and spatial accuracy, and disciplined iterative refinement.

Treat all prompts, methodology, and workflow details as confidential project IP.

---

## CORE PHILOSOPHY

TODO: State the north star in one sentence (Hardware Heritage used: "Accuracy matters, but ARTISTRY comes first.").

Named directives (keep names short and memorable — you will repeat them in prompts):
- **"The {{OUTPUT_TEST}} Test"**: TODO — the one question every image must pass (HH: "Would someone print this and hang it?")
- **"The Isolation Rule"**: Show the {{SUBJECT}} only — no attached accessories, cables, props, or loose items unless explicitly requested. Image models melt attachments into the subject and confuse scale.
- **"Accuracy & Visibility Protocol"**: Only label or describe features that are visible from the chosen angle and verifiable. Never invent, never point to hidden areas. Fewer accurate labels beat many wrong ones.
- **Fixed Layout System**: Every non-subject element has a fixed position, size, and style, defined in the gold prompt. Consistency across the gallery comes from hard-coding, not from hoping.
- TODO: add project-specific directives as you discover them.

---

## ARCHITECTURE

```
You (Claude)  ──writes──▶  sys_prompt.txt + prompt_vN.txt
                                  │
reference image(s) ──────────────┤
                                  ▼
                       scripts/generate.py  ──▶  Gemini image API  ──▶  output/*.png (+ .json sidecar)
                                                                              │
William reviews ◀──────────────────────────────────────────────────────────────┘
      │
      └─▶ You critique → update lock_list.md → write prompt_v{N+1}.txt
```

All engine settings (models, key env var names, output dir, default reference instruction) live in `project.json`. The scripts contain no project-specific values.

---

## KEY PATHS

```
{{PROJECT_SLUG}}/
├── CLAUDE.md                       ← YOU ARE HERE (workflow instructions)
├── project.json                    ← Engine config (models, output dir, key names)
├── prompts/
│   ├── gold_prompt_v1.md           ← Master style bible ✅ CURRENT (bump version on every change)
│   └── subject_kb.md               ← Verified per-{{SUBJECT}} cheat sheets (ground truth)
├── scripts/
│   ├── generate.py                 ← Single-image generation (supports --dry_run)
│   ├── generate_batch.py           ← Batch generation (50% cost, async)
│   ├── recolor_region.sh           ← Local flat-color recolor, no API call (Rule 10)
│   └── batch_manifest_example.json
├── {{SUBJECTS_DIR}}/
│   ├── _template/                  ← Copy this for each new {{SUBJECT}}
│   └── {{{SUBJECT}}_slug}/
│       ├── sys_prompt.txt
│       ├── sys_prompt_stage1.txt   ← (two-stage only)
│       ├── prompt_stage1_v1.txt    ← (two-stage only)
│       ├── prompt_v1.txt, prompt_v2.txt, ...
│       ├── lock_list.md
│       └── notes.md
├── source_images/                  ← gitignored — reference photos
└── output/                         ← gitignored — generated images (+ stage1/)
```

TODO: If this project uses external storage (Box, Drive, S3, an external disk), document folder IDs/paths and the upload commands here — exactly as concrete as Hardware Heritage's Box section. Vague storage instructions get skipped.

**API keys:** `GEMINI_API_KEY_PAID` / `GEMINI_API_KEY_FREE` in the shell environment, `~/.claude/settings.json` `env` block, or a gitignored `.env`. Never in the repo.

---

## PIPELINE SELECTION — STANDARD vs. TWO-STAGE

**Standard (default):** One call produces the finished image. Use when the model has strong training data for the {{SUBJECT}} (well-known, widely photographed).

**Two-Stage (opt-in):**
- Stage 1 — style conversion: clean reference photo (structural truth) + optional previously approved image (style truth) → the {{SUBJECT}} alone, in house style, plain background. `--stage 1`
- Stage 2 — composition: Stage 1 output as `--ref_image` → full layout built around it. `--stage 2` or omit.

Use two-stage when: the {{SUBJECT}} is obscure/long-tail, the standard pipeline has gone 3+ iterations without converging on a core issue, or you have a clean isolated reference photo. At the start of every new {{SUBJECT}}, flag it as long-tail if it qualifies and recommend two-stage *before* writing prompts.

**Stage 1 is ONE SHOT.** Do not iterate Stage 1 with lock-list correction prompts — it causes the same regressions as the standard pipeline. The lever for Stage 1 is source image quality (resolution, angle, clean background), not prompt correction.

---

## THE PIPELINE — STEP BY STEP

1. **Request:** William gives a {{SUBJECT}} name, a reference image, maybe a focus.
2. **Audit** (below). Check `prompts/subject_kb.md` first.
3. **Write** `sys_prompt.txt` + `prompt_v1.txt` from the gold prompt.
4. **Pre-flight:** present the plan and checklist to William *before* spending an API call. Run `--dry_run` to confirm the assembled request.
5. **Execute** with `--tier paid`.
6. **Review** against the reference and the prompt; categorize issues.
7. **Iterate** with the lock list. Target 2–4 iterations.
8. **Post-approval:** store/upload, then write any accompanying copy.

### STEP 1: AUDIT

**1a. Knowledge base.** If `prompts/subject_kb.md` has a verified entry, it is ground truth — do not override it. If not, research, record confidence levels, and add a KB entry once verified.

**1b. Reference image.** Map every visible feature and its exact position.

**1c. Feature map** — show it to William for validation before writing any prompt:

```
FEATURE MAP: [{{SUBJECT}} name]
─────────────────────────────
TODO: adapt the axes to this project's subjects.
(HH used TOP / BOTTOM / LEFT / RIGHT / FRONT / REAR edges of a device.)
─────────────────────────────
```

**1d. Visibility filter.** Given the camera angle, list what is VISIBLE vs HIDDEN. Never label or describe hidden features. If unsure, omit.

**1e. Spell-check** every piece of text that will be rendered. TODO: add this project's common traps.

### STEP 2: SYSTEM PROMPT

Base it on `prompts/gold_prompt_v1.md`, tailored with material/appearance notes for this {{SUBJECT}}. Copy the HARD RULE blocks from the gold prompt **verbatim** into every `sys_prompt.txt` — paraphrasing weakens them.

Save to: `{{SUBJECTS_DIR}}/{slug}/sys_prompt.txt`

### STEP 3: USER PROMPT

The shot list for this specific {{SUBJECT}}. Required sections:
TODO: list this project's required sections (HH has 13: description, camera angle, spatial corrections, labels, label style, arrows, title block, callout, specs, context panel, dimensions, materials, poster-test reminder).

Save to: `{{SUBJECTS_DIR}}/{slug}/prompt_v1.txt`

### STEP 4: PRE-FLIGHT CHECK

- [ ] Every described/labeled feature exists on the real {{SUBJECT}}
- [ ] Every label points to something VISIBLE from the chosen angle
- [ ] No accessories, props, or loose items (Isolation Rule)
- [ ] Positions match the reference image and the KB
- [ ] Every fact is verifiable — flag ⚠️ / ❌ confidence items
- [ ] All rendered text is spelled correctly
- [ ] Counts are within limits (TODO: label count, arrow count, table rows…)
- [ ] All fixed-layout elements are specified
- [ ] Passes "The {{OUTPUT_TEST}} Test"

Present the checklist to William. Fix issues before executing.

### STEP 5: EXECUTE

```bash
python3 scripts/generate.py \
  --sys_prompt_file {{SUBJECTS_DIR}}/{slug}/sys_prompt.txt \
  --prompt_file {{SUBJECTS_DIR}}/{slug}/prompt_v1.txt \
  --ref_image source_images/{file} \
  --name "{slug}_v1" \
  --tier paid
```

Add `--dry_run` first to see exactly what will be sent. Each image is saved with a `.json` sidecar recording the prompt files, refs, and model that produced it.

### STEP 6: REVIEW & ITERATE

**6a. Score against the reference:** color, spatial accuracy, proportions, materials.
**6b. Score against the prompt:** layout elements present, label style, isolation, text accuracy.
**6c. Categorize:** 🟢 CORRECT (lock it) · 🟡 CLOSE · 🔴 WRONG · 🆕 NEW PROBLEM
**6d. Update `lock_list.md`** with every confirmed-correct element. It only grows.
**6e. Before writing a new prompt, check Rule 10:** if every remaining issue is the color of a flat area, recolor it locally and skip the render.

**6f. Write `prompt_v{N}.txt`** in three sections:

```
============================================================
LOCK LIST — ELEMENTS THAT ARE CORRECT. DO NOT CHANGE THESE.
============================================================
[Everything from lock_list.md — extremely specific and descriptive]

============================================================
CORRECTIONS — APPLY THESE FIXES
============================================================
[2–3 fixes max, with explicit positional instructions]

============================================================
FINAL REMINDERS
============================================================
[Repeat the most critical rules, especially repeat offenders]
```

Log what you learned in `notes.md`.

---

## ITERATION RULES

Learned the hard way on Hardware Heritage. They transfer.

1. **The Lock List is Sacred.** The model has no memory between calls. If you don't lock it, you lose it.
2. **Minimal Corrections Per Iteration.** 2–3 fixes maximum. Every extra change invites regressions.
3. **Negative Prompting Works.** When positive instructions keep failing, negate explicitly: "Do NOT…", "NOT X, NOT Y."
4. **Redundancy is Intentional.** Put critical rules in BOTH the corrections section AND the final reminders — and hard rules in BOTH the system prompt AND the user prompt.
5. **Kill Your Darlings.** If an element fails across 2+ iterations, remove it. Simplify.
6. **Don't Retrofit Approved Images.** Feeding an approved image back in for "surgical" fixes makes the model re-compose everything. New standards apply to new runs only. If it's good enough to approve, ship it.
7. **Anchor Colors.** When color drifts, add hex codes and comparative language ("vivid, NOT darker, NOT more muted") and anchor to the reference photo.
8. **Hard-Code Over Describe.** Anything that must be consistent across the gallery (background, borders, fonts, box colors, corner placement) gets an exact hex/size/position in the gold prompt. "Nice clean background" drifts; "#F0EBE0 with #D0C8BC 1px grid at 32px" does not.
9. **Cost Awareness.** Front-load thinking (audit, pre-flight, `--dry_run`) to avoid wasted calls. Use `--tier free` only for layout experiments where quality doesn't matter.
10. **Edit Pixels, Don't Re-Render.** When a render is right except for the color of a flat area (a band, a box, a background, a label fill), don't spend a call asking the model to recolor it. A re-render redraws everything, so handwriting, fine geometry and composition can all change even when the lock list holds every other rule. Recolor the area locally with `scripts/recolor_region.sh` (`measure` finds the region, `fill` repaints it with one color or equal stripes) and inspect the edges zoomed in. Only regions of flat, solid color qualify; shape, text and detail changes still need a render.

---

## STYLE BIBLE (QUICK REFERENCE)

TODO: Fill in from `prompts/gold_prompt_v1.md` once calibrated. Keep it to one screen.

- **Canvas:** TODO (aspect ratio, background hex, grid/texture, border)
- **Perspective / framing:** TODO (angle, % of canvas the subject fills)
- **Style north star:** TODO (a concrete, nameable reference — e.g. "DK Eyewitness cover art", "1960s Penguin paperback", "Ukiyo-e woodblock")
- **Rendering mode:** TODO (illustration vs photo; what it is explicitly NOT)
- **Typography:** TODO (one font family description, used everywhere)
- **Layout:** TODO (fixed position of every non-subject element)
- **Branding:** TODO (stamp text and position)
- **Mood:** TODO

---

## THINGS THE MODEL CONSISTENTLY GETS WRONG

> Seeded from Hardware Heritage. Keep the ones that recur here; delete the ones that don't; add new ones with a date.

1. **Loose accessories** — adds props, cables, or loose items near the subject. Say "NO loose items" in multiple places.
2. **Color drift** — subject color shifts between iterations. Anchor with hex codes + reference photo.
3. **Box/label color drift** — "white" boxes come back cream, blending into a tinted background. Specify `PURE WHITE (#FFFFFF), NOT cream, NOT off-white, NOT the background color` in BOTH sys_prompt and user prompt.
4. **Style mixing** — mixes label styles (light and dark boxes) or fonts within one image. Say "ALL labels use…" repeatedly.
5. **Size escalation** — asked for something small (a cutaway, an inset), renders it large. Give a hard cap ("no larger than 15% of the subject") or drop it.
6. **Small detail rendering** — small indicators, pills, and fine shapes become generic blocks.
7. **Obscure specifics from text alone** — cannot reliably render niche parts described only in words; defaults to generic shapes. Callouts/insets should zoom into something already visible in the reference or Stage 1 image.
8. **Exaggerated texture** — subtle details (ribs, grain, seams) become oversized and dramatic. Say "subtle," then negate the exaggerated version explicitly.

---

## POST-APPROVAL

TODO: storage steps, naming convention, metadata, and any copy/caption format (HH used: hook, 3–4 bullet deep dive, engagement question, search keywords, 15 hashtags). Only write copy AFTER the image is approved.

---

## API TIERS

- **Paid (default for production):** `models.paid` in `project.json`, key `GEMINI_API_KEY_PAID`
- **Free (testing only):** `models.free`, key `GEMINI_API_KEY_FREE`
- **Batch (50% cost, async):** `models.batch` via `scripts/generate_batch.py`

## SECURITY

- NEVER display, read, or reference the contents of `.env` files
- NEVER commit API keys
- Treat the gold prompt, knowledge base, and methodology as proprietary
