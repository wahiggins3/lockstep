import os
import sys
import json
import base64
import argparse
import time
import io
from datetime import datetime
from PIL import Image
from google import genai

# ==========================================
# {{PROJECT_NAME}} - BATCH IMAGE FACTORY
# Engine: Gemini Batch API (50% cost reduction)
# Stage 1 use case: queue multiple style-transfer
# jobs, submit, walk away.
# Settings come from project.json at the repo root.
# Built on Lockstep — https://github.com/wahiggins3/lockstep
# ==========================================
#
# USAGE:
#   python3 scripts/generate_batch.py --manifest batch_manifest.json [--submit | --status JOB_NAME | --fetch JOB_NAME]
#
# MANIFEST FORMAT (batch_manifest.json):
#   [
#     {
#       "name": "example_subject_STAGE1",
#       "sys_prompt_file": "{{SUBJECTS_DIR}}/example_subject/sys_prompt_stage1.txt",
#       "prompt_file": "{{SUBJECTS_DIR}}/example_subject/prompt_stage1_v1.txt",
#       "ref_image": "source_images/example_subject.png"
#     },
#     ...
#   ]
#
# WORKFLOW:
#   1. Build JSONL + submit:   --submit
#   2. Check status:           --status projects/.../batchJobs/12345
#   3. Download + save images: --fetch  projects/.../batchJobs/12345


SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT   = os.path.dirname(SCRIPTS_DIR)

with open(os.path.join(REPO_ROOT, "project.json")) as _f:
    CONFIG = json.load(_f)

BATCH_MODEL  = CONFIG["models"].get("batch", CONFIG["models"]["free"])
PROJECT_SLUG = CONFIG.get("project_slug", "project")
_base = os.path.expanduser(CONFIG.get("output_dir", "output"))
OUTPUT_DIR   = os.path.join(_base if os.path.isabs(_base) else os.path.join(REPO_ROOT, _base), "stage1")


def load_env():
    for env_path in (os.path.join(SCRIPTS_DIR, '.env'), os.path.join(REPO_ROOT, '.env')):
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ.setdefault(key.strip(), value.strip().strip("'").strip('"'))


def get_client():
    load_env()
    key_var = CONFIG["api_key_env"]["paid"]
    api_key = os.environ.get(key_var)
    if not api_key:
        print(f"❌ {key_var} not set (environment or .env)")
        sys.exit(1)
    return genai.Client(api_key=api_key)


