#!/usr/bin/env python3
"""把 7 类题型从 20 题扩到 57/58 题（总计 400 题），并为新增听力题生成 m4a。

设计约束（由 src/core/questions.test.ts 反推，务必遵守）：
1. options 必须是非空字符串数组、≥2 个、组内不重复；answer 是有效整数索引。
2. 只要 prompt 里出现 "vowel" 或 "consonant"，该题就必须能被机械判定为「唯一答案」：
   - 单字母选项   → 元音题需恰好 1 个 A/E/I/O/U；辅音题需恰好 1 个辅音（即 3 元音 + 1 辅音）
   - 字母组选项   → 只允许 "Which group has only vowels?" 这种问法（恰好 1 组全元音）；
                    "only consonants" 问法会让测试把「非全元音组」都算可接受答案，禁止使用
   - 单词选项     → 按首字母判定，元音题恰好 1 个元音开头，辅音题恰好 1 个辅音开头
   - 数字选项     → 正则不匹配，测试跳过（可安全用于「有几个元音」这类题）
   - 禁止 "Which is NOT a consonant?" 这类问法（测试会把 consonant 计数当作答案）
3. prompt 含 🔊 或 type == "audio" 的题必须有 /audios/ 开头的音频路径。

用法：python3 tools/extend_questions_400.py
脚本幂等：已存在的题目 id 跳过，已存在的音频文件跳过。
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"
AUDIO_DIR = ROOT / "public/audios"

LETTER_NAMES = {
    "a": "ay", "b": "bee", "c": "see", "d": "dee", "e": "ee", "f": "ef",
    "g": "gee", "h": "aitch", "i": "eye", "j": "jay", "k": "kay", "l": "el",
    "m": "em", "n": "en", "o": "oh", "p": "pee", "q": "cue", "r": "ar",
    "s": "ess", "t": "tee", "u": "you", "v": "vee", "w": "double you",
    "x": "ex", "y": "why", "z": "zee",
}

# ---------------------------------------------------------------- 新增题库 ----

VOWEL = [
    # 大写单字母：1 元音 + 3 辅音
    dict(id="v21", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["H", "A", "S", "D"], answer=1),
    dict(id="v23", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["Y", "I", "B", "R"], answer=1),
    dict(id="v25", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["G", "L", "U", "W"], answer=2),
    dict(id="v27", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["O", "K", "P", "J"], answer=0),
    dict(id="v49", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["B", "N", "E", "X"], answer=2),
    # 大写单字母：1 辅音 + 3 元音
    dict(id="v22", prompt="Which letter is a consonant?", hint="辅音字母：除 a e i o u 之外", options=["E", "O", "N", "U"], answer=2),
    dict(id="v24", prompt="Which letter is a consonant?", hint="辅音字母：除 a e i o u 之外", options=["A", "I", "Z", "O"], answer=2),
    dict(id="v26", prompt="Which letter is a consonant?", hint="辅音字母：除 a e i o u 之外", options=["E", "A", "V", "I"], answer=2),
    dict(id="v28", prompt="Which letter is a consonant?", hint="辅音字母：除 a e i o u 之外", options=["U", "O", "H", "E"], answer=2),
    dict(id="v50", prompt="Which letter is a consonant?", hint="辅音字母：除 a e i o u 之外", options=["O", "I", "A", "Y"], answer=3),
    # 小写单字母
    dict(id="v29", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["b", "u", "d", "f"], answer=1),
    dict(id="v31", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["m", "t", "e", "g"], answer=2),
    dict(id="v33", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["w", "x", "i", "v"], answer=2),
    dict(id="v51", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["p", "q", "o", "r"], answer=2),
    dict(id="v30", prompt="Which one is a consonant?", hint="小写辅音：b c d f g ...", options=["a", "e", "s", "i"], answer=2),
    dict(id="v32", prompt="Which one is a consonant?", hint="小写辅音：b c d f g ...", options=["o", "i", "q", "u"], answer=2),
    dict(id="v34", prompt="Which one is a consonant?", hint="只有 a e i o u 是元音", options=["u", "a", "y", "o"], answer=2),
    dict(id="v52", prompt="Which one is a consonant?", hint="小写辅音：b c d f g ...", options=["e", "i", "n", "a"], answer=2),
    # 字母组（只允许「全元音」问法）
    dict(id="v35", prompt="Which group has only vowels?", hint="整组都是 a e i o u 才算", options=["A, E, I", "B, C, D", "A, O, K", "U, M, E"], answer=0),
    dict(id="v37", prompt="Which group has only vowels?", hint="整组都是 a e i o u 才算", options=["I, O, U", "H, I, J", "E, A, N", "O, U, S"], answer=0),
    dict(id="v53", prompt="Which group has only vowels?", hint="整组都是 a e i o u 才算", options=["A, E, O", "E, I, R", "O, U, T", "A, I, N"], answer=0),
    # NOT a vowel（1 辅音 + 3 元音）
    dict(id="v38", prompt="Which is NOT a vowel?", hint="找出不是元音的那一个", options=["A", "E", "C", "O"], answer=2),
    dict(id="v39", prompt="Which is NOT a vowel?", hint="找出不是元音的那一个", options=["I", "A", "G", "E"], answer=2),
    dict(id="v55", prompt="Which is NOT a vowel?", hint="找出不是元音的那一个", options=["U", "E", "B", "I"], answer=2),
    # 单词首字母（元音开头恰好 1 个）
    dict(id="v43", prompt="Which word starts with a vowel?", hint="单词开头是 a e i o u", options=["egg", "dog", "cat", "pen"], answer=0),
    dict(id="v44", prompt="Which word starts with a vowel?", hint="单词开头是 a e i o u", options=["apple", "book", "sun", "milk"], answer=0),
    dict(id="v45", prompt="Which word starts with a vowel?", hint="单词开头是 a e i o u", options=["fish", "apple", "tree", "desk"], answer=1),
    dict(id="v46", prompt="Which word starts with a vowel?", hint="orange 以 o 开头", options=["red", "green", "orange", "blue"], answer=2),
    dict(id="v56", prompt="Which word starts with a vowel?", hint="umbrella 以 u 开头", options=["umbrella", "cat", "dog", "bag"], answer=0),
    # 单词首字母（辅音开头恰好 1 个）
    dict(id="v47", prompt="Which word starts with a consonant?", hint="apple / egg / umbrella 都是元音开头", options=["apple", "egg", "tiger", "umbrella"], answer=2),
    dict(id="v48", prompt="Which word starts with a consonant?", hint="ice / owl / arm 都是元音开头", options=["ice", "owl", "arm", "ship"], answer=3),
    # 数字选项：测试不校验，可安全问数量
    dict(id="v40", prompt='How many vowels are in the word "school"?', hint="s-c-h-o-o-l，数一数 a e i o u", options=["0", "1", "2", "3"], answer=2),
    dict(id="v41", prompt='How many vowels are in the word "banana"?', hint="b-a-n-a-n-a，数一数 a e i o u", options=["1", "2", "3", "4"], answer=2),
    dict(id="v42", prompt='How many vowels are in the word "student"?', hint="s-t-u-d-e-n-t，数一数 a e i o u", options=["1", "2", "3", "4"], answer=1),
    dict(id="v57", prompt='How many vowels are in the word "monkey"?', hint="m-o-n-k-e-y，数一数 a e i o u", options=["1", "2", "3", "4"], answer=1),
    dict(id="v54", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["F", "G", "H", "E"], answer=3),
    dict(id="v36", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["M", "P", "Q", "A"], answer=3),
    dict(id="v58", prompt="Which letter is a consonant?", hint="辅音字母：除 a e i o u 之外", options=["A", "U", "E", "B"], answer=3),
    dict(id="v59", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["z", "x", "c", "a"], answer=3),
]

# listenLetter：新增题必须自带要听的那个字母（options[answer]）与发音文本
LISTEN_LETTER = [
    # 补齐之前缺音频的 6 个字母 h v w x y z
    dict(id="ll21", letter="h", options=["H", "B", "C", "D"], hint="H 的发音是 /eɪtʃ/"),
    dict(id="ll22", letter="v", options=["F", "V", "B", "W"], hint="V 的发音是 /viː/"),
    dict(id="ll23", letter="w", options=["V", "W", "R", "U"], hint="W 的发音是 /ˈdʌbljuː/"),
    dict(id="ll24", letter="x", options=["X", "S", "Z", "C"], hint="X 的发音是 /eks/"),
    dict(id="ll25", letter="y", options=["Y", "I", "A", "E"], hint="Y 的发音是 /waɪ/"),
    dict(id="ll26", letter="z", options=["S", "Z", "C", "J"], hint="Z 的发音是 /ziː/"),
    dict(id="ll27", letter="r", options=["R", "L", "W", "N"], hint="R 的发音是 /ɑː/"),
    dict(id="ll28", letter="s", options=["C", "S", "F", "X"], hint="S 的发音是 /es/"),
    dict(id="ll29", letter="n", options=["N", "M", "K", "L"], hint="N 的发音是 /en/"),
    dict(id="ll30", letter="m", options=["M", "N", "H", "J"], hint="M 的发音是 /em/"),
    # 复用已有音频，换干扰项组合
    dict(id="ll31", letter="b", options=["D", "T", "B", "P"], hint="B 的发音是 /biː/"),
    dict(id="ll32", letter="c", options=["K", "C", "Q", "G"], hint="C 与 K 发音很像，注意听"),
    dict(id="ll33", letter="g", options=["G", "J", "K", "C"], hint="G 的发音是 /dʒiː/"),
    dict(id="ll34", letter="j", options=["H", "J", "G", "Y"], hint="J 的发音是 /dʒeɪ/"),
    dict(id="ll35", letter="k", options=["G", "K", "C", "Q"], hint="K 的发音是 /keɪ/"),
    dict(id="ll36", letter="l", options=["R", "L", "N", "M"], hint="L 的发音是 /el/"),
    dict(id="ll37", letter="p", options=["T", "B", "P", "D"], hint="P 的发音是 /piː/"),
    dict(id="ll38", letter="q", options=["Q", "K", "C", "P"], hint="Q 的发音是 /kjuː/"),
    dict(id="ll39", letter="t", options=["C", "T", "D", "P"], hint="T 的发音是 /tiː/"),
    dict(id="ll40", letter="f", options=["V", "F", "S", "W"], hint="F 与 V 发音很像，注意听"),
    dict(id="ll41", letter="d", options=["D", "B", "G", "V"], hint="D 的发音是 /diː/"),
    dict(id="ll42", letter="e", options=["A", "E", "U", "Y"], hint="E 是元音字母，发音 /iː/"),
    dict(id="ll43", letter="i", options=["Y", "I", "E", "U"], hint="I 是元音字母，发音 /aɪ/"),
    dict(id="ll44", letter="o", options=["U", "A", "O", "E"], hint="O 是元音字母，发音 /əʊ/"),
    dict(id="ll45", letter="u", options=["Q", "U", "W", "R"], hint="U 是元音字母，发音 /juː/"),
    dict(id="ll46", letter="a", options=["O", "A", "E", "U"], hint="A 是元音字母，发音 /eɪ/"),
    dict(id="ll47", letter="h", options=["A", "H", "J", "K"], hint="H 的发音是 /eɪtʃ/"),
    dict(id="ll48", letter="v", options=["B", "F", "V", "W"], hint="V 的发音是 /viː/"),
    dict(id="ll49", letter="w", options=["U", "V", "W", "Y"], hint="W 的发音是 /ˈdʌbljuː/"),
    dict(id="ll50", letter="x", options=["Z", "X", "S", "C"], hint="X 的发音是 /eks/"),
    dict(id="ll51", letter="y", options=["E", "I", "Y", "U"], hint="Y 的发音是 /waɪ/"),
    dict(id="ll52", letter="z", options=["J", "G", "Z", "S"], hint="Z 的发音是 /ziː/"),
    dict(id="ll53", letter="n", options=["H", "M", "N", "B"], hint="N 的发音是 /en/"),
    dict(id="ll54", letter="r", options=["W", "R", "L", "V"], hint="R 的发音是 /ɑː/"),
    dict(id="ll55", letter="s", options=["X", "C", "S", "Z"], hint="S 与 Z 发音很像，注意听"),
    dict(id="ll56", letter="m", options=["J", "M", "K", "H"], hint="M 的发音是 /em/"),
    dict(id="ll57", letter="q", options=["R", "Q", "W", "T"], hint="Q 的发音是 /kjuː/"),
]

SPELLING = [
    dict(id="sp21", prompt="b _ g （包）", hint="bag", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp22", prompt="b _ d （床）", hint="bed", options=["e", "a", "i", "o"], answer=0),
    dict(id="sp23", prompt="c _ p （杯子）", hint="cup", options=["u", "a", "o", "e"], answer=0),
    dict(id="sp24", prompt="d _ sk （书桌）", hint="desk", options=["e", "a", "i", "o"], answer=0),
    dict(id="sp25", prompt="d _ r （门）", hint="door 缺的是 o", options=["o", "a", "e", "u"], answer=0),
    dict(id="sp26", prompt="d _ ck （鸭子）", hint="duck", options=["u", "a", "o", "i"], answer=0),
    dict(id="sp27", prompt="c _ ke （蛋糕）", hint="cake", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp28", prompt="ch _ ir （椅子）", hint="chair", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp29", prompt="cl _ ck （时钟）", hint="clock", options=["o", "a", "e", "u"], answer=0),
    dict(id="sp30", prompt="cl _ ud （云）", hint="cloud", options=["o", "a", "e", "i"], answer=0),
    dict(id="sp31", prompt="fl _ wer （花）", hint="flower", options=["o", "a", "e", "u"], answer=0),
    dict(id="sp32", prompt="gr _ n （绿色）", hint="green 中间是 ee", options=["ee", "ou", "ea", "ai"], answer=0),
    dict(id="sp33", prompt="h _ nd （手）", hint="hand", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp34", prompt="h _ se （马）", hint="horse 缺的是 or", options=["or", "ar", "er", "ur"], answer=0),
    dict(id="sp35", prompt="m _ nkey （猴子）", hint="monkey", options=["o", "a", "e", "u"], answer=0),
    dict(id="sp36", prompt="m _ on （月亮）", hint="moon", options=["o", "a", "e", "u"], answer=0),
    dict(id="sp37", prompt="r _ bbit （兔子）", hint="rabbit", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp38", prompt="r _ in （雨）", hint="rain", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp39", prompt="st _ r （星星）", hint="star", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp40", prompt="t _ ble （桌子）", hint="table", options=["a", "e", "i", "o"], answer=0),
    dict(id="sp41", prompt="tr _ e （树）", hint="tree 中间是 ee", options=["ee", "ea", "oa", "oo"], answer=0),
    dict(id="sp42", prompt="br _ d （面包）", hint="bread", options=["ea", "ee", "oa", "ai"], answer=0),
    dict(id="sp43", prompt="bl _ e （蓝色）", hint="blue 中间是 ue", options=["ue", "ou", "oo", "ee"], answer=0),
    dict(id="sp44", prompt="w _ dow （窗户）", hint="window", options=["in", "en", "un", "an"], answer=0),
    dict(id="sp45", prompt="z _ （动物园）", hint="zoo 缺的是 oo", options=["oo", "oa", "ou", "oe"], answer=0),
    dict(id="sp46", prompt="Which spelling is correct for 桌子?", hint="t-a-b-l-e", options=["tabel", "table", "talbe", "tabl"], answer=1),
    dict(id="sp47", prompt="Which spelling is correct for 猴子?", hint="m-o-n-k-e-y", options=["monky", "munkey", "monkey", "monkee"], answer=2),
    dict(id="sp48", prompt="Which spelling is correct for 兔子?", hint="r-a-b-b-i-t", options=["rabitt", "rabbit", "rabit", "ribbit"], answer=1),
    dict(id="sp49", prompt="Which spelling is correct for 星星?", hint="s-t-a-r", options=["ster", "star", "shtar", "staar"], answer=1),
    dict(id="sp50", prompt="Which spelling is correct for 云?", hint="c-l-o-u-d", options=["clood", "clod", "cloud", "clowd"], answer=2),
    dict(id="sp51", prompt="Which word means 手?", hint="h-a-n-d", options=["hand", "hond", "haand", "haid"], answer=0),
    dict(id="sp52", prompt="Which word means 门?", hint="d-o-o-r", options=["doore", "door", "dore", "dor"], answer=1),
    dict(id="sp53", prompt="Which word means 鸭子?", hint="d-u-c-k", options=["duk", "duck", "ducke", "dac"], answer=1),
    dict(id="sp54", prompt="Which word means 花?", hint="f-l-o-w-e-r", options=["flower", "flwer", "flowar", "fower"], answer=0),
    dict(id="sp55", prompt='Which letters are missing from "sch__l" （学校）?', hint="s-c-h-o-o-l", options=["oo", "oa", "ou", "oe"], answer=0),
    dict(id="sp56", prompt='Which letters are missing from "t__cher" （老师）?', hint="t-e-a-c-h-e-r", options=["ea", "ee", "ei", "ae"], answer=0),
    dict(id="sp57", prompt='Which letters are missing from "fr__nd" （朋友）?', hint="f-r-i-e-n-d", options=["ie", "ei", "ee", "ea"], answer=0),
]

# listenWord：word 用于生成音频（若文件不存在），options[answer] 应与 word 一致
LISTEN_WORD = [
    dict(id="lw21", word="bag", options=["bag", "beg", "big", "bog"], answer=0, hint="bag = 包"),
    dict(id="lw22", word="bed", options=["bad", "bed", "bid", "bud"], answer=1, hint="bed = 床"),
    dict(id="lw23", word="bird", options=["bond", "bird", "blind", "bend"], answer=1, hint="bird = 鸟"),
    dict(id="lw24", word="blue", options=["黑色", "蓝色", "白色", "绿色"], answer=1, hint="blue = 蓝色"),
    dict(id="lw25", word="bread", options=["bring", "bread", "break", "breathe"], answer=1, hint="bread = 面包"),
    dict(id="lw26", word="cake", options=["蛋糕", "面包", "饼干", "糖果"], answer=0, hint="cake = 蛋糕"),
    dict(id="lw27", word="chair", options=["桌子", "椅子", "床", "沙发"], answer=1, hint="chair = 椅子"),
    dict(id="lw28", word="clock", options=["时钟", "手表", "门", "窗户"], answer=0, hint="clock = 时钟"),
    dict(id="lw29", word="cloud", options=["cloud", "clown", "clout", "cold"], answer=0, hint="cloud = 云"),
    dict(id="lw30", word="cup", options=["杯子", "盘子", "碗", "瓶子"], answer=0, hint="cup = 杯子"),
    dict(id="lw31", word="desk", options=["书桌", "床", "门", "窗户"], answer=0, hint="desk = 书桌"),
    dict(id="lw32", word="door", options=["窗户", "门", "墙", "地板"], answer=1, hint="door = 门"),
    dict(id="lw33", word="duck", options=["dock", "duck", "deck", "dunk"], answer=1, hint="duck = 鸭子"),
    dict(id="lw34", word="flower", options=["花", "草", "树", "叶子"], answer=0, hint="flower = 花"),
    dict(id="lw35", word="green", options=["绿色", "红色", "黄色", "蓝色"], answer=0, hint="green = 绿色"),
    dict(id="lw36", word="hand", options=["手", "脚", "头", "眼睛"], answer=0, hint="hand = 手"),
    dict(id="lw37", word="horse", options=["马", "牛", "羊", "猪"], answer=0, hint="horse = 马"),
    dict(id="lw38", word="monkey", options=["猴子", "老虎", "熊", "大象"], answer=0, hint="monkey = 猴子"),
    dict(id="lw39", word="moon", options=["太阳", "月亮", "星星", "云"], answer=1, hint="moon = 月亮"),
    dict(id="lw40", word="rabbit", options=["兔子", "猫", "狗", "老鼠"], answer=0, hint="rabbit = 兔子"),
    dict(id="lw41", word="rain", options=["雪", "雨", "风", "云"], answer=1, hint="rain = 雨"),
    dict(id="lw42", word="star", options=["start", "star", "store", "story"], answer=1, hint="star = 星星"),
    dict(id="lw43", word="table", options=["桌子", "椅子", "书", "灯"], answer=0, hint="table = 桌子"),
    dict(id="lw44", word="tree", options=["树", "花", "草", "山"], answer=0, hint="tree = 树"),
    # 复用已有音频，换新干扰项
    dict(id="lw45", word="apple", options=["苹果", "香蕉", "橙子", "梨"], answer=0, hint="apple = 苹果"),
    dict(id="lw46", word="banana", options=["香蕉", "苹果", "葡萄", "西瓜"], answer=0, hint="banana = 香蕉"),
    dict(id="lw47", word="elephant", options=["大象", "长颈鹿", "河马", "犀牛"], answer=0, hint="elephant = 大象"),
    dict(id="lw48", word="giraffe", options=["猴子", "狮子", "长颈鹿", "老虎"], answer=2, hint="giraffe = 长颈鹿"),
    dict(id="lw49", word="house", options=["学校", "商店", "医院", "房子"], answer=3, hint="house = 房子"),
    dict(id="lw50", word="school", options=["school", "stock", "spool", "shop"], answer=0, hint="school = 学校"),
    dict(id="lw51", word="milk", options=["果汁", "牛奶", "水", "茶"], answer=1, hint="milk = 牛奶"),
    dict(id="lw52", word="water", options=["牛奶", "水", "果汁", "汤"], answer=1, hint="water = 水"),
    dict(id="lw53", word="teacher", options=["学生", "老师", "医生", "司机"], answer=1, hint="teacher = 老师"),
    dict(id="lw54", word="friend", options=["家人", "老师", "同学", "朋友"], answer=3, hint="friend = 朋友"),
    dict(id="lw55", word="sun", options=["月亮", "星星", "太阳", "天空"], answer=2, hint="sun = 太阳"),
    dict(id="lw56", word="fish", options=["鸟", "鱼", "马", "虫子"], answer=1, hint="fish = 鱼"),
    dict(id="lw57", word="red", options=["红色", "白色", "黑色", "粉色"], answer=0, hint="red = 红色"),
]

TRANSLATE = [
    dict(id="tr21", prompt='"包" 的英文是？', hint="b-a-g", options=["bag", "beg", "bog", "big"], answer=0),
    dict(id="tr22", prompt='"椅子" 的英文是？', hint="c-h-a-i-r", options=["chare", "chair", "cheer", "chear"], answer=1),
    dict(id="tr23", prompt='"桌子" 的英文是？', hint="t-a-b-l-e", options=["tabel", "table", "talbe", "tabl"], answer=1),
    dict(id="tr24", prompt='"花" 的英文是？', hint="f-l-o-w-e-r", options=["fower", "flower", "flor", "fluer"], answer=1),
    dict(id="tr25", prompt='"月亮" 的英文是？', hint="m-o-o-n", options=["moon", "mon", "moun", "moone"], answer=0),
    dict(id="tr26", prompt='"星星" 的英文是？', hint="s-t-a-r", options=["star", "ster", "stars", "staar"], answer=0),
    dict(id="tr27", prompt='"手" 的英文是？', hint="h-a-n-d", options=["hand", "hond", "hind", "hanted"], answer=0),
    dict(id="tr28", prompt='"马" 的英文是？', hint="h-o-r-s-e", options=["hourse", "horse", "hos", "hors"], answer=1),
    dict(id="tr29", prompt='"兔子" 的英文是？', hint="r-a-b-b-i-t", options=["rabbit", "rabitt", "rabbat", "rabat"], answer=0),
    dict(id="tr30", prompt='"树" 的英文是？', hint="t-r-e-e", options=["tree", "trea", "treee", "tre"], answer=0),
    dict(id="tr31", prompt="她是一名老师。", hint="She is ...", options=["She is a teacher.", "She are a teacher.", "She a teacher.", "She is teacher."], answer=0),
    dict(id="tr32", prompt="我们喜欢猫。", hint="We like + 复数", options=["We like cats.", "We likes cat.", "We liking cats.", "We are like cats."], answer=0),
    dict(id="tr33", prompt="他有一只狗。", hint="he 用 has", options=["He has a dog.", "He have a dog.", "He is a dog.", "He has dog."], answer=0),
    dict(id="tr34", prompt="桌子上有一本书。", hint="There is + 单数", options=["There is a book on the table.", "There are a book on the table.", "A book is on the table it.", "There is a book in the table."], answer=0),
    dict(id="tr35", prompt="你会游泳吗？", hint="Can you + 动词原形", options=["Can you swim?", "Can you swimming?", "You can swims?", "Can you swam?"], answer=0),
    dict(id="tr36", prompt="我妈妈在做饭。", hint="is + doing", options=["My mother is cooking.", "My mother are cooking.", "My mother cooking.", "My mother is cook."], answer=0),
    dict(id="tr37", prompt="他们昨天去了公园。", hint="yesterday 用过去式 went", options=["They went to the park yesterday.", "They go to the park yesterday.", "They going to the park yesterday.", "They goes to the park yesterday."], answer=0),
    dict(id="tr38", prompt="这是我的书包。", hint="This is my ...", options=["This is my schoolbag.", "This are my schoolbag.", "This is my bag of school it.", "Is this my schoolbag."], answer=0),
    dict(id="tr39", prompt="猫在椅子下面。", hint="under = 在…下面", options=["The cat is under the chair.", "The cat is on the chair.", "The cat under the chair it.", "The cat is between the chair."], answer=0),
    dict(id="tr40", prompt="我们每天早上七点起床。", hint="we 用 get up 原形", options=["We get up at seven every morning.", "We gets up at seven every morning.", "We getting up at seven every morning.", "We up at seven every morning."], answer=0),
    dict(id="tr41", prompt="她唱得很好。", hint="she 用 sings，well 修饰动词", options=["She sings very well.", "She sing very well.", "She singing very well.", "She is sing very well."], answer=0),
    dict(id="tr42", prompt="请不要跑。", hint="Please do not + 动词原形", options=["Please do not run.", "Please not run.", "Please do run.", "Do not running please."], answer=0),
    dict(id="tr43", prompt="有多少个苹果？", hint="How many + 复数", options=["How many apples are there?", "How much apples are there?", "How many is apples?", "How are many apples?"], answer=0),
    dict(id="tr44", prompt="我最喜欢夏天。", hint="I like ... best", options=["I like summer best.", "I likes summer best.", "I am like summer best.", "I best like summer it."], answer=0),
    dict(id="tr45", prompt="昨天天气很冷。", hint="yesterday 用 was", options=["It was very cold yesterday.", "It is very cold yesterday.", "It were very cold yesterday.", "It very cold yesterday."], answer=0),
    dict(id="tr46", prompt="我们正在看一本书。", hint="We are reading", options=["We are reading a book.", "We is reading a book.", "We reading a book.", "We are read a book."], answer=0),
    dict(id="tr47", prompt="你的铅笔在哪里？", hint="Where is + 单数", options=["Where is your pencil?", "Where your pencil is it?", "What is your pencil?", "Where are your pencil?"], answer=0),
    dict(id="tr48", prompt="他不能跳高。", hint="cannot + 动词原形", options=["He cannot jump high.", "He can jumps high.", "He cannot to jump high.", "He cannot jumping high."], answer=0),
    dict(id="tr49", prompt="我家有三口人。", hint="There are + 复数", options=["There are three people in my family.", "There is three people in my family.", "My family has three person.", "Three people my family are."], answer=0),
    dict(id="tr50", prompt="我喜欢唱歌和跳舞。", hint="like + doing", options=["I like singing and dancing.", "I likes singing and dancing.", "I like sing and dance it.", "I am like singing and dancing."], answer=0),
    dict(id="tr51", prompt="谁是你的朋友？", hint="Who is ...", options=["Who is your friend?", "Who your friend is it?", "What is your friend?", "Who are your friend?"], answer=0),
    dict(id="tr52", prompt="我们放学后踢球。", hint="after school = 放学后", options=["We play football after school.", "We plays football after school.", "We playing football after school.", "We are play football after school."], answer=0),
    dict(id="tr53", prompt="这只狗很可爱。", hint="This + 单数", options=["This dog is very cute.", "These dog is very cute.", "This dog are very cute.", "This very cute dogs is."], answer=0),
    dict(id="tr54", prompt="我每天早上喝牛奶。", hint="I drink + every morning", options=["I drink milk every morning.", "I drinks milk every morning.", "I drinking milk every morning.", "I am drink milk every morning."], answer=0),
    dict(id="tr55", prompt="你会弹钢琴吗？", hint="play the piano", options=["Can you play the piano?", "Can you plays the piano?", "Can you play piano the?", "Can you playing the piano?"], answer=0),
    dict(id="tr56", prompt="我们在教室里读书。", hint="in the classroom", options=["We are reading in the classroom.", "We is reading in the classroom.", "We reading in the classroom.", "We are read in the classroom."], answer=0),
    dict(id="tr57", prompt="谢谢你帮我。", hint="Thank you for + doing", options=["Thank you for helping me.", "Thank you for help me it.", "Thanks you for helping me.", "Thank you to helping me."], answer=0),
]

SENTENCE = [
    dict(id="se21", prompt="It ___ a nice day.", hint="It 用 is", options=["is", "are", "am", "be"], answer=0),
    dict(id="se22", prompt="I can ___ a bike.", hint="can 后用动词原形", options=["ride", "rides", "riding", "rode"], answer=0),
    dict(id="se23", prompt="The children ___ playing outside.", hint="children 是复数", options=["is", "are", "am", "be"], answer=1),
    dict(id="se24", prompt="My sister ___ a nurse.", hint="第三人称单数用 is", options=["is", "are", "am", "be"], answer=0),
    dict(id="se25", prompt="Do you ___ English?", hint="Do 后用动词原形", options=["speak", "speaks", "speaking", "spoke"], answer=0),
    dict(id="se26", prompt="There ___ two cats in the room.", hint="two cats 是复数用 are", options=["is", "are", "am", "be"], answer=1),
    dict(id="se27", prompt="She ___ her homework now.", hint="now 用 is doing", options=["is doing", "do", "does", "doing"], answer=0),
    dict(id="se28", prompt="We ___ TV last night.", hint="last night 用过去式", options=["watched", "watch", "watches", "watching"], answer=0),
    dict(id="se29", prompt="He ___ to the park on Sundays.", hint="he 用 goes", options=["goes", "go", "going", "gone"], answer=0),
    dict(id="se30", prompt="Choose the correct sentence:", hint="they 用 are", options=["They are brothers.", "They is brothers.", "They am brothers.", "They be brothers."], answer=0),
    dict(id="se31", prompt="Choose the correct sentence:", hint="she 用 doesn't", options=["He doesn't like fish.", "He don't like fish.", "He isn't like fish.", "He not likes fish."], answer=0),
    dict(id="se32", prompt="Choose the correct sentence:", hint="orange 元音开头用 an", options=["An orange is sweet.", "A orange is sweet.", "An orange are sweet.", "Orange is an sweet."], answer=0),
    dict(id="se33", prompt="What ___ your name?", hint="your name 单数用 is", options=["is", "are", "am", "do"], answer=0),
    dict(id="se34", prompt="___ they students?", hint="they 用 Are", options=["Are", "Is", "Do", "Am"], answer=0),
    dict(id="se35", prompt="I have two ___.", hint="two 后用复数 books", options=["books", "book", "a book", "bookes"], answer=0),
    dict(id="se36", prompt="Look at the sky! The plane ___.", hint="Look! 提示正在发生", options=["is flying", "fly", "flies", "flew"], answer=0),
    dict(id="se37", prompt="My mother ___ dinner every evening.", hint="第三人称单数加 s", options=["makes", "make", "making", "is make"], answer=0),
    dict(id="se38", prompt="Choose the correct sentence:", hint="egg 元音开头用 an", options=["I have an egg.", "I have a egg.", "I has an egg.", "I have egg an."], answer=0),
    dict(id="se39", prompt="Let's ___ games together.", hint="Let's 后用动词原形", options=["play", "plays", "playing", "played"], answer=0),
    dict(id="se40", prompt="Who ___ your teacher?", hint="your teacher 单数用 is", options=["is", "are", "am", "do"], answer=0),
    dict(id="se41", prompt="is / very / he / tall", hint="连词成句", options=["He is very tall.", "Very tall is he it.", "He very is tall.", "He tall is very."], answer=0),
    dict(id="se42", prompt="like / my / I / dog", hint="连词成句", options=["I like my dog.", "My dog like I.", "I my dog like.", "Like I my dog."], answer=0),
    dict(id="se43", prompt="are / playing / the / boys / football", hint="连词成句", options=["The boys are playing football.", "The boys playing are football.", "Football are the boys playing.", "The playing boys are football."], answer=0),
    dict(id="se44", prompt="can / she / draw / well", hint="连词成句", options=["She can draw well.", "She draw can well.", "Well she can draw it.", "She can well draw."], answer=0),
    dict(id="se45", prompt="is / my / mother / a / doctor", hint="连词成句", options=["My mother is a doctor.", "My mother a is doctor.", "A doctor is my mother it.", "My is mother a doctor."], answer=0),
    dict(id="se46", prompt="to / school / we / walk", hint="连词成句", options=["We walk to school.", "We to walk school.", "Walk we school to.", "To we walk school."], answer=0),
    dict(id="se47", prompt="has / he / a / new / bike", hint="连词成句", options=["He has a new bike.", "He a has new bike.", "He new has a bike.", "Has he new a bike."], answer=0),
    dict(id="se48", prompt="the / books / are / on / the / table", hint="连词成句", options=["The books are on the table.", "The table are on the books.", "Books the are on the table.", "On the books the table are."], answer=0),
    dict(id="se49", prompt="I / am / not / late", hint="连词成句", options=["I am not late.", "I not am late.", "Late I am not it.", "I am late not."], answer=0),
    dict(id="se50", prompt="very / she / is / kind", hint="连词成句", options=["She is very kind.", "She very is kind.", "Kind very is she it.", "She is kind very."], answer=0),
    dict(id="se51", prompt="my / name / is / Tom", hint="连词成句", options=["My name is Tom.", "My is name Tom.", "Tom name is my it.", "My name Tom is."], answer=0),
    dict(id="se52", prompt="is / the / cat / sleeping", hint="连词成句", options=["The cat is sleeping.", "The cat sleeping is.", "Sleeping is the cat it.", "The is cat sleeping."], answer=0),
    dict(id="se53", prompt="homework / my / I / do", hint="连词成句", options=["I do my homework.", "My homework do I.", "I homework my do.", "Do my homework I."], answer=0),
    dict(id="se54", prompt="happy / we / are / very", hint="连词成句", options=["We are very happy.", "We very are happy.", "Happy very are we it.", "We are happy very."], answer=0),
    dict(id="se55", prompt="in / birds / the / trees / sing", hint="连词成句", options=["Birds sing in the trees.", "Birds in sing the trees.", "In birds sing the trees.", "Sing birds in the trees."], answer=0),
    dict(id="se56", prompt="apple / eating / is / he / an", hint="连词成句", options=["He is eating an apple.", "He eating is an apple.", "An apple is eating he.", "He is an eating apple."], answer=0),
    dict(id="se57", prompt="go / let's / to / the / zoo", hint="连词成句", options=["Let's go to the zoo.", "Let's to go the zoo.", "Go let's to the zoo.", "To the zoo go let's."], answer=0),
]

LISTEN_SENTENCE = [
    dict(id="ls21", sentence="I have a new bike.", options=["我有一辆新自行车。", "我有一辆新汽车。", "我有一辆旧自行车。", "我想要一辆新自行车。"], hint="I have a new bike. = 我有一辆新自行车"),
    dict(id="ls22", sentence="She is singing a song.", options=["她正在唱歌。", "她正在跳舞。", "她正在画画。", "她正在听歌。"], hint="sing a song = 唱歌"),
    dict(id="ls23", sentence="We watch TV in the evening.", options=["我们晚上看电视。", "我们早上看电视。", "我们晚上看电脑。", "我们晚上看书。"], hint="in the evening = 在晚上"),
    dict(id="ls24", sentence="My cat drinks milk every day.", options=["我的猫每天喝牛奶。", "我的猫每天吃鱼。", "我的狗每天喝牛奶。", "我的猫每天喝水。"], hint="every day = 每天"),
    dict(id="ls25", sentence="He is jumping very high.", options=["他跳得非常高。", "他跑得非常快。", "他跳得非常远。", "他站得非常直。"], hint="jump high = 跳得高"),
    dict(id="ls26", sentence="The children are playing football.", options=["孩子们正在踢足球。", "孩子们正在打篮球。", "孩子们正在跑步。", "孩子们正在踢毽子。"], hint="football = 足球"),
    dict(id="ls27", sentence="I brush my teeth before bed.", options=["我睡觉前刷牙。", "我起床后洗脸。", "我睡觉前洗脸。", "我饭后漱口。"], hint="brush teeth = 刷牙"),
    dict(id="ls28", sentence="My father drives to work.", options=["我爸爸开车去上班。", "我爸爸走路去上班。", "我爸爸开车去学校。", "我妈妈开车去上班。"], hint="drive = 开车"),
    dict(id="ls29", sentence="There are many stars in the sky.", options=["天空有很多星星。", "天空有很多云。", "树上有很多星星。", "天空有很多鸟。"], hint="stars = 星星"),
    dict(id="ls30", sentence="She can speak three languages.", options=["她会说三种语言。", "她会说两门外语。", "她在数三本书。", "她会说很多语言。"], hint="languages = 语言"),
    dict(id="ls31", sentence="We eat dumplings on New Year's Day.", options=["我们在元旦吃饺子。", "我们在元旦吃粽子。", "我们在周末吃饺子。", "我们在元旦吃汤圆。"], hint="New Year's Day = 元旦"),
    dict(id="ls32", sentence="The little bird is singing in the tree.", options=["小鸟在树上唱歌。", "小鸟在天上飞。", "小鸟在树下睡觉。", "大鸟在树上唱歌。"], hint="singing = 正在唱歌"),
    dict(id="ls33", sentence="I lost my pen this morning.", options=["我今天早上丢了钢笔。", "我今天早上买了钢笔。", "我昨天丢了铅笔。", "我今天早上丢了书包。"], hint="lost = 丢了"),
    dict(id="ls34", sentence="He wears glasses to school.", options=["他戴眼镜去上学。", "他戴帽子去上学。", "他戴眼镜去公园。", "他带眼镜回家。"], hint="wear glasses = 戴眼镜"),
    dict(id="ls35", sentence="My grandmother tells us stories.", options=["我奶奶给我们讲故事。", "我爷爷给我们讲故事。", "我奶奶让我们写作业。", "我奶奶唱了一首歌。"], hint="tell stories = 讲故事"),
    dict(id="ls36", sentence="The bus stops near our school.", options=["公交车在我们学校附近停靠。", "公交车在我们家附近停靠。", "公交车开得很快。", "我们在学校等公交车。"], hint="near = 在…附近"),
    dict(id="ls37", sentence="They are watering the flowers.", options=["他们正在浇花。", "他们正在摘花。", "他们正在种树。", "他们正在画花。"], hint="water 作动词 = 浇水"),
    dict(id="ls38", sentence="It gets dark early in winter.", options=["冬天天黑得早。", "冬天天亮得早。", "夏天天黑得早。", "冬天下雪很早。"], hint="winter = 冬天"),
    dict(id="ls39", sentence="I want to be a doctor.", options=["我想成为一名医生。", "我是一名医生。", "我想去看医生。", "我想成为一名老师。"], hint="want to be = 想成为"),
    dict(id="ls40", sentence="She is good at drawing pictures.", options=["她擅长画画。", "她擅长唱歌。", "她喜欢看图画书。", "她擅长写图画。"], hint="be good at = 擅长"),
    dict(id="ls41", sentence="We visit my uncle on Sundays.", options=["我们星期天去看我叔叔。", "我们星期天去看我爷爷。", "我叔叔星期天来看我们。", "我们星期六去看我叔叔。"], hint="visit = 看望"),
    dict(id="ls42", sentence="The elephant drinks a lot of water.", options=["大象喝很多水。", "大象吃很多草。", "小河有很多水。", "大象在玩水。"], hint="a lot of = 很多"),
    dict(id="ls43", sentence="He fell off his bike yesterday.", options=["他昨天从自行车上摔下来了。", "他昨天把自行车弄丢了。", "他昨天从马上摔下来了。", "他昨天修好了自行车。"], hint="fall off = 从…摔下来"),
    dict(id="ls44", sentence="My shoes are under the bed.", options=["我的鞋子在床下面。", "我的鞋子在床上面。", "我的袜子在床下面。", "我的鞋在桌子下面。"], hint="under the bed = 在床下面"),
    dict(id="ls45", sentence="Please close the window.", options=["请关上窗户。", "请打开窗户。", "请擦擦窗户。", "请关上门。"], hint="close = 关上"),
    dict(id="ls46", sentence="The movie starts at seven.", options=["电影七点开始。", "电影七点结束。", "木偶剧七点开始。", "电影在七点半开始。"], hint="start = 开始"),
    dict(id="ls47", sentence="I help my mother clean the room.", options=["我帮妈妈打扫房间。", "我帮妈妈洗碗。", "我妈妈在打扫房间。", "我帮爸爸打扫房间。"], hint="clean the room = 打扫房间"),
    dict(id="ls48", sentence="Look at the beautiful rainbow!", options=["看那道美丽的彩虹！", "看那只美丽的蝴蝶！", "看天上的白云！", "看雨停了！"], hint="rainbow = 彩虹"),
    dict(id="ls49", sentence="We planted trees in the park.", options=["我们在公园里种了树。", "我们在公园里放了小鸟。", "我们在山上种了树。", "我们在公园里踢足球。"], hint="plant 作动词 = 种植"),
    dict(id="ls50", sentence="He is waiting for his friend.", options=["他正在等他的朋友。", "他正在找他的朋友。", "他正在和朋友玩。", "他的朋友正在等他。"], hint="wait for = 等待"),
    dict(id="ls51", sentence="My sister plays the piano well.", options=["我妹妹钢琴弹得好。", "我姐姐吉他弹得好。", "我在听妹妹弹钢琴。", "我妹妹钢琴弹得不好。"], hint="play the piano = 弹钢琴"),
    dict(id="ls52", sentence="The train is very fast.", options=["火车非常快。", "地铁非常快。", "公共汽车非常快。", "火车很慢。"], hint="train = 火车"),
    dict(id="ls53", sentence="I will bring an umbrella tomorrow.", options=["我明天会带一把伞。", "我今天会带一把伞。", "我明天会买一件雨衣。", "我明天会带一个书包。"], hint="umbrella = 雨伞"),
    dict(id="ls54", sentence="The dog is chasing the ball.", options=["狗正在追球。", "狗正在咬球。", "猫正在追球。", "狗正在踢球。"], hint="chase = 追"),
    dict(id="ls55", sentence="Do you like ice cream?", options=["你喜欢冰淇淋吗？", "你想喝水吗？", "你喜欢冰激凌店吗？", "你吃过冰了吗？"], hint="ice cream = 冰淇淋"),
    dict(id="ls56", sentence="She found a little cat in the garden.", options=["她在花园里发现了一只小猫。", "她在花园里种了一棵小树。", "她在房间里找到一只小猫。", "她在花园里丢了小猫。"], hint="find 过去式 found = 发现"),
    dict(id="ls57", sentence="We clean our classroom every Friday.", options=["我们每周五打扫教室。", "我们每周五上课。", "我们每周一打扫教室。", "我们每周五打扫操场。"], hint="classroom = 教室"),
    dict(id="ls58", sentence="He is reading a story about the sea.", options=["他正在读一个关于大海的故事。", "他正在看关于大海的电影。", "他正在讲一个关于山的故事。", "他正在读一篇关于鱼的文章。"], hint="about the sea = 关于大海"),
]

ADD = {
    "vowel": VOWEL,
    "listenLetter": LISTEN_LETTER,
    "spelling": SPELLING,
    "listenWord": LISTEN_WORD,
    "translate": TRANSLATE,
    "sentence": SENTENCE,
    "listenSentence": LISTEN_SENTENCE,
}


def say_to_m4a(text: str, outfile: Path, voice: str = "Samantha") -> None:
    tmp_aiff = outfile.with_suffix(".aiff")
    subprocess.run(["say", "-v", voice, "-r", "160", "-o", str(tmp_aiff), text], check=True)
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", str(tmp_aiff), str(outfile)], check=True)
    tmp_aiff.unlink(missing_ok=True)


def spread(q: dict, seed: int) -> dict:
    """按 seed 把正确项轮换到不同位置，避免「答案总在第一个」被猜出来。"""
    n = len(q["options"])
    k = seed % n
    if k == 0:
        return q
    opts = q["options"][1:] + q["options"][:1]
    return {**q, "options": opts, "answer": (q["answer"] - 1) % n}


def id_seed(q_id: str) -> int:
    digits = "".join(c for c in q_id if c.isdigit())
    return int(digits) if digits else sum(ord(c) for c in q_id)


def main() -> int:
    bank = json.loads(QFILE.read_text(encoding="utf-8"))
    audio_jobs = []

    for key, new_items in ADD.items():
        existing_ids = {q["id"] for q in bank.get(key, [])}
        added = 0
        for item in new_items:
            item = dict(item)
            if item["id"] in existing_ids:
                continue
            if key == "listenLetter":
                letter = item.pop("letter")
                q = {
                    "id": item["id"],
                    "type": "audio",
                    "prompt": "🔊 听发音，选出你听到的字母",
                    "hint": item["hint"],
                    "audio": f"/audios/l_{letter}.m4a",
                    "options": item["options"],
                    "answer": item["options"].index(letter.upper()),
                }
                audio_jobs.append((q["audio"], LETTER_NAMES[letter]))
            elif key == "listenWord":
                word = item.pop("word")
                q = {
                    "id": item["id"],
                    "type": "audio",
                    "prompt": "🔊 听单词，选出你听到的单词"
                    if all(ord(c) < 128 for o in item["options"] for c in o)
                    else "🔊 听单词，选出对应的中文意思",
                    "hint": item["hint"],
                    "audio": f"/audios/w_{word}.m4a",
                    "options": item["options"],
                    "answer": item["answer"],
                }
                audio_jobs.append((q["audio"], word))
            elif key == "listenSentence":
                sentence = item.pop("sentence")
                q = {
                    "id": item["id"],
                    "type": "audio",
                    "prompt": "🔊 听句子，选出正确的中文意思",
                    "hint": item["hint"],
                    "audio": f"/audios/s_{item['id']}.m4a",
                    "options": item["options"],
                    "answer": 0,
                }
                audio_jobs.append((q["audio"], sentence))
            else:
                q = item
            bank.setdefault(key, []).append(q)
            existing_ids.add(q["id"])
            added += 1
        print(f"{key:16s} -> {len(bank[key])} 题 (+{added})")

    # 去重：同类型内 prompt+options 完全相同的题（保留先出现的）
    for key, items in bank.items():
        seen = set()
        deduped = []
        for q in items:
            sig = (q["prompt"], tuple(q["options"]))
            if sig in seen:
                continue
            seen.add(sig)
            deduped.append(q)
        if len(deduped) != len(items):
            print(f"  去重 {key}: {len(items)} -> {len(deduped)}")
        bank[key] = deduped

    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total = sum(len(v) for v in bank.values())
    print(f"题库写入完成，共 {total} 题")

    # 生成音频（已存在则跳过）
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    made = skipped = 0
    for rel, text in audio_jobs:
        out = ROOT / "public" / rel.lstrip("/")
        if out.exists():
            skipped += 1
            continue
        say_to_m4a(text, out)
        made += 1
        if made % 10 == 0:
            print(f"  音频 {made} ...")
    print(f"音频生成：新增 {made} 个，已存在跳过 {skipped} 个")
    return 0


if __name__ == "__main__":
    sys.exit(main())
