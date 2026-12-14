#!/usr/bin/env python3
"""把 7 类题型从 12/4 扩到 20 题，并为 listenLetter / listenWord / listenSentence 生成 m4a 音频。
注意：新增题目的 id 必须在该类内唯一（建议继续用类型缩写+序号）。
音频文件写到 public/audios/，命名规则：l_<word>.m4a / s_<sentence_id>.m4a
"""
import json
import subprocess
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"
AFILE = ROOT / "public/audios"

q = json.loads(QFILE.read_text(encoding="utf-8"))

# --- 1. 题库扩充模板（每类从现有数量补到 20） ---
# 仅提供结构化模板，实际内容写在 EXTEND 字典里
TARGET = 20

# 字母元音/辅音
VOWEL_TEMPLATES = [
    ("v13", "Which letter is a vowel?", "a e i o u", ["B", "E", "D", "F"], 1),
    ("v14", "Which letter is a consonant?", "a e i o u", ["A", "C", "I", "O"], 1),
    ("v15", "Pick the vowel.", "a e i o u", ["H", "U", "T", "M"], 1),
    ("v16", "Which is NOT a vowel?", "a e i o u", ["E", "K", "I", "A"], 1),
    ("v17", "Choose the vowel sound.", "a e i o u", ["R", "O", "L", "N"], 1),
    ("v18", "Which group has only vowels?", "a e i o u", ["A, E, I, O, U", "B, C, D, F, G", "H, J, K, L, M", "P, Q, R, S, T"], 0),
    ("v19", "Find the consonant.", "a e i o u", ["O", "W", "Z", "U"], 2),
    ("v20", "Which letter is a vowel?", "a e i o u", ["S", "I", "P", "T"], 1),
]

# 听音辨字母（需音频）
LISTEN_LETTER_TEMPLATES = [
    ("ll13", "j", ["J", "G", "H", "I"], 0),
    ("ll14", "k", ["C", "K", "Q", "P"], 1),
    ("ll15", "l", ["I", "L", "R", "N"], 1),
    ("ll16", "m", ["N", "M", "W", "V"], 1),
    ("ll17", "n", ["M", "N", "H", "G"], 1),
    ("ll18", "o", ["O", "U", "A", "I"], 0),
    ("ll19", "p", ["B", "P", "D", "T"], 1),
    ("ll20", "q", ["K", "Q", "C", "X"], 1),
]

# 拼写单词
SPELLING_TEMPLATES = [
    ("sp13", "C_T", "cat", ["a", "e", "i", "o"], 0),
    ("sp14", "D_G", "dog", ["o", "a", "i", "u"], 0),
    ("sp15", "H_T", "hat", ["a", "e", "i", "o"], 0),
    ("sp16", "P_N", "pen", ["e", "a", "i", "o"], 0),
    ("sp17", "B_X", "box", ["o", "a", "i", "u"], 0),
    ("sp18", "S_N", "sun", ["u", "a", "e", "i"], 0),
    ("sp19", "B_D", "bed", ["e", "a", "i", "o"], 0),
    ("sp20", "C_P", "cup", ["u", "a", "e", "o"], 0),
]

# 听音辨单词（需音频）
LISTEN_WORD_TEMPLATES = [
    ("lw13", "apple", ["apple", "angle", "ample", "ankle"], 0),
    ("lw14", "banana", ["banner", "banana", "balcony", "bandana"], 1),
    ("lw15", "cat", ["cut", "cat", "cot", "kit"], 1),
    ("lw16", "dog", ["dog", "dug", "dig", "dag"], 0),
    ("lw17", "elephant", ["elephant", "elegant", "element", "elevate"], 0),
    ("lw18", "fish", ["fish", "fist", "feast", "fast"], 0),
    ("lw19", "giraffe", ["giraffe", "graph", "grape", "grasp"], 0),
    ("lw20", "house", ["horse", "house", "hose", "hoarse"], 1),
]