def image_to_base64(image_path):
    """Load an image and return base64-encoded string + mime type."""
    with Image.open(image_path) as img:
        # Convert to RGB if needed (handles RGBA PNGs)
        if img.mode in ("RGBA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "RGBA":
                background.paste(img, mask=img.split()[3])
            else:
                background.paste(img)
            img = background
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8"), "image/png"


def build_jsonl(manifest, output_jsonl_path):
    """Build the JSONL request file from a manifest list."""
    lines = []
    for job in manifest:
        name = job["name"]
        print(f"  Building request for: {name}")

        # Load prompts
        with open(job["sys_prompt_file"], "r") as f:
            sys_prompt = f.read()
        with open(job["prompt_file"], "r") as f:
            user_prompt = f.read()

        full_text = f"SYSTEM INSTRUCTIONS:\n{sys_prompt}\n\nUSER REQUEST:\n{user_prompt}"

        # Build parts list — image(s) first, then text
        parts = []

        ref_images = job.get("ref_images") or []
        if job.get("ref_image"):
            ref_images = [job["ref_image"]] + ref_images

        for img_path in ref_images:
            if not os.path.exists(img_path):
                print(f"  ⚠️  Reference image not found, skipping: {img_path}")
                continue
            print(f"     Loading ref image: {img_path}")
            b64data, mime = image_to_base64(img_path)
            parts.append({
                "inline_data": {
                    "mime_type": mime,
                    "data": b64data
                }
            })

        parts.append({"text": full_text})

        request_obj = {
            "key": name,
            "request": {
                "contents": [
                    {
                        "role": "user",
                        "parts": parts
                    }
                ],
                "generation_config": {
                    "response_modalities": ["IMAGE"]
                }
            }
        }

        lines.append(json.dumps(request_obj))

    with open(output_jsonl_path, "w") as f:
        f.write("\n".join(lines))

    print(f"\n✅ JSONL written: {output_jsonl_path} ({len(lines)} requests)")
    return output_jsonl_path


def submit_batch(manifest_path):
    """Build JSONL, upload to File API, create batch job."""
    client = get_client()

    with open(manifest_path, "r") as f:
        manifest = json.load(f)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    jsonl_path = os.path.join(SCRIPTS_DIR, f"batch_requests_{timestamp}.jsonl")

    print(f"\n📦 Building JSONL from {len(manifest)} manifest entries...")
    build_jsonl(manifest, jsonl_path)

    print(f"\n⬆️  Uploading JSONL to Gemini File API...")
    batch_input = client.files.upload(
        file=jsonl_path,
        config={"mime_type": "application/jsonl"}
    )
    print(f"   File URI:  {batch_input.uri}")
    print(f"   File name: {batch_input.name}")

    display_name = f"{PROJECT_SLUG}_stage1_{timestamp}"
    print(f"\n🚀 Creating batch job: {display_name}")
    batch_job = client.batches.create(
        model=BATCH_MODEL,
        src=batch_input.name,
        config={"display_name": display_name}
    )

    print(f"\n✅ Batch job created!")
    print(f"   Job name:  {batch_job.name}")
    print(f"   State:     {batch_job.state}")
    print(f"\n💡 To check status:")
    print(f"   python3 scripts/generate_batch.py --status \"{batch_job.name}\"")
    print(f"\n💡 To fetch results when complete:")
    print(f"   python3 scripts/generate_batch.py --fetch \"{batch_job.name}\"")

    # Save job info for easy reference
    job_log_path = os.path.join(SCRIPTS_DIR, f"batch_job_{timestamp}.json")
    with open(job_log_path, "w") as f:
        json.dump({
            "job_name": batch_job.name,
            "display_name": display_name,
            "manifest": manifest_path,
            "jsonl": jsonl_path,
            "submitted": timestamp,
            "state": str(batch_job.state)
        }, f, indent=2)
    print(f"\n📋 Job info saved to: {job_log_path}")

    return batch_job.name


def check_status(job_name):
    """Check the current status of a batch job."""
    client = get_client()
    status = client.batches.get(name=job_name)
    print(f"\n📊 Batch Job Status")
    print(f"   Name:  {job_name}")
    print(f"   State: {status.state}")
    if hasattr(status, 'completed_count'):
        print(f"   Completed: {status.completed_count}")
    if hasattr(status, 'failed_count'):
        print(f"   Failed: {status.failed_count}")
    return status.state


def poll_and_fetch(job_name, poll_interval=60):
    """Poll until complete, then fetch results."""
    client = get_client()
    print(f"\n⏳ Polling batch job (every {poll_interval}s)...")

    while True:
        status = client.batches.get(name=job_name)
        state = str(status.state)
        print(f"   [{datetime.now().strftime('%H:%M:%S')}] State: {state}")

        if "SUCCEEDED" in state:
            print("✅ Job complete!")
            break
        elif "FAILED" in state or "CANCELLED" in state:
            print(f"❌ Job ended with state: {state}")
            sys.exit(1)

        time.sleep(poll_interval)

    fetch_results(job_name, status)


def fetch_results(job_name, status=None):
    """Download results and save images to <output_dir>/stage1/."""
    client = get_client()

    if status is None:
        status = client.batches.get(name=job_name)

    state = str(status.state)
    if "SUCCEEDED" not in state:
        print(f"❌ Job is not complete yet. Current state: {state}")
        print("   Run --status to check, or --poll to wait automatically.")
        sys.exit(1)

    print(f"\n⬇️  Fetching results for: {job_name}")

    # Get the output file URI
    output_uri = None
    if hasattr(status, 'dest') and status.dest:
        output_uri = status.dest
    elif hasattr(status, 'output_config'):
        output_uri = status.output_config

    if not output_uri:
        print("❌ Could not find output URI in batch job response.")
        print(f"   Full status: {status}")
        sys.exit(1)

    # Download the result JSONL
    print(f"   Output URI: {output_uri}")
    # output_uri is a BatchJobDestination object; extract the file_name string
    file_name = output_uri.file_name if hasattr(output_uri, 'file_name') else str(output_uri)
    print(f"   File name:  {file_name}")
    result_file = client.files.download(file=file_name)
    result_lines = result_file.decode("utf-8").strip().split("\n")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    saved = 0

    for line in result_lines:
        try:
            result = json.loads(line)
            key = result.get("key", f"unknown_{saved}")
            response = result.get("response", {})
            candidates = response.get("candidates", [])

            if not candidates:
                print(f"  ⚠️  No candidates for key: {key}")
                continue

            parts = candidates[0].get("content", {}).get("parts", [])
            for part in parts:
                # API returns camelCase "inlineData", not snake_case "inline_data"
                inline = part.get("inlineData") or part.get("inline_data")
                if inline:
                    img_bytes = base64.b64decode(inline["data"])
                    mime = inline.get("mimeType", inline.get("mime_type", "image/jpeg"))
                    ext = "jpg" if "jpeg" in mime else "png"
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = os.path.join(OUTPUT_DIR, f"{key}_batch_{timestamp}.{ext}")
                    with open(filename, "wb") as f:
                        f.write(img_bytes)
                    print(f"  ✅ Saved: {filename}")
                    saved += 1

        except Exception as e:
            print(f"  ❌ Error processing line: {e}")

    print(f"\n✅ Done. {saved} image(s) saved to {OUTPUT_DIR}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="{{PROJECT_NAME}} Batch Image Factory — Stage 1 bulk style transfer at 50% cost"
    )
    parser.add_argument("--manifest",  help="Path to JSON manifest file (list of Stage 1 jobs)")
    parser.add_argument("--submit",    action="store_true", help="Build JSONL and submit batch job")
    parser.add_argument("--status",    metavar="JOB_NAME",  help="Check status of a batch job")
    parser.add_argument("--poll",      metavar="JOB_NAME",  help="Poll until complete then fetch results")
    parser.add_argument("--fetch",     metavar="JOB_NAME",  help="Fetch + save results of a completed batch job")
    args = parser.parse_args()

    if args.submit:
        if not args.manifest:
            print("❌ --submit requires --manifest")
            sys.exit(1)
        submit_batch(args.manifest)

    elif args.status:
        check_status(args.status)

    elif args.poll:
        poll_and_fetch(args.poll)

    elif args.fetch:
        fetch_results(args.fetch)

    else:
        parser.print_help()
