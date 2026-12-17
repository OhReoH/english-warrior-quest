#!/usr/bin/env python3
"""题库扩容：10 个题型各追加 20 道，1000 → 1200 题。

设计约束（与 src/core/questions.test.ts 一一对应，追加前逐项自检）：
- 同 prompt 下选项集合不重复；同一 prompt 的选项集合内部选项不重复
- 每题 answer 是合法索引
- 全库正确答案位置分布不退化（追加后每个位置占比仍 < 50%）
- 元音/辅音单选题必须只有 1 个可机械判定的正确答案（字母 / 字母组 / 单词首字母三种形态）
- 音频题必须带 /audios/ 路径；新增听力词/句在 tts_edge.py 的规范表里登记，音频随后生成

用法：
    python3 tools/expand_bank.py            # 追加并自检
    python3 tools/expand_bank.py --revert   # 恢复到本次追加前（用备份）
"""
import argparse
import json
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"
BACKUP_DIR = ROOT / "backups"

VOWELS = set("AEIOU")

# ============ 各题型新增题目（人工撰写，脚本只做校验与写入） ============

NEW: dict[str, list[dict]] = {}

# ---- 元音辅音 20 道 ----
NEW["vowel"] = [
    {"id": "v101", "prompt": "Which letter is a vowel?", "hint": "元音字母：a e i o u", "options": ["U", "K", "T", "P"], "answer": 0},
    {"id": "v102", "prompt": "Which letter is a consonant?", "hint": "除 a e i o u 外都是辅音", "options": ["R", "A", "E", "O"], "answer": 0},
    {"id": "v103", "prompt": "Which one is a vowel?", "hint": "元音字母：a e i o u", "options": ["Y", "I", "M", "S"], "answer": 1},
    {"id": "v104", "prompt": "Which one is a consonant?", "hint": "a e i o u 是元音", "options": ["A", "E", "B", "U"], "answer": 2},
    {"id": "v105", "prompt": "Which word starts with a vowel?", "hint": "umbrella 以 u 开头", "options": ["umbrella", "chair", "table", "door"], "answer": 0},
    {"id": "v106", "prompt": "Which word starts with a consonant?", "hint": "lion 以 l 开头", "options": ["egg", "ice", "owl", "lion"], "answer": 3},
    {"id": "v107", "prompt": "Which group has only vowels?", "hint": "元音字母：a e i o u", "options": ["A, E, I", "B, C, D", "F, G, H", "J, K, L"], "answer": 0},
    {"id": "v108", "prompt": "Which group has only vowels?", "hint": "逐个检查每个字母", "options": ["M, N, P", "O, U, A", "E, R, T", "S, I, O"], "answer": 1},
    {"id": "v109", "prompt": "How many vowels are in the word \"tomato\"?", "hint": "t-o-m-a-t-o 里 o、a、o 是元音", "options": ["1", "2", "3", "4"], "answer": 1},
    {"id": "v110", "prompt": "How many vowels are in the word \"potato\"?", "hint": "p-o-t-a-t-o 里 o、a、o 是元音", "options": ["2", "3", "4", "1"], "answer": 1},
    {"id": "v111", "prompt": "How many vowels are in the word \"weather\"?", "hint": "w-e-a-t-h-e-r 里 e、a、e 是元音", "options": ["2", "4", "3", "5"], "answer": 2},
    {"id": "v112", "prompt": "How many vowels are in the word \"breakfast\"?", "hint": "b-r-e-a-k-f-a-s-t 里 e、a、a 是元音", "options": ["4", "3", "2", "5"], "answer": 1},
    {"id": "v113", "prompt": "How many consonants are in the word \"river\"?", "hint": "r-i-v-e-r 里 r、v、r 是辅音", "options": ["1", "2", "3", "4"], "answer": 2},
    {"id": "v114", "prompt": "How many consonants are in the word \"cloud\"?", "hint": "c-l-o-u-d 里 c、l、d 是辅音", "options": ["2", "3", "4", "1"], "answer": 1},
    {"id": "v115", "prompt": "Which letter is a vowel in \"mountain\"?", "hint": "mountain 里的元音是 o、u、a、i", "options": ["n", "o", "t", "m"], "answer": 1},
    {"id": "v116", "prompt": "Which letter is a consonant in \"apple\"?", "hint": "apple 里 p、l 是辅音，单选 p", "options": ["a", "e", "p", "o"], "answer": 2},
    {"id": "v117", "prompt": "Find the vowel.", "hint": "元音字母：a e i o u", "options": ["G", "W", "H", "E"], "answer": 3},
    {"id": "v118", "prompt": "Find the consonant.", "hint": "除 a e i o u 外都是辅音", "options": ["Q", "I", "O", "A"], "answer": 0},
    {"id": "v119", "prompt": "Which word starts with a vowel?", "hint": "orange 以 o 开头", "options": ["orange", "banana", "grape", "pear"], "answer": 0},
    {"id": "v120", "prompt": "How many vowels are in the word \"elephant\"?", "hint": "e-l-e-p-h-a-n-t 里 e、e、a 是元音", "options": ["2", "3", "4", "5"], "answer": 1},
]

