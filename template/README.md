# {{PROJECT_NAME}} — Image Generation Pipeline

Claude writes the prompts; the Gemini image API renders; William reviews; the lock list carries what's correct into the next iteration.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # or export GEMINI_API_KEY_PAID / GEMINI_API_KEY_FREE
```

## Quick Start

```bash
cp -r {{SUBJECTS_DIR}}/_template {{SUBJECTS_DIR}}/my_first_{{SUBJECT}}
# ...ask Claude to run the audit and fill in the prompts...

python3 scripts/generate.py \
  --sys_prompt_file {{SUBJECTS_DIR}}/my_first_{{SUBJECT}}/sys_prompt.txt \
  --prompt_file {{SUBJECTS_DIR}}/my_first_{{SUBJECT}}/prompt_v1.txt \
  --ref_image source_images/my_first_{{SUBJECT}}.png \
  --name "my_first_{{SUBJECT}}_v1" \
  --tier paid --dry_run      # drop --dry_run to spend the API call
```

Images land in `output/` (Stage 1 in `output/stage1/`), each with a `.json` sidecar recording the prompts and model used.

See `CLAUDE.md` for the full workflow.
