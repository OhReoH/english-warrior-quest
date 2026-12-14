#!/usr/bin/env python3
"""把 antonym / category / math 三种新题型从 30 补到 50（全库 700 → 760）。

新题统一先写 answer=0，之后跑 balance_questions_700.py 做全库轮排。
脚本可重复运行：若目标题型已达 50 题则跳过。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"

ANTONYM_NEW = [
    ("dark", "bright", ["black", "blue", "dim"]),
    ("cold", "warm", ["cool", "wet", "dry"]),
    ("old", "young", ["tiny", "small", "short"]),
    ("bad", "good", ["evil", "wrong", "sad"]),
    ("sad", "happy", ["angry", "tired", "sleepy"]),
    ("slow", "fast", ["weak", "quiet", "calm"]),
    ("small", "large", ["tiny", "thin", "low"]),
    ("tall", "short", ["thin", "small", "low"]),
    ("soft", "hard", ["smooth", "weak", "light"]),
    ("wet", "dry", ["cold", "warm", "clean"]),
    ("straight", "curved", ["long", "wide", "flat"]),
    ("sharp", "blunt", ["pointy", "thin", "hard"]),
    ("cheap", "expensive", ["low", "small", "basic"]),
    ("strong", "weak", ["heavy", "firm", "brave"]),
    ("true", "false", ["right", "real", "wrong"]),
    ("front", "back", ["top", "side", "middle"]),
    ("first", "last", ["next", "early", "new"]),
    ("always", "never", ["often", "daily", "soon"]),
    ("beautiful", "ugly", ["pretty", "lovely", "nice"]),
    ("rich", "poor", ["weak", "low", "small"]),
    ("borrow", "lend", ["take", "keep", "give"]),
]

CATEGORY_NEW = [
    ("clothes", ["shirt", "dress", "coat"], "socks"),
    ("school things", ["book", "pen", "ruler"], "spoon"),
    ("weather words", ["rain", "snow", "wind"], "table"),
    ("drinks", ["water", "milk", "juice"], "bread"),
    ("vehicles", ["car", "bus", "train"], "tree"),
    ("part of the face", ["eye", "nose", "mouth"], "finger"),
    ("ball games", ["football", "basketball", "tennis"], "kite"),
    ("rooms", ["kitchen", "bedroom", "bathroom"], "garden"),
    ("toys", ["doll", "ball", "kite"], "shoe"),
    ("sea animals", ["whale", "dolphin", "shark"], "monkey"),
    ("musical instruments", ["piano", "drum", "violin"], "stove"),
    ("vegetables", ["carrot", "potato", "onion"], "grape"),
    ("family words", ["mother", "father", "sister"], "doctor"),
    ("shapes", ["circle", "square", "triangle"], "metal"),
    ("farm animals", ["cow", "sheep", "horse"], "eagle"),
    ("kitchen things", ["spoon", "plate", "cup"], "chair? no"),
    ("wild animals", ["tiger", "lion", "bear"], "hen"),
    ("things you wear on your head", ["hat", "cap", "helmet"], "gloves"),
    ("bird words", ["eagle", "penguin", "sparrow"], "frog"),
    ("sports words", ["swim", "run", "skate"], "sleep"),
]
# 修正一处占位（保证选项互不为子串且确为异类）
CATEGORY_NEW[15] = ("kitchen things", ["spoon", "plate", "cup"], "towel")

NUM_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
             7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}

MATH_NEW = [
    (7, "+", 5), (9, "+", 3), (6, "+", 6), (11, "+", 1), (4, "+", 8),
    (12, "-", 5), (11, "-", 3), (10, "-", 7), (9, "-", 6), (12, "-", 9),
    (3, "+", 9), (5, "+", 7), (8, "+", 4), (2, "+", 10), (6, "+", 5),
    (12, "-", 4), (10, "-", 2), (11, "-", 8), (7, "-", 2), (9, "-", 1),
]


def distractors_pool(words, exclude):
    pool = ["one", "two", "three", "four", "five", "six", "seven", "eight",
            "nine", "ten", "eleven", "twelve"]
    return [w for w in pool if w not in exclude]


def main() -> int:
    bank = json.loads(QFILE.read_text(encoding="utf-8"))

    added = 0

    if len(bank["antonym"]) < 50:
        existing_prompts = {q["prompt"] for q in bank["antonym"]}
        n = len(bank["antonym"]) + 1
        for word, ant, distract in ANTONYM_NEW:
            prompt = f'"{word}" 的反义词是？'
            if prompt in existing_prompts or n > 50:
                continue
            options = [ant] + distract
            bank["antonym"].append({
                "id": f"an{n:02d}", "prompt": prompt,
                "hint": f"{word} 和 {ant} 意思相反",
                "options": options, "answer": 0,
            })
            n += 1
            added += 1

    if len(bank["category"]) < 50:
        existing_prompts = {q["prompt"] for q in bank["category"]}
        n = len(bank["category"]) + 1
        for name, members, odd in CATEGORY_NEW:
            prompt = f"Which one is NOT {name}?"
            if prompt in existing_prompts or n > 50:
                continue
            options = [odd] + members
            bank["category"].append({
                "id": f"ca{n:02d}", "prompt": prompt,
                "hint": " / ".join(members) + " 都属于同一类",
                "options": options, "answer": 0,
            })
            n += 1
            added += 1

    if len(bank["math"]) < 50:
        existing_prompts = {q["prompt"] for q in bank["math"]}
        n = len(bank["math"]) + 1
        for a, op, b in MATH_NEW:
            prompt = f"{NUM_WORDS[a]} {op} {NUM_WORDS[b]} = ?"
            if prompt in existing_prompts or n > 50:
                continue
            result = a + b if op == "+" else a - b
            res_word = NUM_WORDS[result]
            distract = distractors_pool(None, {res_word, NUM_WORDS[a], NUM_WORDS[b]})[:3]
            options = [res_word] + distract
            bank["math"].append({
                "id": f"ma{n:02d}", "prompt": prompt,
                "hint": f"{a} {'+' if op=='+' else '−'} {b} = {result}",
                "options": options, "answer": 0,
            })
            n += 1
            added += 1

    print(f"新增 {added} 题")
    for k in ("antonym", "category", "math"):
        print(k, len(bank[k]))
    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
