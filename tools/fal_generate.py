"""fal.ai 批量 3D 生成（Tripo H3.1 / 混元 3D v3.1 Pro 托管端点）。

为什么走 fal：本机网络无法直连 openapi.tripo3d.ai（DNS 污染 + TCP 443 被阻断），
但 fal.ai 官方托管了 Tripo 的模型，fal.run 可达。

用法：
  export FAL_KEY="fal_xxxxxxxx"
  python3 fal_generate.py run [--only all|heroes|monsters] [--provider tripo|hunyuan]
  python3 fal_generate.py status
  python3 fal_generate.py download

provider 对应的端点：
  tripo   -> fal-ai/tripo3d/h3.1/text-to-3d
  hunyuan -> fal-ai/hunyuan-3d/v3.1/pro/text-to-3d

产物下载到 ai-models/fal-<role>.glb，状态存 ai-models/fal_state.json。
之后用 batch_optimize_ai.py 归一化压缩（该脚本已支持 fal- 前缀）。
"""
import argparse
import json
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "ai-models")
STATE_FILE = os.path.join(OUT_DIR, "fal_state.json")
os.makedirs(OUT_DIR, exist_ok=True)

from batch_generate_3d import ROLES  # noqa: E402

ENDPOINTS = {
    "tripo": "fal-ai/tripo3d/h3.1/text-to-3d",
    "hunyuan": "fal-ai/hunyuan-3d/v3.1/pro/text-to-3d",
}
QUEUE_BASE = "https://queue.fal.run"
POLL_INTERVAL = 5
TIMEOUT = 20 * 60


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def headers(key):
    # fal 接受 "Key <key>"；部分端点也接受 Bearer。
    return {"Authorization": f"Key {key}", "Content-Type": "application/json"}


def already_have(role):
    for prefix in ("fal-", "meshy-", "ai-"):
        if os.path.exists(os.path.join(OUT_DIR, f"{prefix}{role}.glb")):
            return True
    return False


def payload_for(provider, prompt):
    if provider == "tripo":
        return {
            "prompt": prompt,
            # H3.1 是 Tripo 高精度系列；面数控制在网页可用的量级
            "face_limit": 50000,
            "texture": True,
            "pbr": True,
            "texture_quality": "detailed",
        }
    # hunyuan v3.1 pro
    return {
        "prompt": prompt,
        "enable_pbr": True,
        "face_count": 50000,
        "generate_type": "Normal",
    }


def submit(key, provider, prompt):
    url = f"{QUEUE_BASE}/{ENDPOINTS[provider]}"
    r = requests.post(url, headers=headers(key), json=payload_for(provider, prompt), timeout=60)
    if not r.ok:
        return None, f"{r.status_code} {r.text[:250]}"
    data = r.json()
    return data.get("request_id") or data.get("task_id"), None


def poll(key, status_url, label):
    start = time.time()
    while time.time() - start < TIMEOUT:
        try:
            r = requests.get(status_url, headers=headers(key), timeout=30)
            if r.ok:
                data = r.json()
                status = data.get("status", "")
                if status == "COMPLETED":
                    return data.get("response_url") or data, None
                pos = data.get("queue_position") or data.get("position")
                print(f"[{label}] {status} {('pos=' + str(pos)) if pos else ''}", flush=True)
            else:
                print(f"[{label}] poll {r.status_code} {r.text[:120]}", flush=True)
        except Exception as e:
            print(f"[{label}] poll error {e}", flush=True)
        time.sleep(POLL_INTERVAL)
    return None, "TIMEOUT"


def fetch_result(key, response_url):
    r = requests.get(response_url, headers=headers(key), timeout=60)
    if not r.ok:
        return None, f"{r.status_code} {r.text[:250]}"
    return r.json(), None


def pick_model_url(data):
    """fal 各端点字段不一，按优先级找 GLB 直链与预览图。"""
    candidates = []
    if isinstance(data, dict):
        for k in ("model_url", "model_glb", "glb_url"):
            v = data.get(k)
            if isinstance(v, str):
                candidates.append((k, v))
            elif isinstance(v, dict) and v.get("url"):
                candidates.append((k, v["url"]))
        mu = data.get("model_urls") or {}
        if isinstance(mu, dict) and mu.get("glb"):
            v = mu["glb"]
            candidates.append(("model_urls.glb", v.get("url") if isinstance(v, dict) else v))
        for k in ("rendered_image_url", "preview_url"):
            v = data.get(k)
            if isinstance(v, str):
                return candidates[0][1] if candidates else None, v
        thumb = data.get("thumbnail")
        if isinstance(thumb, dict) and thumb.get("url"):
            return (candidates[0][1] if candidates else None), thumb["url"]
    return (candidates[0][1] if candidates else None), None