# ---- 听音辨字母 20 道（复用已有 26 个字母音频）----
LL_LETTER = {  # 题目 id → 音频字母（答案必须等于该字母）
    "ll101": "b", "ll102": "d", "ll103": "f", "ll104": "g", "ll105": "h",
    "ll106": "j", "ll107": "k", "ll108": "m", "ll109": "n", "ll110": "p",
    "ll111": "q", "ll112": "r", "ll113": "s", "ll114": "t", "ll115": "v",
    "ll116": "w", "ll117": "x", "ll118": "y", "ll119": "z", "ll120": "c",
}
# 易混字母优先作干扰项（形近/音近），不足时按字母表顺序补齐
CONFUSABLE = {
    "b": "dpt", "d": "bpq", "f": "tsvx", "g": "jqk", "h": "kmn",
    "j": "gqy", "k": "gqc", "m": "nwh", "n": "mhl", "p": "bdq",
    "q": "gko", "r": "lwn", "s": "zcx", "t": "fdp", "v": "bfw",
    "w": "vuy", "x": "skz", "y": "jwu", "z": "scx", "c": "kqs",
}
_existing_ll = json.loads(QFILE.read_text(encoding="utf-8"))["listenLetter"]
_used_combos = {tuple(sorted(q["options"])) for q in _existing_ll}
NEW["listenLetter"] = []
for i, (qid, letter) in enumerate(LL_LETTER.items(), start=1):
    # 干扰项候选：易混字母优先，其余按字母表顺序；逐个组合试到不与已有题撞车为止
    pool = [c for c in CONFUSABLE.get(letter, "") if c != letter]
    pool += [c for c in "abcdefghijklmnopqrstuvwxyz"
             if c != letter and c not in pool]
    pos = (i - 1) % 4
    chosen = None
    for d3 in [(pool[a], pool[b], pool[c])
               for a in range(8) for b in range(a + 1, 9) for c in range(b + 1, 10)]:
        options = [letter.upper()] + [x.upper() for x in d3]
        options[0], options[pos] = options[pos], options[0]
        combo = tuple(sorted(options))
        if combo not in _used_combos:
            chosen = (options, combo)
            break
    assert chosen, f"{qid}: 找不到不重复的选项组合"
    options, combo = chosen
    _used_combos.add(combo)
    _used_combos.add(combo)
    NEW["listenLetter"].append({
        "id": qid,
        "type": "audio",
        "prompt": "🔊 听发音，选出你听到的字母",
        "hint": f"{letter.upper()} 的发音",
        "audio": f"/audios/l_{letter}.m4a",
        "options": options,
        "answer": pos,
    })

# ---- 拼写单词 20 道（全部新词）----
SPELL_WORDS = [
    ("socks", "袜子", 1), ("shoes", "鞋子", 1), ("drum", "鼓", 1), ("piano", "钢琴", 1),
    ("guitar", "吉他", 1), ("train", "火车", 0), ("boat", "小船", 1), ("bus", "公交车", 1),
    ("bike", "自行车", 1), ("plane", "飞机", 1), ("wheel", "轮子", 1), ("bridge", "桥", 1),
    ("forest", "森林", 1), ("river", "河", 1), ("mountain", "山", 1), ("beach", "海滩", 1),
    ("stone", "石头", 1), ("leaf", "叶子", 1), ("grass", "草", 1), ("feather", "羽毛", 1),
]
SPELL_LETTERS = [
    ("o", ["a", "e", "o", "u"]), ("o", ["o", "u", "a", "i"]), ("u", ["a", "o", "e", "u"]),
    ("i", ["a", "o", "i", "u"]), ("u", ["u", "i", "a", "o"]), ("r", ["r", "l", "w", "n"]),
    ("o", ["i", "o", "a", "e"]), ("u", ["a", "e", "i", "u"]), ("i", ["i", "a", "o", "e"]),
    ("a", ["e", "i", "o", "a"]), ("e", ["a", "i", "o", "e"]), ("i", ["o", "u", "i", "a"]),
    ("o", ["a", "e", "u", "o"]), ("i", ["u", "o", "i", "e"]), ("o", ["u", "o", "e", "a"]),
    ("e", ["e", "a", "i", "o"]), ("o", ["a", "i", "u", "o"]), ("e", ["o", "u", "i", "e"]),
    ("a", ["a", "o", "i", "u"]), ("e", ["i", "a", "o", "e"]),
]
NEW["spelling"] = []
for idx, ((word, zh, blank_at), (letter, options)) in enumerate(zip(SPELL_WORDS, SPELL_LETTERS), start=1):
    # 挖掉一个字母：blank_at 是挖掉的字符下标
    prompt = f"{word[:blank_at]} _ {word[blank_at + 1:]} （{zh}）"
    answer = options.index(letter)
    NEW["spelling"].append({
        "id": f"sp{100 + idx}",
        "prompt": prompt,
        "hint": word,
        "options": options,
        "answer": answer,
    })

