"""AI 3D 批量生成守护进程：滑动窗口调度，并发上限 2，凭据热更新。

用法：
  python3 batch_daemon.py --token-file /tmp/batch_token.txt [--only all]
  python3 batch_daemon.py --status-only --token-file /tmp/batch_token.txt

token 文件可被外部覆盖（凭据到期前刷新），脚本每轮重新读取。
已下载的模型跳过；SUBMIT_ERROR 会重试。
"""
import argparse
import json
import os
import subprocess
import sys
import time

import requests

from batch_generate_3d import (
    ROLES, SCRIPT, OUT_DIR, STATE_FILE,
    load_state, save_state, query_one, download_one,
)

ACTIVE = {"SUBMITTED", "QUEUED", "PROCESSING", "RUN", "WAITING"}
TERMINAL_OK = {"DONE"}
MAX_CONCURRENT = 2


def read_token(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def submit_one(role, prompt, token):
    """提交单个任务，返回 (job_id, error)。429 视作可重试错误。"""
    cmd = [sys.executable, SCRIPT, "3d", prompt, "--enable-pbr", "--no-poll", "--token", token]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return None, "submit timeout"
    if p.returncode != 0:
        # 从 stdout 的 JSON 里提取 message
        msg = ""
        try:
            msg = json.loads(p.stdout).get("message", "")
        except Exception:
            msg = p.stdout[-300:]
        return None, msg or "submit failed"
    try:
        return json.loads(p.stdout).get("job_id"), None
    except Exception as e:
        return None, f"parse: {e}"


def run(only, token_file, status_only=False):
    state = load_state()
    # 重置可重试的失败状态
    for k, v in state.items():
        if v.get("status") in ("SUBMIT_ERROR", "QUERY_ERROR", "PARSE_ERROR"):
            v.pop("status", None)
            v.pop("error", None)
            v.pop("query_error", None)
    save_state(state)

    total = sum(1 for _, (_, grp) in ROLES.items() if only == "all" or grp == only)
    print(f"[daemon] total={total} status_only={status_only}", flush=True)

    round_no = 0
    while True:
        round_no += 1
        state = load_state()
        token = read_token(token_file)

        # 1) 查询所有运行中任务
        running = [k for k, v in state.items()
                   if v.get("job_id") and not v.get("glb")
                   and v.get("status") not in TERMINAL_OK
                   and (only == "all" or ROLES[k][1] == only)]
        for k in running:
            role, status, urls, err = query_one(k, state[k]["job_id"], token)
            if urls:
                state[k]["status"] = "DONE"
                state[k]["urls"] = urls
                save_state(state)
                role2, path, size, derr = download_one(role, urls)
                if path:
                    state[k]["glb"] = path
                    state[k]["size"] = size
                    print(f"[daemon] DOWNLOADED {role} {size//1024//1024}MB", flush=True)
                else:
                    print(f"[daemon] DOWNLOAD_FAIL {role} {derr}", flush=True)
                save_state(state)
            elif err:
                # 凭据过期时记录错误，等外部刷新
                state[k]["status"] = "QUERY_ERROR"
                state[k]["query_error"] = err
                print(f"[daemon] QUERY_FAIL {role} {err[:120]}", flush=True)
                save_state(state)
            else:
                state[k]["status"] = status
                print(f"[daemon] {role} {status}", flush=True)
                save_state(state)

        if status_only:
            done = sum(1 for k in ROLES if state.get(k, {}).get("glb"))
            print(f"[daemon] round {round_no}: done {done}/{total}", flush=True)
            if done >= total:
                print("[daemon] ALL DONE", flush=True)
                return
            time.sleep(30)
            continue

        # 2) 补充到上限（提交前重新读 state）
        state = load_state()
        active = [k for k, v in state.items()
                  if v.get("job_id") and not v.get("glb")
                  and v.get("status") not in TERMINAL_OK
                  and v.get("status") != "QUERY_ERROR"
                  and (only == "all" or ROLES[k][1] == only)]
        slot = MAX_CONCURRENT - len(active)
        pending = [k for k, (_, grp) in ROLES.items()
                   if (only == "all" or grp == only)
                   and not state.get(k, {}).get("glb")
                   and not state.get(k, {}).get("job_id")
                   and state.get(k, {}).get("status") != "QUERY_ERROR"]
        if slot > 0 and pending:
            print(f"[daemon] slots={slot} pending={len(pending)}", flush=True)
            for k in pending[:slot]:
                job_id, err = submit_one(k, ROLES[k][0], token)
                entry = state.setdefault(k, {})
                if job_id:
                    entry["job_id"] = job_id
                    entry["status"] = "SUBMITTED"
                    print(f"[daemon] SUBMITTED {k} {job_id}", flush=True)
                else:
                    msg = (err or "")[:160]
                    entry["status"] = "SUBMIT_ERROR"
                    entry["error"] = msg
                    print(f"[daemon] SUBMIT_FAIL {k} {msg}", flush=True)
                save_state(state)
                # 命中并发上限就停止本轮提交
                if err and "429" in msg:
                    break

        done = sum(1 for k in ROLES if state.get(k, {}).get("glb"))
        print(f"[daemon] round {round_no}: done {done}/{total} active={len(active)}", flush=True)
        if done >= total:
            print("[daemon] ALL DONE", flush=True)
            return
        time.sleep(20)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token-file", required=True)
    ap.add_argument("--only", default="all", choices=["all", "heroes", "monsters"])
    ap.add_argument("--status-only", action="store_true")
    args = ap.parse_args()
    run(args.only, args.token_file, args.status_only)


if __name__ == "__main__":
    main()