# 中译英
TRANSLATE_TEMPLATES = [
    ("tr13", "我喜欢苹果。", ["I like apples.", "I likes apple.", "I like apple.", "I am like apples."], 0),
    ("tr14", "这是一本书。", ["This is a book.", "This are a book.", "This is book.", "This book is."], 0),
    ("tr15", "他在跑步。", ["He is running.", "He run.", "He running.", "He is run."], 0),
    ("tr16", "我们是学生。", ["We are students.", "We is students.", "We student.", "We are student."], 0),
    ("tr17", "她很开心。", ["She is happy.", "She happy.", "She is happiness.", "She has happy."], 0),
    ("tr18", "我看电视。", ["I watch TV.", "I watching TV.", "I see TV.", "I look TV."], 0),
    ("tr19", "他们在吃饭。", ["They are eating.", "They eat.", "They eating.", "They are eat."], 0),
    ("tr20", "请打开门。", ["Please open the door.", "Please open door.", "Open the door please.", "Open door."], 0),
]

# 连词成句
SENTENCE_TEMPLATES = [
    ("se13", "a / is / This / cat", ["This is a cat.", "Is this a cat.", "A cat is this.", "Cat this is a."], 0),
    ("se14", "like / I / apples", ["I like apples.", "Apples like I.", "Like I apples.", "I apples like."], 0),
    ("se15", "dog / The / runs", ["The dog runs.", "Runs the dog.", "Dog the runs.", "The runs dog."], 0),
    ("se16", "she / reading / is / book / a", ["She is reading a book.", "She reading a book is.", "Is she reading a book.", "A book she is reading."], 0),
    ("se17", "we / play / soccer", ["We play soccer.", "Soccer play we.", "Play we soccer.", "We soccer play."], 0),
    ("se18", "he / happy / is", ["He is happy.", "Is he happy.", "Happy he is.", "He happy is."], 0),
    ("se19", "book / This / my / is", ["This is my book.", "My book is this.", "This book is my.", "Is this my book."], 0),
    ("se20", "I / can / swim", ["I can swim.", "Can I swim.", "Swim I can.", "I swim can."], 0),
]

# 听句理解（需音频）
LISTEN_SENTENCE_TEMPLATES = [
    ("ls5", "The cat is on the table.", ["猫在桌子上。", "猫在桌子下。", "猫在椅子上。", "猫在床上。"], 0),
    ("ls6", "She likes to read books.", ["她喜欢读书。", "她喜欢看电视。", "她喜欢跑步。", "她喜欢唱歌。"], 0),
    ("ls7", "We go to school by bus.", ["我们坐公交车去上学。", "我们走路去上学。", "我们骑自行车去上学。", "我们坐火车去上学。"], 0),
    ("ls8", "My father cooks dinner.", ["我爸爸做晚饭。", "我妈妈做晚饭。", "我哥哥做晚饭。", "我姐姐做晚饭。"], 0),
    ("ls9", "The dog runs fast.", ["狗跑得快。", "猫跑得快。", "鸟飞得快。", "鱼游得快。"], 0),
    ("ls10", "They are playing soccer.", ["他们在踢足球。", "他们在打篮球。", "他们在游泳。", "他们在跑步。"], 0),
    ("ls11", "I have a red pen.", ["我有一支红笔。", "我有一支蓝笔。", "我有一支黑笔。", "我有一本书。"], 0),
    ("ls12", "The sun is hot.", ["太阳很热。", "太阳很亮。", "月亮很亮。", "天气很冷。"], 0),
    ("ls13", "She can dance well.", ["她跳舞跳得好。", "她唱歌唱得好。", "她画画画得好。", "她跑得快。"], 0),
    ("ls14", "We eat rice for lunch.", ["我们午餐吃米饭。", "我们早餐吃面包。", "我们晚餐吃面条。", "我们午餐吃饺子。"], 0),
    ("ls14", "The bird flies high.", ["鸟飞得高。", "鸟飞得低。", "飞机飞得高。", "风筝飞得高。"], 0),
    ("ls15", "I do my homework.", ["我做作业。", "我打扫房间。", "我洗碗。", "我倒垃圾。"], 0),
    ("ls16", "It is raining today.", ["今天下雨。", "今天晴天。", "今天刮风。", "今天下雪。"], 0),
    ("ls17", "He likes playing piano.", ["他喜欢弹钢琴。", "他喜欢弹吉他。", "他喜欢唱歌。", "他喜欢跳舞。"], 0),
    ("ls18", "The box is heavy.", ["盒子很重。", "盒子很轻。", "书很重。", "球很重。"], 0),
    ("ls19", "We are good friends.", ["我们是好朋友。", "我们是同学。", "我们是邻居。", "我们是亲戚。"], 0),
    ("ls20", "Please close the window.", ["请关窗户。", "请开窗户。", "请关门。", "请开门。"], 0),
]

