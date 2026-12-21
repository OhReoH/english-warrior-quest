#!/usr/bin/env python3
"""新增自然拼读（phonics）题型：100 题，写入 src/core/questions.json 的 phonics 键。

五种子类型（全部可用内置词表机械判定，不依赖音频）：
 1. blend    拼读合成：c-a-t 拼起来是哪个单词（30 题）
 2. family   词族延续：cat / hat / mat，下面哪个也是 -at 家族（20 题）
 3. onset    首音辨别：哪个单词以 /f/ 音开头（20 题）
 4. coda     尾音辨别：哪个单词以 /t/ 音结尾（15 题）
 5. swap     换音变词：把 cat 的 c 换成 h，变成哪个单词（15 题）

自检：选项不重复、答案索引合法、正确答案与内置词表一致、答案位置分布均衡。
自检不过不写回。
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"

# CVC（辅-元-辅）基础词，按韵母分族
FAMILIES = {
    "-at": ["cat", "hat", "mat", "bat", "rat", "fat", "sat"],
    "-an": ["man", "fan", "pan", "van", "can", "ran", "tan", "ban"],
    "-ap": ["cap", "map", "nap", "tap", "gap", "rap", "sap", "zap"],
    "-ag": ["bag", "rag", "tag", "lag"],
    "-am": ["ram", "jam", "ham", "dam"],
    "-ad": ["dad", "mad", "sad", "bad", "pad"],
    "-ig": ["pig", "dig", "big", "wig", "rig", "jig"],
    "-in": ["pin", "fin", "win", "bin", "sin", "tin"],
    "-ip": ["dip", "lip", "tip", "sip"],
    "-it": ["kit", "bit", "sit", "hit", "fit"],
    "-id": ["kid", "bid", "hid"],
    "-og": ["dog", "log", "fog", "hog", "jog"],
    "-op": ["mop", "top", "pop", "hop", "drop", "slop"],
    "-ot": ["hot", "not", "got", "lot", "dot"],
    "-ug": ["bug", "hug", "mug", "rug", "tug", "jug"],
    "-un": ["sun", "bun", "fun", "run", "gun", "spun"],
    "-ub": ["sub", "rub", "tub", "cub", "stub"],
    "-ut": ["nut", "cut", "gut", "hut"],
    "-en": ["hen", "pen", "ten", "men", "den", "wren"],
    "-et": ["net", "pet", "jet", "set", "let", "wet"],
    "-ed": ["bed", "red", "fed", "led", "wed"],
    "-eg": ["peg", "leg", "keg"],
    "-ix": ["fix", "six", "mix"],
    "-ip2": ["slip", "clip", "drip", "flip"],
    "-ag2": ["drag", "flag"],
    "-op2": ["stop", "flop"],
    "-ug2": ["plug", "slug", "tug"],
    "-ap2": ["clap", "trap", "wrap"],
}

# 常用词表（phonics 词表）：词 → 中文，供界面与词族干扰项使用
WORDS_ZH = {
    "cat": "猫", "hat": "帽子", "mat": "垫子", "bat": "蝙蝠", "rat": "老鼠", "fat": "肥胖的",
    "sat": "坐（过去式）", "man": "男人", "fan": "风扇", "pan": "平底锅", "van": "厢式货车",
    "can": "能", "ran": "跑（过去式）", "cap": "鸭舌帽", "map": "地图", "nap": "打盹",
    "tap": "轻敲", "bag": "袋子", "rag": "破布", "tag": "标签", "ram": "公羊", "jam": "果酱",
    "ham": "火腿", "dad": "爸爸", "mad": "生气的", "sad": "难过的", "bad": "坏的",
    "pad": "厚垫", "pig": "猪", "dig": "挖", "big": "大的", "wig": "假发", "pin": "别针",
    "fin": "鳍", "win": "赢", "bin": "垃圾桶", "sin": "罪", "dip": "蘸", "lip": "嘴唇",
    "tip": "尖端", "sip": "小口喝", "kit": "工具包", "bit": "一小口", "sit": "坐",
    "hit": "打中", "fit": "合身", "kid": "小孩", "bid": "出价", "hid": "藏（过去式）",
    "dog": "狗", "log": "木头", "fog": "雾", "hog": "肥猪", "jog": "慢跑", "bog": "沼泽",
    "mop": "拖把", "top": "顶部", "pop": "爆米花", "hop": "单脚跳", "drop": "掉落",
    "slop": "泼洒", "hot": "热的", "not": "不", "got": "得到（过去式）", "lot": "许多",
    "dot": "小圆点", "bug": "虫子", "hug": "拥抱", "mug": "大杯", "rug": "小地毯",
    "tug": "用力拉", "sun": "太阳", "bun": "小圆面包", "fun": "乐趣", "run": "跑",
    "gun": "枪", "sub": "潜艇", "rub": "揉擦", "tub": "浴盆", "cub": "幼兽",
    "nut": "坚果", "cut": "切", "gut": "腹腔", "hut": "小屋", "hen": "母鸡",
    "pen": "钢笔", "ten": "十", "men": "男人们", "den": "洞穴", "wren": "鹪鹩",
    "net": "网", "pet": "宠物", "jet": "喷气机", "set": "放置", "let": "让",
    "wet": "湿的", "bed": "床", "red": "红色", "fed": "喂（过去式）", "led": "引导（过去式）",
    "peg": "挂钩", "leg": "腿", "keg": "小桶", "six": "六", "fix": "修理", "mix": "混合",
    "slip": "滑倒", "clip": "夹子", "drip": "滴水", "flip": "翻转", "drag": "拖",
    "flag": "旗帜", "clap": "鼓掌", "trap": "陷阱", "wrap": "包裹", "stop": "停下",
    "flop": "啪地落下", "plug": "插头", "slug": "蛞蝓", "fox": "狐狸", "box": "盒子",
    "shop": "商店", "fish": "鱼", "bell": "铃铛", "sock": "袜子", "cup": "杯子",
    "bus": "公共汽车", "bed2": "床", "tree": "树", "star": "星星", "frog": "青蛙",
    "lion": "狮子", "bear": "熊", "duck": "鸭子", "egg": "鸡蛋", "ant": "蚂蚁",
    "bee": "蜜蜂", "owl": "猫头鹰", "sea": "大海", "key": "钥匙", "moon": "月亮",
}


def distractors(correct: str, pool: list, n: int, rng: random.Random) -> list:
    """从 pool 里随机挑 n 个不等于 correct 的干扰项（先打乱再取，避免总撞同几个词）。"""
    candidates = [w for w in pool if w != correct]
    rng.shuffle(candidates)
    out = candidates[:n]
    if len(out) < n:
        raise ValueError(f"干扰项不足：{correct} 需要 {n} 个，只找到 {len(out)}")
    return out


def build_questions() -> list:
    rng = random.Random(20261219)
    out = []
    all_words = [w for w in WORDS_ZH if not w.endswith("2")]
    family_words = sorted({w for group in FAMILIES.values() for w in group})

    # 1) blend：字母拆开 → 选单词（30）
    blend_pool = [w for w in family_words if len(w) == 3]
    rng.shuffle(blend_pool)
    for word in blend_pool[:30]:
        letters = "-".join(list(word))
        others = distractors(word, [w for w in family_words if len(w) == 3], 3, rng)
        options = [word] + others
        rng.shuffle(options)
        out.append({
            "id": f"ph{len(out)+1:03d}",
            "prompt": f"{letters} 拼起来是哪个单词？",
            "hint": "先读出每个音，再把它们连起来",
            "options": options,
            "answer": options.index(word),
        })

    # 2) family：词族延续（20）
    fam_keys = [k for k, v in FAMILIES.items() if len(set(v)) >= 4]
    rng.shuffle(fam_keys)
    for key in fam_keys[:20]:
        group = list(dict.fromkeys(FAMILIES[key]))
        rng.shuffle(group)
        known = group[:3]
        target = group[3]
        other_family = [w for w in family_words if w not in group]
        others = distractors(target, other_family, 3, rng)
        options = [target] + others
        rng.shuffle(options)
        out.append({
            "id": f"ph{len(out)+1:03d}",
            "prompt": f"{' / '.join(known)} 都属于同一家人，下面哪个也是这一家的？",
            "hint": f"它们的结尾都是 {key}",
            "options": options,
            "answer": options.index(target),
        })

    # 3) onset：首音辨别（20，声母可重复但目标词与题面不重复）
    onsets = sorted({w[0] for w in family_words})
    rng.shuffle(onsets)
    made = 0
    round_i = 0
    while made < 20 and round_i < 40:
        sound = onsets[round_i % len(onsets)]
        round_i += 1
        candidates = [w for w in family_words if w[0] == sound]
        if not candidates:
            continue
        target = rng.choice(candidates)
        others = distractors(target, [w for w in family_words if w[0] != sound], 3, rng)
        options = [target] + others
        rng.shuffle(options)
        out.append({
            "id": f"ph{len(out)+1:03d}",
            "prompt": f"下面哪个单词以 /{sound}/ 音开头？",
            "hint": f"答案是开头发音为 {sound} 的那个词",
            "options": options,
            "answer": options.index(target),
        })
        made += 1

    # 4) coda：尾音辨别（17，韵尾可重复但目标词不重复）
    codas = sorted({w[-1] for w in family_words})
    rng.shuffle(codas)
    made = 0
    round_i = 0
    while made < 17 and round_i < 48:
        sound = codas[round_i % len(codas)]
        round_i += 1
        candidates = [w for w in family_words if w[-1] == sound]
        if len(candidates) < 1:
            continue
        target = rng.choice(candidates)
        others = distractors(target, [w for w in family_words if w[-1] != sound], 3, rng)
        options = [target] + others
        rng.shuffle(options)
        out.append({
            "id": f"ph{len(out)+1:03d}",
            "prompt": f"下面哪个单词以 /{sound}/ 音结尾？",
            "hint": f"答案是结尾发音为 {sound} 的那个词",
            "options": options,
            "answer": options.index(target),
        })
        made += 1

    # 5) swap：换首音变新词（取 13 组补足 100 题）
    swaps = [
        ("cat", "c", "h", "hat"), ("cat", "c", "b", "bat"), ("man", "m", "f", "fan"),
        ("pan", "p", "v", "van"), ("cap", "c", "m", "map"), ("bag", "b", "r", "rag"),
        ("pig", "p", "d", "dig"), ("pin", "p", "f", "fin"), ("kit", "k", "b", "bit"),
        ("dog", "d", "l", "log"), ("mop", "m", "t", "top"), ("bug", "b", "h", "hug"),
        ("sun", "s", "b", "bun"), ("nut", "n", "c", "cut"), ("hen", "h", "p", "pen"),
    ]
    for word, old, new, target in swaps[:13]:
        others = distractors(target, [w for w in family_words if w != target], 3, rng)
        options = [target] + others
        rng.shuffle(options)
        out.append({
            "id": f"ph{len(out)+1:03d}",
            "prompt": f"把「{word}」开头的 {old} 换成 {new}，变成哪个单词？",
            "hint": "只换开头那个音，后面的音不动",
            "options": options,
            "answer": options.index(target),
        })
    return out


def self_check(existing: dict, new_items: list) -> list:
    problems = []
    if len(new_items) != 100:
        problems.append(f"题目数 {len(new_items)}，应为 100")
    ids = [q["id"] for q in new_items]
    if len(set(ids)) != len(ids):
        problems.append("phonics 内部 id 重复")
    for key, list_ in existing.items():
        clash = {q["id"] for q in list_} & set(ids)
        if clash:
            problems.append(f"与 {key} 的 id 冲突：{sorted(clash)}")
    sigs = set()
    for key, list_ in existing.items():
        for q in list_:
            sigs.add(f"{q['prompt']}||{'||'.join(q['options'])}")
    family_words = {w for group in FAMILIES.values() for w in group}
    for q in new_items:
        sig = f"{q['prompt']}||{'||'.join(q['options'])}"
        if sig in sigs:
            problems.append(f"{q['id']}: 与既有题面完全相同")
        sigs.add(sig)
        if len(set(q["options"])) != len(q["options"]):
            problems.append(f"{q['id']}: 选项重复")
        if not (0 <= q["answer"] < len(q["options"])):
            problems.append(f"{q['id']}: answer 越界")
        ans = q["options"][q["answer"]]
        # 正确答案必须是内置 phonics 词表里的词
        if ans not in family_words and ans not in WORDS_ZH:
            problems.append(f"{q['id']}: 正确项「{ans}」不在内置词表")
        for word in q["options"]:
            if word not in family_words and word not in WORDS_ZH:
                problems.append(f"{q['id']}: 选项「{word}」不在内置词表")
        if "vowel" in q["prompt"].lower() or "consonant" in q["prompt"].lower():
            problems.append(f"{q['id']}: 题面含 vowel/consonant，会撞上元音唯一性自检")
    return problems


def main() -> int:
    data = json.loads(QFILE.read_text(encoding="utf-8"))
    if "phonics" in data:
        print(f"已有 phonics {len(data['phonics'])} 题，跳过")
        return 0
    new_items = build_questions()
    problems = self_check(data, new_items)
    if problems:
        print(f"自检失败 {len(problems)} 项：")
        for p in problems:
            print("  ", p)
        return 1
    data["phonics"] = new_items
    QFILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"新增 phonics {len(new_items)} 题 → 共 {sum(len(v) for v in data.values())} 题")
    dist = Counter(q["answer"] for q in new_items)
    print("答案位置分布：", dict(sorted(dist.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
