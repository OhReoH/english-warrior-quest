"""Meshy text-to-3D 批量生成：替换剩余 12 个角色模型。

依赖：requests（已安装）。
API 文档：https://docs.meshy.ai/en/api/text-to-3d

流程（v2 两步）：
  1. preview 任务：无贴图网格，先看造型（便宜，可选，--skip-preview 时自动跑）
  2. refine 任务：给 preview 上 PBR 贴图，产出 GLB
脚本默认直接 preview -> refine 全自动串联，产物下载到 ai-models/，
状态记录在 ai-models/meshy_state.json，支持断点续跑（已完成自动跳过）。

用法：
  export MESHY_API_KEY=<你的key>          # 或 --key 参数
  python3 meshy_generate.py run [--only all|heroes|monsters] [--concurrency 1]
  python3 meshy_generate.py status
  python3 meshy_generate.py download

成本提示（2026-11）：preview 约 5-10 积分，refine 约 10-30 积分/个；
Free 计划无 API 权限，最低需 Pro（$20/月，1000 积分）。
"""
import argparse
import json
import os
import sys
import time

import requests

API_BASE = "https://api.meshy.ai/openapi/v2/text-to-3d"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "ai-models")
STATE_FILE = os.path.join(OUT_DIR, "meshy_state.json")
os.makedirs(OUT_DIR, exist_ok=True)

# 复用与混元通路一致的 14 个角色提示词（混元已完成 hero/fox/wizard/detective，
# meshy 默认只跑其余 12 个；已完成状态会自动跳过）
from batch_generate_3d import ROLES  # noqa: E402

POLL_INTERVAL = 10          # 秒
PREVIEW_TIMEOUT = 30 * 60   # 秒
REFINE_TIMEOUT = 40 * 60    # 秒


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def api_headers(key):
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def create_task(key, payload):
    r = requests.post(API_BASE, headers=api_headers(key), json=payload, timeout=60)
    if r.status_code == 429:
        msg = r.json().get("message", "rate limited")
        return None, f"429 {msg}"
    if r.status_code == 402:
        return None, f"402 {r.json().get('message', 'insufficient credits / plan')}"
    if not r.ok:
        return None, f"{r.status_code} {r.text[:200]}"
    return r.json().get("result"), None


def get_task(key, task_id):
    r = requests.get(f"{API_BASE}/{task_id}", headers=api_headers(key), timeout=60)
    if not r.ok:
        return None, f"{r.status_code} {r.text[:200]}"
    return r.json(), None


def wait_for(key, task_id, timeout, label):
    start = time.time()
    while time.time() - start < timeout:
        data, err = get_task(key, task_id)
        if err:
            print(f"[{label}] poll error: {err}", flush=True)
        else:
            status = data.get("status")
            if status == "SUCCEEDED":
                return data, None
            if status in ("FAILED", "CANCELED"):
                return None, f"{status}: {data.get('error', '')}"
            progress = data.get("progress", 0)
            print(f"[{label}] {status} {progress}%", flush=True)
        time.sleep(POLL_INTERVAL)
    return None, "TIMEOUT"


def run_role(key, role, prompt, skip_preview):
    """preview -> refine，返回 (glb_url, preview_thumb_url, err)。"""
    state = load_state()
    entry = state.setdefault(role, {})

    preview_id = entry.get("preview_task")
    if not preview_id and not skip_preview:
        preview_id, err = create_task(key, {
            "mode": "preview",
            "prompt": prompt,
            "ai_model": "meshy-7.1",
            "target_polycount": 30000,
            "target_formats": ["glb"],
        })
        if err:
            entry["status"] = "PREVIEW_FAIL"
            entry["error"] = err
            save_state(state)
            return None, None, f"preview submit: {err}"
        entry["preview_task"] = preview_id
        entry["status"] = "PREVIEWING"
        save_state(state)
        print(f"[{role}] preview submitted {preview_id}", flush=True)
        data, err = wait_for(key, preview_id, PREVIEW_TIMEOUT, f"{role}/preview")
        if err:
            entry["status"] = "PREVIEW_FAILED"
            entry["error"] = err
            save_state(state)
            return None, None, err

    refine_id = entry.get("refine_task")
    if not refine_id:
        refine_id, err = create_task(key, {
            "mode": "refine",
            "preview_task_id": preview_id,
            "enable_pbr": True,
            "texture_resolution": "2k",
            "target_formats": ["glb"],
        })
        if err:
            entry["status"] = "REFINE_FAIL"
            entry["error"] = err
            save_state(state)
            return None, None, f"refine submit: {err}"
        entry["refine_task"] = refine_id
        entry["status"] = "REFINING"
        save_state(state)
        print(f"[{role}] refine submitted {refine_id}", flush=True)

    data, err = wait_for(key, refine_id, REFINE_TIMEOUT, f"{role}/refine")
    if err:
        entry["status"] = "REFINE_FAILED"
        entry["error"] = err
        save_state(state)
        return None, None, err

    urls = data.get("model_urls", {})
    thumbnail = data.get("thumbnail_url")
    glb_url = urls.get("glb")
    entry["status"] = "SUCCEEDED"
    entry["glb_url"] = glb_url
    entry["preview_url"] = thumbnail
    entry["raw_credit_consumed"] = data.get("credit_consumed")
    save_state(state)
    return glb_url, thumbnail, None


