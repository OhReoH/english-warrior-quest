"""批量 AI 3D 生成：提交 14 个角色任务，轮询并下载 GLB + 预览图。

凭据通过命令行 --token 传入（短时效），提交后任务在云端运行不依赖本地。
支持断点续跑：已下载的模型会跳过。

用法：
  python3 batch_generate_3d.py submit --token <ck_t_...> [--only heroes|monsters|all]
  python3 batch_generate_3d.py status --token <ck_t_...> [--only heroes|monsters|all]
  python3 batch_generate_3d.py download --token <ck_t_...> [--only heroes|monsters|all]
"""
import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys

import requests

SCRIPT = "/Applications/WorkBuddy.app/Contents/Resources/app.asar.unpacked/resources/plugins/workbuddy-builtin/skills/buddy-multimodal-generation/scripts/buddy-multimodal-generation.py"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "ai-models")
STATE_FILE = os.path.join(OUT_DIR, "batch_state.json")
os.makedirs(OUT_DIR, exist_ok=True)

# 14 个待生成角色：name -> (prompt, group)
ROLES = {
    "wizard": (
        "A highly detailed original 3D game character model of a young arcane mage boy, "
        "MOBA game art style, full body standing pose, deep blue star-patterned wizard robes "
        "with golden trim, a pointed wizard hat with star motifs, holding a slender staff "
        "topped with a glowing golden star, soft youthful face with curious expression, "
        "stylized 1:5 head-to-body proportions, collectible figurine quality, isolated on clean background",
        "heroes",
    ),
    "astronaut": (
        "A highly detailed original 3D game character model of a space explorer, "
        "MOBA game art style, full body standing pose, sleek purple and silver futuristic "
        "spacesuit with glowing panels, a large spherical transparent helmet showing a friendly face, "
        "a floating holographic ring around the waist, chunky boots, stylized 1:5 head-to-body "
        "proportions, collectible figurine quality, isolated on clean background",
        "heroes",
    ),
    "detective": (
        "A highly detailed original 3D game character model of a clever detective, "
        "MOBA game art style, full body standing pose, dark gray trench coat with golden yellow "
        "accents, a classic fedora hat, holding a large brass magnifying glass, sharp alert "
        "expression, stylized 1:5 head-to-body proportions, collectible figurine quality, "
        "isolated on clean background",
        "heroes",
    ),
    "cat": (
        "A highly detailed original 3D game character model of a cat scholar, "
        "MOBA game art style, full body standing pose, orange fur with cream markings, large "
        "pointy cat ears and a fluffy tail, wearing an academic graduation robe, holding an open "
        "book, round glasses, clever smile, stylized 1:5 head-to-body proportions, collectible "
        "figurine quality, isolated on clean background",
        "heroes",
    ),
    "panda": (
        "A highly detailed original 3D game character model of a panda martial artist, "
        "MOBA game art style, full body standing pose, black and white panda fur, wearing a "
        "monk robe, brown boxing gloves with golden trim, holding a bamboo staff, serene "
        "determined expression, stylized 1:5 head-to-body proportions, collectible figurine "
        "quality, isolated on clean background",
        "heroes",
    ),
    "tiger": (
        "A highly detailed original 3D game character model of a young tiger warrior, "
        "MOBA game art style, full body standing pose, orange fur with dark tiger stripes, "
        "wearing a beast-head shoulder armor, holding a massive decorated axe, fierce proud "
        "expression, stylized 1:5 head-to-body proportions, collectible figurine quality, "
        "isolated on clean background",
        "heroes",
    ),
    "letter": (
        "A highly detailed original 3D game character model of a cute floating letter sprite, "
        "game art style, a small friendly purple rounded cube creature with big expressive eyes, "
        "a golden letter A emblem glowing on its body, tiny arms and legs, playful cheerful "
        "expression, stylized chibi proportions, collectible figurine quality, isolated on clean background",
        "monsters",
    ),
    "dino": (
        "A highly detailed original 3D game character model of an adorable little dinosaur, "
        "game art style, full body standing pose, mint green scales with cream belly, small "
        "triangular back spikes, big round friendly eyes, short stubby arms, cute clumsy "
        "expression, stylized proportions, collectible figurine quality, isolated on clean background",
        "monsters",
    ),
    "wolf": (
        "A highly detailed original 3D game character model of a cartoon gray wolf, "
        "game art style, full body standing pose, slate gray and white fur, pointy ears, "
        "friendly clever eyes, fluffy tail, wearing a small blue collar, stylized proportions, "
        "collectible figurine quality, isolated on clean background",
        "monsters",
    ),
    "spider": (
        "A highly detailed original 3D game character model of a cute spider creature, "
        "game art style, dark slate blue body with red markings, large round friendly eyes, "
        "eight short curved legs, cheerful expression, stylized proportions, collectible "
        "figurine quality, isolated on clean background",
        "monsters",
    ),
    "dragon": (
        "A highly detailed original 3D game character model of a cute young dragon, "
        "game art style, full body standing pose, crimson red scales with golden horns and "
        "small wings, big bright eyes, a friendly smile, tiny claws, stylized proportions, "
        "collectible figurine quality, isolated on clean background",
        "monsters",
    ),
    "owl": (
        "A highly detailed original 3D game character model of a wise owl, "
        "game art style, full body standing pose, warm brown feathers with cream face, "
        "very large round amber eyes, small triangular beak, fluffy body, friendly scholarly "
        "expression, stylized proportions, collectible figurine quality, isolated on clean background",
        "monsters",
    ),
    "octopus": (
        "A highly detailed original 3D game character model of a cute pink octopus, "
        "game art style, soft pink body with lighter pink accents, large friendly eyes, "
        "eight curling tentacles, cheerful wave pose, stylized proportions, collectible "
        "figurine quality, isolated on clean background",
        "monsters",
    ),
    "unicorn": (
        "A highly detailed original 3D game character model of a majestic unicorn, "
        "game art style, full body standing pose, pearlescent white coat, a spiraling golden "
        "horn, flowing rainbow mane and tail, gentle noble eyes, stylized proportions, "
        "collectible figurine quality, isolated on clean background",
        "monsters",
    ),
}


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def selected(only):
    return {k: v for k, v in ROLES.items() if only == "all" or v[1] == only}


