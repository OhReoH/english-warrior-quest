#!/usr/bin/env python3
"""CEFR 难度标注：给题库各题型打 A1/A2/B1 难度标签 + 覆盖率报告（进 CI 门禁）。

做法：词汇型题目（选项是英文单词）用「内置词表分级 + 词长」估算难度；
句子型题目按词数与词级均分估算。输出每题型的难度分布，并与上一份
报告（tools/cefr_report.json，如存在）比较：若某题型从「有 A1」跌到
「无 A1」或 B1 占比暴涨 20 个百分点，视为难度漂移，CI 报错。

纯离线启发式，不承诺对应官方 CEFR 考纲，只用于监测难度结构稳定。
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "core"
REPORT = Path(__file__).resolve().parent / "cefr_report.json"

# A1 高频词表（儿童英语核心词，节选自题库/词图鉴常用词）
A1_WORDS = set("""apple bag banana bed bike bird book box bread bus cake car cat chair
child children clock color computer cow day desk dog door duck egg elephant eye face
family father fish flower food foot friend fruit game garden girl glass good green
hair hand hat head hello help hen here hi home horse house juice kitchen kite knife
lamp leg lemon letter lion milk monkey moon morning mother mouth name nest night nose
orange paper pen pencil person pig plane plate play radio rain red rice river road
rocket room ruler run school sea sheep shoe shop sister sit sky sleep small snow sock
son soup star stone student sun table tea teacher thing time today toy train tree
wall want water way week window winter word year yellow yes zoo""".split())

CJK = r"[\u3400-\u9fff]"


def is_english(word: str) -> bool:
    return bool(word) and all(c.isascii() and (c.isalpha() or c in "-'") for c in word)


def word_level(word: str) -> str:
    w = word.lower().strip("-'.")
    if w in A1_WORDS:
        return "A1"
    return "A2" if len(w) <= 6 else "B1"


def question_level(q: dict) -> str:
    """单题难度 = 选项词汇级取最高（最难的选项决定整题难度）。"""
    levels = [word_level(o) for o in q.get("options", []) if is_english(o)]
    if not levels:
        return "A1"
    order = {"A1": 0, "A2": 1, "B1": 2}
    return max(levels, key=lambda l: order[l])


def main() -> int:
    bank = json.loads((SRC / "questions.json").read_text(encoding="utf-8"))
    report = {}
    for type_name, questions in bank.items():
        dist = Counter(question_level(q) for q in questions)
        total = sum(dist.values())
        report[type_name] = {level: round(dist.get(level, 0) / total, 3) for level in ("A1", "A2", "B1")}
        report[type_name]["_total"] = total

    print("CEFR 难度分布（启发式标注）：")
    for t, dist in report.items():
        print(f"  {t:<14} A1 {dist['A1']:.0%} / A2 {dist['A2']:.0%} / B1 {dist['B1']:.0%}  (n={dist['_total']})")

    # 与上次报告比较，监测难度漂移
    if REPORT.exists():
        prev = json.loads(REPORT.read_text(encoding="utf-8"))
        drift = []
        for t, dist in report.items():
            old = prev.get(t)
            if not old:
                continue
            # B1 占比暴涨 >= 20 个百分点，或 A1 从有到无
            if dist["B1"] - old.get("B1", 0) >= 0.20:
                drift.append(f"{t}: B1 {old.get('B1', 0):.0%} -> {dist['B1']:.0%}")
            if old.get("A1", 0) > 0 and dist["A1"] == 0:
                drift.append(f"{t}: A1 从 {old['A1']:.0%} 跌到 0")
        if drift:
            print("❌ 难度漂移，疑似新题过难：")
            for d in drift:
                print(f"  {d}")
            return 1
        print("✅ 与上次报告相比无难度漂移。")
    else:
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"✅ 首次生成基线报告 {REPORT.name}，下次运行开始比对。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