# ---- 听音辨单词 20 道（新增 20 个词 → 需生成 w_*.m4a）----
LISTEN_WORDS = [
    ("socks", "袜子", "cn"), ("train", "火车", "en"), ("boat", "小船", "cn"), ("bus", "公交车", "en"),
    ("bike", "自行车", "cn"), ("plane", "飞机", "en"), ("wheel", "轮子", "cn"), ("drum", "鼓", "cn"),
    ("piano", "钢琴", "en"), ("guitar", "吉他", "cn"), ("forest", "森林", "cn"), ("river", "河", "en"),
    ("mountain", "山", "cn"), ("beach", "海滩", "cn"), ("stone", "石头", "en"), ("leaf", "叶子", "cn"),
    ("grass", "草", "en"), ("feather", "羽毛", "cn"), ("bridge", "桥", "cn"), ("shoes", "鞋子", "en"),
]
LISTEN_OPTS = {
    "socks": (["socks", "shoes", "locks", "soxs"], 0),
    "train": (["brain", "train", "grain", "drain"], 1),
    "boat": (["小船", "自行车", "公交车", "飞机"], 0),
    "bus": (["bug", "bus", "but", "buss"], 1),
    "bike": (["风筝", "自行车", "小船", "鼓"], 1),
    "plane": (["plan", "play", "plane", "plate"], 2),
    "wheel": (["石桥", "森林", "河流", "轮子"], 3),
    "drum": (["鼓", "吉他", "钢琴", "勺子"], 0),
    "piano": (["piano", "picnic", "potato", "piano"], None),  # 见下方修正
    "guitar": (["钢琴", "小提琴", "吉他", "鼓"], 2),
    "forest": (["河流", "高山", "海滩", "森林"], 3),
    "river": (["liver", "river", "silver", "driver"], 1),
    "mountain": (["山", "海滩", "森林", "石桥"], 0),
    "beach": (["草地", "海滩", "石头", "树叶"], 1),
    "stone": (["bone", "stone", "alone", "stove"], 1),
    "leaf": ( ["石头", "羽毛", "树枝", "叶子"], 3),
    "grass": (["glass", "grass", "class", "guess"], 1),
    "feather": (["树叶", "石头", "草地", "羽毛"], 3),
    "bridge": (["森林", "小桥", "轮子", "公交车"], 1),
    "shoes": (["shows", "shoes", "holes", "shops"], 1),
}
NEW["listenWord"] = []
for word, zh, mode in LISTEN_WORDS:
    options, answer = LISTEN_OPTS[word]
    if word == "piano":  # 去掉重复项，重新定义
        options, answer = ["picnic", "piano", "potato", "pillar"], 1
    prompt = "🔊 听单词，选出你听到的单词" if mode == "en" else "🔊 听单词，选出对应的中文意思"
    NEW["listenWord"].append({
        "id": f"lw_{word}",
        "type": "audio",
        "prompt": prompt,
        "hint": f"{word} = {zh}",
        "audio": f"/audios/w_{word}.m4a",
        "options": options,
        "answer": answer,
    })

