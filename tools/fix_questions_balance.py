#!/usr/bin/env python3
"""修复扩充后的两处数据问题：

1. listenSentence 的 hint 被写成词汇释义（如 "visit = 看望"），丢失了英文原句；
   且据此生成的 s_ls41…s_ls58 音频念的是词汇而不是句子。
   → 用下表恢复「完整英文句」，重写 hint 为 "英文句 = 中文意思"，并重新生成音频。
2. 新增题的正确项 100% 落在 options[0]，玩家不看题也能猜对。
   → 对新增题做循环左移（答案索引同步换算），使答案位置分布均匀。
   只对新增题动手，已有题（线上已在用的题面与音频）一律不改。
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"
AUDIO_DIR = ROOT / "public/audios"

# 新增听力句子的正确英文原文（id → sentence）
SENTENCES = {
    "ls21": "I have a new bike.",
    "ls22": "She is singing a song.",
    "ls23": "We watch TV in the evening.",
    "ls24": "My cat drinks milk every day.",
    "ls25": "He is jumping very high.",
    "ls26": "The children are playing football.",
    "ls27": "I brush my teeth before bed.",
    "ls28": "My father drives to work.",
    "ls29": "There are many stars in the sky.",
    "ls30": "She can speak three languages.",
    "ls31": "We eat dumplings on New Year's Day.",
    "ls32": "The little bird is singing in the tree.",
    "ls33": "I lost my pen this morning.",
    "ls34": "He wears glasses to school.",
    "ls35": "My grandmother tells us stories.",
    "ls36": "The bus stops near our school.",
    "ls37": "They are watering the flowers.",
    "ls38": "It gets dark early in winter.",
    "ls39": "I want to be a doctor.",
    "ls40": "She is good at drawing pictures.",
    "ls41": "We visit my uncle on Sundays.",
    "ls42": "The elephant drinks a lot of water.",
    "ls43": "He fell off his bike yesterday.",
    "ls44": "My shoes are under the bed.",
    "ls45": "Please close the window.",
    "ls46": "The movie starts at seven.",
    "ls47": "I help my mother clean the room.",
    "ls48": "Look at the beautiful rainbow!",
    "ls49": "We planted trees in the park.",
    "ls50": "He is waiting for his friend.",
    "ls51": "My sister plays the piano well.",
    "ls52": "The train is very fast.",
    "ls53": "I will bring an umbrella tomorrow.",
    "ls54": "The dog is chasing the ball.",
    "ls55": "Do you like ice cream?",
    "ls56": "She found a little cat in the garden.",
    "ls57": "We clean our classroom every Friday.",
    "ls58": "He is reading a story about the sea.",
}

# 保留原有中文提示（hint 的「=」后半段语义），这里直接给出完整 hint 文本
HINTS = {
    "ls21": ("I have a new bike.", "我有一辆新自行车"),
    "ls22": ("She is singing a song.", "她正在唱歌"),
    "ls23": ("We watch TV in the evening.", "我们晚上看电视"),
    "ls24": ("My cat drinks milk every day.", "我的猫每天喝牛奶"),
    "ls25": ("He is jumping very high.", "他跳得非常高"),
    "ls26": ("The children are playing football.", "孩子们正在踢足球"),
    "ls27": ("I brush my teeth before bed.", "我睡觉前刷牙"),
    "ls28": ("My father drives to work.", "我爸爸开车去上班"),
    "ls29": ("There are many stars in the sky.", "天空有很多星星"),
    "ls30": ("She can speak three languages.", "她会说三种语言"),
    "ls31": ("We eat dumplings on New Year's Day.", "我们在元旦吃饺子"),
    "ls32": ("The little bird is singing in the tree.", "小鸟在树上唱歌"),
    "ls33": ("I lost my pen this morning.", "我今天早上丢了钢笔"),
    "ls34": ("He wears glasses to school.", "他戴眼镜去上学"),
    "ls35": ("My grandmother tells us stories.", "我奶奶给我们讲故事"),
    "ls36": ("The bus stops near our school.", "公交车在我们学校附近停靠"),
    "ls37": ("They are watering the flowers.", "他们正在浇花"),
    "ls38": ("It gets dark early in winter.", "冬天天黑得早"),
    "ls39": ("I want to be a doctor.", "我想成为一名医生"),
    "ls40": ("She is good at drawing pictures.", "她擅长画画"),
    "ls41": ("We visit my uncle on Sundays.", "我们星期天去看我叔叔"),
    "ls42": ("The elephant drinks a lot of water.", "大象喝很多水"),
    "ls43": ("He fell off his bike yesterday.", "他昨天从自行车上摔下来了"),
    "ls44": ("My shoes are under the bed.", "我的鞋子在床下面"),
    "ls45": ("Please close the window.", "请关上窗户"),
    "ls46": ("The movie starts at seven.", "电影七点开始"),
    "ls47": ("I help my mother clean the room.", "我帮妈妈打扫房间"),
    "ls48": ("Look at the beautiful rainbow!", "看那道美丽的彩虹"),
    "ls49": ("We planted trees in the park.", "我们在公园里种了树"),
    "ls50": ("He is waiting for his friend.", "他正在等他的朋友"),
    "ls51": ("My sister plays the piano well.", "我妹妹钢琴弹得好"),
    "ls52": ("The train is very fast.", "火车非常快"),
    "ls53": ("I will bring an umbrella tomorrow.", "我明天会带一把伞"),
    "ls54": ("The dog is chasing the ball.", "狗正在追球"),
    "ls55": ("Do you like ice cream?", "你喜欢冰淇淋吗"),
    "ls56": ("She found a little cat in the garden.", "她在花园里发现了一只小猫"),
    "ls57": ("We clean our classroom every Friday.", "我们每周五打扫教室"),
    "ls58": ("He is reading a story about the sea.", "他正在读一个关于大海的故事"),
}

# 需要重做音频的听力句子（之前被写成了词汇发音）
REDO_AUDIO = {sid: SENTENCES[sid] for sid in SENTENCES if int(sid[2:]) >= 25}

# 只对本次扩充新增的题做答案位置轮换
NEW_ID_PREFIXES = ("v2", "v3", "v4", "v5", "ll", "sp", "lw", "tr", "se", "ls")


def is_new(key: str, q_id: str) -> bool:
    digits = "".join(c for c in q_id if c.isdigit())
    if not digits:
        return False
    n = int(digits)
    limits = {"vowel": 21, "listenLetter": 21, "spelling": 21, "listenWord": 21,
              "translate": 21, "sentence": 21, "listenSentence": 21}
    return n >= limits.get(key, 10 ** 9)


def rotate(q: dict, seed: int) -> dict:
    n = len(q["options"])
    k = seed % n
    if k == 0:
        return q
    shifted = q["options"][k:] + q["options"][:k]
    return {**q, "options": shifted, "answer": (q["answer"] - k) % n}


def say_to_m4a(text: str, outfile: Path) -> None:
    tmp = outfile.with_suffix(".aiff")
    subprocess.run(["say", "-v", "Samantha", "-r", "160", "-o", str(tmp), text], check=True)
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", str(tmp), str(outfile)], check=True)
    tmp.unlink(missing_ok=True)


def main() -> int:
    bank = json.loads(QFILE.read_text(encoding="utf-8"))

    # 1) 恢复 listenSentence 的 hint 与音频
    fixed_hint = 0
    for q in bank["listenSentence"]:
        info = HINTS.get(q["id"])
        if not info:
            continue
        en, zh = info
        want = f"{en} = {zh}"
        if q["hint"] != want:
            q["hint"] = want
            fixed_hint += 1
    print(f"hint 修复：{fixed_hint} 条")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for sid, sentence in REDO_AUDIO.items():
        out = AUDIO_DIR / f"s_{sid}.m4a"
        say_to_m4a(sentence, out)
    print(f"音频重做：{len(REDO_AUDIO)} 个")

    # 2) 新增题的答案位置轮换（用 id 数字作种子，可复现）
    rotated = 0
    for key, items in bank.items():
        for i, q in enumerate(items):
            if not is_new(key, q["id"]):
                continue
            digits = int("".join(c for c in q["id"] if c.isdigit()))
            new_q = rotate(q, (digits * 7 + i * 3) % 11)
            if new_q is not q:
                items[i] = new_q
                rotated += 1
    print(f"答案位置轮换：{rotated} 题")

    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    dist = Counter(q["answer"] for items in bank.values() for q in items)
    total = sum(dist.values())
    print("答案位置分布：", {k: f"{v} ({v / total * 100:.1f}%)" for k, v in sorted(dist.items())})
    print("总题数：", total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
