#!/usr/bin/env python3
"""新增近义词（synonym）题型：100 题，写入 src/core/questions.json 的 synonym 键。

每题四选一：目标词的近义词为正确答案，三个干扰项从同词性、不同语义簇的词里挑，
保证干扰项不是目标词的近义词。答案位置严格 25/25/25/25 均衡。

自检：题数、id 唯一、不与既有题冲突、选项不重复、答案位置均衡、
正确答案确为指定近义词、干扰项与目标词不同簇、题面不重复。自检不过不写回。
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"

# (word, synonym, 中文, 词性, 语义簇)
# 语义簇相同的词互为近义词，绝不能互相当干扰项。
PAIRS = [
    ("big", "large", "大的", "adj", "size-big"),
    ("small", "little", "小的", "adj", "size-small"),
    ("happy", "glad", "高兴的", "adj", "mood-happy"),
    ("sad", "unhappy", "难过的", "adj", "mood-sad"),
    ("fast", "quick", "快的", "adj", "speed-fast"),
    ("brave", "bold", "勇敢的", "adj", "brave"),
    ("hot", "warm", "热的", "adj", "temp-hot"),
    ("cold", "cool", "冷的", "adj", "temp-cold"),
    ("tired", "sleepy", "疲倦的", "adj", "tired"),
    ("smart", "clever", "聪明的", "adj", "smart"),
    ("difficult", "hard", "困难的", "adj", "difficult"),
    ("easy", "simple", "容易的", "adj", "easy"),
    ("angry", "mad", "生气的", "adj", "angry"),
    ("beautiful", "pretty", "美丽的", "adj", "beautiful"),
    ("rich", "wealthy", "富有的", "adj", "rich"),
    ("loud", "noisy", "吵闹的", "adj", "loud"),
    ("quiet", "silent", "安静的", "adj", "quiet"),
    ("strong", "powerful", "强壮的", "adj", "strong"),
    ("old", "aged", "年老的", "adj", "old"),
    ("tall", "high", "高的", "adj", "tall"),
    ("thin", "slim", "瘦的", "adj", "thin"),
    ("clean", "tidy", "干净的", "adj", "clean"),
    ("dirty", "messy", "脏的", "adj", "dirty"),
    ("bright", "shiny", "明亮的", "adj", "bright"),
    ("dark", "dim", "黑暗的", "adj", "dark"),
    ("expensive", "costly", "昂贵的", "adj", "expensive"),
    ("cheap", "inexpensive", "便宜的", "adj", "cheap"),
    ("kind", "nice", "善良的", "adj", "kind"),
    ("correct", "right", "正确的", "adj", "correct"),
    ("wrong", "incorrect", "错误的", "adj", "wrong"),
    ("real", "genuine", "真的", "adj", "real"),
    ("common", "usual", "常见的", "adj", "common"),
    ("rare", "uncommon", "稀有的", "adj", "rare"),
    ("calm", "peaceful", "平静的", "adj", "calm"),
    ("funny", "humorous", "有趣的", "adj", "funny"),
    ("serious", "grave", "严肃的", "adj", "serious"),
    ("shy", "timid", "害羞的", "adj", "shy"),
    ("young", "youthful", "年轻的", "adj", "young"),
    ("long", "lengthy", "长的", "adj", "long"),
    ("wide", "broad", "宽的", "adj", "wide"),

    ("begin", "start", "开始", "verb", "begin"),
    ("finish", "end", "完成", "verb", "finish"),
    ("help", "assist", "帮助", "verb", "help"),
    ("answer", "reply", "回答", "verb", "answer"),
    ("say", "speak", "说", "verb", "say"),
    ("run", "jog", "跑步", "verb", "run"),
    ("jump", "leap", "跳", "verb", "jump"),
    ("sleep", "rest", "睡觉", "verb", "sleep"),
    ("make", "create", "制作", "verb", "make"),
    ("build", "construct", "建造", "verb", "build"),
    ("break", "smash", "打碎", "verb", "break"),
    ("fix", "repair", "修理", "verb", "fix"),
    ("choose", "pick", "选择", "verb", "choose"),
    ("give", "offer", "给", "verb", "give"),
    ("take", "grab", "拿", "verb", "take"),
    ("think", "believe", "认为", "verb", "think"),
    ("hope", "wish", "希望", "verb", "hope"),
    ("like", "enjoy", "喜欢", "verb", "like"),
    ("love", "adore", "爱", "verb", "love"),
    ("hate", "dislike", "讨厌", "verb", "hate"),
    ("shout", "yell", "喊叫", "verb", "shout"),
    ("leave", "depart", "离开", "verb", "leave"),
    ("stay", "remain", "停留", "verb", "stay"),
    ("find", "discover", "发现", "verb", "find"),
    ("learn", "study", "学习", "verb", "learn"),
    ("teach", "instruct", "教", "verb", "teach"),
    ("remember", "recall", "记得", "verb", "remember"),
    ("protect", "defend", "保护", "verb", "protect"),
    ("look", "watch", "看", "verb", "look"),
    ("buy", "purchase", "买", "verb", "buy"),
    ("walk", "stroll", "散步", "verb", "walk"),
    ("tell", "inform", "告诉", "verb", "tell"),
    ("understand", "comprehend", "理解", "verb", "understand"),
    ("guess", "suppose", "猜测", "verb", "guess"),
    ("whisper", "murmur", "低语", "verb", "whisper"),

    ("home", "house", "家", "noun", "home"),
    ("road", "street", "道路", "noun", "road"),
    ("job", "work", "工作", "noun", "job"),
    ("child", "kid", "孩子", "noun", "child"),
    ("mother", "mom", "妈妈", "noun", "mother"),
    ("father", "dad", "爸爸", "noun", "father"),
    ("doctor", "physician", "医生", "noun", "doctor"),
    ("car", "automobile", "汽车", "noun", "car"),
    ("bag", "sack", "袋子", "noun", "bag"),
    ("teacher", "instructor", "老师", "noun", "teacher"),
    ("student", "pupil", "学生", "noun", "student"),
    ("story", "tale", "故事", "noun", "story"),
    ("image", "picture", "图像", "noun", "image"),
    ("reply", "response", "回答", "noun", "answer"),
    ("problem", "issue", "问题", "noun", "problem"),
    ("mistake", "error", "错误", "noun", "mistake"),
    ("trip", "journey", "旅行", "noun", "trip"),
    ("gift", "present", "礼物", "noun", "gift"),
    ("party", "celebration", "聚会", "noun", "party"),
    ("dinner", "supper", "晚餐", "noun", "dinner"),
    ("drink", "beverage", "饮料", "noun", "drink"),
    ("clothes", "clothing", "衣服", "noun", "clothes"),
    ("hat", "cap", "帽子", "noun", "hat"),
    ("money", "cash", "钱", "noun", "money"),
    ("world", "globe", "世界", "noun", "world"),
]

ZH_BY_WORD = {}
CLUSTER_BY_WORD = {}
POS_BY_WORD = {}
for word, syn, zh, pos, cluster in PAIRS:
    ZH_BY_WORD[word] = zh
    ZH_BY_WORD[syn] = zh
    CLUSTER_BY_WORD[word] = cluster
    CLUSTER_BY_WORD[syn] = cluster
    POS_BY_WORD[word] = pos
    POS_BY_WORD[syn] = pos

POOL = {}
for word, syn, zh, pos, cluster in PAIRS:
    POOL.setdefault(pos, set()).update([word, syn])


def build_questions() -> list:
    out = []
    for i, (word, syn, zh, pos, cluster) in enumerate(PAIRS):
        answer_at = i % 4
        candidates = sorted(
            w for w in POOL[pos]
            if w != word and w != syn and CLUSTER_BY_WORD.get(w) != cluster
        )
        rng = random.Random(20261221 + i)
        rng.shuffle(candidates)
        distractors = candidates[:3]
        if len(distractors) < 3:
            raise ValueError(f"干扰项不足：{word} 只有 {len(distractors)} 个")
        options = [None] * 4
        options[answer_at] = syn
        slot = 0
        for idx in range(4):
            if options[idx] is None:
                options[idx] = distractors[slot]
                slot += 1
        out.append({
            "id": f"sy{i + 1:03d}",
            "prompt": f'"{word}" 的近义词是？',
            "hint": f"{syn} = {zh}；近义词就是意思相近的词",
            "options": options,
            "answer": answer_at,
        })
    return out


def self_check(existing: dict, new_items: list) -> list:
    problems = []
    if len(new_items) != 100:
        problems.append(f"题目数 {len(new_items)}，应为 100")
    ids = [q["id"] for q in new_items]
    if len(set(ids)) != len(ids):
        problems.append("synonym 内部 id 重复")
    old_ids = {q["id"] for lst in existing.values() for q in lst}
    clash = old_ids & set(ids)
    if clash:
        problems.append(f"与既有题 id 冲突：{sorted(clash)}")
    dist = Counter(q["answer"] for q in new_items)
    if any(dist[i] != 25 for i in range(4)):
        problems.append(f"答案位置不均衡：{dict(sorted(dist.items()))}")
    sigs = set()
    for lst in existing.values():
        for q in lst:
            sigs.add(f"{q['prompt']}||{'||'.join(q['options'])}")
    for q, pair in zip(new_items, PAIRS):
        word, syn, zh, pos, cluster = pair
        if len(set(q["options"])) != len(q["options"]):
            problems.append(f"{q['id']}: 选项重复")
        if not (0 <= q["answer"] < len(q["options"])):
            problems.append(f"{q['id']}: answer 越界")
        if q["options"][q["answer"]] != syn:
            problems.append(f"{q['id']}: 正确答案不是 {syn}")
        sig = f"{q['prompt']}||{'||'.join(q['options'])}"
        if sig in sigs:
            problems.append(f"{q['id']}: 与既有题面完全相同")
        sigs.add(sig)
        for opt in q["options"]:
            if CLUSTER_BY_WORD.get(opt) == cluster and opt != syn:
                problems.append(f"{q['id']}: 干扰项 {opt} 与目标词同义簇")
            if opt not in ZH_BY_WORD:
                problems.append(f"{q['id']}: 选项 {opt} 不在核对词表")
    return problems


def main() -> int:
    data = json.loads(QFILE.read_text(encoding="utf-8"))
    if "synonym" in data:
        print(f"已有 synonym {len(data['synonym'])} 题，跳过")
        return 0
    new_items = build_questions()
    problems = self_check(data, new_items)
    if problems:
        print(f"自检失败 {len(problems)} 项：")
        for p in problems[:40]:
            print("  ", p)
        return 1
    data["synonym"] = new_items
    QFILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"新增 synonym {len(new_items)} 题 → 共 {sum(len(v) for v in data.values())} 题")
    print("答案位置分布：", dict(sorted(Counter(q["answer"] for q in new_items).items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