# ---- 中译英 20 道 ----
NEW["translate"] = [
    {"id": "tr101", "prompt": "\"火车\" 的英文是？", "hint": "t-r-a-i-n", "options": ["train", "rain", "brain", "grain"], "answer": 0},
    {"id": "tr102", "prompt": "\"小船\" 的英文是？", "hint": "b-o-a-t", "options": ["boat", "coat", "goat", "boot"], "answer": 0},
    {"id": "tr103", "prompt": "\"公交车\" 的英文是？", "hint": "b-u-s", "options": ["box", "bus", "bug", "but"], "answer": 1},
    {"id": "tr104", "prompt": "\"自行车\" 的英文是？", "hint": "b-i-k-e", "options": ["bite", "bike", "like", "bake"], "answer": 1},
    {"id": "tr105", "prompt": "\"飞机\" 的英文是？", "hint": "p-l-a-n-e", "options": ["plane", "plan", "plate", "place"], "answer": 0},
    {"id": "tr106", "prompt": "\"桥\" 的英文是？", "hint": "b-r-i-d-g-e", "options": ["ridge", "bridge", "bride", "badge"], "answer": 1},
    {"id": "tr107", "prompt": "\"森林\" 的英文是？", "hint": "f-o-r-e-s-t", "options": ["forest", "forget", "foreign", "flower"], "answer": 0},
    {"id": "tr108", "prompt": "\"河\" 的英文是？", "hint": "r-i-v-e-r", "options": ["liver", "river", "silver", "driver"], "answer": 1},
    {"id": "tr109", "prompt": "\"山\" 的英文是？", "hint": "m-o-u-n-t-a-i-n", "options": ["mountain", "fountain", "mount", "counting"], "answer": 0},
    {"id": "tr110", "prompt": "\"海滩\" 的英文是？", "hint": "b-e-a-c-h", "options": ["beach", "peach", "teach", "each"], "answer": 0},
    {"id": "tr111", "prompt": "\"石头\" 的英文是？", "hint": "s-t-o-n-e", "options": ["bone", "stone", "alone", "stove"], "answer": 1},
    {"id": "tr112", "prompt": "\"叶子\" 的英文是？", "hint": "l-e-a-f", "options": ["leaf", "leafs", "leef", "leave"], "answer": 0},
    {"id": "tr113", "prompt": "\"草\" 的英文是？", "hint": "g-r-a-s-s", "options": ["glass", "grass", "class", "guess"], "answer": 1},
    {"id": "tr114", "prompt": "\"羽毛\" 的英文是？", "hint": "f-e-a-t-h-e-r", "options": ["weather", "leather", "feather", "heather"], "answer": 2},
    {"id": "tr115", "prompt": "\"鼓\" 的英文是？", "hint": "d-r-u-m", "options": ["drum", "trim", "dream", "drop"], "answer": 0},
    {"id": "tr116", "prompt": "\"钢琴\" 的英文是？", "hint": "p-i-a-n-o", "options": ["picnic", "potato", "pillar", "piano"], "answer": 3},
    {"id": "tr117", "prompt": "\"吉他\" 的英文是？", "hint": "g-u-i-t-a-r", "options": ["guitar", "gate", "goat", "guard"], "answer": 0},
    {"id": "tr118", "prompt": "\"轮子\" 的英文是？", "hint": "w-h-e-e-l", "options": ["wheel", "heel", "weel", "peel"], "answer": 0},
    {"id": "tr119", "prompt": "\"我们每天骑自行车去学校。\" 的英文是？", "hint": "We ride bikes to school every day.", "options": ["We ride bikes to school every day.", "We walk to school every day.", "We rode bikes to school last week.", "I will ride a bike tomorrow."], "answer": 0},
    {"id": "tr120", "prompt": "\"河上有许多小船。\" 的英文是？", "hint": "There are many small boats on the river.", "options": ["There is one big ship on the river.", "There are many small boats on the river.", "The river flows to the sea.", "Boats sleep on the lake."], "answer": 1},
]

