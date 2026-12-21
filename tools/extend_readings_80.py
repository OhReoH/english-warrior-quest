#!/usr/bin/env python3
"""阅读扩容 40 → 80 篇：新增 40 篇（五道具各 +8），并给全部短文标注难度档 level。

数据来自 tools/readings_new_40.json（新题统一 answer=0，之后跑 balance_readings.py 轮排）。
既有 40 篇按正文词数自动补 level：<50 easy，50–70 mid，>70 hard。
脚本内置与 readings.test.ts 相同的数据自检（词数/生词数/题数/选项子串/
题面去重/正确项关键词出自短文），自检不过不写回。
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RFILE = ROOT / "src" / "core" / "readings.json"
NEWFILE = ROOT / "tools" / "readings_new_40.json"

STOP = set(
    'the a an it is was were he she they we you your his her in on at to of and or '
    'but for with that this from as by are be not do does what which who'.split(' ')
)


def auto_level(passage: str) -> str:
    words = len(passage.strip().split())
    if words < 50:
        return "easy"
    if words <= 70:
        return "mid"
    return "hard"


def self_check(existing, new_items):
    problems = []
    existing_ids = {r["id"] for r in existing}
    existing_sigs = set()
    for r in existing:
        for q in r["questions"]:
            existing_sigs.add(f"{q['prompt']}||{'||'.join(q['options'])}")
    seen_new = set()
    for r in new_items:
        if r["id"] in existing_ids or r["id"] in seen_new:
            problems.append(f"{r['id']}: id 已存在/重复")
        seen_new.add(r["id"])
        words = len(r["passage"].strip().split())
        if not (30 <= words <= 140):
            problems.append(f"{r['id']}: 正文 {words} 词")
        if not r["title"].strip() or not r["translation"].strip():
            problems.append(f"{r['id']}: 缺标题/翻译")
        if len(r["words"]) != 4:
            problems.append(f"{r['id']}: 生词 {len(r['words'])} 个")
        if not (2 <= len(r["questions"]) <= 4):
            problems.append(f"{r['id']}: 题目数 {len(r['questions'])}")
        text = f"{r['passage']} {r['title']}".lower()
        vocab = [w["en"].lower() for w in r["words"]]
        for i, q in enumerate(r["questions"]):
            sig = f"{q['prompt']}||{'||'.join(q['options'])}"
            if sig in existing_sigs:
                problems.append(f"{r['id']} 第{i+1}题: 与既有题面重复")
            if len(set(q["options"])) != len(q["options"]):
                problems.append(f"{r['id']} 第{i+1}题: 选项重复")
            for a in range(len(q["options"])):
                for b in range(len(q["options"])):
                    if a != b and len(q["options"][a]) >= 3 and q["options"][b].find(q["options"][a]) >= 0:
                        problems.append(f"{r['id']} 第{i+1}题: 「{q['options'][a]}」是「{q['options'][b]}」的子串")
            if re.search(r"moral|lesson|learn from|mean", q["prompt"], re.I):
                continue
            if re.search(r"[\u3400-\u9fff]", q["prompt"]):
                continue
            ans_words = [w for w in re.findall(r"[a-z']+", q["options"][q["answer"]].lower())
                         if len(w) >= 3 and w not in STOP]
            if ans_words and not any(text.find(w) >= 0 or w in vocab for w in ans_words):
                problems.append(f"{r['id']} 第{i+1}题: 正确项「{q['options'][q['answer']]}」无出处")
    return problems


def main() -> int:
    data = json.loads(RFILE.read_text(encoding="utf-8"))
    if len(data) >= 80:
        print(f"已有 {len(data)} 篇，跳过")
        return 0
    new_items = json.loads(NEWFILE.read_text(encoding="utf-8"))
    # 既有短文按词数补难度档（幂等：只在缺字段时写入）
    for r in data:
        if not r.get("level"):
            r["level"] = auto_level(r["passage"])
    problems = self_check(data, new_items)
    if problems:
        print(f"自检失败 {len(problems)} 项：")
        for p in problems[:60]:
            print("  ", p)
        return 1
    data.extend(new_items)
    RFILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"新增 {len(new_items)} 篇 → 共 {len(data)} 篇")
    print("道具分布：", dict(Counter(r["itemId"] for r in data)))
    print("难度分布：", dict(Counter(r.get("level") for r in data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
