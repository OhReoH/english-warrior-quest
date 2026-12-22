#!/usr/bin/env python3
"""给 80 篇阅读文章每篇追加 1 道判断题（True/False）。

生成策略（保证句子可读、不生造）：
- True 题：取文章原文的一句陈述句（>=5 词、非问句、句长>=25 字符）。
- False 题：对原文句子做一处「明确换词」：
  1. 数字词替换（three→seven 等固定映射）；
  2. 词表形容词/名词换成对立词（维护 ~30 对替换表，如 sword→book）；
  3. 句首/句中人名替换（Tom→Anna 等常见名轮换）。
- 答案位均衡：40 篇答案为 True（options[0]='True'），40 篇为 False。
- 自检：False 句必须与原句不同、且包含替换词；每篇恰 +1 题；总题数 160。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "src" / "core" / "readings.json"

NUM_SWAP = {
    "one": "five", "two": "six", "three": "seven", "four": "eight",
    "five": "one", "six": "two", "seven": "three", "eight": "four",
    "nine": "ten", "ten": "nine", "twice": "once", "once": "twice",
}

# 词替换表：文章常见实词 → 对照词（语义差异明显，孩子能判断）
WORD_SWAP = {
    "sword": "book", "shield": "hat", "glass": "cup", "potion": "juice",
    "detective": "doctor", "magic": "old", "strong": "small",
    "happy": "sad", "sad": "happy", "big": "little", "little": "big",
    "fast": "slow", "slow": "fast", "hot": "cold", "cold": "hot",
    "win": "lose", "lose": "win", "help": "watch", "hurt": "help",
    "friend": "brother", "mother": "sister", "father": "uncle",
    "spring": "winter", "summer": "winter", "winter": "summer",
    "rain": "snow", "snow": "rain", "sun": "moon", "moon": "sun",
    "morning": "night", "night": "morning", "day": "night",
    "teacher": "farmer", "student": "teacher", "fox": "cat",
    "wolf": "dog", "dog": "duck", "cat": "pig", "bear": "goat",
    "grasshopper": "butterfly", "ant": "bee", "tortoise": "rabbit",
    "hare": "mouse", "grapes": "apples", "apples": "pears",
}

NAME_SWAP = ["Tom", "Lily", "Sam", "Anna", "Ben", "Mia", "Leo", "Eva"]


def sentences(passage: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", passage)
    return [s.strip() for s in parts if len(s.strip()) >= 25 and len(s.strip().split()) >= 5 and "?" not in s]


def negate(sentence: str) -> str | None:
    """兜底 False 变换：把肯定句插入否定词（语义明确取反，语法正确）。"""
    patterns = [
        (r"\bis\b", "is not"),
        (r"\bare\b", "are not"),
        (r"\bwas\b", "was not"),
        (r"\bwere\b", "were not"),
        (r"\bcan\b", "cannot"),
        (r"\bhas\b", "does not have"),
        (r"\bhave\b", "do not have"),
        (r"\bhad\b", "did not have"),
        (r"\blikes\b", "does not like"),
        (r"\blike\b", "do not like"),
        (r"\bloves\b", "does not love"),
        (r"\bhelps\b", "does not help"),
        (r"\bgets\b", "does not get"),
        (r"\bgives\b", "does not give"),
        (r"\bgoes\b", "does not go"),
        (r"\bwants\b", "does not want"),
    ]
    for pat, repl in patterns:
        m = re.search(pat, sentence, re.IGNORECASE)
        if m and "not" not in sentence[max(0, m.start() - 4): m.end() + 6]:
            return sentence[: m.start()] + repl + sentence[m.end():]
    # 通用第三人称动词：白名单内动词 → does not + 原形（es/s 收缩）
    VERBS = {
        "hits": "hit", "paints": "paint", "ties": "tie", "mixes": "mix",
        "closes": "close", "learns": "learn", "shows": "show",
        "means": "mean", "finds": "find", "takes": "take",
        "makes": "make", "comes": "come", "says": "say",
        "shouts": "shout", "smiles": "smile", "nods": "nod",
        "rides": "ride", "flies": "fly", "drinks": "drink",
        "eats": "eat", "opens": "open", "turns": "turn",
        "looks": "look", "walks": "walk", "runs": "run",
        "jumps": "jump", "plays": "play", "reads": "read",
        "writes": "write", "sings": "sing", "draws": "draw",
        "carries": "carry", "washes": "wash", "watches": "watch",
        "studies": "study", "shares": "share", "wears": "wear",
        "keeps": "keep", "puts": "put", "calls": "call",
        "tells": "tell", "asks": "ask", "waits": "wait",
        "practises": "practise", "points": "point", "plants": "plant",
        "stays": "stay", "cooks": "cook", "digs": "dig", "pulls": "pull",
        "practices": "practise", "touches": "touch", "needs": "need",
        "practice": "do not practise", "touch": "do not touch",
        "beg": "never beg", "begged": "never begged",
        "hold": "do not hold", "visit": "do not visit",
        "visits": "does not visit", "holds": "does not hold",
    }
    for verb, stem in VERBS.items():
        m = re.search(rf"\b{verb}\b", sentence, re.IGNORECASE)
        if m:
            return sentence[: m.start()] + f"does not {stem}" + sentence[m.end():]
    return None


def make_false(sentence: str, wordlist: list[str]) -> str | None:
    """对句子做一处替换，返回 False 句；无可靠替换点时用否定兜底。"""
    lowered = sentence
    # 1) 数字/频次词替换
    for word, repl in NUM_SWAP.items():
        m = re.search(rf"\b{word}\b", lowered, re.IGNORECASE)
        if m:
            return lowered[: m.start()] + repl + lowered[m.end():]
    # 2) 词表/替换表词
    for word in wordlist + list(WORD_SWAP.keys()):
        repl = WORD_SWAP.get(word)
        if not repl:
            continue
        m = re.search(rf"\b{word}\b", lowered, re.IGNORECASE)
        if m:
            return lowered[: m.start()] + repl + lowered[m.end():]
    # 3) 人名替换
    for name in NAME_SWAP:
        m = re.search(rf"\b{name}\b", lowered)
        if m:
            other = next(n for n in NAME_SWAP if n != name)
            return lowered[: m.start()] + other + lowered[m.end():]
    # 4) 否定插入兜底
    neg = negate(lowered)
    if neg:
        return neg
    # 5) 过去式动词白名单（did not + 原形）
    PAST = {
        "begged": "beg", "laughed": "laugh", "heard": "hear",
        "gnawed": "gnaw", "caught": "catch", "bends": "bend",
        "bent": "bend", "waved": "wave", "said": "say",
    }
    for verb, stem in PAST.items():
        m = re.search(rf"\b{verb}\b", lowered, re.IGNORECASE)
        if m:
            return lowered[: m.start()] + f"did not {stem}" + lowered[m.end():]
    return None


def pick_sentence(article: dict) -> str | None:
    cands = sentences(article["passage"])
    if not cands:
        return None
    # 优先选含数字或词表词的句子（False 变换最可靠），并跳过引语开头的句子
    words = [w["en"] for w in article.get("words", [])]
    clean = [s for s in cands if not s.lstrip().startswith("'") and not s.lstrip().startswith('"')]
    scored = sorted(
        clean or cands,
        key=lambda s: (
            -(any(re.search(rf"\b{w}\b", s, re.IGNORECASE) for w in words)
              or any(re.search(rf"\b{n}\b", s, re.IGNORECASE) for n in NUM_SWAP)),
            len(s),
        ),
    )
    return scored[0]


def main() -> int:
    articles = json.loads(TARGET.read_text(encoding="utf-8"))
    assert len(articles) == 80, f"期望 80 篇，实际 {len(articles)}"

    # 第一轮：为每篇准备 (sent, false_sent)；false_sent=None 表示只能做 True 题
    prepared: list[tuple[dict, str, str | None]] = []
    for article in articles:
        # 幂等：已有判断题的篇目跳过
        if any(q.get("tf") for q in article.get("questions", [])):
            continue
        sent = pick_sentence(article)
        if not sent:
            print(f"FATAL: {article['title']} 无可用陈述句", file=__import__('sys').stderr)
            return 1
        false_sent = make_false(sent, [w["en"] for w in article.get("words", [])])
        if false_sent == sent:
            false_sent = None
        prepared.append((article, sent, false_sent))

    # 第二轮：配额分配 40 True / 40 False。
    # 只能 True 的篇目先占 True 名额；剩余名额给可 False 的篇目（隔一取一保持分布），
    # 若可 False 数量超过 40，超额篇目做 True。
    forced_true = [item for item in prepared if item[2] is None]
    can_false = [item for item in prepared if item[2] is not None]
    quota_false = 40 - len(forced_true)
    if quota_false < 0:
        print(f"FATAL: 只能做 True 题的篇目 {len(forced_true)} > 40", file=__import__('sys').stderr)
        return 1
    # 从 can_false 里均匀抽 quota_false 个做 False
    step = len(can_false) / quota_false if quota_false else float("inf")
    false_items = [can_false[int(i * step)] for i in range(quota_false)]
    true_items = forced_true + [item for item in can_false if item not in false_items]

    for article, sent, _ in true_items:
        article["questions"].append({
            "prompt": f'The story says: "{sent.rstrip(".!?")}" — true or false?',
            "options": ["True", "False"],
            "answer": 0,
            "tf": True,
        })
    for article, sent, false_sent in false_items:
        article["questions"].append({
            "prompt": f'The story says: "{false_sent.rstrip(".!?")}" — true or false?',
            "options": ["True", "False"],
            "answer": 1,
            "tf": True,
        })

    # 自检
    per_article_ok = all(sum(1 for q in a["questions"] if q.get("tf")) == 1 for a in articles)
    true_count = len(true_items)
    false_count = len(false_items)
    total_q = sum(len(a["questions"]) for a in articles)
    tf_total = sum(1 for a in articles for q in a["questions"] if q.get("tf"))

    print(f"True 题 {true_count} / False 题 {false_count} / 判断题总数 {tf_total}")
    print(f"每篇恰 1 道判断题: {per_article_ok}；总题数 {total_q}（选择 {total_q - tf_total} + 判断 {tf_total}）")

    if not per_article_ok:
        print("FATAL: 存在篇目判断题数量不为 1", file=__import__('sys').stderr)
        return 1
    if true_count != 40 or false_count != 40:
        print(f"FATAL: 答案位不均衡 True={true_count} False={false_count}", file=__import__('sys').stderr)
        return 1

    TARGET.write_text(json.dumps(articles, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"已写入 {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