# ---- 连词成句 20 道 ----
NEW["sentence"] = [
    {"id": "se101", "prompt": "We ___ watching TV now.", "hint": "复数主语用 are", "options": ["are", "is", "am", "was"], "answer": 0},
    {"id": "se102", "prompt": "My mother ___ cooking dinner.", "hint": "第三人称单数用 is", "options": ["are", "am", "is", "be"], "answer": 2},
    {"id": "se103", "prompt": "The dogs ___ running in the garden.", "hint": "复数主语用 are", "options": ["is", "are", "am", "does"], "answer": 1},
    {"id": "se104", "prompt": "There ___ many stars tonight.", "hint": "stars 是复数", "options": ["is", "am", "be", "are"], "answer": 3},
    {"id": "se105", "prompt": "He and I ___ good friends.", "hint": "两个人是复数", "options": ["are", "is", "am", "my"], "answer": 0},
    {"id": "se106", "prompt": "___ she like apples?", "hint": "第三人称单数疑问用 Does", "options": ["Do", "Does", "Is", "Are"], "answer": 1},
    {"id": "se107", "prompt": "I ___ my homework now.", "hint": "现在进行时：am doing", "options": ["am doing", "do does", "is doing", "are doing"], "answer": 0},
    {"id": "se108", "prompt": "Look! The baby ___ sleeping.", "hint": "单数主语用 is", "options": ["are", "am", "was", "is"], "answer": 3},
    {"id": "se109", "prompt": "My brother ___ football on Sundays.", "hint": "第三人称单数：动词加 s", "options": ["plays", "play", "playing", "is play"], "answer": 0},
    {"id": "se110", "prompt": "___ they students?", "hint": "复数主语用 Are", "options": ["Is", "Are", "Was", "Does"], "answer": 1},
    {"id": "se111", "prompt": "a / is / This / boat", "hint": "This is a boat.", "options": ["This is a boat.", "Boat is a this.", "A boat is this.", "Is this a boat."], "answer": 0},
    {"id": "se112", "prompt": "to / We / ride / school / bikes", "hint": "We ride bikes to school.", "options": ["We bikes ride to school.", "We ride bikes to school.", "Ride we bikes to school.", "To school we ride bikes."], "answer": 1},
    {"id": "se113", "prompt": "the / bridge / is / long / The", "hint": "The bridge is long.", "options": ["Bridge the is long the.", "Long is the bridge the.", "The bridge is long.", "Is the bridge long the."], "answer": 2},
    {"id": "se114", "prompt": "in / live / A / village / small", "hint": "A live... → A farmer lives in a small village. 这里用短句：I live in a small village.", "options": ["I live in a small village.", "In a small village I live the.", "Small village live in I.", "I in village live small."], "answer": 0},
    {"id": "se115", "prompt": "Choose the correct sentence:", "hint": "主谓一致 + 冠词", "options": ["She are a pianist.", "She is a pianist.", "She am a pianist.", "She be a pianist."], "answer": 1},
    {"id": "se116", "prompt": "Choose the correct sentence:", "hint": "现在进行时结构：be + doing", "options": ["The children is playing.", "The children plays playing.", "The children are playing.", "The children be playing."], "answer": 2},
    {"id": "se117", "prompt": "There ___ a small boat on the river.", "hint": "单数用 There is", "options": ["are", "is", "am", "be"], "answer": 1},
    {"id": "se118", "prompt": "I can ___ the guitar.", "hint": "can 后用动词原形", "options": ["plays", "playing", "play", "played"], "answer": 2},
    {"id": "se119", "prompt": "___ your favourite sport?", "hint": "询问「是什么」用 What is", "options": ["Who", "What", "Where", "When"], "answer": 1},
    {"id": "se120", "prompt": "My shoes ___ under the bed.", "hint": "复数用 are", "options": ["is", "am", "be", "are"], "answer": 3},
]

# ---- 听句理解 20 道（新增 20 句 → 需生成 s_ls1xx.m4a）----
LISTEN_SENTENCES = {
    "ls101": ("The children are riding their bikes.", "孩子们正在骑自行车。"),
    "ls102": ("My grandma lives in a small village.", "我奶奶住在一个小村庄里。"),
    "ls103": ("We are reading books in the library.", "我们正在图书馆里看书。"),
    "ls104": ("The train leaves at six in the morning.", "火车早上六点钟出发。"),
    "ls105": ("He is feeding the ducks by the river.", "他正在河边喂鸭子。"),
    "ls106": ("Bees make honey for us.", "蜜蜂为我们酿蜜。"),
    "ls107": ("Stars shine in the dark sky.", "星星在漆黑的天空中闪烁。"),
    "ls108": ("I am learning to cook dinner.", "我正在学做晚饭。"),
    "ls109": ("Our dog runs very fast in the park.", "我们的狗在公园里跑得很快。"),
    "ls110": ("The bus takes us to school every day.", "公交车每天送我们去学校。"),
    "ls111": ("She keeps a small notebook in her bag.", "她在包里放着一个小笔记本。"),
    "ls112": ("Rain falls on the green leaves.", "雨落在绿色的叶子上。"),
    "ls113": ("My uncle fixes cars in his garage.", "我叔叔在他的车库里修汽车。"),
    "ls114": ("A little boat sails on the river.", "小船在河上航行。"),
    "ls115": ("We must wear helmets when we ride.", "我们骑车时必须戴头盔。"),
    "ls116": ("This story begins with a magic key.", "这个故事始于一把魔法钥匙。"),
    "ls117": ("The farmer grows corn and rice.", "农民种玉米和水稻。"),
    "ls118": ("Grandpa is picking apples in the garden.", "爷爷正在果园里摘苹果。"),
    "ls119": ("A plane flies above the clouds.", "飞机在云层上方飞行。"),
    "ls120": ("Can you help me find my red socks?", "你能帮我找到我的红袜子吗？"),
}
# 干扰项：从本批其余句子的中文意思里挑，保证每题四选一互不相同
ZH_POOL = [zh for _, zh in LISTEN_SENTENCES.values()]
NEW["listenSentence"] = []
for i, (qid, (en, zh)) in enumerate(LISTEN_SENTENCES.items()):
    distractors = []
    # 固定步长取三个干扰项，跨池分布，避免出现语义极近的干扰
    for step in (5, 9, 13):
        cand = ZH_POOL[(i + step) % len(ZH_POOL)]
        if cand != zh and cand not in distractors:
            distractors.append(cand)
    options = distractors + [zh]
    answer = i % 4
    options[answer], options[-1] = options[-1], options[answer]
    NEW["listenSentence"].append({
        "id": qid,
        "type": "audio",
        "prompt": "🔊 听句子，选出正确的中文意思",
        "hint": f"{en} = {zh.rstrip('。？')}",
        "audio": f"/audios/s_{qid}.m4a",
        "options": options,
        "answer": answer,
    })

