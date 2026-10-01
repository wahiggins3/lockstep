#!/usr/bin/env python3
"""
Lockstep — build a new image-generation project (a "construct") from the template.

Usage:
  # Create a new project directory from a Lockstep checkout
  python3 new_project.py --name "Botanical Atlas" --subject specimen --dest ~/code/botanical-atlas --git

  # Or: "Use this template" on GitHub, clone your copy, then convert it in place
  python3 new_project.py --name "Botanical Atlas" --subject specimen --in-place
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date

LOCKSTEP_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(LOCKSTEP_DIR, "template")
LOCKSTEP_FILES = ["README.md", "PLAYBOOK.md", "new_project.py", "template", ".gitignore"]
TEXT_EXTENSIONS = {".md", ".txt", ".py", ".json", ".example", ".gitignore"}


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def fill_placeholders(root_dir, replacements):
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d != ".git"]
        for fname in files:
            if os.path.splitext(fname)[1] not in TEXT_EXTENSIONS and fname not in TEXT_EXTENSIONS:
                continue
            path = os.path.join(root, fname)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            for key, value in replacements.items():
                content = content.replace(key, value)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)


def build_construct(staging, subjects_dir, replacements):
    """Copy the template into `staging` and fill it in."""
    shutil.copytree(TEMPLATE_DIR, staging, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    if subjects_dir != "subjects":
        os.rename(os.path.join(staging, "subjects"), os.path.join(staging, subjects_dir))
    fill_placeholders(staging, replacements)
    os.makedirs(os.path.join(staging, "source_images"), exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Lockstep — scaffold a new image pipeline project.")
    parser.add_argument("--name", required=True, help='Project display name, e.g. "Botanical Atlas"')
    parser.add_argument("--subject", required=True,
                        help='Singular noun for the thing each image depicts, e.g. "device", "specimen", "car"')
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--dest", help="Directory to create (must not exist)")
    target.add_argument("--in-place", action="store_true",
                        help="Convert this Lockstep checkout into the project (for repos made with 'Use this template')")
    parser.add_argument("--subjects-dir", help='Per-subject working folder name (default: --subject + "s")')
    parser.add_argument("--slug", help="Project slug (default: derived from --name)")
    parser.add_argument("--test-name", default="Poster",
                        help='Name of the quality test every image must pass (default: "Poster" → "The Poster Test")')
    parser.add_argument("--git", action="store_true", help="Commit the result (runs git init first when using --dest)")
    args = parser.parse_args()

    subject = args.subject.strip().lower().replace(" ", "_")
    subjects_dir = args.subjects_dir or f"{subject}s"
    replacements = {
        "{{PROJECT_NAME_UPPER}}": args.name.upper(),
        "{{PROJECT_NAME}}": args.name,
        "{{PROJECT_SLUG}}": args.slug or slugify(args.name),
        "{{SUBJECTS_DIR}}": subjects_dir,
        "{{SUBJECT}}": subject,
        "{{OUTPUT_TEST}}": args.test_name,
        "{{YEAR}}": str(date.today().year),
    }

    if args.in_place:
        dest = LOCKSTEP_DIR
        if not os.path.isdir(TEMPLATE_DIR):
            sys.exit("Error: template/ not found — this checkout has already been converted")
        with tempfile.TemporaryDirectory() as tmp:
            staging = os.path.join(tmp, "construct")
            build_construct(staging, subjects_dir, replacements)
            for name in LOCKSTEP_FILES:
                path = os.path.join(dest, name)
                if os.path.isdir(path):
                    shutil.rmtree(path)
                elif os.path.exists(path):
                    os.remove(path)
            for name in os.listdir(staging):
                target_path = os.path.join(dest, name)
                if os.path.exists(target_path):
                    sys.exit(f"Error: {target_path} already exists; aborting before overwrite")
                shutil.move(os.path.join(staging, name), target_path)
    else:
        dest = os.path.abspath(os.path.expanduser(args.dest))
        if os.path.exists(dest):
            sys.exit(f"Error: {dest} already exists")
        build_construct(dest, subjects_dir, replacements)
        if args.git:
            subprocess.run(["git", "init", "-q"], cwd=dest, check=True)

    if args.git:
        subprocess.run(["git", "add", "-A"], cwd=dest, check=True)
        subprocess.run(["git", "commit", "-q", "-m", f"Construct {args.name} from Lockstep"], cwd=dest, check=True)

    print(f"✅ Construct created: {args.name} at {dest}")
    print("Next steps (see Lockstep's PLAYBOOK.md):")
    print("  1. Fill the TODOs in CLAUDE.md and prompts/gold_prompt_v1.md (calibration phase)")
    print("  2. Add API keys: cp .env.example .env")
    print(f"  3. Open the project in Claude Code and ask for your first {subject}")


if __name__ == "__main__":
    main()