def run_script(args, token):
    cmd = [sys.executable, SCRIPT] + args + ["--token", token]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return p.returncode, p.stdout, p.stderr


def submit(role, prompt, token):
    code, out, err = run_script(["3d", prompt, "--enable-pbr", "--no-poll"], token)
    if code != 0:
        return role, None, f"submit failed: {err[-500:]}"
    try:
        job = json.loads(out)
        return role, job.get("job_id"), None
    except Exception as e:
        return role, None, f"parse failed: {e} {out[-300:]}"


def cmd_submit(token, only):
    state = load_state()
    todo = [(k, v[0]) for k, v in selected(only).items()
            if not state.get(k, {}).get("glb") and not state.get(k, {}).get("job_id")]
    print(f"[submit] {len(todo)} roles", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(submit, k, p, token) for k, p in todo]
        for fut in concurrent.futures.as_completed(futs):
            role, job_id, err = fut.result()
            entry = state.setdefault(role, {})
            if job_id:
                entry["job_id"] = job_id
                entry["status"] = "SUBMITTED"
                print(f"[submit] OK {role} -> {job_id}", flush=True)
            else:
                entry["status"] = "SUBMIT_ERROR"
                entry["error"] = err
                print(f"[submit] FAIL {role}: {err}", flush=True)
            save_state(state)


def query_one(role, job_id, token):
    code, out, err = run_script(["status", job_id, "--type", "3d"], token)
    if code != 0:
        return role, "QUERY_ERROR", None, err[-300:]
    try:
        data = json.loads(out)
        status = data.get("status", "")
        raw = data.get("raw_result", {})
        glb = None
        preview = None
        for f in raw.get("ResultFile3Ds", []):
            if f.get("Type") == "GLB":
                glb = {"url": f.get("Url"), "preview": f.get("PreviewImageUrl")}
        return role, status, glb, None
    except Exception as e:
        return role, "PARSE_ERROR", None, str(e)


def cmd_status(token, only):
    state = load_state()
    todo = [(k, v["job_id"]) for k, v in state.items()
            if v.get("job_id") and not v.get("glb")
            and (only == "all" or ROLES[k][1] == only)]
    print(f"[status] {len(todo)} jobs", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(query_one, k, j, token) for k, j in todo]
        for fut in concurrent.futures.as_completed(futs):
            role, status, glb, err = fut.result()
            entry = state[role]
            entry["status"] = status
            if glb:
                entry["urls"] = glb
                print(f"[status] {role} DONE", flush=True)
            elif err:
                entry["query_error"] = err
                print(f"[status] {role} {status} err={err[:100]}", flush=True)
            else:
                print(f"[status] {role} {status}", flush=True)
            save_state(state)


def download_one(role, urls):
    try:
        glb = requests.get(urls["url"], timeout=300)
        glb_path = os.path.join(OUT_DIR, f"ai-{role}.glb")
        with open(glb_path, "wb") as f:
            f.write(glb.content)
        if urls.get("preview"):
            img = requests.get(urls["preview"], timeout=120)
            img_path = os.path.join(OUT_DIR, f"ai-{role}_preview.png")
            with open(img_path, "wb") as f:
                f.write(img.content)
        return role, glb_path, len(glb.content), None
    except Exception as e:
        return role, None, 0, str(e)


def cmd_download(only):
    state = load_state()
    todo = [(k, v["urls"]) for k, v in state.items()
            if v.get("urls") and not v.get("glb")
            and (only == "all" or ROLES[k][1] == only)]
    print(f"[download] {len(todo)} models", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(download_one, k, u) for k, u in todo]
        for fut in concurrent.futures.as_completed(futs):
            role, path, size, err = fut.result()
            if path:
                state[role]["glb"] = path
                state[role]["size"] = size
                print(f"[download] OK {role} {size//1024//1024}MB", flush=True)
            else:
                print(f"[download] FAIL {role}: {err}", flush=True)
            save_state(state)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["submit", "status", "download", "list"])
    ap.add_argument("--token", default="")
    ap.add_argument("--only", default="all", choices=["all", "heroes", "monsters"])
    args = ap.parse_args()
    if args.command == "list":
        state = load_state()
        for k, (_, grp) in ROLES.items():
            e = state.get(k, {})
            print(f"{k:12s} {grp:8s} status={e.get('status','-'):12s} "
                  f"job={e.get('job_id','-')} glb={'Y' if e.get('glb') else 'N'}")
        return
    if not args.token.startswith("ck_t_"):
        print("ERROR: --token required", file=sys.stderr)
        sys.exit(1)
    if args.command == "submit":
        cmd_submit(args.token, args.only)
    elif args.command == "status":
        cmd_status(args.token, args.only)
    elif args.command == "download":
        cmd_download(args.only)


if __name__ == "__main__":
    main()
