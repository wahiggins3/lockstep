# Lockstep Playbook

How to take the method behind Hardware Heritage and apply it to a new image project.

---

## 1. What actually made it work

Hardware Heritage looks like a Gemini prompt, but the results come from five habits around the prompt:

| Habit | Where it lives | Why it matters |
|---|---|---|
| **A versioned style bible** | `gold_prompt_vN.md` | Every image starts from the same hard-coded spec. Consistency comes from exact hex codes, sizes, and positions, not adjectives. |
| **Verified ground truth** | `subject_kb.md` + reference photos | The model is never asked to remember facts. It is told them. |
| **Audit → pre-flight → spend** | CLAUDE.md steps 1–4 | Most failures get caught before an API call. Thinking is cheap and renders are not. |
| **The lock list** | `lock_list.md` + three-section v2+ prompts | The model has no memory between calls, so the lock list is that memory. |
| **A failure log** | "Things the model gets wrong" | Each lesson becomes a standing negative prompt, so it doesn't have to be learned again. |

The two-stage pipeline is a rescue tool built on top of these habits. Use it for long-tail subjects or when iterations stop converging.

**The split that makes this portable:**

- **Portable (Lockstep carries it):** scripts, the audit → pre-flight → lock-list loop, iteration rules, two-stage mechanics, the three-section prompt structure, and the seeded failure list.
- **Per project (you write it):** the north star, the canvas spec, the layout system, typography, the subject KB, the storage plan, and the copy format.

---

## 2. Starting a new project

```bash
python3 new_project.py \
  --name "Botanical Atlas" \
  --subject specimen \
  --dest ~/code/botanical-atlas \
  --test-name Frame \
  --git
```

Or click **Use this template** on GitHub, clone your copy, and run the same command with `--in-place` instead of `--dest`.

Either way you get a self-contained repo with `CLAUDE.md`, `project.json`, a gold prompt skeleton, a KB skeleton, generic `generate.py` / `generate_batch.py`, and a `specimens/_template/` folder. The project has no dependency on Hardware Heritage paths, Box IDs, or Obsidian.

Then open the new folder in Claude Code. CLAUDE.md loads automatically.

---

## 3. The calibration phase (most important)

Hardware Heritage reached gold prompt **v9** through real iterations. A new project will go through the same climb, and it's faster if you plan for it:

1. **Write the north star first.** Pick one concrete style reference the model already knows ("DK Eyewitness cover art," "1970s NASA mission patch," "Audubon plate"). A vague style gives vague output.
2. **Pick 3 calibration subjects:** one famous and easy, one mid, and one obscure. Run them all on gold prompt v1 using `--tier free`. Expect them to look wrong.
3. **Watch what drifts *between* the three.** Every element that came out differently (background tone, font, box color, title placement, border) gets **hard-coded** in the gold prompt with exact values and a HARD RULE block. That's how HH got from v7 to v9.
4. **Bump the gold prompt version on every change** and write *why* in the changelog. Keep old versions.
5. **Re-run the same 3 on paid.** When all three pass your quality test with ≤3 iterations each, calibration is done. Fill in the CLAUDE.md "Style Bible" quick reference from the final gold prompt.
6. **Prune the seeded failure list.** Keep the entries that recurred and delete the ones that didn't apply.

Budget for it: calibration is roughly 10–20 renders, and most can run on the free tier.

---

## 4. Choosing what to keep, adapt, or drop

| HH element | Advice for a new project |
|---|---|
| Spatial audit (TOP/BOTTOM/LEFT/RIGHT…) | **Adapt the axes.** Objects use faces/edges. Maps use regions. Garments use front/back/sleeves. Animals use head/body/limbs. Keep the visibility filter in every case. |
| Isolation Rule | **Keep.** It applies to almost every subject. |
| Labels, arrows, callouts | **Optional.** Many projects aren't infographics. If you drop them, also drop their counts from the pre-flight checklist. |
| Fixed layout system | **Keep the principle** (every non-subject element has a fixed slot and style) even if the slots are different. |
| Color-coded arrows / teal spec column | **HH brand only.** Invent your own signature element. One recurring accent across the gallery does a lot for recognition. |
| Two-stage pipeline | **Keep.** It's the strongest tool for subjects the model doesn't know well. Remember Stage 1 is one shot: fix the source photo, not the prompt. |
| Social copy (Part 3) | **Adapt or drop.** Only write it after the image is approved. |
| Box upload + metadata | **Replace** with your storage. Be equally concrete (IDs, commands, naming spec). Vague storage instructions get skipped. |

---

## 5. What Lockstep adds over the original HH scripts

Lockstep's `generate.py` adds a few things HH didn't have:

- **`project.json` config.** Models, key names, output dir, and the reference instruction are all out of the code. Swapping models (or the whole project) means editing JSON.
- **`--dry_run`.** Prints the exact assembled request without calling the API, which makes pre-flight free.
- **`.json` sidecar per image.** Records which prompt files, references, and model produced each PNG. This answers "which prompt made the good one?" without having to remember.
- **Non-zero exit on failure**, so scripts and batch wrappers can detect errors.

These are not backported to Hardware Heritage, following its own "don't retrofit working systems" rule. You can port them later if you want them.

---

## 6. The finishing move: edit pixels, don't re-render

The lock list keeps the *rules* stable across renders, but it can't freeze the *exact drawing*. Every render redraws handwriting, small shapes and spacing from scratch. So once a render is right except for the color of a flat area, stop rendering.

The Hardware Heritage logo is the case study:
- **v2** was right except for a teal label band that needed to become retro stripes.
- **v3**, a re-render asking only for the stripe change, got the stripes but redrew the lettering, flipped the direction of the tape strand, resized the window and dropped the white margin.
- **The fix** was `recolor_region.sh` on v2: the band repainted pixel-for-pixel, with no API call and nothing else changed. Earlier attempts at the same logo took 14 tries across Gemini and ChatGPT over three days without a final; with Lockstep plus this edit it took three renders.

```bash
scripts/recolor_region.sh measure v2.png "#0F7083"
scripts/recolor_region.sh fill v2.png v2_stripes.png 102 97 784 110 \
  --radius 24 --round top "#FEC816" "#FE6812" "#FF1130" "#B10FD4" "#4D08B8"
```

It only works for flat, solid-color regions. Changes to shapes, text or detail still need a render. Always zoom in on the edges afterwards; rounded corners and leftover anti-aliasing are where it shows.

## 7. Growing Lockstep

- **Feed lessons back.** When a project teaches you something that isn't tied to its style (a new iteration rule or a new recurring model failure), add it to `template/CLAUDE.md` so the next construct starts with it.
- **Graduate to skills.** After 2+ projects, wrap the audit, pre-flight and review steps as Claude Code skills (`/audit`, `/preflight`, `/review-render`) so the method can be run in any repo.
- **Keep projects independent.** A scaffolded project is a snapshot, so later Lockstep changes don't reach it automatically. Port improvements by hand, and only where they help (don't retrofit what works).