# ---- 反义词 20 道（全部用未出现过的词对）----
ANTONYM_PAIRS = [
    ("first", "last", ["last", "next", "early", "later"]),
    ("never", "often", ["always", " seldom", "never", "hardly"]),
    ("south", "north", ["east", "south", "north", "west"]),
    ("outside", "inside", ["inside", "outside", "under", "above"]),
    ("front", "back", ["front", "back", "side", "middle"]),
    ("expensive", "cheap", ["cheap", "cheap", "costly", "rich"]),
    ("weak", "strong", ["small", "weak", "strong", "soft"]),
    ("messy", "tidy", ["dirty", "messy", "clean", "tidy"]),
    ("late", "early", ["early", "late", "slow", "fast"]),
    ("risky", "safe", ["dangerous", "safe", "risky", "calm"]),
    ("rough", "smooth", ["hard", "rough", "smooth", "sharp"]),
    ("dry", "wet", ["hot", "dry", "wet", "cold"]),
    ("warm", "cool", ["cool", "hot", "warm", "freezing"]),
    ("bright", "dark", ["dark", "bright", "light", "dim"]),
    ("silent", "noisy", ["quiet", "silent", "loud", "noisy"]),
    ("asleep", "awake", ["sleeping", "awake", "tired", "awake"]),
    ("dead", "alive", ["alive", "dead", "old", "young"]),
    ("sell", "buy", ["sell", "buy", "give", "keep"]),
    ("lend", "borrow", ["give", "borrow", "lend", "take"]),
    ("end", "begin", ["begin", "start", "stop", "finish"]),
]
NEW["antonym"] = []
for i, (word, opposite, raw_opts) in enumerate(ANTONYM_PAIRS, start=1):
    # 去掉选项里的重复项与首尾空格，再把正确答案放到轮换位置
    options = [o.strip() for o in raw_opts]
    options = list(dict.fromkeys(options))
    if opposite not in options:
        options[0] = opposite
    target_pos = (i - 1) % len(options)
    cur = options.index(opposite)
    options[cur], options[target_pos] = options[target_pos], options[cur]
    prompt = f"\"{word}\" 的反义词是？" if i % 2 else f"Which word is the opposite of {word}?"
    NEW["antonym"].append({"id": f"an{100 + i}", "prompt": prompt, "hint": f"{word} ↔ {opposite}", "options": options, "answer": target_pos})

