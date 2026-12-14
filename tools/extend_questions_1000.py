#!/usr/bin/env python3
"""题库扩容 760 → 950：每个题型统一补到 100 题。

做四件事：
1. 修复既有「同题干 + 同选项集合」的隐性撞车（顺序靠后的题换掉一个错误选项）。
   这些撞车此前只按精确 tuple 比较查不出（轮换后顺序不同），孩子会看到几乎一样的题。
2. 追加 190 道新题（每类补到 100），全部带组内选项集合去重检查：
   同一 prompt 下不允许出现选项集合（无序）相同的题。
3. 新题统一 answer=0，之后跑 balance_questions_700.py 做全库轮排。
4. 听力题只写 audio 路径，音频由 tts_edge.py --missing 免费补齐。

可重复运行：某类已达 100 题则跳过该类。
"""
import json
import re
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"

TARGET = 100
LETTERS = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
VOWELS = {"A", "E", "I", "O", "U"}
DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]
CJK_POOL = ["马", "灯", "城堡", "风筝", "书桌", "勺子", "叉子", "碗", "青蛙", "鸟巢",
            "刀", "椅子", "球", "杯子", "窗户", "树", "花", "雨", "雪", "风",
            "红色", "蓝色", "绿色", "黄色", "香蕉", "牛奶", "汤", "鸡蛋"]
# 听力句干扰项池（中文句意）
CJK_SENT_POOL = [
    "猫在沙发上睡觉。", "我喜欢苹果和牛奶。", "她每天去上学。", "他是个医生。",
    "我们在公园。", "外面在下雨。", "春天来了，花开了。", "他丢了铅笔。",
    "火车到站了。", "请把窗户关上。", "小猫喝温牛奶。", "我的新鞋是黑白色的。",
    "他每个星期天在游泳池游泳。", "今晚月亮很亮。", "小心，水很烫。",
    "我们星期六去图书馆。", "我早餐吃一个鸡蛋。", "注意红色交通信号灯。",
    "冬天是我最喜欢的季节。", "请帮我把盐递过来好吗？", "你把我的蓝色笔放哪儿了？",
    "我的叔叔在医院工作。", "他正在读一本关于大海的故事。", "我们在星期五打扫教室。",
    "我妈妈在做饭。", "你会弹钢琴吗？", "桌子上有一本书。", "昨天天气很冷。",
    "请不要在走廊里跑。", "谁是你的朋友？",
]

def is_cjk(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff]", text))


def option_pool(options: list[str]):
    """按选项形态挑替换候选池。"""
    if all(re.fullmatch(r"[A-Za-z]", o) for o in options):
        return LETTERS
    if all(re.fullmatch(r"\d+", o) for o in options):
        return DIGITS
    if all(is_cjk(o) for o in options):
        return CJK_POOL
    return None


def fix_existing_collisions(bank: dict) -> tuple[int, list[str]]:
    """同 prompt 下选项集合（无序）撞车：给后出现的题换掉一个错误选项。"""
    fixed, problems = 0, []
    for key, items in bank.items():
        used: dict[str, set] = {}
        for q in items:
            p = q["prompt"]
            used.setdefault(p, set())
            fs = frozenset(q["options"])
            if fs in used[p]:
                pool = option_pool(q["options"])
                done = False
                if pool:
                    correct = q["options"][q["answer"]]
                    for idx in range(len(q["options"])):
                        if idx == q["answer"]:
                            continue
                            continue
                        for cand in pool:
                            if cand == correct or cand in q["options"]:
                                continue
                            trial = list(q["options"])
                            trial[idx] = cand
                            if frozenset(trial) not in used[p]:
                                q["options"] = trial
                                done = True
                                break
                        if done:
                            break
                if done:
                    fixed += 1
                    fs = frozenset(q["options"])
                else:
                    problems.append(f"{key}/{q['id']}: 无法消除与同题干既有题的选项集合撞车")
            used[p].add(fs)
    return fixed, problems


def unique_triple(correct: str, pool: list[str], used: set, want=None) -> list[str] | None:
    """从 pool 里挑 3 个干扰项，使整组集合未出现过；want 用于形态约束。"""
    for combo in combinations(pool, 3):
        opts = [correct] + list(combo)
        if len(set(opts)) != 4:
            continue
        if want and not want(opts):
            continue
        if frozenset(opts) not in used:
            return opts
    return None