EXTEND = {
    "vowel": VOWEL_TEMPLATES,
    "listenLetter": LISTEN_LETTER_TEMPLATES,
    "spelling": SPELLING_TEMPLATES,
    "listenWord": LISTEN_WORD_TEMPLATES,
    "translate": TRANSLATE_TEMPLATES,
    "sentence": SENTENCE_TEMPLATES,
    "listenSentence": LISTEN_SENTENCE_TEMPLATES,
}

# --- 2. 生成新题目并合并 ---
for k, templates in EXTEND.items():
    existing = q.get(k, [])
    existing_ids = {item["id"] for item in existing}
    needed = TARGET - len(existing)
    added = []
    for tmpl in templates:
        if len(added) >= needed:
            break
        if tmpl[0] in existing_ids:
            continue
        item = {"id": tmpl[0], "prompt": tmpl[1], "options": tmpl[2], "answer": tmpl[3]}
        if len(tmpl) > 4 and isinstance(tmpl[4], str):
            item["hint"] = tmpl[4]
        added.append(item)
    q[k] = existing + added
    print(f"{k:16s} {len(existing)} -> {len(q[k])} (+{len(added)})")

QFILE.write_text(json.dumps(q, ensure_ascii=False, indent=2), encoding="utf-8")
print("题库已更新")

# --- 3. 生成听力音频 ---
def say_to_m4a(text, outfile, voice="Samantha"):
    """macOS say 命令生成 m4a"""
    cmd = ["say", "-v", voice, "-o", str(outfile), text]
    subprocess.run(cmd, check=True)

def gen_audio():
    AFILE.mkdir(parents=True, exist_ok=True)
    # listenLetter: 单字母发音
    for item in q["listenLetter"]:
        if len(item["id"]) > 2 and item["id"][2:].isdigit() and int(item["id"][2:]) > 12:
            # 新增题目：ID 如 ll13, ll14...
            letter = item["options"][item["answer"]].lower()
            # 发音用字母名称而非字母音
            names = {"a":"ay","b":"bee","c":"see","d":"dee","e":"ee","f":"ef","g":"gee","h":"aitch","i":"eye","j":"jay","k":"kay","l":"el","m":"em","n":"en","o":"oh","p":"pee","q":"cue","r":"ar","s":"ess","t":"tee","u":"you","v":"vee","w":"double you","x":"ex","y":"why","z":"zee"}
            phon = names.get(letter, letter)
            out = AFILE / f"l_{letter}.m4a"
            if not out.exists():
                say_to_m4a(phon, out)
                print(f"音频生成: {out.name}")
    # listenWord
    for item in q["listenWord"]:
        if len(item["id"]) > 2 and item["id"][2:].isdigit() and int(item["id"][2:]) > 12:
            word = item["options"][item["answer"]].lower()
            out = AFILE / f"w_{word}.m4a"
            if not out.exists():
                say_to_m4a(word, out)
                print(f"音频生成: {out.name}")
    # listenSentence
    for item in q["listenSentence"]:
        if len(item["id"]) > 2 and item["id"][2:].isdigit() and int(item["id"][2:]) > 4:
            sent = item["prompt"]
            idx = item["id"]
            out = AFILE / f"s_{idx}.m4a"
            if not out.exists():
                say_to_m4a(sent, out)
                print(f"音频生成: {out.name}")

gen_audio()
print("音频生成完成")