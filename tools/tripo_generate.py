"""Tripo text-to-model 批量生成（官方 v3 API）。

注意：本机网络对 openapi.tripo3d.ai 存在 DNS 污染 + 443 阻断，直连会失败。
若本机已开代理，用 --proxy http://127.0.0.1:PORT 走代理即可跑通。

用法：
  export TRIPO_API_KEY="tsk_..."
  python3 tripo_generate.py run [--only all|heroes|monsters] [--concurrency 8]
  python3 tripo_generate.py status
  python3 tripo_generate.py download      # GLB 直链 5 分钟过期，必须尽快下载

产物 ai-models/tripo-<role>.glb，状态 ai-models/tripo_state.json。
batch_optimize_ai.py 已支持 tripo- 前缀（不减面、只归一化高度与贴图）。
"""
import argparse
import concurrent.futures
import json
import os
import sys
import time

import requests

BASE = "https://openapi.tripo3d.ai/v3"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "ai-models")
STATE_FILE = os.path.join(OUT_DIR, "tripo_state.json")
os.makedirs(OUT_DIR, exist_ok=True)

from batch_generate_3d import ROLES  # noqa: E402

MODEL = "v3.1-20260211"        # Tripo H 系列当前推荐版本
FACE_LIMIT = 50000             # 网页可用；文档建议 Web 10k-50k
POLL_INTERVAL = 3
POLL_MAX = 300                 # 300 * 3s = 15 分钟


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def session(proxy):
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {os.environ['TRIPO_API_KEY']}",
                     "Content-Type": "application/json"})
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    else:
        # 忽略环境里的沙箱代理，避免被劫持
        s.trust_env = False
    return s


def already_have(role):
    for p in ("tripo-", "fal-", "meshy-", "ai-"):
        if os.path.exists(os.path.join(OUT_DIR, f"{p}{role}.glb")):
            return True
    return False


def create_task(s, prompt):
    body = {"prompt": prompt, "model": MODEL, "face_limit": FACE_LIMIT,
            "pbr": True, "texture": True, "texture_quality": "detailed"}
    r = s.post(f"{BASE}/generation/text-to-model", json=body, timeout=60)
    data = r.json() if r.content else {}
    if r.status_code == 429:
        retry = r.headers.get("Retry-After", "30")
        return None, f"429 code={data.get('code')} {data.get('message','')} retry_after={retry}"
    if data.get("code") != 0:
        return None, f"HTTP {r.status_code} code={data.get('code')} {data.get('message','')}"
    return data["data"]["task_id"], None


def poll(s, task_id, label):
    for _ in range(POLL_MAX):
        r = s.get(f"{BASE}/tasks/{task_id}", timeout=30)
        data = r.json() if r.content else {}
        d = data.get("data") or {}
        status = d.get("status")
        if status == "success":
            return d, None
        if status in ("failed", "cancelled", "banned", "expired"):
            return None, f"{status}: {d.get('error') or data.get('message','')}"
        print(f"[{label}] {status} {d.get('progress', 0)}%", flush=True)
        time.sleep(POLL_INTERVAL)
    return None, "TIMEOUT"


def run_one(s, role, prompt):
    state = load_state()
    entry = state.setdefault(role, {})
    task_id = entry.get("task_id")
    if not task_id:
        task_id, err = create_task(s, prompt)
        if err:
            entry["status"] = "SUBMIT_FAIL"
            entry["error"] = err
            save_state(state)
            return err
        entry["task_id"] = task_id
        entry["status"] = "RUNNING"
        save_state(state)
        print(f"[{role}] task {task_id}", flush=True)

    d, err = poll(s, task_id, role)
    if err:
        entry["status"] = "FAILED"
        entry["error"] = err
        save_state(state)
        return err

    out = d.get("output") or {}
    entry["status"] = "SUCCEEDED"
    entry["model_url"] = out.get("model_url")
    entry["preview_url"] = out.get("rendered_image_url")
    save_state(state)

    # GLB 直链 5 分钟过期：立刻下载
    try:
        r = s.get(entry["model_url"], timeout=300)
        r.raise_for_status()
        path = os.path.join(OUT_DIR, f"tripo-{role}.glb")
        with open(path, "wb") as f:
            f.write(r.content)
        entry["glb"] = path
        entry["size"] = len(r.content)
        if entry.get("preview_url"):
            try:
                img = s.get(entry["preview_url"], timeout=120)
                if img.ok:
                    with open(os.path.join(OUT_DIR, f"tripo-{role}_preview.png"), "wb") as f:
                        f.write(img.content)
            except Exception:
                pass
        save_state(state)
        print(f"[{role}] downloaded {len(r.content)//1024}KB", flush=True)
    except Exception as e:
        entry["status"] = "DOWNLOAD_FAIL"
        entry["error"] = str(e)
        save_state(state)
        return str(e)
    return None


def cmd_run(only, concurrency, force):
    if not os.environ.get("TRIPO_API_KEY"):
        print("ERROR: 需要 TRIPO_API_KEY 环境变量", file=sys.stderr)
        sys.exit(1)
    s = session(os.environ.get("TRIPO_PROXY"))
    state = load_state()
    todo = [(k, v[0]) for k, v in ROLES.items()
            if (only == "all" or v[1] == only) and (force or not already_have(k))]
    print(f"[run] {len(todo)} roles, concurrency={concurrency}", flush=True)
    if not todo:
        print("[run] nothing to do", flush=True)
        return
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futs = {ex.submit(run_one, s, k, p): k for k, p in todo}
        for fut in concurrent.futures.as_completed(futs):
            k = futs[fut]
            err = fut.result()
            print(f"[run] {'FAIL ' + k + ': ' + err if err else 'DONE ' + k}", flush=True)


def cmd_status():
    state = load_state()
    for k, (_, grp) in ROLES.items():
        e = state.get(k, {})
        done = "Y" if e.get("glb") else ("Y(已有)" if already_have(k) else "N")
        print(f"{k:12s} {grp:8s} status={e.get('status','-'):14s} glb={done}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["run", "status"])
    ap.add_argument("--only", default="all", choices=["all", "heroes", "monsters"])
    ap.add_argument("--concurrency", type=int, default=8,
                    help="Tripo H 系列默认并发 10")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if args.command == "status":
        cmd_status()
    else:
        cmd_run(args.only, args.concurrency, args.force)


if __name__ == "__main__":
    main()