def run_one(key, provider, role, prompt):
    state = load_state()
    entry = state.setdefault(role, {"provider": provider})

    if not entry.get("request_id"):
        rid, err = submit(key, provider, prompt)
        if err:
            entry["status"] = "SUBMIT_FAIL"
            entry["error"] = err
            save_state(state)
            return None, err
        entry["request_id"] = rid
        entry["status_url"] = f"{QUEUE_BASE}/{ENDPOINTS[provider]}/requests/{rid}"
        entry["status"] = "QUEUED"
        save_state(state)
        print(f"[{role}] submitted {rid}", flush=True)

    resp_url, err = poll(key, entry["status_url"], f"{role}")
    if err:
        entry["status"] = "POLL_FAIL"
        entry["error"] = err
        save_state(state)
        return None, err

    data, err = fetch_result(key, resp_url)
    if err:
        entry["status"] = "FETCH_FAIL"
        entry["error"] = err
        save_state(state)
        return None, err

    model_url, preview_url = pick_model_url(data)
    if not model_url:
        entry["status"] = "NO_MODEL_URL"
        entry["raw"] = data
        save_state(state)
        return None, "响应里没有 GLB 字段，已存原始 JSON 供排查"

    entry["status"] = "SUCCEEDED"
    entry["model_url"] = model_url
    entry["preview_url"] = preview_url
    save_state(state)
    print(f"[{role}] succeeded", flush=True)
    return model_url, None


def cmd_run(key, provider, only, force):
    state = load_state()
    todo = [(k, v[0]) for k, v in ROLES.items()
            if (only == "all" or v[1] == only)
            and (force or not already_have(k))]
    print(f"[run] provider={provider} {len(todo)} roles", flush=True)
    if not todo:
        print("[run] nothing to do", flush=True)
        return
    # fal 新账号默认 2 并发，串行最稳
    for k, prompt in todo:
        _, err = run_one(key, provider, k, prompt)
        if err:
            print(f"[run] FAIL {k}: {err}", flush=True)
            if "401" in err or "402" in err or "insufficient" in err.lower():
                print("[run] 鉴权/额度问题，停止", flush=True)
                return
        else:
            print(f"[run] DONE {k}", flush=True)


def cmd_download(only):
    state = load_state()
    for k, entry in state.items():
        if ROLES.get(k, (0, "heroes"))[1] != only and only != "all":
            continue
        if entry.get("glb") or not entry.get("model_url"):
            continue
        try:
            r = requests.get(entry["model_url"], timeout=300)
            r.raise_for_status()
            path = os.path.join(OUT_DIR, f"fal-{k}.glb")
            with open(path, "wb") as f:
                f.write(r.content)
            entry["glb"] = path
            entry["size"] = len(r.content)
            if entry.get("preview_url"):
                try:
                    img = requests.get(entry["preview_url"], timeout=120)
                    if img.ok:
                        with open(os.path.join(OUT_DIR, f"fal-{k}_preview.png"), "wb") as f:
                            f.write(img.content)
                except Exception:
                    pass
            print(f"[download] OK {k} {len(r.content)//1024}KB", flush=True)
        except Exception as e:
            print(f"[download] FAIL {k}: {e}", flush=True)
        save_state(state)


def cmd_status():
    state = load_state()
    for k, (_, grp) in ROLES.items():
        e = state.get(k, {})
        done = "Y" if e.get("glb") else ("Y(已有)" if already_have(k) else "N")
        print(f"{k:12s} {grp:8s} status={e.get('status','-'):14s} glb={done}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["run", "download", "status"])
    ap.add_argument("--key", default=os.environ.get("FAL_KEY", ""))
    ap.add_argument("--provider", default="tripo", choices=["tripo", "hunyuan"])
    ap.add_argument("--only", default="all", choices=["all", "heroes", "monsters"])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    if args.command == "status":
        cmd_status()
        return
    if args.command == "download":
        cmd_download(args.only)
        return
    if not args.key:
        print("ERROR: 需要 FAL_KEY 环境变量或 --key 参数", file=sys.stderr)
        sys.exit(1)
    cmd_run(args.key, args.provider, args.only, args.force)


if __name__ == "__main__":
    main()
