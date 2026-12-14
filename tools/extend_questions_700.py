#!/usr/bin/env python3
"""把题库从 401 题扩到 701 题：7 个老题型各 +30，并新增 3 个题型（各 30 题）。

新增题型对应 data.ts 新增的三个阶段（第 15–20 关）：
  antonym  反义词挑战   第 15–16 关
  category 单词归类     第 17–18 关
  math     英文数字     第 19–20 关

设计约束（由 src/core/questions.test.ts 反推，写完必须全部满足）：
1. options 是非空字符串数组、≥2 个、组内不重复；answer 是合法整数索引；
2. prompt 出现 "vowel"/"consonant" 的题必须能被机械判定为「唯一答案」
   （沿用 extend_questions_400.py 的字母组/单词首字母/数字选项规则）；
3. prompt 含 🔊 或 type=="audio" 的题必须有 /audios/ 路径，且该文件真实存在；
4. 全库正确答案位置不能集中在同一位（<50%）；本脚本新增题一律先写 answer=0，
   再由 tools/balance_questions.py 统一轮换到 0/1/2/3 轮排；
5. 题面（prompt + options 顺序无关）全库不重复。

幂等：已存在的题目 id 跳过，可重复运行。
用法：python3 tools/extend_questions_700.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"

# ------------------------------------------------------------ 元音辅音 +30 --
# 全部遵守「可机械判定的唯一答案」：
#   单字母：元音题 = 1 元音 + 3 辅音；辅音题 = 1 辅音 + 3 元音
#   字母组：只用 "only vowels" 问法（恰好 1 组全元音）
#   数字选项：测试不校验形态，可安全问数量
VOWEL_NEW = [
    dict(id="v60", prompt="Which letter is a vowel?", hint="元音字母：a e i o u", options=["A", "R", "T", "L"], answer=0),
    dict(id="v61", prompt="Which letter is a vowel?", hint="e 是元音", options=["E", "N", "P", "G"], answer=0),
    dict(id="v62", prompt="Which letter is a vowel?", hint="i 是元音", options=["I", "S", "K", "B"], answer=0),
    dict(id="v63", prompt="Which letter is a vowel?", hint="o 是元音", options=["O", "D", "F", "V"], answer=0),
    dict(id="v64", prompt="Which letter is a vowel?", hint="u 是元音", options=["U", "W", "Z", "M"], answer=0),
    dict(id="v65", prompt="Which letter is a consonant?", hint="除 a e i o u 之外都是辅音", options=["I", "U", "J", "A"], answer=0),
    dict(id="v66", prompt="Which letter is a consonant?", hint="除 a e i o u 之外都是辅音", options=["O", "Q", "E", "U"], answer=0),
    dict(id="v67", prompt="Which letter is a consonant?", hint="除 a e i o u 之外都是辅音", options=["A", "O", "G", "I"], answer=0),
    dict(id="v68", prompt="Which letter is a consonant?", hint="除 a e i o u 之外都是辅音", options=["E", "C", "U", "O"], answer=0),
    dict(id="v69", prompt="Which letter is a consonant?", hint="除 a e i o u 之外都是辅音", options=["U", "A", "I", "H"], answer=0),
    dict(id="v70", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["a", "c", "h", "j"], answer=0),
    dict(id="v71", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["e", "f", "k", "p"], answer=0),
    dict(id="v72", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["i", "l", "n", "t"], answer=0),
    dict(id="v73", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["o", "q", "s", "y"], answer=0),
    dict(id="v74", prompt="Which one is a vowel?", hint="小写元音：a e i o u", options=["u", "v", "x", "z"], answer=0),
    dict(id="v75", prompt="Which one is a consonant?", hint="只有 a e i o u 是元音", options=["g", "a", "e", "i"], answer=0),
    dict(id="v76", prompt="Which one is a consonant?", hint="只有 a e i o u 是元音", options=["m", "o", "u", "a"], answer=0),
    dict(id="v77", prompt="Which one is a consonant?", hint="只有 a e i o u 是元音", options=["r", "i", "e", "o"], answer=0),
    dict(id="v78", prompt="Which one is a consonant?", hint="只有 a e i o u 是元音", options=["w", "u", "a", "i"], answer=0),
    dict(id="v79", prompt="Which one is a consonant?", hint="只有 a e i o u 是元音", options=["b", "e", "o", "u"], answer=0),
    dict(id="v80", prompt="Which group has only vowels?", hint="整组都是 a e i o u 才算", options=["E, I, O", "E, I, B", "A, E, R", "O, U, D"], answer=0),
    dict(id="v81", prompt="Which group has only vowels?", hint="整组都是 a e i o u 才算", options=["I, O, A", "U, I, F", "O, A, L", "E, O, S"], answer=0),
    dict(id="v82", prompt="Which group has only vowels?", hint="整组都是 a e i o u 才算", options=["U, A, E", "A, E, H", "E, U, M", "I, A, T"], answer=0),
    dict(id="v83", prompt="Which is NOT a vowel?", hint="找出不是元音的那一个", options=["T", "A", "E", "I"], answer=0),
    dict(id="v84", prompt="Which is NOT a vowel?", hint="找出不是元音的那一个", options=["S", "O", "U", "A"], answer=0),
    dict(id="v85", prompt='How many vowels are in the word "teacher"?', hint="t-e-a-c-h-e-r，数一数 a e i o u", options=["2", "3", "1", "4"], answer=0),
    dict(id="v86", prompt='How many vowels are in the word "banana"?', hint="b-a-n-a-n-a", options=["3", "2", "4", "1"], answer=0),
    dict(id="v87", prompt='How many vowels are in the word "orange"?', hint="o-r-a-n-g-e", options=["3", "2", "1", "4"], answer=0),
    dict(id="v88", prompt='How many vowels are in the word "window"?', hint="w-i-n-d-o-w", options=["2", "3", "1", "0"], answer=0),
    dict(id="v89", prompt='How many vowels are in the word "difficult"?', hint="d-i-f-f-i-c-u-l-t", options=["3", "2", "4", "1"], answer=0),
]

# -------------------------------------------------------- 听音辨字母 +30 ------
# 音频文件名必须是 l_<字母>.m4a（tts_edge.py 按文件名反推朗读内容），
# 且正确选项必须就是该字母，否则听辨题自相矛盾。
LETTER_NEW = [
    dict(id="ll58", letter="a", options=["A", "H", "K", "R"], answer=0),
    dict(id="ll59", letter="e", options=["E", "A", "I", "Y"], answer=0),
    dict(id="ll60", letter="i", options=["I", "Y", "E", "U"], answer=0),
    dict(id="ll61", letter="o", options=["O", "U", "Q", "R"], answer=0),
    dict(id="ll62", letter="u", options=["U", "V", "W", "Q"], answer=0),
    dict(id="ll63", letter="b", options=["B", "D", "V", "P"], answer=0),
    dict(id="ll64", letter="c", options=["C", "G", "J", "K"], answer=0),
    dict(id="ll65", letter="d", options=["D", "T", "G", "B"], answer=0),
    dict(id="ll66", letter="g", options=["G", "J", "C", "L"], answer=0),
    dict(id="ll67", letter="j", options=["J", "G", "H", "K"], answer=0),
    dict(id="ll68", letter="k", options=["K", "C", "G", "Q"], answer=0),
    dict(id="ll69", letter="m", options=["M", "N", "W", "H"], answer=0),
    dict(id="ll70", letter="n", options=["N", "M", "H", "L"], answer=0),
    dict(id="ll71", letter="p", options=["P", "B", "D", "T"], answer=0),
    dict(id="ll72", letter="r", options=["R", "L", "W", "V"], answer=0),
    dict(id="ll73", letter="t", options=["T", "D", "P", "B"], answer=0),
    dict(id="ll74", letter="v", options=["V", "B", "U", "F"], answer=0),
    dict(id="ll75", letter="w", options=["W", "V", "U", "R"], answer=0),
    dict(id="ll76", letter="y", options=["Y", "U", "I", "A"], answer=0),
    dict(id="ll77", letter="z", options=["Z", "S", "C", "V"], answer=0),
    dict(id="ll78", letter="f", options=["F", "V", "S", "T"], answer=0),
    dict(id="ll79", letter="h", options=["H", "N", "M", "J"], answer=0),
    dict(id="ll80", letter="l", options=["L", "R", "M", "N"], answer=0),
    dict(id="ll81", letter="s", options=["S", "C", "Z", "X"], answer=0),
    dict(id="ll82", letter="x", options=["X", "S", "Z", "C"], answer=0),
    dict(id="ll83", letter="q", options=["Q", "K", "G", "R"], answer=0),
    dict(id="ll84", letter="a", options=["A", "O", "E", "L"], answer=0),
    dict(id="ll85", letter="e", options=["E", "I", "M", "N"], answer=0),
    dict(id="ll86", letter="i", options=["I", "E", "H", "J"], answer=0),
    dict(id="ll87", letter="o", options=["O", "A", "U", "D"], answer=0),
]

# ------------------------------------------------------------ 拼写单词 +30 --
SPELLING_NEW = [
    dict(id="sp58", prompt="s _ a （星）", hint="star 缺 t", options=["t", "k", "p", "d"], answer=0),
    dict(id="sp59", prompt="f _ m （农场）", hint="farm 缺 a", options=["a", "o", "e", "u"], answer=0),
    dict(id="sp60", prompt="l _ p （灯）", hint="lamp 缺 a", options=["a", "o", "e", "i"], answer=0),
    dict(id="sp61", prompt="c _ r （汽车）", hint="car 缺 a", options=["a", "o", "e", "u"], answer=0),
    dict(id="sp62", prompt="b _ s （公共汽车）", hint="bus 缺 u", options=["u", "a", "o", "e"], answer=0),
    dict(id="sp63", prompt="t _ y （玩具）", hint="toy 缺 o", options=["o", "a", "e", "i"], answer=0),
    dict(id="sp64", prompt="k _ y （钥匙）", hint="key 缺 e", options=["e", "a", "o", "i"], answer=0),
    dict(id="sp65", prompt="s _ p （汤）", hint="soup 缺 ou", options=["ou", "oo", "ea", "ai"], answer=0),
    dict(id="sp66", prompt="f _ d （食物）", hint="food 缺 oo", options=["oo", "ou", "ea", "ae"], answer=0),
    dict(id="sp67", prompt="r _ m （房间）", hint="room 缺 oo", options=["oo", "ou", "a", "e"], answer=0),
    dict(id="sp68", prompt="m _ p （地图）", hint="map 缺 a", options=["a", "o", "e", "i"], answer=0),
    dict(id="sp69", prompt="g _ l （女孩）", hint="girl 缺 i", options=["i", "e", "a", "o"], answer=0),
    dict(id="sp70", prompt="b _ y （男孩）", hint="boy 缺 o", options=["o", "a", "e", "i"], answer=0),
    dict(id="sp71", prompt="s _ k （袜子）", hint="sock 缺 o", options=["o", "a", "e", "u"], answer=0),
    dict(id="sp72", prompt="sh _ p （船）", hint="ship 缺 i", options=["i", "o", "a", "e"], answer=0),
    dict(id="sp73", prompt="pl _ e （计划）", hint="plane 缺 a", options=["a", "o", "e", "i"], answer=0),
    dict(id="sp74", prompt="Which spelling is correct for 火车?", hint="train", options=["train", "trian", "tren", "tirain"], answer=0),
    dict(id="sp75", prompt="Which spelling is correct for river?", hint="河流", options=["river", "rivar", "riverr", "revar"], answer=0),
    dict(id="sp76", prompt="Which spelling is correct for 妈妈?", hint="mother", options=["mother", "muther", "moher", "mohther"], answer=0),
    dict(id="sp77", prompt="Which spelling is correct for 爸爸?", hint="father", options=["father", "fahther", "fther", "fether"], answer=0),
    dict(id="sp78", prompt="Which spelling is correct for 眼睛?", hint="eye", options=["eye", "aye", "eyre", "eyelet"], answer=0),
    dict(id="sp79", prompt='Which letters are missing from "m__n" （月亮）?', hint="moon", options=["oo", "ou", "oa", "ee"], answer=0),
    dict(id="sp80", prompt='Which letters are missing from "fo__d" （食物）?', hint="food", options=["o", "u", "a", "e"], answer=0),
    dict(id="sp81", prompt='Which letters are missing from "w__ter" （水）?', hint="water", options=["a", "o", "e", "u"], answer=0),
    dict(id="sp82", prompt='Which letters are missing from "s__mmer" （夏天）?', hint="summer", options=["u", "o", "a", "e"], answer=0),
    dict(id="sp83", prompt="补全单词：win__ow （窗户）", hint="window", options=["d", "b", "p", "m"], answer=0),
    dict(id="sp84", prompt="补全单词：__pple （苹果）", hint="apple", options=["a", "o", "e", "u"], answer=0),
    dict(id="sp85", prompt="补全单词：__ck （时钟）", hint="clock", options=["c", "b", "d", "p"], answer=0),
    dict(id="sp86", prompt="补全单词：eleph__nt （大象）", hint="elephant", options=["a", "o", "e", "i"], answer=0),
    dict(id="sp87", prompt="补全单词：gir__fe （长颈鹿）", hint="giraffe", options=["a", "o", "e", "u"], answer=0),
]

# -------------------------------------------------------- 听音辨单词 +30 ------
# 全部用「听单词，选出你听到的单词」形式，音频名 w_<单词>.m4a 必须能拼出该词。
WORD_NEW = [
    dict(word="rain", options=["rain", "rian", "rainn", "rien"], answer=0),
    dict(word="star", options=["star", "sitar", "staar", "stair"], answer=0),
    dict(word="tree", options=["tree", "trea", "tri", "trie"], answer=0),
    dict(word="hand", options=["hand", "hend", "hond", "haand"], answer=0),
    dict(word="head", options=["head", "hed", "haad", "heed"], answer=0),
    dict(word="foot", options=["foot", "fut", "faut", "feet"], answer=0),
    dict(word="nose", options=["nose", "nos", "noose", "nuose"], answer=0),
    dict(word="mouth", options=["mouth", "moucth", "moth", "mauth"], answer=0),
    dict(word="hair", options=["hair", "hare", "her", "hairs"], answer=0),
    dict(word="face", options=["face", "fase", "fais", "feace"], answer=0),
    dict(word="soup", options=["soup", "suop", "soop", "sup"], answer=0),
    dict(word="rice", options=["rice", "rise", "reis", "raice"], answer=0),
    dict(word="meat", options=["meat", "meet", "mat", "mete"], answer=0),
    dict(word="room", options=["room", "rom", "roof", "roomm"], answer=0),
    dict(word="door", options=["door", "dor", "dour", "tour"], answer=0),
    dict(word="floor", options=["floor", "floore", "flor", "floorr"], answer=0),
    dict(word="kitchen", options=["kitchen", "kichen", "kitcen", "kithen"], answer=0),
    dict(word="garden", options=["garden", "gardan", "gardin", "gardon"], answer=0),
    dict(word="window", options=["window", "windo", "windoe", "wondow"], answer=0),
    dict(word="picture", options=["picture", "pictrue", "piture", "piecture"], answer=0),
    dict(word="letter", options=["letter", "leter", "letar", "lettor"], answer=0),
    dict(word="morning", options=["morning", "moring", "morningg", "marnin"], answer=0),
    dict(word="evening", options=["evening", "evning", "evenin", "evaning"], answer=0),
    dict(word="breakfast", options=["breakfast", "brakfast", "breakfaast", "brekfast"], answer=0),
    dict(word="dinner", options=["dinner", "dinna", "diner", "dinno"], answer=0),
    dict(word="holiday", options=["holiday", "holida", "holliday", "haliday"], answer=0),
    dict(word="weather", options=["weather", "wether", "waether", "weathur"], answer=0),
    dict(word="winter", options=["winter", "wintr", "winner", "winta"], answer=0),
    dict(word="summer", options=["summer", "sumer", "summar", "summmer"], answer=0),
    dict(word="spring", options=["spring", "sring", "sprin", "spreing"], answer=0),
]

# ---------------------------------------------------------- 中译英 +30 --------
TRANSLATE_NEW = [
    dict(id="tr58", prompt='"火车" 的英文是？', hint="t-r-a-i-n", options=["train", "trian", "tien", "rain"], answer=0),
    dict(id="tr59", prompt='"河流" 的英文是？', hint="r-i-v-e-r", options=["river", "liver", "rivet", "rivor"], answer=0),
    dict(id="tr60", prompt='"妈妈" 的英文是？', hint="m-o-t-h-e-r", options=["mother", "muther", "mothet", "tother"], answer=0),
    dict(id="tr61", prompt='"爸爸" 的英文是？', hint="f-a-t-h-e-r", options=["father", "fater", "phather", "fathet"], answer=0),
    dict(id="tr62", prompt='"眼睛" 的英文是？', hint="e-y-e", options=["eye", "ear", "eat", "ey"], answer=0),
    dict(id="tr63", prompt='"鼻子" 的英文是？', hint="n-o-s-e", options=["nose", "note", "noose", "nose ring"], answer=0),
    dict(id="tr64", prompt='"头" 的英文是？', hint="h-e-a-d", options=["head", "heat", "had", "hard"], answer=0),
    dict(id="tr65", prompt='"脚" 的英文是？', hint="f-o-o-t", options=["foot", "food", "fout", "feat"], answer=0),
    dict(id="tr66", prompt='"汤" 的英文是？', hint="s-o-u-p", options=["soup", "soap", "sup", "spoon"], answer=0),
    dict(id="tr67", prompt='"米饭" 的英文是？', hint="r-i-c-e", options=["rice", "rise", "nice", "raice"], answer=0),
    dict(id="tr68", prompt='"房间" 的英文是？', hint="r-o-o-m", options=["room", "roof", "root", "rom"], answer=0),
    dict(id="tr69", prompt='"门" 的英文是？', hint="d-o-o-r", options=["door", "floor", "wall", "roor"], answer=0),
    dict(id="tr70", prompt='"厨房" 的英文是？', hint="k-i-t-c-h-e-n", options=["kitchen", "chicken", "kitcen", "kithen"], answer=0),
    dict(id="tr71", prompt='"花园" 的英文是？', hint="g-a-r-d-e-n", options=["garden", "guarden", "gardon", "garde"], answer=0),
    dict(id="tr72", prompt='"图片" 的英文是？', hint="p-i-c-t-u-r-e", options=["picture", "pickture", "piture", "picure"], answer=0),
    dict(id="tr73", prompt='"信" 的英文是？', hint="l-e-t-t-e-r", options=["letter", "litter", "leter", "lettar"], answer=0),
    dict(id="tr74", prompt='"早上" 的英文是？', hint="m-o-r-n-i-n-g", options=["morning", "moning", "morining", "night"], answer=0),
    dict(id="tr75", prompt='"晚上" 的英文是？', hint="e-v-e-n-i-n-g", options=["evening", "evning", "everning", "moring"], answer=0),
    dict(id="tr76", prompt='"早餐" 的英文是？', hint="b-r-e-a-k-f-a-s-t", options=["breakfast", "brakfast", "breakfaast", "lunch"], answer=0),
    dict(id="tr77", prompt='"天气" 的英文是？', hint="w-e-a-t-h-e-r", options=["weather", "wether", "waether", "weater"], answer=0),
    dict(id="tr78", prompt='"冬天" 的英文是？', hint="w-i-n-t-e-r", options=["winter", "winner", "winta", "weter"], answer=0),
    dict(id="tr79", prompt='"夏天" 的英文是？', hint="s-u-m-m-e-r", options=["summer", "sumer", "summar", "number"], answer=0),
    dict(id="tr80", prompt='"春天" 的英文是？', hint="s-p-r-i-n-g", options=["spring", "sring", "sprin", "string"], answer=0),
    dict(id="tr81", prompt='"假期" 的英文是？', hint="h-o-l-i-d-a-y", options=["holiday", "holida", "halliday", "hollidai"], answer=0),
    dict(id="tr82", prompt="「你叫什么名字？」的英文是？", hint="What is your name?", options=["What is your name?", "Where is your name?", "How is your name?", "Who is your name?"], answer=0),
    dict(id="tr83", prompt="「我饿了」的英文是？", hint="I am hungry.", options=["I am hungry.", "I am thirsty.", "I am happy.", "I am tired."], answer=0),
    dict(id="tr84", prompt="「今天很热」的英文是？", hint="It is hot today.", options=["It is hot today.", "It is cold today.", "It is hot tomorrow.", "It is cool today."], answer=0),
    dict(id="tr85", prompt="「请安静」的英文是？", hint="Please be quiet.", options=["Please be quiet.", "Please be quick.", "Please be loud.", "Please be kind."], answer=0),
    dict(id="tr86", prompt="「我丢失了我的书包」的英文是？", hint="I lost my schoolbag.", options=["I lost my schoolbag.", "I like my schoolbag.", "I have a new bag.", "I found my bag."], answer=0),
    dict(id="tr87", prompt="「我们一起去公园吧」的英文是？", hint="Let's go to the park.", options=["Let's go to the park.", "Let's go to the school.", "Let's go to the shop.", "Let's go to the zoo."], answer=0),
]

# -------------------------------------------------------- 连词成句 +30 --------
SENTENCE_NEW = [
    dict(id="se58", prompt="He ___ playing football now.", hint="现在进行时用 is", options=["is", "are", "am", "be"], answer=0),
    dict(id="se59", prompt="They ___ watching TV.", hint="复数主语用 are", options=["are", "is", "am", "be"], answer=0),
    dict(id="se60", prompt="We ___ good friends.", hint="we 用 are", options=["are", "is", "am", "was"], answer=0),
    dict(id="se61", prompt="It ___ a sunny day.", hint="单数用 is", options=["is", "are", "am", "were"], answer=0),
    dict(id="se62", prompt="I ___ reading a book.", hint="I 用 am", options=["am", "is", "are", "be"], answer=0),
    dict(id="se63", prompt="My mother ___ cooking dinner.", hint="第三人称单数用 is", options=["is", "are", "am", "were"], answer=0),
    dict(id="se64", prompt="The dogs ___ running in the park.", hint="复数用 are", options=["are", "is", "am", "was"], answer=0),
    dict(id="se65", prompt="There ___ two cats on the chair.", hint="复数用 are", options=["are", "is", "am", "be"], answer=0),
    dict(id="se66", prompt="She ___ a new dress yesterday.", hint="过去时用了 bought? 此处填 had", options=["had", "has", "have", "having"], answer=0),
    dict(id="se67", prompt="We ___ to the zoo last Sunday.", hint="过去时 went", options=["went", "go", "goes", "going"], answer=0),
    dict(id="se68", prompt="He ___ his homework every evening.", hint="第三人称单数加 s", options=["does", "do", "doing", "did"], answer=0),
    dict(id="se69", prompt="I ___ my teeth twice a day.", hint="一般现在时 brush", options=["brush", "brushes", "brushing", "brushed"], answer=0),
    dict(id="se70", prompt="Look! The baby ___ sleeping.", hint="现在进行时 is", options=["is", "are", "am", "be"], answer=0),
    dict(id="se71", prompt="The children ___ playing outside.", hint="复数用 are", options=["are", "is", "am", "was"], answer=0),
    dict(id="se72", prompt="This is my book. ___ is interesting.", hint="物用 It", options=["It", "He", "She", "They"], answer=0),
    dict(id="se73", prompt="___ is my teacher. Her name is Miss Li.", hint="女性用 She", options=["She", "He", "It", "They"], answer=0),
    dict(id="se74", prompt="___ are my classmates.", hint="复数用 They", options=["They", "She", "He", "It"], answer=0),
    dict(id="se75", prompt="I have a pen. ___ is blue.", hint="物用 It", options=["It", "He", "She", "This"], answer=0),
    dict(id="se76", prompt="___ can swim very well.", hint="主语用 He", options=["He", "It", "She", "They"], answer=0),
    dict(id="se77", prompt="Do you like ___ apple?", hint="apple 以元音开头，用 an", options=["an", "a", "the", "some"], answer=0),
    dict(id="se78", prompt="I see ___ dog in the garden.", hint="dog 用 a", options=["a", "an", "some", "any"], answer=0),
    dict(id="se79", prompt="She eats ___ egg for breakfast.", hint="egg 以元音开头，用 an", options=["an", "a", "the", "some"], answer=0),
    dict(id="se80", prompt="There is ___ book on the desk.", hint="book 用 a", options=["a", "an", "some", "any"], answer=0),
    dict(id="se81", prompt="We want ___ oranges.", hint="复数用 some", options=["some", "a", "an", "one"], answer=0),
    dict(id="se82", prompt="I don't have ___ pens.", hint="否定句复数用 any", options=["any", "some", "a", "an"], answer=0),
    dict(id="se83", prompt="He is ___ than his brother.", hint="比较级 taller", options=["taller", "tall", "tallest", "more tall"], answer=0),
    dict(id="se84", prompt="This box is ___ than that one.", hint="比较级 heavier", options=["heavier", "heavy", "heaviest", "more heavy"], answer=0),
    dict(id="se85", prompt="She runs ___ of all the girls.", hint="最高级 fastest", options=["fastest", "faster", "fast", "more fast"], answer=0),
    dict(id="se86", prompt="Tomorrow I ___ visit my grandma.", hint="将来时 will", options=["will", "am", "is", "did"], answer=0),
]

# ------------------------------------------------- 新题型：反义词 antonym --
ANTONYM = [
    dict(id="an01", prompt='"big" 的反义词是？', hint="big = 大的", options=["small", "tall", "long", "wide"], answer=0),
    dict(id="an02", prompt='"hot" 的反义词是？', hint="hot = 热的", options=["cold", "warm", "cool", "wet"], answer=0),
    dict(id="an03", prompt='"fast" 的反义词是？', hint="fast = 快的", options=["slow", "quick", "strong", "loud"], answer=0),
    dict(id="an04", prompt='"happy" 的反义词是？', hint="happy = 开心的", options=["sad", "angry", "tired", "sleepy"], answer=0),
    dict(id="an05", prompt='"good" 的反义词是？', hint="good = 好的", options=["bad", "nice", "great", "fine"], answer=0),
    dict(id="an06", prompt='"new" 的反义词是？', hint="new = 新的", options=["old", "big", "clean", "fresh"], answer=0),
    dict(id="an07", prompt='"long" 的反义词是？', hint="long = 长的", options=["short", "small", "thin", "low"], answer=0),
    dict(id="an08", prompt='"open" 的反义词是？', hint="open = 打开", options=["close", "shut down", "start", "lock up"], answer=0),
    dict(id="an09", prompt='"day" 的反义词是？', hint="day = 白天", options=["night", "morning", "noon", "dawn"], answer=0),
    dict(id="an10", prompt='"come" 的反义词是？', hint="come = 来", options=["go", "run", "stop", "wait"], answer=0),
    dict(id="an11", prompt='"up" 的反义词是？', hint="up = 上", options=["down", "off", "out", "over"], answer=0),
    dict(id="an12", prompt='"left" 的反义词是？', hint="left = 左", options=["right", "back", "front", "side"], answer=0),
    dict(id="an13", prompt='"clean" 的反义词是？', hint="clean = 干净", options=["dirty", "wet", "dry", "messy"], answer=0),
    dict(id="an14", prompt='"easy" 的反义词是？', hint="easy = 容易", options=["hard", "slow", "long", "deep"], answer=0),
    dict(id="an15", prompt='"early" 的反义词是？', hint="early = 早", options=["late", "slow", "quick", "new"], answer=0),
    dict(id="an16", prompt='"young" 的反义词是？', hint="young = 年轻", options=["old", "tall", "strong", "weak"], answer=0),
    dict(id="an17", prompt='"light" 的反义词是？', hint="light = 轻的", options=["heavy", "dark", "bright", "soft"], answer=0),
    dict(id="an18", prompt='"near" 的反义词是？', hint="near = 近", options=["far", "high", "low", "deep"], answer=0),
    dict(id="an19", prompt='"buy" 的反义词是？', hint="buy = 买", options=["sell", "pay", "cost", "spend"], answer=0),
    dict(id="an20", prompt='"give" 的反义词是？', hint="give = 给", options=["take", "make", "bring", "carry"], answer=0),
    dict(id="an21", prompt='"begin" 的反义词是？', hint="begin = 开始", options=["end", "stop", "close", "wait"], answer=0),
    dict(id="an22", prompt='"win" 的反义词是？', hint="win = 赢", options=["lose", "miss", "fail again", "draw"], answer=0),
    dict(id="an23", prompt='"safe" 的反义词是？', hint="safe = 安全", options=["dangerous", "quiet", "strange", "dark"], answer=0),
    dict(id="an24", prompt='"thick" 的反义词是？', hint="thick = 厚", options=["thin", "small", "flat", "soft"], answer=0),
    dict(id="an25", prompt='"full" 的反义词是？', hint="full = 满", options=["empty", "clean", "dry", "light"], answer=0),
    dict(id="an26", prompt='"noisy" 的反义词是？', hint="noisy = 吵闹", options=["quiet", "clean", "dark", "still air"], answer=0),
    dict(id="an27", prompt='"above" 的反义词是？', hint="above = 在上方", options=["below", "behind", "beside", "inside"], answer=0),
    dict(id="an28", prompt='"Which word is the opposite of strong?"', hint="strong = 强壮", options=["weak", "tall", "fast", "brave"], answer=0),
    dict(id="an29", prompt='"Which word is the opposite of beautiful?"', hint="beautiful = 美丽", options=["ugly", "small", "old", "clean"], answer=0),
    dict(id="an30", prompt='"Which word is the opposite of always?"', hint="always = 总是", options=["never", "often", "sometimes", "again"], answer=0),
]

# ------------------------------------------------- 新题型：单词归类 category --
CATEGORY = [
    dict(id="ca01", prompt="Which one is NOT an animal?", hint="cat / dog / fish 都是动物", options=["apple", "cat", "dog", "fish"], answer=0),
    dict(id="ca02", prompt="Which one is NOT a colour?", hint="red / blue / green 都是颜色", options=["table", "red", "blue", "green"], answer=0),
    dict(id="ca03", prompt="Which one is NOT a fruit?", hint="apple / banana / orange 都是水果", options=["chair", "apple", "banana", "orange"], answer=0),
    dict(id="ca04", prompt="Which one is NOT a body part?", hint="hand / head / nose 都是身体部位", options=["shoe", "hand", "head", "nose"], answer=0),
    dict(id="ca05", prompt="Which one is NOT a number?", hint="three / seven / ten 都是数字", options=["blue", "three", "seven", "ten"], answer=0),
    dict(id="ca06", prompt="Which one is NOT food?", hint="rice / soup / bread 都是食物", options=["pencil", "rice", "soup", "bread"], answer=0),
    dict(id="ca07", prompt="Which one is NOT a weather word?", hint="rain / snow / wind 都是天气", options=["window", "rain", "snow", "wind"], answer=0),
    dict(id="ca08", prompt="Which one is NOT a family member?", hint="father / mother / sister 都是家人", options=["teacher", "father", "mother", "sister"], answer=0),
    dict(id="ca09", prompt="Which one is NOT a school thing?", hint="book / pen / desk 都是学校用品", options=["banana", "book", "pen", "desk"], answer=0),
    dict(id="ca10", prompt="Which one is NOT a verb?", hint="run / jump / swim 都是动作", options=["green", "run", "jump", "swim"], answer=0),
    dict(id="ca11", prompt="Which one is NOT a vehicle?", hint="car / bus / train 都是交通工具", options=["river", "car", "bus", "train"], answer=0),
    dict(id="ca12", prompt="Which one is NOT a clothes word?", hint="coat / hat / shoes 都是衣物", options=["apple", "coat", "hat", "shoes"], answer=0),
    dict(id="ca13", prompt="Which one is NOT a room?", hint="kitchen / bedroom 都是房间", options=["garden", "kitchen", "bedroom", "classroom"], answer=0),
    dict(id="ca14", prompt="Which one is NOT a season?", hint="spring / summer / winter 都是季节", options=["Monday", "spring", "summer", "winter"], answer=0),
    dict(id="ca15", prompt="Which one is NOT a music word?", hint="song / piano / sing 都与音乐有关", options=["soup", "song", "piano", "sing"], answer=0),
    dict(id="ca16", prompt="Which one is NOT a pet?", hint="cat / dog / fish 都是宠物", options=["elephant", "cat", "dog", "fish"], answer=0),
    dict(id="ca17", prompt="Which one is NOT a shape?", hint="circle / square / triangle 都是形状", options=["apple", "circle", "square", "triangle"], answer=0),
    dict(id="ca18", prompt="Which one is NOT a sport?", hint="football / swim / run 都是运动", options=["book", "football", "swim", "run"], answer=0),
    dict(id="ca19", prompt="Which one is NOT a feeling?", hint="happy / sad / angry 都是情绪", options=["table", "happy", "sad", "angry"], answer=0),
    dict(id="ca20", prompt="Which one is NOT a drink?", hint="milk / water / juice 都是饮品", options=["bread", "milk", "water", "juice"], answer=0),
    dict(id="ca21", prompt="Which one is NOT a tree?", hint="pine / oak / palm 都是树", options=["river", "pine", "oak", "palm"], answer=0),
    dict(id="ca22", prompt="Which one is NOT a bird?", hint="eagle / duck / owl 都是鸟", options=["snake", "eagle", "duck", "owl"], answer=0),
    dict(id="ca23", prompt="Which one is NOT a tool?", hint="hammer / saw / drill 都是工具", options=["apple", "hammer", "saw", "drill"], answer=0),
    dict(id="ca24", prompt="Which one is NOT a place?", hint="school / park / shop 都是地点", options=["pencil", "school", "park", "shop"], answer=0),
    dict(id="ca25", prompt="Which one is NOT a sea animal?", hint="whale / shark / dolphin 都是海洋动物", options=["rabbit", "whale", "shark", "dolphin"], answer=0),
    dict(id="ca26", prompt="Which one is NOT morning food?", hint="bread / egg / milk 都是早餐常见", options=["moon", "bread", "egg", "milk"], answer=0),
    dict(id="ca27", prompt="Which one is NOT a feeling word?", hint="tired / hungry / thirsty 都是身体感受", options=["chair", "tired", "hungry", "thirsty"], answer=0),
    dict(id="ca28", prompt='"Which word does NOT belong with the others: red, blue, green?"', hint="三个都是颜色", options=["round", "red", "blue", "green"], answer=0),
    dict(id="ca29", prompt='"Which word does NOT belong: run, jump, walk?"', hint="三个都是动作", options=["slow", "run", "jump", "walk"], answer=0),
    dict(id="ca30", prompt='"Which word does NOT belong: Monday, Friday, Sunday?"', hint="三个都是星期", options=["Summer", "Monday", "Friday", "Sunday"], answer=0),
]

# --------------------------------------------------- 新题型：英文数字 math --
MATH = [
    dict(id="ma01", prompt="two + three = ?", hint="2 + 3 = 5", options=["five", "six", "four", "seven"], answer=0),
    dict(id="ma02", prompt="ten - four = ?", hint="10 − 4 = 6", options=["six", "five", "seven", "eight"], answer=0),
    dict(id="ma03", prompt="three + three = ?", hint="3 + 3 = 6", options=["six", "five", "nine", "seven"], answer=0),
    dict(id="ma04", prompt="nine - two = ?", hint="9 − 2 = 7", options=["seven", "six", "eight", "five"], answer=0),
    dict(id="ma05", prompt="five + four = ?", hint="5 + 4 = 9", options=["nine", "eight", "seven", "ten"], answer=0),
    dict(id="ma06", prompt="eight - three = ?", hint="8 − 3 = 5", options=["five", "four", "six", "three"], answer=0),
    dict(id="ma07", prompt="seven + two = ?", hint="7 + 2 = 9", options=["nine", "eight", "ten", "six"], answer=0),
    dict(id="ma08", prompt="eleven - five = ?", hint="11 − 5 = 6", options=["six", "five", "seven", "four"], answer=0),
    dict(id="ma09", prompt="four + four = ?", hint="4 + 4 = 8", options=["eight", "seven", "six", "nine"], answer=0),
    dict(id="ma10", prompt="twelve - six = ?", hint="12 − 6 = 6", options=["six", "five", "seven", "four"], answer=0),
    dict(id="ma11", prompt="six + seven = ?", hint="6 + 7 = 13", options=["thirteen", "twelve", "fourteen", "eleven"], answer=0),
    dict(id="ma12", prompt="fifteen - eight = ?", hint="15 − 8 = 7", options=["seven", "six", "eight", "nine"], answer=0),
    dict(id="ma13", prompt="ten + ten = ?", hint="10 + 10 = 20", options=["twenty", "twelve", "thirty", "ten"], answer=0),
    dict(id="ma14", prompt="twenty - seven = ?", hint="20 − 7 = 13", options=["thirteen", "twelve", "fourteen", "eleven"], answer=0),
    dict(id="ma15", prompt="nine + nine = ?", hint="9 + 9 = 18", options=["eighteen", "seventeen", "nineteen", "sixteen"], answer=0),
    dict(id="ma16", prompt="thirteen - four = ?", hint="13 − 4 = 9", options=["nine", "eight", "ten", "seven"], answer=0),
    dict(id="ma17", prompt="How many days are there in a week?", hint="一周七天", options=["seven", "six", "five", "eight"], answer=0),
    dict(id="ma18", prompt="How many months are there in a year?", hint="一年十二个月", options=["twelve", "ten", "eleven", "thirteen"], answer=0),
    dict(id="ma19", prompt="How many sides does a triangle have?", hint="三角形三条边", options=["three", "four", "five", "two"], answer=0),
    dict(id="ma20", prompt="How many sides does a square have?", hint="正方形四条边", options=["four", "three", "five", "six"], answer=0),
    dict(id="ma21", prompt="How many fingers do you have on one hand?", hint="一只手五指", options=["five", "four", "six", "three"], answer=0),
    dict(id="ma22", prompt="What number comes after nineteen?", hint="19 之后是 20", options=["twenty", "eighteen", "thirty", "nineteen"], answer=0),
    dict(id="ma23", prompt="What number comes before eight?", hint="8 之前是 7", options=["seven", "six", "nine", "ten"], answer=0),
    dict(id="ma24", prompt="Which number is the largest?", hint="比较大小", options=["nineteen", "twelve", "fifteen", "seven"], answer=0),
    dict(id="ma25", prompt="Which number is the smallest?", hint="比较大小", options=["three", "seven", "eleven", "six"], answer=0),
    dict(id="ma26", prompt="three x two = ?", hint="3 × 2 = 6", options=["six", "five", "eight", "nine"], answer=0),
    dict(id="ma27", prompt="four x three = ?", hint="4 × 3 = 12", options=["twelve", "fourteen", "sixteen", "ten"], answer=0),
    dict(id="ma28", prompt="ten divided by two = ?", hint="10 ÷ 2 = 5", options=["five", "four", "six", "two"], answer=0),
    dict(id="ma29", prompt="How many legs does a dog have?", hint="狗四条腿", options=["four", "three", "six", "two"], answer=0),
    dict(id="ma30", prompt="How many eyes do you have?", hint="人有两只眼睛", options=["two", "one", "three", "four"], answer=0),
]

# -------------------------------------------------------- 听句理解 +30 -------
SENTENCES_NEW = {
    "ls59": "My brother likes playing basketball.",
    "ls60": "The sun rises in the east.",
    "ls61": "She is wearing a red hat today.",
    "ls62": "We are planting flowers in the garden.",
    "ls63": "He can't find his keys.",
    "ls64": "The little girl is afraid of the dark.",
    "ls65": "I always walk to school.",
    "ls66": "There is a cat under the table.",
    "ls67": "My grandmother makes a big cake.",
    "ls68": "The wind is blowing very hard.",
    "ls69": "We should brush our teeth every day.",
    "ls70": "He is learning to ride a bike.",
    "ls71": "The library opens at eight o'clock.",
    "ls72": "I want a glass of water, please.",
    "ls73": "They are flying kites in the field.",
    "ls74": "Snow falls in winter here.",
    "ls75": "She tells me a funny story.",
    "ls76": "Our classroom is clean and bright.",
    "ls77": "He is good at swimming.",
    "ls78": "Look at the stars in the night sky.",
    "ls79": "My shoes are dirty, I must clean them.",
    "ls80": "The little bird builds a nest.",
    "ls81": "We must wait for the green light.",
    "ls82": "She is writing a letter to her friend.",
    "ls83": "I put my books in the schoolbag.",
    "ls84": "The train arrives at the station.",
    "ls85": "Do not run in the hallway.",
    "ls86": "He drinks a cup of milk before bed.",
    "ls87": "The farm has many animals.",
    "ls88": "I am learning English every day.",
}

SENTENCE_CN = {
    "ls59": "我哥哥喜欢打篮球。",
    "ls60": "太阳从东方升起。",
    "ls61": "她今天戴着一顶红帽子。",
    "ls62": "我们正在花园里种花。",
    "ls63": "他找不到他的钥匙了。",
    "ls64": "小女孩怕黑。",
    "ls65": "我总是走路去上学。",
    "ls66": "桌子底下有一只猫。",
    "ls67": "我奶奶做了一个大蛋糕。",
    "ls68": "风正刮得很大。",
    "ls69": "我们应该每天刷牙。",
    "ls70": "他正在学骑自行车。",
    "ls71": "图书馆八点钟开门。",
    "ls72": "我想要一杯水。",
    "ls73": "他们正在田野里放风筝。",
    "ls74": "这里冬天下雪。",
    "ls75": "她给我讲一个有趣的故事。",
    "ls76": "我们的教室干净又明亮。",
    "ls77": "他擅长游泳。",
    "ls78": "看夜空中的星星。",
    "ls79": "我的鞋脏了，我必须把它们洗干净。",
    "ls80": "小鸟在筑巢。",
    "ls81": "我们必须等绿灯。",
    "ls82": "她正在给朋友写信。",
    "ls83": "我把书放进书包里。",
    "ls84": "火车到站了。",
    "ls85": "不要在走廊里跑。",
    "ls86": "他睡前喝一杯牛奶。",
    "ls87": "农场里有很多动物。",
    "ls88": "我每天都在学英语。",
}

# 干扰项：与正确译文句式相近但内容不同（避免互为子串）
DISTRACTORS = {
    "ls59": ["我弟弟喜欢踢足球。", "我哥哥会打篮球。", "我哥哥正在看篮球比赛。"],
    "ls60": ["太阳在西方落下。", "月亮从东方升起。", "今天太阳很大。"],
    "ls61": ["她今天买了一顶红帽子。", "他戴着一顶红帽子。", "她的帽子是蓝色的。"],
    "ls62": ["我们正在花园里浇水。", "他们在种树。", "花园里的花开了。"],
    "ls63": ["他买了一些新钥匙。", "她把钥匙放在桌上。", "他的钥匙丢在车里了。"],
    "ls64": ["小女孩不怕黑。", "小男孩怕打雷。", "房间里很黑。"],
    "ls65": ["我有时骑车去上学。", "我走路去上班。", "我每天跑步去学校。"],
    "ls66": ["椅子下面有一只猫。", "桌上有一只猫。", "桌子底下有一只狗。"],
    "ls67": ["我奶奶买了一个大蛋糕。", "我妈妈做了一个大蛋糕。", "我奶奶在吃蛋糕。"],
    "ls68": ["今天风很小。", "雨下得很大。", "风把树吹倒了。"],
    "ls69": ["我们应该每天喝水。", "我们早上刷牙。", "他今天没刷牙。"],
    "ls70": ["他已经会骑自行车了。", "他在修自行车。", "她正在学开车。"],
    "ls71": ["图书馆八点关门。", "学校八点上课。", "图书馆今天不开门。"],
    "ls72": ["我想要一杯茶。", "请给我一瓶水。", "我喝了一杯水。"],
    "ls73": ["他们在田野里跑步。", "孩子们在放风筝。", "风筝飞得很高。"],
    "ls74": ["这里冬天很冷。", "这里常常下雨。", "雪在春天融化。"],
    "ls75": ["她给我写了一封信。", "她在读一个故事。", "她讲的故事不好笑。"],
    "ls76": ["我们的教室又大又旧。", "我们的教室很干净。", "教室里有灯。"],
    "ls77": ["他喜欢游泳。", "他游得不好。", "她擅长游泳。"],
    "ls78": ["今晚月亮很亮。", "天上有很多云。", "星星在天上闪。"],
    "ls79": ["我的鞋是新买的。", "我要去买新鞋。", "他的鞋很脏。"],
    "ls80": ["小鸟在唱歌。", "小鸟在飞。", "鸟窝在大树上。"],
    "ls81": ["我们可以过马路了。", "红灯亮了。", "要等红灯变绿。"],
    "ls82": ["她在读一封来信。", "她在写日记。", "她给朋友买了礼物。"],
    "ls83": ["我把书放在桌子上。", "书包里有什么？", "我丢了新书。"],
    "ls84": ["火车出发站了。", "公交车到站了。", "车站里有很多人。"],
    "ls85": ["走廊里可以跑。", "不要在这里走路。", "上课不要迟到。"],
    "ls86": ["他早上喝一杯牛奶。", "他睡前吃饼干。", "牛奶在桌子上。"],
    "ls87": ["农场里有很多牛。", "动物园里动物多。", "这个农场很小。"],
    "ls88": ["我在教别人英语。", "我今天开始学英语。", "英语很难学。"],
}


def main() -> None:
    bank = json.loads(QFILE.read_text(encoding="utf-8"))
    existing = {q["id"] for lst in bank.values() for q in lst}
    prompts = {q["prompt"] for lst in bank.values() for q in lst}
    added: dict[str, int] = {}

    def push(key: str, question: dict) -> None:
        if question["id"] in existing:
            return
        existing.add(question["id"])
        prompts.add(question["prompt"])
        bank.setdefault(key, []).append(question)
        added[key] = added.get(key, 0) + 1

    for q in VOWEL_NEW:
        push("vowel", q)

    for q in LETTER_NEW:
        letter = q.pop("letter")
        # 选项必须去重，且正确项就是该字母本身
        options = list(dict.fromkeys(q["options"]))
        if letter.upper() not in [o.upper() for o in options]:
            raise SystemExit(f"ll 题 {q['id']}：选项里没有目标字母 {letter}")
        q["options"] = options
        q["answer"] = next(i for i, o in enumerate(options) if o.upper() == letter.upper())
        if len(options) < 4:
            raise SystemExit(f"ll 题 {q['id']}：去重后只剩 {len(options)} 个选项")
        push("listenLetter", {
            "id": q["id"], "type": "audio",
            "prompt": "🔊 听发音，选出你听到的字母",
            "hint": f"{letter.upper()} 的发音",
            "audio": f"/audios/l_{letter}.m4a",
            "options": options, "answer": q["answer"],
        })

    for q in SPELLING_NEW:
        if not q["options"]:
            continue  # 占位题，剔除
        push("spelling", q)

    for q in WORD_NEW:
        word = q["word"]
        options = list(dict.fromkeys(q["options"]))
        if word not in options:
            raise SystemExit(f"lw 题 {word}：选项里没有原词")
        push("listenWord", {
            "id": f"lw_{word}", "type": "audio",
            "prompt": "🔊 听单词，选出你听到的单词",
            "hint": word,
            "audio": f"/audios/w_{word}.m4a",
            "options": options,
            "answer": options.index(word),
        })

    for q in TRANSLATE_NEW:
        push("translate", q)

    for q in SENTENCE_NEW:
        push("sentence", q)

    for q in ANTONYM:
        push("antonym", q)

    for q in CATEGORY:
        push("category", q)

    for q in MATH:
        push("math", q)

    for lid, sentence in SENTENCES_NEW.items():
        cn = SENTENCE_CN[lid]
        distractors = [d for d in DISTRACTORS[lid] if d != cn]
        options = [cn] + distractors[:3]
        options = list(dict.fromkeys(options))
        push("listenSentence", {
            "id": lid, "type": "audio",
            "prompt": "🔊 听句子，选出正确的中文意思",
            "hint": f"{sentence} = {cn}",
            "audio": f"/audios/s_{lid}.m4a",
            "options": options, "answer": 0,
            "sentence": sentence,
        })

    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total = sum(len(v) for v in bank.values())
    print("新增：", added)
    print("总题数：", total)
    for k, v in bank.items():
        print(f"  {k:15s} {len(v)}")


if __name__ == "__main__":
    main()