def main() -> int:
    bank = json.loads(QFILE.read_text(encoding="utf-8"))

    # 1) 既有撞车修复
    fixed, problems = fix_existing_collisions(bank)
    print(f"既有同集合撞车修复：{fixed} 题")
    if problems:
        print("\n".join(problems))
        return 1

    # 组内已用集合（修复后）
    used: dict[str, set] = {}
    prompts: dict[str, int] = {}
    for items in bank.values():
        for q in items:
            used.setdefault(q["prompt"], set()).add(frozenset(q["options"]))
            prompts[q["prompt"]] = prompts.get(q["prompt"], 0) + 1

    added_total = 0

    def push(key: str, q: dict):
        nonlocal added_total
        sig = (q["prompt"], tuple(q["options"]))
        assert frozenset(q["options"]) not in used[q["prompt"]], f"{q['id']} 组内集合撞车"
        used.setdefault(q["prompt"], set()).add(frozenset(q["options"]))
        bank[key].append(q)
        added_total += 1

    # 2) vowel → 100（补 12）
    n = TARGET - len(bank["vowel"])
    new_vowel = [
        ("Which letter is a vowel?", "U"), ("Which letter is a vowel?", "E"),
        ("Which letter is a vowel?", "I"), ("Which letter is a consonant?", "Q"),
        ("Which letter is a consonant?", "Z"), ("Which letter is a consonant?", "W"),
        ("How many vowels are in the word \"school\"?", "2"),
        ("How many consonants are in the word \"apple\"?", "3"),
    ]
    id_i = 89
    for prompt, correct in new_vowel:
        if n <= 0:
            break
        if prompt in prompts and prompts[prompt] >= 30:
            continue
        if re.fullmatch(r"[A-Z]", correct):
            pool = [l for l in LETTERS if l != correct]
            want = (lambda opts: sum(1 for o in opts if o in VOWELS) == (1 if correct in VOWELS else 3))
        else:
            pool = [d for d in DIGITS if d != correct]
            want = None
        opts = unique_triple(correct, pool, used.get(prompt, set()), want)
        if opts is None:
            continue
        hint = ""
        if "vowels" in prompt:
            hint = "元音字母：a e i o u"
        elif "consonants" in prompt:
            hint = "apple 里的辅音：p p l"
        elif "school" in prompt:
            hint = "school 里的元音：o o"
        bank["vowel"].append({"id": f"v{id_i:02d}", "prompt": prompt, "hint": hint or f"{correct} 是答案",
                              "options": opts, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(opts))
        added_total += 1
        n -= 1
        id_i += 1
    # 单词开头元音/辅音 4 道（固定文案）
    word_q = [
        ("Which word starts with a vowel?", ["egg", "dog", "cat", "pig"]),
        ("Which word starts with a vowel?", ["octopus", "bear", "mouse", "tiger"]),
        ("Which word starts with a consonant?", ["bear", "ice", "ant", "egg"]),
        ("Which word starts with a consonant?", ["zoo", "oven", "apple", "ear"]),
    ]
    for prompt, opts in word_q:
        if n <= 0:
            break
        correct = opts[0]
        want = (lambda o: sum(1 for x in o if x[0].upper() in VOWELS) == (1 if correct[0].upper() in VOWELS else 3))
        if not want(opts) or frozenset(opts) in used.get(prompt, set()):
            continue
        bank["vowel"].append({"id": f"v{id_i:02d}", "prompt": prompt,
                              "hint": "看单词的第一个字母", "options": opts, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(opts))
        added_total += 1
        n -= 1
        id_i += 1
    print(f"vowel: {len(bank['vowel'])}")

    # 3) listenLetter → 100（补 13；字母音频 l_a..l_z 已全存在）
    n = TARGET - len(bank["listenLetter"])
    order = "QZXJVWUYKHBMTNLRFGCSPAOE"
    idx = 88
    if n > 0:
        existing_audio_letters = {q["audio"].split("l_")[1].split(".")[0].upper()
                                  for q in bank["listenLetter"] if re.search(r"l_[a-z]\.m4a", q["audio"])}
        cycle = [c for c in order] + LETTERS  # 允许字母复用（音频都在）
        ci = 0
        while len(bank["listenLetter"]) < TARGET:
            correct = cycle[ci % len(cycle)]
            ci += 1
            pool = [l for l in LETTERS if l != correct]
            opts = unique_triple(correct, pool, used.get("🔊 听发音，选出你听到的字母", set()))
            if opts is None:
                continue
            prompt = "🔊 听发音，选出你听到的字母"
            bank["listenLetter"].append({
                "id": f"ll{idx}", "type": "audio", "prompt": prompt,
                "hint": f"{correct} 的发音", "audio": f"/audios/l_{correct.lower()}.m4a",
                "options": opts, "answer": 0})
            used.setdefault(prompt, set()).add(frozenset(opts))
            added_total += 1
            idx += 1
    print(f"listenLetter: {len(bank['listenLetter'])}")

    # 4) spelling → 100（补 13）
    new_spelling = [
        ("e _ g （鸡蛋）", "g", ["g", "k", "b", "p"], "egg 缺 g"),
        ("l _ g （腿）", "e", ["e", "a", "i", "o"], "leg"),
        ("a _ m （手臂）", "r", ["r", "l", "n", "p"], "arm"),
        ("e _ r （耳朵）", "a", ["a", "o", "i", "e"], "ear"),
        ("n _ se （鼻子）", "o", ["o", "a", "e", "i"], "nose"),
        ("m _ uth （嘴巴）", "o", ["o", "a", "e", "i"], "mouth"),
        ("f _ ot （脚）", "o", ["o", "a", "i", "u"], "foot"),
        ("k _ te （风筝）", "i", ["i", "a", "o", "e"], "kite"),
        ("b _ ll （球）", "a", ["a", "o", "i", "e"], "ball"),
        ("d _ ll （玩偶）", "o", ["o", "a", "i", "e"], "doll"),
        ("sh _ es （鞋子）", "o", ["o", "a", "i", "e"], "shoes"),
        ("补全单词：br__ther （兄弟）", "ot", ["ot", "or", "to", "on"], "brother = br + ot + her"),
        ("补全单词：bl__ck （黑色）", "ac", ["ac", "ca", "oa", "ai"], "black = bl + ac + k"),
    ]
    id_i = 88
    for prompt, correct, opts, hint in new_spelling:
        if len(bank["spelling"]) >= TARGET:
            break
        if prompt in prompts:
            continue
        if opts[0] != correct:
            continue
        bank["spelling"].append({"id": f"sp{id_i:02d}", "prompt": prompt, "hint": hint,
                                 "options": opts, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(opts))
        prompts[prompt] = prompts.get(prompt, 0) + 1
        added_total += 1
        id_i += 1
    print(f"spelling: {len(bank['spelling'])}")

    # 5) listenWord → 100（补 13：新单词音频 w_<word>.m4a）
    lw_en = [
        ("spoon", "勺子", ["spoon", "spone", "spown", "spoone"]),
        ("plate", "盘子", ["plate", "plade", "palte", "platte"]),
        ("knife", "刀", ["knife", "knive", "knief", "kife"]),
        ("bowl", "碗", ["bowl", "bowle", "boule", "boul"]),
        ("horse", "马", ["horse", "whorse", "hos", "house"]),
        ("castle", "城堡", ["castle", "casle", "cassle", "kastle"]),
        ("crown", "王冠", ["crown", "croun", "croan", "crawn"]),
    ]
    lw_cn = [
        ("fork", "叉子", ["椅子", "桌子", "碗"]),
        ("desk", "书桌", ["椅子", "床", "黑板"]),
        ("frog", "青蛙", ["马", "鸟", "蝴蝶"]),
        ("nest", "鸟巢", ["树", "花", "城堡"]),
        ("lamp", "灯", ["风筝", "杯子", "窗户"]),
        ("kite", "风筝", ["球", "勺子", "青蛙"]),
    ]
    prompt_en = "🔊 听单词，选出你听到的单词"
    prompt_cn = "🔊 听单词，选出对应的中文意思"
    for word, zh, wrong_opts in lw_en:
        if len(bank["listenWord"]) >= TARGET:
            break
        opts = list(wrong_opts)
        if frozenset(opts) in used.get(prompt_en, set()) or len(set(opts)) != 4:
            # 换干扰项
            alt = [w for w in ["spone", "spown", "kife", "firk", "furk", "boul", "bowle", "whorse",
                              "hos", "house", "casle", "cassle", "kastle", "croun", "croan", "plade",
                              "palte", "knive", "knief", "boule"] if w != word]
            got = unique_triple(word, alt, used.get(prompt_en, set()))
            if got is None:
                continue
            opts = got
        bank["listenWord"].append({
            "id": f"lw_{word}", "type": "audio", "prompt": prompt_en,
            "hint": f"{word} = {zh}", "audio": f"/audios/w_{word}.m4a",
            "options": opts, "answer": 0})
        used.setdefault(prompt_en, set()).add(frozenset(opts))
        added_total += 1
    for word, zh, wrong_opts in lw_cn:
        if len(bank["listenWord"]) >= TARGET:
            break
        base = [zh] + wrong_opts
        if len(set(base)) != 4 or frozenset(base) in used.get(prompt_cn, set()):
            got = unique_triple(zh, CJK_POOL, used.get(prompt_cn, set()))
            if got is None:
                continue
            base = got
        bank["listenWord"].append({
            "id": f"lw_{word}_cn", "type": "audio", "prompt": prompt_cn,
            "hint": f"{word} = {zh}", "audio": f"/audios/w_{word}.m4a",
            "options": base, "answer": 0})
        used.setdefault(prompt_cn, set()).add(frozenset(base))
        added_total += 1
    print(f"listenWord: {len(bank['listenWord'])}")

    # 6) translate → 100（补 13）
    tr_new = [
        ("sister", ["sister", "siter", "sistre", "sista"], "s-i-s-t-e-r"),
        ("brother", ["brother", "broter", "brither", "brohter"], "b-r-o-t-h-e-r"),
        ("bird", ["bird", "bord", "bard", "berd"], "b-i-r-d"),
        ("fish", ["fish", "fush", "fash", "fishe"], "f-i-s-h"),
        ("leg", ["leg", "lig", "legg", "lug"], "l-e-g"),
        ("arm", ["arm", "aim", "ram", "arr"], "a-r-m"),
        ("ear", ["ear", "eer", "ur", "ears"], "e-a-r"),
        ("shoe", ["shoe", "shue", "sheo", "show"], "s-h-o-e"),
        ("kite", ["kite", "kait", "keet", "kitee"], "k-i-t-e"),
        ("clock", ["clock", "clok", "cloack", "clocke"], "c-l-o-c-k"),
        ("lamp", ["lamp", "lomp", "lump", "lanp"], "l-a-m-p"),
        ("egg", ["egg", "eeg", "agg", "egs"], "e-g-g"),
        ("nest", ["nest", "netst", "nesst", "naste"], "n-e-s-t"),
    ]
    id_i = 88
    zh_names = {"sister": "姐妹", "brother": "兄弟", "bird": "鸟", "fish": "鱼", "leg": "腿",
                "arm": "手臂", "ear": "耳朵", "shoe": "鞋子", "kite": "风筝", "clock": "时钟",
                "lamp": "灯", "egg": "鸡蛋", "nest": "鸟巢"}
    for en, opts, hint in tr_new:
        if len(bank["translate"]) >= TARGET:
            break
        prompt = f"\"{zh_names[en]}\" 的英文是？"
        if prompt in prompts:
            continue
        bank["translate"].append({"id": f"tr{id_i:02d}", "prompt": prompt, "hint": hint,
                                  "options": opts, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(opts))
        prompts[prompt] = prompts.get(prompt, 0) + 1
        added_total += 1
        id_i += 1
    print(f"translate: {len(bank['translate'])}")

    # 7) sentence → 100（补 14）
    se_new = [
        ("He ___ my best friend.", ["is", "am", "are", "be"], "He 后面用 is"),
        ("They ___ watching TV now.", ["are", "is", "am", "be"], "They 后面用 are"),
        ("We ___ to the park yesterday.", ["went", "go", "goes", "going"], "yesterday 表示过去，用 went"),
        ("She ___ her homework every evening.", ["does", "do", "doing", "done"], "第三人称单数用 does"),
        ("There ___ two cats on the sofa.", ["are", "is", "am", "be"], "two cats 是复数，用 are"),
        ("___ you speak French?", ["Do", "Does", "Are", "Is"], "you 前面用 Do"),
        ("My mother ___ a nurse.", ["is", "are", "am", "be"], "My mother 是单数，用 is"),
        ("The children ___ in the garden.", ["are", "is", "am", "be"], "children 是复数，用 are"),
        ("Water ___ important for us.", ["is", "are", "am", "be"], "不可数名词用 is"),
        ("He can ___ a bicycle well.", ["ride", "rides", "riding", "rode"], "can 后面用动词原形"),
        ("Let's ___ football after school.", ["play", "plays", "playing", "to play"], "Let's 后面用动词原形"),
        ("What time ___ the film start?", ["does", "do", "is", "are"], "the film 是单数，用 does"),
        ("There isn't ___ milk in the cup.", ["any", "some", "a", "many"], "否定句用 any"),
        ("My brother ___ like vegetables.", ["doesn't", "don't", "isn't", "not"], "第三人称单数否定用 doesn't"),
    ]
    id_i = 87
    for prompt, opts, hint in se_new:
        if len(bank["sentence"]) >= TARGET:
            break
        if prompt in prompts:
            continue
        bank["sentence"].append({"id": f"se{id_i:02d}", "prompt": prompt, "hint": hint,
                                 "options": opts, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(opts))
        prompts[prompt] = prompts.get(prompt, 0) + 1
        added_total += 1
        id_i += 1
    print(f"sentence: {len(bank['sentence'])}")

    # 8) listenSentence → 100（补 12，音频 s_lsNN.m4a）
    ls_new = [
        ("ls89", "My uncle works in a hospital.", "我的叔叔在医院工作。"),
        ("ls90", "We go to the library on Saturdays.", "我们星期六去图书馆。"),
        ("ls91", "The little cat drinks warm milk.", "小猫喝温牛奶。"),
        ("ls92", "My new shoes are black and white.", "我的新鞋是黑白色的。"),
        ("ls93", "Look out for the red traffic lights.", "注意红色交通信号灯。"),
        ("ls94", "Winter is my favourite season.", "冬天是我最喜欢的季节。"),
        ("ls95", "Can you pass me the salt, please?", "请帮我把盐递过来好吗？"),
        ("ls96", "The moon is bright tonight.", "今晚月亮很亮。"),
        ("ls97", "I eat an egg for breakfast.", "我早餐吃一个鸡蛋。"),
        ("ls98", "He swims in the pool every Sunday.", "他每个星期天在游泳池游泳。"),
        ("ls99", "Be careful, the water is hot.", "小心，水很烫。"),
        ("ls100", "Where did you put my blue pen?", "你把我的蓝色笔放哪儿了？"),
    ]
    prompt_ls = "🔊 听句子，选出正确的中文意思"
    pool_ls = [s for s in CJK_SENT_POOL]
    for lid, en, zh in ls_new:
        if len(bank["listenSentence"]) >= TARGET:
            break
        opts = unique_triple(zh, pool_ls, used.get(prompt_ls, set()))
        if opts is None:
            print(f"  ! {lid}: 找不到不重复的干扰项组合，跳过")
            continue
        bank["listenSentence"].append({
            "id": lid, "type": "audio", "prompt": prompt_ls,
            "hint": f"{en} = {zh}", "audio": f"/audios/s_{lid}.m4a",
            "options": opts, "answer": 0})
        used.setdefault(prompt_ls, set()).add(frozenset(opts))
        added_total += 1
    print(f"listenSentence: {len(bank['listenSentence'])}")

    # 9) antonym → 100（补 50）
    an_new = [
        ("angry", "calm", ["sad", "hungry", "sleepy"]), ("awake", "asleep", ["tired", "lazy", "quiet"]),
        ("brave", "afraid", ["angry", "strong", "fast"]), ("busy", "free", ["tired", "sad", "loud"]),
        ("difficult", "easy", ["short", "soft", "slow"]), ("down", "up", ["left", "right", "front"]),
        ("empty", "full", ["big", "thin", "old"]), ("far", "near", ["tall", "wide", "fast"]),
        ("finish", "start", ["stop", "win", "open"]), ("forget", "remember", ["think", "dream", "sleep"]),
        ("huge", "tiny", ["big", "wide", "heavy"]), ("inside", "outside", ["above", "under", "between"]),
        ("laugh", "cry", ["shout", "sing", "dance"]), ("later", "earlier", ["soon", "now", "always"]),
        ("life", "death", ["heart", "body", "sleep"]), ("lose", "find", ["win", "keep", "buy"]),
        ("more", "less", ["many", "few", "much"]), ("most", "least", ["all", "some", "many"]),
        ("narrow", "wide", ["long", "high", "short"]), ("next", "last", ["only", "few", "new"]),
        ("over", "under", ["above", "behind", "near"]), ("quick", "slow", ["short", "small", "soft"]),
        ("same", "different", ["old", "new", "like"]), ("shallow", "deep", ["short", "thin", "low"]),
        ("simple", "hard", ["easy", "small", "short"]), ("smooth", "rough", ["soft", "clean", "wet"]),
        ("summer", "winter", ["spring", "autumn", "season"]), ("sweet", "sour", ["salty", "dry", "cold"]),
        ("thin", "thick", ["long", "wide", "big"]), ("together", "alone", ["many", "full", "near"]),
        ("top", "bottom", ["high", "side", "middle"]), ("ugly", "beautiful", ["small", "old", "angry"]),
        ("useful", "useless", ["good", "new", "strong"]), ("wide", "narrow", ["broad", "long", "high"]),
        ("winter", "summer", ["spring", "cold", "snow"]), ("wrong", "right", ["bad", "false", "wrong"]),
        ("before", "after", ["first", "later", "now"]), ("behind", "front", ["near", "under", "above"]),
        ("better", "worse", ["best", "bad", "good"]), ("black", "white", ["dark", "blue", "night"]),
        ("dangerous", "safe", ["brave", "strong", "fast"]), ("deep", "shallow", ["short", "thin", "low"]),
        ("dirty", "clean", ["messy", "wet", "dark"]), ("east", "west", ["north", "south", "left"]),
        ("even", "odd", ["big", "small", "old"]), ("lucky", "unlucky", ["rich", "sad", "happy"]),
        ("find", "lose", ["win", "hide", "keep"]), ("floor", "ceiling", ["wall", "ground", "mat"]),
        ("glad", "sad", ["angry", "tired", "hungry"]), ("hard", "soft", ["small", "light", "heavy"]),
    ]
    id_i = 51
    for word, correct, wrong in an_new:
        if len(bank["antonym"]) >= TARGET:
            break
        prompt = f"\"{word}\" 的反义词是？"
        opts = [correct] + wrong
        if len(set(opts)) != 4:
            continue
        bank["antonym"].append({"id": f"an{id_i:02d}", "prompt": prompt,
                                "hint": f"{word} 的反义词是 {correct}", "options": opts, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(opts))
        added_total += 1
        id_i += 1
    print(f"antonym: {len(bank['antonym'])}")

    # 10) category → 100（补 50，index 0 是「不属于」的那个）
    ca_new = [
        ("desert animal", ["penguin", "camel", "snake", "lizard"]),
        ("mountain animal", ["whale", "goat", "eagle", "yak"]),
        ("insect", ["spider", "ant", "bee", "beetle"]),
        ("bird of prey", ["sparrow", "owl", "eagle", "hawk"]),
        ("hot drink", ["lemonade", "tea", "coffee", "cocoa"]),
        ("winter sport", ["swim", "ski", "skate", "sled"]),
        ("animal in water", ["horse", "fish", "frog", "duck"]),
        ("school subject", ["football", "math", "art", "music"]),
        ("thing in the sky", ["tree", "sun", "moon", "cloud"]),
        ("thing on a desk", ["fridge", "lamp", "computer", "notebook"]),
        ("bathroom thing", ["pan", "towel", "soap", "toothbrush"]),
        ("garden thing", ["chair", "flower", "grass", "tree"]),
        ("bedroom thing", ["stove", "bed", "lamp", "mirror"]),
        ("foot wear", ["hat", "socks", "shoes", "boots"]),
        ("writing tool", ["cup", "pen", "pencil", "marker"]),
        ("yellow food", ["blueberry", "banana", "corn", "lemon"]),
        ("red thing", ["grass", "apple", "tomato", "cherry"]),
        ("fast vehicle", ["bicycle", "plane", "rocket", "train"]),
        ("slow animal", ["rabbit", "snail", "turtle", "sloth"]),
        ("animal with stripes", ["elephant", "zebra", "tiger", "skunk"]),
        ("animal that jumps", ["snake", "frog", "kangaroo", "grasshopper"]),
        ("thing that flies", ["boat", "plane", "bird", "kite"]),
        ("snow word", ["sandcastle", "snowman", "snowball", "snowflake"]),
        ("rain thing", ["sunglasses", "umbrella", "raincoat", "boots"]),
        ("animal with shell", ["dolphin", "snail", "clam", "tortoise"]),
        ("cooking tool", ["pillow", "pan", "pot", "spatula"]),
        ("food on bread", ["socks", "butter", "jam", "cheese"]),
        ("playground thing", ["desk", "slide", "swing", "seesaw"]),
        ("teacher tool", ["pillow", "board", "chalk", "marker"]),
        ("helper people", ["pirate", "doctor", "teacher", "fireman"]),
        ("big cat", ["horse", "lion", "tiger", "leopard"]),
        ("farm bird", ["lion", "hen", "duck", "goose"]),
        ("bedtime word", ["textbook", "pillow", "blanket", "pyjamas"]),
        ("thing in fridge", ["socks", "milk", "eggs", "juice"]),
        ("strong animal", ["ant", "elephant", "lion", "bear"]),
        ("small animal", ["elephant", "mouse", "ant", "rabbit"]),
        ("animal with wings", ["fish", "bird", "bat", "butterfly"]),
        ("two-wheel vehicle", ["train", "bicycle", "motorcycle", "scooter"]),
        ("water vehicle", ["bus", "boat", "ship", "canoe"]),
        ("space thing", ["boat", "rocket", "planet", "star"]),
        ("story character", ["pencil", "prince", "witch", "giant"]),
        ("circus show", ["toothbrush", "clown", "magician", "acrobat"]),
        ("baby animal", ["hen", "kitten", "puppy", "calf"]),
        ("bird that cannot fly", ["eagle", "penguin", "ostrich", "emu"]),
        ("thing made of paper", ["plate", "book", "card", "letter"]),
        ("thing made of glass", ["shirt", "window", "mirror", "bottle"]),
        ("which is NOT a sleep word?", ["run", "sleep", "dream", "snore"]),
        ("thing on a farm", ["spaceship", "barn", "fence", "tractor"]),
        ("clothes for cold days", ["shorts", "coat", "scarf", "gloves"]),
    ]
    id_i = 51
    for name, opts in ca_new:
        if len(bank["category"]) >= TARGET:
            break
        prompt = f"Which one is NOT {name}?"
        if prompt in prompts or len(set(opts)) != 4:
            continue
        bank["category"].append({"id": f"ca{id_i:02d}", "prompt": prompt,
                                 "hint": f"{opts[1]} / {opts[2]} / {opts[3]} 都属于 {name}",
                                 "options": opts, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(opts))
        prompts[prompt] = prompts.get(prompt, 0) + 1
        added_total += 1
        id_i += 1
    print(f"category: {len(bank['category'])}")

    # 11) math → 100（补 50）
    NUM = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
           8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen",
           14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen",
           19: "nineteen", 20: "twenty"}
    math_ops = ([(a, "+", b) for a in range(3, 16) for b in range(2, 16)]
                + [(a, "-", b) for a in range(4, 20) for b in range(2, 16)])
    id_i = 51
    for a, op, b in math_ops:
        if len(bank["math"]) >= TARGET:
            break
        res = a + b if op == "+" else a - b
        if res < 1 or res > 20:
            continue
        prompt = f"{NUM[a]} {op} {NUM[b]} = ?"
        if prompt in prompts:
            continue
        banned = {NUM[res], NUM[a], NUM[b]}
        pool = [w for w in NUM.values() if w not in banned]
        distract = unique_triple(NUM[res], pool, used.get(prompt, set()))
        if distract is None:
            continue
        bank["math"].append({"id": f"ma{id_i:02d}", "prompt": prompt,
                             "hint": f"{a} {'+' if op == '+' else '−'} {b} = {res}",
                             "options": distract, "answer": 0})
        used.setdefault(prompt, set()).add(frozenset(distract))
        prompts[prompt] = prompts.get(prompt, 0) + 1
        added_total += 1
        id_i += 1
    print(f"math: {len(bank['math'])}")

    # 汇总
    allq = [q for items in bank.values() for q in items]
    print(f"新增 {added_total} 题，全库 {len(allq)} 题")
    short = {k: len(v) for k, v in bank.items() if len(v) < TARGET}
    if short:
        print(f"未补足：{short}")

    # 写回（balance 脚本再统一轮换与体检）
    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写回 questions.json（新题 answer=0，待 balance 轮换）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
