import os
import sys
import json
import argparse
import io
from datetime import datetime

# ==========================================
# {{PROJECT_NAME}} - IMAGE FACTORY
# Built on Lockstep — https://github.com/wahiggins3/lockstep
# Engine: Gemini image models + reference images
# Two-Stage Pipeline Support (--stage 1 / 2)
# All project-specific settings live in project.json at the repo root.
# ==========================================

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPTS_DIR)


def load_config():
    config_path = os.path.join(REPO_ROOT, "project.json")
    if not os.path.exists(config_path):
        print(f"Error: project.json not found at {config_path}")
        sys.exit(1)
    with open(config_path) as f:
        return json.load(f)


def load_env():
    """Load KEY=VALUE pairs from .env files without overriding real environment variables."""
    for env_path in (os.path.join(SCRIPTS_DIR, ".env"), os.path.join(REPO_ROOT, ".env")):
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        os.environ.setdefault(key.strip(), value.strip().strip("'").strip('"'))


def resolve_output_dir(config, stage):
    base = os.path.expanduser(config.get("output_dir", "output"))
    if not os.path.isabs(base):
        base = os.path.join(REPO_ROOT, base)
    return os.path.join(base, "stage1") if stage == 1 else base


def build_prompt(config, prompt_text, sys_prompt_text, has_refs, stage):
    gem_instructions = sys_prompt_text or config.get("default_persona", "Act as an expert illustrator.")
    full_prompt = f"SYSTEM INSTRUCTIONS:\n{gem_instructions}\n\nUSER REQUEST:\n{prompt_text}"
    # Stage 1 (style conversion) defines its own structural truth rules in the system prompt.
    if has_refs and stage != 1 and config.get("reference_instruction"):
        full_prompt += f"\n\n{config['reference_instruction']}"
    return full_prompt


def generate_image(prompt_text, output_name, tier="paid", sys_prompt_text=None, ref_image_paths=None,
                   stage=None, model_override=None, dry_run=False, prompt_files=None):
    config = load_config()
    ref_image_paths = ref_image_paths or []

    for ref_path in ref_image_paths:
        if not os.path.exists(ref_path):
            print(f"Error: Reference image not found at {ref_path}")
            sys.exit(1)

    model_name = model_override or config["models"][tier]
    full_prompt = build_prompt(config, prompt_text, sys_prompt_text, bool(ref_image_paths), stage)
    stage_label = f" [STAGE {stage}]" if stage else ""

    print(f"Executing Generation for: {output_name}{stage_label}")
    print(f"Engine: Gemini API ({model_name}) - {tier.upper()} TIER KEY")

    if dry_run:
        print("\n----- DRY RUN: no API call made. Assembled request below. -----")
        for ref_path in ref_image_paths:
            print(f"[IMAGE] {ref_path}")
        print(full_prompt)
        print(f"\n----- Prompt length: {len(full_prompt)} chars -----")
        return

    load_env()
    key_var = config["api_key_env"][tier]
    api_key = os.environ.get(key_var)
    if not api_key:
        print(f"Error: {key_var} not set (environment or .env)")
        sys.exit(1)

    from PIL import Image
    from google import genai

    client = genai.Client(api_key=api_key)

    contents = []
    for ref_path in ref_image_paths:
        print(f"Loading reference image: {ref_path}")
        contents.append(Image.open(ref_path))
    contents.append(full_prompt)

    try:
        print(f"Requesting generation using {model_name}...")
        response = client.models.generate_content(model=model_name, contents=contents)

        if getattr(response, "candidates", None):
            for part in response.candidates[0].content.parts:
                if getattr(part, "inline_data", None):
                    output_dir = resolve_output_dir(config, stage)
                    os.makedirs(output_dir, exist_ok=True)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    stem = os.path.join(output_dir, f"{output_name}_{tier}_{timestamp}")

                    Image.open(io.BytesIO(part.inline_data.data)).save(f"{stem}.png")

                    # Sidecar log: which prompts/refs/model produced this image.
                    with open(f"{stem}.json", "w") as f:
                        json.dump({
                            "name": output_name,
                            "model": model_name,
                            "tier": tier,
                            "stage": stage,
                            "ref_images": ref_image_paths,
                            "prompt_files": prompt_files or {},
                            "generated": timestamp,
                        }, f, indent=2)

                    print(f"✅ Success! Image saved to: {stem}.png")
                    return
            print(f"❌ No inline_data found in parts. Response: {response}")
        else:
            print(f"❌ No candidates returned. Response: {response}")
    except Exception as e:
        print(f"\n❌ Gemini API Error: {str(e)}")
    sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="{{PROJECT_NAME}} Image Factory")
    parser.add_argument("--prompt", required=False)
    parser.add_argument("--prompt_file", required=False)
    parser.add_argument("--sys_prompt_file", required=False)
    parser.add_argument("--ref_image", required=False, action="append", dest="ref_images",
                        help="Path to a reference image. Repeatable for reference stacking "
                             "(e.g. structural photo + style reference).")
    parser.add_argument("--name", required=True)
    parser.add_argument("--tier", choices=["free", "paid"], default="paid")
    parser.add_argument("--stage", type=int, choices=[1, 2], default=None,
                        help="1=style conversion (output to <output_dir>/stage1/, no reference instruction appended), "
                             "2=full composition (standard behavior). Omit for standard single-stage pipeline.")
    parser.add_argument("--model", required=False, default=None,
                        help="Override the model configured for the selected tier in project.json.")
    parser.add_argument("--dry_run", action="store_true",
                        help="Print the assembled request and exit without calling the API (free pre-flight).")
    args = parser.parse_args()

    prompt = args.prompt
    if args.prompt_file:
        with open(args.prompt_file, "r") as f:
            prompt = f.read()
    if not prompt:
        parser.error("one of --prompt or --prompt_file is required")

    sys_prompt = None
    if args.sys_prompt_file:
        with open(args.sys_prompt_file, "r") as f:
            sys_prompt = f.read()

    generate_image(prompt, args.name, args.tier, sys_prompt, args.ref_images or [], args.stage, args.model,
                   args.dry_run, {"sys_prompt_file": args.sys_prompt_file, "prompt_file": args.prompt_file})