# ---- 单词归类 20 道 ----
CATEGORY_SETS = [
    ("animal", ["cat", "dog", "train", "frog"], 2, "cat / dog / frog 都是动物"),
    ("vehicle", ["apple", "bus", "train", "boat"], 0, "bus / train / boat 都是交通工具"),
    ("fruit", ["carrot", "apple", "pear", "mango"], 0, "apple / pear / mango 都是水果"),
    ("vegetable", ["apple", "carrot", "potato", "onion"], 0, "carrot / potato / onion 都是蔬菜"),
    ("colour", ["green", "table", "blue", "yellow"], 1, "green / blue / yellow 都是颜色"),
    ("body part", ["knee", "elbow", "spoon", "shoulder"], 2, "knee / elbow / shoulder 都是身体部位"),
    ("piece of clothing", ["socks", "jacket", "pencil", "hat"], 2, "socks / jacket / hat 都是衣物"),
    ("musical instrument", ["drum", "piano", "stove", "violin"], 2, "drum / piano / violin 都是乐器"),
    ("family member", ["cousin", "uncle", "aunt", "nurse"], 3, "cousin / uncle / aunt 都是亲属"),
    ("place", ["school", "library", "hospital", "pillow"], 3, "school / library / hospital 都是场所"),
    ("sport", ["soccer", "swimming", "homework", "tennis"], 2, "soccer / swimming / tennis 都是运动"),
    ("food", ["bread", "rice", "music", "egg"], 2, "bread / rice / egg 都是食物"),
    ("bird", ["eagle", "owl", "dolphin", "sparrow"], 2, "eagle / owl / sparrow 都是鸟"),
    ("insect", ["bee", "ant", "butterfly", "whale"], 3, "bee / ant / butterfly 都是昆虫"),
    ("number word", ["seven", "hundred", "yellow", "thirty"], 2, "seven / hundred / thirty 都是数词"),
    ("day of the week", ["Monday", "Friday", "January", "Sunday"], 2, "Monday / Friday / Sunday 都是星期"),
    ("month", ["March", "June", "Tuesday", "December"], 2, "March / June / December 都是月份"),
    ("school thing", ["book", "pen", "pillow", "ruler"], 2, "book / pen / ruler 都是学习用品"),
    ("kitchen thing", ["plate", "fork", "stove", "pencil"], 3, "plate / fork / stove 都在厨房"),
    ("weather word", ["rainy", "snowy", "cloudy", "table"], 3, "rainy / snowy / cloudy 都是天气"),
]
NEW["category"] = []
for i, (label, options, odd, hint) in enumerate(CATEGORY_SETS, start=1):
    # 轮换「不属于该类」的位置，避免答案总在同一位
    shift = i % 4
    opts = list(options)
    odd_value = opts[odd]
    opts.remove(odd_value)
    opts.insert(shift, odd_value)
    NEW["category"].append({"id": f"ca{100 + i}", "prompt": f"Which one is NOT a {label}?", "hint": hint, "options": opts, "answer": shift})

# ---- 英文数字 20 道 ----
MATH = [
    ("six", "+", "seven", "thirteen"), ("twenty", "-", "eight", "twelve"),
    ("nine", "+", "nine", "eighteen"), ("thirty", "+", "twenty", "fifty"),
    ("eleven", "-", "four", "seven"), ("fifteen", "+", "six", "twenty-one"),
    ("twelve", "-", "five", "seven"), ("fourteen", "+", "six", "twenty"),
    ("twenty", "-", "seven", "thirteen"), ("fifty", "-", "twenty-five", "twenty-five"),
    ("seven", "+", "eight", "fifteen"), ("thirty", "-", "nine", "twenty-one"),
    ("eight", "+", "nine", "seventeen"), ("sixty", "-", "thirty", "thirty"),
    ("thirteen", "-", "six", "seven"), ("twenty", "+", "fifteen", "thirty-five"),
    ("forty", "-", "sixteen", "twenty-four"), ("nine", "+", "twelve", "twenty-one"),
    ("thirty-eight", "+", "two", "forty"), ("twenty", "-", "twelve", "eight"),
]
NUM_WORDS = ["six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
             "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
             "twenty", "twenty-one", "twenty-four", "twenty-five", "thirty",
             "thirty-five", "forty", "fifty", "sixty", "eleven", "twelve", "thirteen"]


def word_to_num(w: str) -> int:
    base = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60}
    small = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
             "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
             "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
             "nineteen": 19}
    if w in base:
        return base[w]
    if w in small:
        return small[w]
    if "-" in w:
        head, tail = w.split("-", 1)
        return base[head] + small[tail]
    raise KeyError(w)


