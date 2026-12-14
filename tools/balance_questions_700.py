#!/usr/bin/env python3
"""700 题全库答案位置轮换 + 重复题面修复。

1. ll59 与 li 的 options 同为 ['E','A','I','Y']（prompt 相同）→ 换干扰项。
   ll81 与 ll50 同为 ['S','C','Z','X'] → 换干扰项。
   正确项（音频念的那个字母）保持不变，只改错误选项。
2. 全库循环轮换：按题序给每题指定目标答案位 0,1,2,3 轮排，
   循环左移 options 并同步换算 answer。音频类题的音频只对应「正确内容」，
   与位置无关，轮换安全。
3. 轮换后全库体检：prompt+options 完全重复 / 选项内重复 / 答案越界 / 音频缺失。
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"
AUDIO_DIR = ROOT / "public/audios"

# 重复题面修复：id → 新 options（index 0 仍为正确项）
DUP_FIX = {
    "ll59": ["E", "U", "O", "W"],   # 原 ['E','A','I','Y'] 与 li 重复
    "ll81": ["S", "B", "D", "V"],   # 原 ['S','C','Z','X'] 与 ll50 重复
    "ll24": ["X", "Q", "V", "W"],   # 轮换后与 lc ['S','Z','C','X'] 撞车
    "ll64": ["C", "T", "P", "F"],   # 轮换后与 ll33 ['G','J','K','C'] 撞车
}


def rotate_to(q: dict, target: int) -> dict:
    """循环左移 options，使 answer 落在 target 位。"""
    n = len(q["options"])
    k = (q["answer"] - target) % n
    if k == 0:
        return q
    return {**q, "options": q["options"][k:] + q["options"][:k], "answer": target}


def signature(q: dict) -> tuple:
    return (q["prompt"], tuple(q["options"]))


def dedup_pass(bank: dict) -> int:
    """轮换后再扫一遍：若新题与全库某题 prompt+options 完全相同，
    给新题换一个未用过的错误选项（正确项不动），直到无重复。"""
    letters = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    changed = 0
    for _round in range(6):
        sig_owner = {}
        collisions = []
        for key, items in bank.items():
            for i, q in enumerate(items):
                sig = signature(q)
                if sig in sig_owner:
                    # 保留先出现的（老题优先），改后出现的
                    collisions.append((key, i, q, sig_owner[sig]))
                else:
                    sig_owner[sig] = q["id"]
        if not collisions:
            return changed
        for key, i, q, owner_id in collisions:
            correct = q["options"][q["answer"]]
            used = set(q["options"])
            # 全库该 prompt 下已用过的选项集合
            banned = set()
            for items in bank.values():
                for other in items:
                    if other["prompt"] == q["prompt"]:
                        banned.update(other["options"])
            cand = [l for l in letters if l not in used and l != correct]
            # 优先选全库未出现过的字母；不行再放宽到未在本选项内
            pick = next((l for l in cand if l not in banned), None) or next(iter(cand), None)
            if pick is None:
                continue
            for j in range(len(q["options"])):
                if j != q["answer"]:
                    q["options"][j] = pick
                    break
            changed += 1
            print(f"  dedup: {q['id']} vs {owner_id} → options {q['options']}")
    return changed


def main() -> int:
    bank = json.loads(QFILE.read_text(encoding="utf-8"))

    # 1) 修重复题面（正确字母从 audio 路径 l_<字母>.m4a 推断，可安全重跑）
    fixed = 0
    for items in bank.values():
        for i, q in enumerate(items):
            if q["id"] in DUP_FIX:
                opts = DUP_FIX[q["id"]]
                letter = q["audio"].split("l_")[1].split(".")[0].upper()
                assert letter in opts, f"{q['id']} audio letter {letter} not in {opts}"
                new_q = {**q, "options": opts, "answer": opts.index(letter)}
                items[i] = new_q
                fixed += 1
    print(f"重复题面修复：{fixed} 条")

    # 2) 全库轮排目标位（题序 × 4 轮排，可复现）
    flat_idx = 0
    rotated = 0
    for key in bank:
        for i, q in enumerate(bank[key]):
            target = flat_idx % 4
            new_q = rotate_to(q, target)
            if new_q is not q:
                bank[key][i] = new_q
                rotated += 1
            flat_idx += 1
    print(f"答案位置轮换：{rotated} 题")

    deduped = dedup_pass(bank)
    if deduped:
        print(f"轮换后再消重：{deduped} 题")

    # 3) 体检
    allq = [q for items in bank.values() for q in items]
    problems = []
    seen = {}
    for q in allq:
        sig = (q["prompt"], tuple(q["options"]))
        if sig in seen:
            problems.append(f"dup prompt+options {q['id']} vs {seen[sig]}")
        seen[sig] = q["id"]
        if len(set(q["options"])) != len(q["options"]):
            problems.append(f"dup options inside {q['id']}: {q['options']}")
        if not (0 <= q["answer"] < len(q["options"])):
            problems.append(f"bad answer {q['id']}: {q['answer']}")
        if q.get("type") == "audio" or "🔊" in q["prompt"]:
            a = q.get("audio")
            if not a:
                problems.append(f"no audio path {q['id']}")
            elif not (AUDIO_DIR / a.split("/audios/")[-1]).exists():
                problems.append(f"missing audio {q['id']} {a}")
    dist = Counter(q["answer"] for q in allq)
    total = sum(dist.values())
    print("答案位置分布：", {k: f"{v} ({v / total * 100:.1f}%)" for k, v in sorted(dist.items())})
    print("总题数：", total)
    if problems:
        print(f"问题 {len(problems)} 个：")
        for p in problems[:60]:
            print("  ", p)
        return 1
    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("全部通过，已写回 questions.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
