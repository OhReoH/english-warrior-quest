#!/usr/bin/env python3
"""阅读扩容 30 → 40 篇：新增 10 篇（五道具各 +2）。

新题统一先写 answer=0，之后跑 balance_readings.py 做全库轮排。
脚本内置与 readings.test.ts 相同的数据自检（词数/生词数/题数/选项子串/
题面去重/正确项关键词出自短文），自检不过不写回。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RFILE = ROOT / "src/core/readings.json"

STOP = set(
    'the a an it is was were he she they we you your his her in on at to of and or '
    'but for with that this from as by are be not do does what which who'.split(' ')
)

NEW_READINGS = [
    {
        "id": "r-shadow", "itemId": "hint", "title": "Shadow Animals on the Wall",
        "passage": "Ben has a small torch and a white wall. In the evening, he puts his hands in front of the torch. A big rabbit appears on the wall! When he moves his fingers, the rabbit opens its mouth and runs. His little sister claps her hands. Ben teaches her to make a flying bird and a tall dog. They call their game the shadow show, and every night they add a new animal.",
        "translation": "本有一支小手电和一面白墙。傍晚，他把手放在手电前面，墙上出现一只大兔子！他动动手指，兔子就张嘴跑起来。妹妹拍手玩得开心，本教她做出飞鸟和高高的狗。他们把这个游戏叫影子表演，每天晚上都添一个新动物。",
        "words": [
            {"en": "torch", "zh": "手电筒"},
            {"en": "wall", "zh": "墙壁"},
            {"en": "shadow", "zh": "影子"},
            {"en": "appear", "zh": "出现"},
        ],
        "questions": [
            {"prompt": "What does Ben put in front of the torch?",
             "options": ["His hands", "A red book", "His football"], "answer": 0},
            {"prompt": "Which animal appears first on the wall?",
             "options": ["A big rabbit", "A tall dog", "A flying bird"], "answer": 0},
            {"prompt": "What do the children call their game?",
             "options": ["The shadow show", "The torch club", "The wall race"], "answer": 0},
        ],
    },
    {
        "id": "r-garden-map", "itemId": "hint", "title": "Sara's Garden Map",
        "passage": "Sara hides a small box of shiny stones under the big tree. To remember the place, she draws a map of her garden on paper. She puts a red cross where the box is, and she writes the names of the flowers. Next week, her friend Kofi wants to find the treasure. Sara gives him the map but keeps the cross covered. Kofi must follow her clues one by one to reach the right spot.",
        "translation": "萨拉把一盒亮晶晶的石头藏在大树下。为了记住地点，她在纸上画了一张花园地图，在盒子所在的地方标了红色十字，还写下花的名字。下星期朋友科菲想找宝藏，萨拉给了他地图，但把十字遮住，科菲必须一条条跟着线索才能找对地方。",
        "words": [
            {"en": "map", "zh": "地图"},
            {"en": "treasure", "zh": "宝藏"},
            {"en": "cross", "zh": "十字标记"},
            {"en": "clue", "zh": "线索"},
        ],
        "questions": [
            {"prompt": "What is inside Sara's small box?",
             "options": ["Shiny stones", "Old coins", "Fresh apples"], "answer": 0},
            {"prompt": "What does Sara draw on the paper?",
             "options": ["A map of her garden", "A picture of Kofi", "A long list of schools"], "answer": 0},
            {"prompt": "What must Kofi follow to reach the right spot?",
             "options": ["Sara's clues", "Sara's red shoes", "The flower names"], "answer": 0},
        ],
    },
    {
        "id": "r-umbrella", "itemId": "shield", "title": "Umbrella Day",
        "passage": "Clouds come over the town, and the wind blows the leaves upside down. Dad tells Mia to take her umbrella to school. On the way home, the rain falls hard. Mia finds shelter under her yellow umbrella and stays dry, but her shoes get wet. At the gate, a small cat runs under the umbrella with her. Dad laughs and calls the cat a little storm hunter. They dry the cat with a warm towel.",
        "translation": "乌云压城，风把树叶吹得翻了个个儿。爸爸让米娅带伞上学。回家路上大雨落下，米娅在黄伞下躲雨没淋湿，鞋子却湿了。门口一只小猫跑来和她挤在同一把伞下，爸爸笑称它是小暴风雨猎手，他们用热毛巾把猫擦干。",
        "words": [
            {"en": "umbrella", "zh": "雨伞"},
            {"en": "shelter", "zh": "躲雨处"},
            {"en": "storm", "zh": "暴风雨"},
            {"en": "dry", "zh": "干的"},
        ],
        "questions": [
            {"prompt": "What does Dad tell Mia to take to school?",
             "options": ["Her umbrella", "Her homework", "Her red boots"], "answer": 0},
            {"prompt": "What gets wet on the way home?",
             "options": ["Mia's shoes", "Mia's coat", "The warm towel"], "answer": 0},
            {"prompt": "Who runs under the umbrella with Mia?",
             "options": ["A small cat", "A big dog", "Her classmate"], "answer": 0},
        ],
    },
    {
        "id": "r-hedgehog", "itemId": "shield", "title": "The Hedgehog's Spikes",
        "passage": "Tiny spikes cover Sam the hedgehog's back. When a fox comes near, Sam curls into a tight ball. His spikes stand out like little needles, and the fox goes away. Sam is not fast, but his spikes are a strong shield. In autumn, he gathers leaves under his body and sleeps through the cold nights. In spring, he walks slowly out to look for slugs and worms.",
        "translation": "小小的尖刺盖满刺猬萨姆的背。狐狸靠近时，萨姆蜷成一个紧紧的球，尖刺像小针一样竖起来，狐狸只好走开。萨姆跑得不快，但尖刺是它坚固的盾牌。秋天它在身下堆叶子，睡过寒冷的夜晚；春天再慢慢出来找蛞蝓和蚯蚓吃。",
        "words": [
            {"en": "hedgehog", "zh": "刺猬"},
            {"en": "spike", "zh": "尖刺"},
            {"en": "curl", "zh": "蜷缩"},
            {"en": "shield", "zh": "盾牌"},
        ],
        "questions": [
            {"prompt": "What does Sam do when a fox comes near?",
             "options": ["He curls into a tight ball", "He runs into the river", "He climbs a tall tree"], "answer": 0},
            {"prompt": "Why does the fox go away?",
             "options": ["Sam's spikes stand out like needles", "Sam can run very fast", "Sam barks very loudly"], "answer": 0},
            {"prompt": "What does Sam look for in spring?",
             "options": ["Slugs and worms", "Fresh apples", "Sweet honey"], "answer": 0},
        ],
    },
    {
        "id": "r-two-kites", "itemId": "double", "title": "The Two Kites",
        "passage": "Nia and her brother fly two kites in the field: a blue one and a red one. The blue kite climbs high, but its string gets loose and the kite falls into a tree. Nia's red kite stays low and steady. Her brother learns to check the string twice before running. Next Sunday, the blue kite rises higher than both, and the children double their fun with a long ribbon on the tail.",
        "translation": "妮娅和哥哥在田野里放两只风筝：一只蓝的一只红的。蓝风筝飞得高，可线松了，风筝掉进树里。红风筝飞得低而稳。哥哥学会在起跑前把线检查两遍。下个星期天，蓝风筝飞得比两只都高，孩子们还在尾巴上加了长长的飘带，快乐加倍。",
        "words": [
            {"en": "kite", "zh": "风筝"},
            {"en": "string", "zh": "线"},
            {"en": "loose", "zh": "松的"},
            {"en": "steady", "zh": "平稳的"},
        ],
        "questions": [
            {"prompt": "Which kite falls into a tree?",
             "options": ["The blue kite", "The red kite", "The yellow kite"], "answer": 0},
            {"prompt": "Why does the red kite stay up well?",
             "options": ["It stays low and steady", "It is bigger than the other", "It has no string at all"], "answer": 0},
            {"prompt": "What do the children add to the kite's tail?",
             "options": ["A long ribbon", "A paper bag", "A small bell"], "answer": 0},
        ],
    },
    {
        "id": "r-doubled-soup", "itemId": "double", "title": "The Soup That Doubled",
        "passage": "Grandma cooks a pot of pumpkin soup. Four friends are coming, so she doubles the soup and adds extra pumpkins. When her little grandson tastes it, his face turns sour. Grandma has put salt into the big pot instead of sugar. She does not worry. She adds a spoon of honey and two slices of lemon, and the doubled soup tastes sweet and warm. Everyone drinks two bowls.",
        "translation": "奶奶煮了一锅南瓜汤。四个朋友要来，所以她把汤做成双份，多加了南瓜。小孙子尝了一口，脸都酸歪了——奶奶往大锅里放的是盐不是糖。她不着急，加了一勺蜂蜜和两片柠檬，双份汤又变得又甜又暖，每个人都喝了两碗。",
        "words": [
            {"en": "double", "zh": "双份的"},
            {"en": "pot", "zh": "锅"},
            {"en": "salt", "zh": "盐"},
            {"en": "honey", "zh": "蜂蜜"},
        ],
        "questions": [
            {"prompt": "Why does Grandma double the soup?",
             "options": ["Four friends are coming", "She is very hungry", "Her pot is too small"], "answer": 0},
            {"prompt": "What mistake does Grandma make?",
             "options": ["She puts in salt instead of sugar", "She forgets the pumpkin", "She cooks the soup too long"], "answer": 0},
            {"prompt": "What makes the soup sweet again?",
             "options": ["A spoon of honey", "A cup of milk", "A piece of bread"], "answer": 0},
        ],
    },
    {
        "id": "r-parrot", "itemId": "translate", "title": "The Parrot Who Translated",
        "passage": "Polly is a green parrot in a small fruit shop. Every day, customers come and Polly listens to many languages. When a visitor speaks French, Polly repeats the words, and the shopkeeper understands the meaning. Children laugh because Polly also translates their whispers into loud English. The shopkeeper says Polly is not clever, only patient, because Polly never stops listening.",
        "translation": "波莉是一只住在小水果店里的绿色鹦鹉。每天顾客来了，波莉就听许多种语言。客人说法语时，波莉把词重复一遍，店主就明白了意思。孩子们笑个不停，因为波莉还把他们的小声嘀咕翻译成大嗓门的英语。店主说波莉不算聪明，只是有耐心，因为它从不停下耳朵。",
        "words": [
            {"en": "parrot", "zh": "鹦鹉"},
            {"en": "translate", "zh": "翻译"},
            {"en": "repeat", "zh": "重复"},
            {"en": "meaning", "zh": "意思"},
        ],
        "questions": [
            {"prompt": "What does Polly do in the shop?",
             "options": ["He repeats words from many languages", "He sells fresh fruit", "He cleans the windows"], "answer": 0},
            {"prompt": "What does the shopkeeper say about Polly?",
             "options": ["Polly is patient, not clever", "Polly can run very fast", "Polly is afraid of children"], "answer": 0},
            {"prompt": "What does Polly translate the children's whispers into?",
             "options": ["Loud English", "Soft French", "A quiet song"], "answer": 0},
        ],
    },
    {
        "id": "r-zoo-signs", "itemId": "translate", "title": "Signs at the Zoo Gate",
        "passage": "At the zoo gate there are many signs. A green arrow points to the bird house. A red circle with a crossed match means no fire. Another sign shows a picture of a camera with a line through it. Tim cannot read all the words yet, but he understands the pictures. His sister reads the words aloud, and they find the penguins before lunch. Signs help people stay safe and find their way.",
        "translation": "动物园门口有许多标志。绿色箭头指向鸟舍；画着划掉的火柴的红圈表示不能有火；另一个标志是一台照相机加一条斜线。蒂姆还不能把所有字读下来，但他看得懂图画。姐姐把字念出来，两人在午饭前找到了企鹅。标志帮大家保安全、找到路。",
        "words": [
            {"en": "sign", "zh": "标志"},
            {"en": "arrow", "zh": "箭头"},
            {"en": "picture", "zh": "图画"},
            {"en": "safe", "zh": "安全的"},
        ],
        "questions": [
            {"prompt": "Where does the green arrow point?",
             "options": ["To the bird house", "To the zoo gate", "To the lunch room"], "answer": 0},
            {"prompt": "What does Tim understand without reading the words?",
             "options": ["The pictures", "The long sentences", "The shopping lists"], "answer": 0},
            {"prompt": "Who reads the sign words aloud?",
             "options": ["Tim's sister", "The zookeeper", "Tim's father"], "answer": 0},
        ],
    },
    {
        "id": "r-garden-doctor", "itemId": "heal", "title": "The Garden Doctor",
        "passage": "Lina finds a little bird under the rose bush. One wing hangs low, and the bird cannot fly. Lina does not pick it up quickly. She moves gently, wraps the wing with a soft bandage, and makes a warm nest from grass. Her mother calls her the garden doctor. After three days, the bird jumps, opens its wings, and flies to a tall tree. Lina keeps a bowl of water near the bush every morning.",
        "translation": "莉娜在玫瑰丛下发现一只小鸟，一只翅膀垂着，飞不起来。莉娜没有马上去抓，而是动作轻柔地用软绷带包住翅膀，用青草做了一个暖和的窝。妈妈叫她花园医生。三天后，小鸟跳起来、张开翅膀飞到高树上。莉娜每天早上都在丛边放一碗水。",
        "words": [
            {"en": "wing", "zh": "翅膀"},
            {"en": "gentle", "zh": "轻柔的"},
            {"en": "bandage", "zh": "绷带"},
            {"en": "heal", "zh": "治愈"},
        ],
        "questions": [
            {"prompt": "What is wrong with the little bird?",
             "options": ["One wing cannot fly", "Its leg is hurt", "It is very hungry"], "answer": 0},
            {"prompt": "What does Lina wrap the bird's wing with?",
             "options": ["A soft bandage", "A red ribbon", "A dry leaf"], "answer": 0},
            {"prompt": "What does her mother call Lina?",
             "options": ["The garden doctor", "The bird keeper", "The flower queen"], "answer": 0},
        ],
    },
    {
        "id": "r-grandpa-soup", "itemId": "heal", "title": "Grandpa's Warm Soup",
        "passage": "Tom has a fever, and his face is hot. Grandpa makes a pot of chicken soup with carrots and noodles. He tells Tom to rest in bed and drink the soup slowly, a little at a time. The warm soup helps Tom's throat, and he falls asleep. When he wakes up, his face looks normal again. Grandpa smiles and says good food and good rest are the best medicine. Tom drinks one more bowl.",
        "translation": "汤姆发烧了，脸烫得厉害。爷爷煮了一锅鸡肉汤，加了胡萝卜和面条。他让汤姆躺在床上休息，慢慢喝汤，一次只喝一点。热汤让汤姆的喉咙舒服些，他睡着了。醒来时脸又恢复正常。爷爷笑着说，好的食物和好的休息就是最好的药。汤姆又多喝了一碗。",
        "words": [
            {"en": "fever", "zh": "发烧"},
            {"en": "throat", "zh": "喉咙"},
            {"en": "rest", "zh": "休息"},
            {"en": "medicine", "zh": "药"},
        ],
        "questions": [
            {"prompt": "Why does Tom stay in bed?",
             "options": ["He has a fever", "He is bored of school", "He lost his slippers"], "answer": 0},
            {"prompt": "What is in Grandpa's soup?",
             "options": ["Carrots and noodles", "Potatoes and eggs", "Fish and rice"], "answer": 0},
            {"prompt": "What does Grandpa say is the best medicine?",
             "options": ["Good food and good rest", "A very long sleep", "Hot chocolate"], "answer": 0},
        ],
    },
]


def self_check(existing, new_items):
    problems = []
    existing_ids = {r["id"] for r in existing}
    existing_sigs = set()
    for r in existing:
        for q in r["questions"]:
            existing_sigs.add(f"{q['prompt']}||{'||'.join(q['options'])}")
    for r in new_items:
        if r["id"] in existing_ids:
            problems.append(f"{r['id']}: id 已存在")
        words = len(r["passage"].strip().split())
        if not (30 <= words <= 140):
            problems.append(f"{r['id']}: 正文 {words} 词")
        if not r["title"].strip() or not r["translation"].strip():
            problems.append(f"{r['id']}: 缺标题/翻译")
        if len(r["words"]) != 4:
            problems.append(f"{r['id']}: 生词 {len(r['words'])} 个")
        if not (2 <= len(r["questions"]) <= 4):
            problems.append(f"{r['id']}: 题目数 {len(r['questions'])}")
        text = f"{r['passage']} {r['title']}".lower()
        vocab = [w["en"].lower() for w in r["words"]]
        for i, q in enumerate(r["questions"]):
            sig = f"{q['prompt']}||{'||'.join(q['options'])}"
            if sig in existing_sigs:
                problems.append(f"{r['id']} 第{i+1}题: 与既有题面重复")
            if len(set(q["options"])) != len(q["options"]):
                problems.append(f"{r['id']} 第{i+1}题: 选项重复")
            for a in range(len(q["options"])):
                for b in range(len(q["options"])):
                    if a != b and len(q["options"][a]) >= 3 and q["options"][b].find(q["options"][a]) >= 0:
                        problems.append(f"{r['id']} 第{i+1}题: 「{q['options'][a]}」是「{q['options'][b]}」的子串")
            if re.search(r"moral|lesson|learn from|mean", q["prompt"], re.I):
                continue
            if re.search(r"[\u3400-\u9fff]", q["prompt"]):
                continue
            ans_words = [w for w in re.findall(r"[a-z']+", q["options"][q["answer"]].lower())
                         if len(w) >= 3 and w not in STOP]
            if ans_words and not any(text.find(w) >= 0 or w in vocab for w in ans_words):
                problems.append(f"{r['id']} 第{i+1}题: 正确项「{q['options'][q['answer']]}」无出处")
    return problems


def main() -> int:
    data = json.loads(RFILE.read_text(encoding="utf-8"))
    if len(data) >= 40:
        print(f"已有 {len(data)} 篇，跳过")
        return 0
    problems = self_check(data, NEW_READINGS)
    if problems:
        print(f"自检失败 {len(problems)} 项：")
        for p in problems:
            print("  ", p)
        return 1
    data.extend(NEW_READINGS)
    RFILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"新增 {len(NEW_READINGS)} 篇 → 共 {len(data)} 篇")
    from collections import Counter
    print("道具分布：", dict(Counter(r["itemId"] for r in data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
