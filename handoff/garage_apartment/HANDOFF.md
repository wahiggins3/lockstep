# Handoff: garage apartment site insertion (Lockstep, two-stage style)

Picked up from a cloud session that couldn't render (no Gemini key there).
Everything below is ready. Only step 4 remains: run the first paid render.

## Goal
Photoreal edit of a drone photo of William's north Georgia mountain property.
Replace the small green-roofed shed (middle-right of the photo, in a clearing
surrounded by trees) with a two-story garage apartment based on
coolhouseplans.com plan 40837, and add a gravel driveway running east to the
paved road on the right side of the photo.

## Plan 40837 specs (from William)
32'0" W x 31'0" D, 2 stories, drive-under 2-car garage (625 sq ft),
992 sq ft upper living, 2 bed / 2 bath, 3:12 single-slope (shed) roof,
max ridge 30'4", 2nd-floor balcony/deck. Exterior per render: charcoal lap
siding, cedar fascia and timber brackets, split-face stone base and piers,
black cable-rail deck.

## Decisions made
- Orientation: the front faces EAST, toward the new drive. The front has the
  garage door, the upper window wall and the deck.
- Placement: magenta box and yellow drive line in 02_placement_guide.jpg
  (William hasn't flagged any changes). The box at the 32-ft scale was checked
  against an estimated ~14-ft shed.
- Sits on existing grade (clearing looks flat). Possible later variant: tuck
  into the slope as a true drive-under.

## Files
- 01_site_clean.jpg: original drone photo (the canvas, structural truth)
- 02_placement_guide.jpg: same photo with edit zones marked (position only)
- 03_design_ref.jpg: plan 40837 rendering (design truth)
- sys_prompt.txt: hard rules (photo is truth, remove markers, match light and angle, isolation)
- prompt_v1.txt: the shot list for Edit A (building) and Edit B (driveway)
- lock_list.md: empty, so fill it after reviewing v1

## Next steps
1. Copy this folder into the Lockstep project that has a working scripts/generate.py and Gemini key.
2. Dry run, then render (paths relative to that project):
   python3 scripts/generate.py \
     --sys_prompt_file garage_apartment/sys_prompt.txt \
     --prompt_file garage_apartment/prompt_v1.txt \
     --ref_image garage_apartment/01_site_clean.jpg \
     --ref_image garage_apartment/02_placement_guide.jpg \
     --ref_image garage_apartment/03_design_ref.jpg \
     --name garage_apt_v1 --tier paid --dry_run
3. Drop --dry_run and run it.
4. Review against the photo and the plan: 🟢 lock / 🟡 close / 🔴 wrong / 🆕 new.
   Watch for leftover magenta or yellow, a ground-level view instead of an aerial
   one, wrong scale, removed trees, and changes outside the edit zones.
5. Write prompt_v2.txt in the three sections (LOCK LIST / 2–3 CORRECTIONS /
   FINAL REMINDERS) and keep iterating.
