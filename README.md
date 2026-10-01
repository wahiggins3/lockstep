# Lockstep

**Consistent, gallery-quality images from a model that forgets everything between calls.**

Image models have no memory. Ask one to fix the label color, and it fixes the label color. It also moves the buttons, changes the background, and invents a cable. Each render starts from zero, so iteration turns into whack-a-mole.

Lockstep is the method that fixed this for **Hardware Heritage**, a series of museum-style infographic posters of iconic gadgets. It's packaged here so any image project can use it.

## The idea

**Claude is the art director and Gemini is the renderer.** Claude never draws anything. It researches, writes, critiques, and rewrites the prompts. That division is what makes the four core habits possible:

1. **The lock list.** Every element confirmed correct gets written down in exact, descriptive language and restated in full at the top of every later prompt. The model can't remember, so the lock list does the remembering. It only grows.
2. **Two or three fixes per pass.** Every iteration prompt has three sections: **LOCKED** (don't touch), **CORRECTIONS** (2–3 surgical fixes), **FINAL REMINDERS** (repeat the rules it keeps breaking). Change more than that and you get regressions.
3. **Hard-code over describe.** "A clean warm background" drifts. "#F0EBE0 with a #D0C8BC 1px grid at 32px" doesn't. Everything that must be consistent across the gallery lives in a versioned *gold prompt* with exact values.
4. **Think before you spend.** Every subject gets an audit (a feature map from verified sources and reference photos, filtered for what's actually visible from the camera angle) and a pre-flight checklist *before* the first paid render.

There's also a **two-stage mode** for subjects the model barely knows. Stage 1 converts a real photo into the house style with nothing else on the canvas, and Stage 2 builds the full composition around that approved illustration.

When a render is right except for the color of a flat area, Lockstep **edits the pixels instead of re-rendering**. A re-render redraws everything; a local recolor changes only what you asked for, and it's free.

And there's a **failure log**. Every recurring model mistake (cream boxes instead of white, invented accessories, a "small" inset rendered huge) becomes a standing negative prompt, so no project has to learn it twice.

Read **[PLAYBOOK.md](PLAYBOOK.md)** for why each piece exists and how to calibrate a new project.

## Start a project (a "construct")

**Option A — from GitHub:** click **Use this template**, clone your new repo, then:

```bash
python3 new_project.py --name "Botanical Atlas" --subject specimen --test-name Frame --in-place --git
```

**Option B — from a Lockstep checkout:**

```bash
python3 new_project.py --name "Botanical Atlas" --subject specimen \
  --dest ~/code/botanical-atlas --test-name Frame --git
```

Either way you get a self-contained project:

```
botanical-atlas/
├── CLAUDE.md                  ← the workflow Claude follows (TODOs mark what you customize)
├── project.json               ← models, API key names, output folder
├── prompts/gold_prompt_v1.md  ← your style bible (versioned)
├── prompts/subject_kb.md      ← verified facts per subject (ground truth)
├── scripts/generate.py        ← one image; --dry_run shows exactly what will be sent
├── scripts/generate_batch.py  ← batch API, ~50% cost
├── scripts/recolor_region.sh  ← recolor a flat area locally instead of re-rendering
└── specimens/_template/       ← prompts, lock list, and notes for each subject
```

Then open it in [Claude Code](https://claude.com/claude-code), add your Gemini API key, and run the calibration phase (PLAYBOOK § 3) before your first paid render.

## Requirements

- Python 3.9+
- `pip install google-genai Pillow`
- A Gemini API key with image-generation access
- Claude Code (or any Claude interface that can read `CLAUDE.md`)