def already_have(role):
    """混元通路已产出的 ai-<role>.glb 也算完成，避免重复扣积分。"""
    return (os.path.exists(os.path.join(OUT_DIR, f"meshy-{role}.glb"))
            or os.path.exists(os.path.join(OUT_DIR, f"ai-{role}.glb")))


def cmd_run(key, only, concurrency, skip_preview, force):
    state = load_state()
    todo = [(k, v[0]) for k, v in ROLES.items()
            if (only == "all" or v[1] == only)
            and not state.get(k, {}).get("glb")
            and (force or not already_have(k))]
    print(f"[run] {len(todo)} roles to generate", flush=True)
    if not todo:
        print("[run] nothing to do", flush=True)
        return

    # Meshy 限的是并发任务数（Free=1，Pro=10）。简单起见串行；
    # concurrency>1 时用线程池。
    if concurrency <= 1:
        for k, prompt in todo:
            glb_url, thumb, err = run_role(key, k, prompt, skip_preview)
            if err:
                print(f"[run] FAIL {k}: {err}", flush=True)
                break
            print(f"[run] DONE {k}", flush=True)
    else:
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
            futs = {ex.submit(run_role, key, k, p, skip_preview): k for k, p in todo}
            for fut in concurrent.futures.as_completed(futs):
                k = futs[fut]
                _, _, err = fut.result()
                print(f"[run] {'FAIL ' + k + ': ' + err if err else 'DONE ' + k}", flush=True)


def cmd_download(only):
    state = load_state()
    for k, entry in state.items():
        if ROLES[k][1] != only and only != "all":
            continue
        if entry.get("glb") or not entry.get("glb_url"):
            continue
        try:
            r = requests.get(entry["glb_url"], timeout=300)
            r.raise_for_status()
            path = os.path.join(OUT_DIR, f"meshy-{k}.glb")
            with open(path, "wb") as f:
                f.write(r.content)
            entry["glb"] = path
            entry["size"] = len(r.content)
            if entry.get("preview_url"):
                img = requests.get(entry["preview_url"], timeout=120)
                if img.ok:
                    with open(os.path.join(OUT_DIR, f"meshy-{k}_preview.png"), "wb") as f:
                        f.write(img.content)
            print(f"[download] OK {k} {len(r.content)//1024//1024}MB", flush=True)
        except Exception as e:
            print(f"[download] FAIL {k}: {e}", flush=True)
        save_state(state)


def cmd_status():
    state = load_state()
    for k, (_, grp) in ROLES.items():
        e = state.get(k, {})
        if e.get("glb"):
            done = "Y"
        elif already_have(k):
            done = "Y(混元)"
        else:
            done = "N"
        print(f"{k:12s} {grp:8s} status={e.get('status','-'):16s} glb={done}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["run", "download", "status"])
    ap.add_argument("--key", default=os.environ.get("MESHY_API_KEY", ""))
    ap.add_argument("--only", default="all", choices=["all", "heroes", "monsters"])
    ap.add_argument("--concurrency", type=int, default=1)
    ap.add_argument("--skip-preview", action="store_true",
                    help="跳过便宜的 preview 步骤，直接 refine（需已有 preview_task）")
    ap.add_argument("--force", action="store_true",
                    help="即使混元已有该角色产物也重新生成")
    args = ap.parse_args()

    if args.command == "status":
        cmd_status()
        return
    if args.command == "download":
        cmd_download(args.only)
        return
    if not args.key:
        print("ERROR: 需要 MESHY_API_KEY 环境变量或 --key 参数", file=sys.stderr)
        sys.exit(1)
    cmd_run(args.key, args.only, args.concurrency, args.skip_preview, args.force)


if __name__ == "__main__":
    main()