NEW["math"] = []
for i, (a, op, b, result) in enumerate(MATH, start=1):
    value = word_to_num(a) + word_to_num(b) if op == "+" else word_to_num(a) - word_to_num(b)
    assert value == word_to_num(result), f"math {i}: {a}{op}{b} != {result}"
    all_words = [w for w in dict.fromkeys(NUM_WORDS) if w != result]
    pool = [w for w in all_words if abs(word_to_num(w) - value) <= 8]
    if len(pool) < 3:  # ±8 范围内凑不满时，按差值从近到远补齐
        extra = sorted((w for w in all_words if w not in pool),
                       key=lambda w: abs(word_to_num(w) - value))
        pool += extra[: 3 - len(pool)]
    assert len(pool) >= 3, f"math {i}: 干扰项不足 ({a} {op} {b})"
    options = [result] + pool[:3]
    pos = (i - 1) % 4
    options[0], options[pos] = options[pos], options[0]
    NEW["math"].append({"id": f"ma{100 + i}", "prompt": f"{a} {op} {b} = ?", "hint": f"{word_to_num(a)} {op} {word_to_num(b)} = {value}", "options": options, "answer": pos})


# ============ 追加前的校验 ============
def validate(bank: dict) -> list[str]:
    problems: list[str] = []
    seen_prompt_options: set[tuple] = set()
    for key, items in bank.items():
        for q in items:
            tag = f"{key}/{q['id']}"
            if not q.get("id"):
                problems.append(f"{tag}: 缺 id")
            if not isinstance(q.get("prompt"), str) or not q["prompt"].strip():
                problems.append(f"{tag}: prompt 为空")
            opts = q.get("options")
            if not isinstance(opts, list) or len(opts) < 2:
                problems.append(f"{tag}: options 少于 2 个")
                continue
            if len(set(opts)) != len(opts):
                problems.append(f"{tag}: 选项重复 {opts}")
            if any(not isinstance(o, str) or not o.strip() for o in opts):
                problems.append(f"{tag}: 选项必须是已填写的字符串")
            if not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < len(opts):
                problems.append(f"{tag}: answer 越界 {q.get('answer')}")
                continue
            pk = (q["prompt"], tuple(sorted(opts)))
            if pk in seen_prompt_options:
                problems.append(f"{tag}: 与已有题目 prompt+选项集合重复")
            seen_prompt_options.add(pk)
            if q.get("type") == "audio":
                if not q.get("audio", "").startswith("/audios/"):
                    problems.append(f"{tag}: 音频题缺少 audio 路径")
    # 元音/辅音可机械判定的题必须唯一
    vowels = set("AEIOU")
    for key, items in bank.items():
        for q in items:
            p = q["prompt"].lower()
            if "vowel" not in p and "consonant" not in p:
                continue
            opts = q["options"]
            want_consonant = "not a vowel" in p or "consonant" in p
            if all(len(o) == 1 and o.isalpha() for o in opts):
                vc = sum(1 for o in opts if o.upper() in vowels)
                correct = len(opts) - vc if want_consonant else vc
            elif all("," in o and all(len(x.strip()) == 1 and x.strip().isalpha() for x in o.split(",")) for o in opts):
                correct = sum(1 for o in opts if all(x.strip().upper() in vowels for x in o.split(",")))
            elif all(o.isalpha() for o in opts):
                vi = sum(1 for o in opts if o[0].upper() in vowels)
                correct = len(opts) - vi if want_consonant else vi
            else:
                continue
            if correct != 1:
                problems.append(f"{key}/{q['id']}: 元音/辅音题意下可接受答案 {correct} 个 {opts}")
    # 答案位置分布
    dist = Counter(q["answer"] for items in bank.values() for q in items)
    total = sum(dist.values())
    worst = max(dist.values()) / total
    if worst >= 0.5:
        problems.append(f"答案位置过于集中：{dict(dist)}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--revert", action="store_true")
    args = ap.parse_args()

    if args.revert:
        marks = sorted(BACKUP_DIR.glob("questions-pre-expand-*.json"))
        if not marks:
            print("没有找到扩容前的备份")
            return 1
        src = marks[-1]
        shutil.copyfile(src, QFILE)
        print(f"已恢复到 {src.name}")
        return 0

    bank = json.loads(QFILE.read_text(encoding="utf-8"))
    before = {k: len(v) for k, v in bank.items()}
    for key, items in NEW.items():
        bank.setdefault(key, []).extend(items)

    problems = validate(bank)
    if problems:
        print("校验失败，未写入：")
        for p in problems:
            print("  -", p)
        return 1

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copyfile(QFILE, BACKUP_DIR / f"questions-pre-expand-{stamp}.json")
    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    after = {k: len(v) for k, v in bank.items()}
    print("题库扩容完成：")
    for k in after:
        print(f"  {k:16s} {before.get(k, 0):4d} → {after[k]:4d}")
    print("总计", sum(after.values()), "题；备份:", f"questions-pre-expand-{stamp}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
