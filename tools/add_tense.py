#!/usr/bin/env python3
"""向题库追加英语时态选择题（tense 类，120 道）。

题型：英文句子留空 + 括号内中文动词提示 + 中文时态说明。
四个选项为同一动词的不同形式，干扰项按时态定制，保证答案唯一。
覆盖五种基础时态：现在进行、一般过去、一般将来、一般现在、现在完成。
第 25 关起在综合挑战里按概率穿插（见 src/core/questions.ts）。

用法：
  python3 tools/add_tense.py            # 追加并写回（校验 + 备份）
  python3 tools/add_tense.py --revert   # 恢复上一次备份
"""
import argparse
import datetime
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
QFILE = HERE.parent / "src" / "core" / "questions.json"
BACKUP_DIR = HERE / "backups"

# (原形, 三单, 过去式, 过去分词, 现在分词, 中文) —— 每种至少 4 个不同形式
VERBS = [
    ("go", "goes", "went", "gone", "going", "去"),
    ("play", "plays", "played", "played", "playing", "玩"),
    ("eat", "eats", "ate", "eaten", "eating", "吃"),
    ("see", "sees", "saw", "seen", "seeing", "看见"),
    ("run", "runs", "ran", "run", "running", "跑"),
    ("write", "writes", "wrote", "written", "writing", "写"),
    ("watch", "watches", "watched", "watched", "watching", "看"),
    ("visit", "visits", "visited", "visited", "visiting", "拜访"),
    ("clean", "cleans", "cleaned", "cleaned", "cleaning", "打扫"),
    ("open", "opens", "opened", "opened", "opening", "打开"),
    ("help", "helps", "helped", "helped", "helping", "帮助"),
    ("like", "likes", "liked", "liked", "liking", "喜欢"),
    ("make", "makes", "made", "made", "making", "制作"),
    ("take", "takes", "took", "taken", "taking", "拿"),
    ("sleep", "sleeps", "slept", "slept", "sleeping", "睡觉"),
    ("drink", "drinks", "drank", "drunk", "drinking", "喝"),
    ("sing", "sings", "sang", "sung", "singing", "唱歌"),
    ("walk", "walks", "walked", "walked", "walking", "走路"),
    ("study", "studies", "studied", "studied", "studying", "学习"),
    ("cook", "cooks", "cooked", "cooked", "cooking", "做饭"),
    ("call", "calls", "called", "called", "calling", "打电话"),
    ("wash", "washes", "washed", "washed", "washing", "洗"),
    ("jump", "jumps", "jumped", "jumped", "jumping", "跳"),
    ("listen", "listens", "listened", "listened", "listening", "听"),
]

THIRD = ["He", "She", "It", "Tom", "My sister", "The boy"]
NOT_THIRD = ["I", "We", "They", "You", "My friends", "The children"]

# (题干模板, 正确形式索引: 0原形 1三单 2过去 3过去分词 4现在分词,
#  干扰项候选顺序, 中文时态提示)
TENSES = [
    ("{s} {be} ___ ({zh}) now.", 4, (0, 1, 2, 3), "现在进行时：now 表示此刻正在做，be 动词后用 ing 形式"),
    ("{s} ___ yesterday ({zh}).", 2, (0, 1, 3, 4), "一般过去时：yesterday 表示昨天，动词用过去式"),
    ("{s} will ___ tomorrow ({zh}).", 0, (1, 2, 3, 4), "一般将来时：tomorrow 表示明天，will 后用动词原形"),
    ("{s} ___ ({zh}) every day.", 1, (0, 2, 3, 4), "一般现在时：every day 表示经常，第三人称单数动词加 s"),
    ("{s} {have} ___ ({zh}) already.", 3, (0, 1, 2, 4), "现在完成时：already 表示已经，have/has 后用过去分词"),
]

MARKERS = ["now", "yesterday", "tomorrow", "every day", "already"]


def build() -> list[dict]:
    questions = []
    idx = 0
    for t_i, (template, correct_i, distractor_is, hint) in enumerate(TENSES):
        for v_i, verb in enumerate(VERBS):
            base, third, past, pp, ing, zh = verb
            forms = [base, third, past, pp, ing]
            correct = forms[correct_i]
            # 动态挑干扰项：跳过与答案同形的动词形式（如 run 的原形=过去分词）
            distractors = []
            for j in distractor_is:
                form = forms[j]
                if form != correct and form not in distractors:
                    distractors.append(form)
                if len(distractors) == 3:
                    break
            assert len({correct, *distractors}) == 4, f"{verb[0]}/{MARKERS[t_i]}: 选项重复"
            options = [correct, *distractors]
            pos = idx % 4
            options[0], options[pos] = options[pos], options[0]

            if t_i in (1, 2):  # 过去 / 将来：非三单主语
                subject = NOT_THIRD[v_i % len(NOT_THIRD)]
            else:              # 进行 / 一般现在 / 完成：三单主语
                subject = THIRD[v_i % len(THIRD)]

            prompt = template.format(s=subject, be="is", have="has", zh=zh)
            questions.append({
                "id": f"te{1 + idx:03d}",
                "prompt": prompt,
                "hint": hint,
                "options": options,
                "answer": pos,
            })
            idx += 1
    return questions


def validate(bank: dict) -> list[str]:
    problems = []
    seen = set()
    for key, items in bank.items():
        for q in items:
            tag = f"{key}/{q['id']}"
            opts = q.get("options")
            if not isinstance(opts, list) or len(opts) < 2:
                problems.append(f"{tag}: options 少于 2 个")
                continue
            if len(set(opts)) != len(opts):
                problems.append(f"{tag}: 选项重复 {opts}")
            sig = (q["prompt"], tuple(sorted(opts)))
            if sig in seen:
                problems.append(f"{tag}: prompt+选项集合重复")
            seen.add(sig)
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--revert", action="store_true")
    args = ap.parse_args()

    if args.revert:
        marks = sorted(BACKUP_DIR.glob("questions-pre-tense-*.json"))
        if not marks:
            print("没有找到加时态题前的备份")
            return 1
        shutil.copyfile(marks[-1], QFILE)
        print(f"已恢复到 {marks[-1].name}")
        return 0

    bank = json.loads(QFILE.read_text(encoding="utf-8"))
    if "tense" in bank:
        print("题库里已有 tense 题型，跳过（如需重跑请先 --revert）")
        return 0

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copyfile(QFILE, BACKUP_DIR / f"questions-pre-tense-{stamp}.json")

    questions = build()
    assert len(questions) == 120, f"题目数应为 120，实际 {len(questions)}"
    bank["tense"] = questions
    problems = validate(bank)
    if problems:
        print("校验失败：")
        for p in problems[:30]:
            print(" -", p)
        return 1

    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"追加 tense 题 {len(questions)} 道；题库总计 {sum(len(v) for v in bank.values())} 题")
    print(f"备份：questions-pre-tense-{stamp}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
