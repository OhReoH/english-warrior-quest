#!/usr/bin/env python3
"""阅读扩容 20 → 30 篇：新增 10 篇（五道具各 +2）。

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
        "id": "r-crow", "itemId": "hint", "title": "The Crow and the Pitcher",
        "passage": "A crow is very thirsty. He finds a pitcher with a little water at the bottom. His beak cannot reach the water. The clever crow picks up small pebbles and drops them into the pitcher. One by one, the water rises higher. At last, the crow drinks and flies away happily.",
        "translation": "一只乌鸦口渴极了。他找到一个水罐，里面只有一点点水，罐底的水够不着。聪明的乌鸦叼来小石子，一颗一颗投进水罐。水慢慢升高，乌鸦终于喝到水，开心地飞走了。",
        "words": [
            {"en": "thirsty", "zh": "口渴的"},
            {"en": "pitcher", "zh": "水罐"},
            {"en": "pebble", "zh": "小石子"},
            {"en": "rise", "zh": "上升"},
        ],
        "questions": [
            {"prompt": "Why can't the crow reach the water at first?",
             "options": ["The pitcher is too deep", "The water is too dirty", "The crow is too tired"], "answer": 0},
            {"prompt": "What does the clever crow drop into the pitcher?",
             "options": ["Small pebbles", "Green leaves", "Sweet corn"], "answer": 0},
            {"prompt": "What can we learn from the story?",
             "options": ["Think of clever ways to solve problems", "Always run as fast as possible", "Never drink water from pitchers"], "answer": 0},
        ],
    },
    {
        "id": "r-dog", "itemId": "shield", "title": "The Dog and Its Reflection",
        "passage": "A dog carries a piece of meat across a bridge. He looks down and sees his reflection in the water. He thinks it is another dog with a bigger piece of meat. He opens his mouth to bark and take it. Splash! His own meat falls into the river.",
        "translation": "一只狗叼着一块肉过桥。他低头看见水里自己的倒影，以为是另一只狗叼着更大的一块肉。他张嘴想去抢，结果自己的肉掉进了河里。",
        "words": [
            {"en": "reflection", "zh": "倒影"},
            {"en": "bark", "zh": "吠叫"},
            {"en": "bridge", "zh": "桥"},
            {"en": "greedy", "zh": "贪婪的"},
        ],
        "questions": [
            {"prompt": "What does the dog carry across the bridge?",
             "options": ["A piece of meat", "A big fish", "A red bone"], "answer": 0},
            {"prompt": "What falls into the river at last?",
             "options": ["The dog's own meat", "The dog's bone", "A large stone"], "answer": 0},
            {"prompt": "What lesson should we learn from the dog?",
             "options": ["Don't be greedy for what you don't have", "Always look at the water", "Never cross a bridge with food"], "answer": 0},
        ],
    },
    {
        "id": "r-goose", "itemId": "double", "title": "The Goose with the Golden Eggs",
        "passage": "Every morning, a farmer's goose lays one golden egg. The farmer sells the eggs and becomes rich. But he is impatient and greedy. He thinks there is a huge lump of gold inside the goose. He cuts open the goose, but finds nothing inside. Now he has neither the gold nor the goose.",
        "translation": "每天早晨，农夫的鹅下金蛋。农夫卖蛋发了财，可他又急又贪，以为鹅肚子里有一大块金子。他剖开鹅，里面什么都没有。如今金蛋和鹅都没有了。",
        "words": [
            {"en": "golden", "zh": "金色的"},
            {"en": "farmer", "zh": "农夫"},
            {"en": "impatient", "zh": "不耐烦的"},
            {"en": "inside", "zh": "在……里面"},
        ],
        "questions": [
            {"prompt": "How many golden eggs does the goose lay each morning?",
             "options": ["One", "Two", "Five"], "answer": 0},
            {"prompt": "What does the farmer find inside the goose?",
             "options": ["Nothing", "A lump of gold", "Many eggs"], "answer": 0},
            {"prompt": "What is the moral of this story?",
             "options": ["Greed destroys what you already have", "Geese can bring good luck", "Farmers should sell more eggs"], "answer": 0},
        ],
    },
    {
        "id": "r-milkmaid", "itemId": "translate", "title": "The Milkmaid and Her Pail",
        "passage": "Molly the milkmaid carries a pail of milk to the market. She starts to daydream. \"I will sell the milk and buy eggs,\" she thinks. \"The eggs will hatch into chicks, and I will sell the chicks for a new dress!\" She jumps up in the dream, and the pail falls over. All the milk runs onto the ground.",
        "translation": "挤奶女工莫莉提着奶桶去市场，开始做白日梦：\"我要把奶卖掉买鸡蛋，鸡蛋孵出小鸡，再把小鸡卖掉换一条新裙子！\"她在梦里跳了起来，奶桶翻了，牛奶全流在了地上。",
        "words": [
            {"en": "milkmaid", "zh": "挤奶女工"},
            {"en": "pail", "zh": "奶桶"},
            {"en": "daydream", "zh": "做白日梦"},
            {"en": "hatch", "zh": "孵化"},
        ],
        "questions": [
            {"prompt": "What does Molly carry to the market?",
             "options": ["A pail of milk", "A basket of eggs", "A bag of coins"], "answer": 0},
            {"prompt": "What happens in the end?",
             "options": ["The pail falls over", "Molly gets a new dress", "The chicks run away"], "answer": 0},
            {"prompt": "「daydream」的意思是？",
             "options": ["做白日梦", "散步", "打瞌睡"], "answer": 0},
        ],
    },
    {
        "id": "r-bell", "itemId": "heal", "title": "Belling the Cat",
        "passage": "Many mice hold a meeting. Their biggest problem is the old cat. \"If we hang a bell on the cat, we will hear it coming!\" says a young mouse. All the mice cheer. Then an old mouse stands up and asks, \"Which of you will put the bell on the cat?\" Nobody answers.",
        "translation": "许多老鼠开会，它们最大的麻烦是那只老猫。一只小老鼠说：\"如果在猫身上挂个铃铛，我们就能听到它来了！\"老鼠们欢呼。这时一只老老鼠站起来问：\"你们谁去把铃铛挂在猫身上？\"没有人回答。",
        "words": [
            {"en": "bell", "zh": "铃铛"},
            {"en": "hang", "zh": "挂上"},
            {"en": "cheer", "zh": "欢呼"},
            {"en": "nobody", "zh": "没有人"},
        ],
        "questions": [
            {"prompt": "Why do the mice want a bell?",
             "options": ["To hear the cat coming", "To feed the old cat", "To teach the cat a lesson"], "answer": 0},
            {"prompt": "Who asks who will put the bell on the cat?",
             "options": ["An old mouse", "A young mouse", "The cat itself"], "answer": 0},
            {"prompt": "What is the moral of the meeting?",
             "options": ["Saying is easy, doing is hard", "Cats are afraid of bells", "Mice should hold more meetings"], "answer": 0},
        ],
    },
    {
        "id": "r-trees", "itemId": "hint", "title": "How Do Trees Rest in Winter?",
        "passage": "In winter, many trees look dead, but they are only resting. Leaves fall down to save water and energy. Under the snow, the tree keeps a little food in its trunk and roots. It waits quietly for spring. When warm rain comes, tiny new buds open, and the tree wakes up again.",
        "translation": "冬天，很多树看起来像死了，其实只是在休息。叶子落下是为了节省水分和能量。在雪下，树把一点养分藏在树干和根里，安静地等待春天。暖雨一来，小小的嫩芽绽开，树又醒来了。",
        "words": [
            {"en": "rest", "zh": "休息"},
            {"en": "trunk", "zh": "树干"},
            {"en": "root", "zh": "根"},
            {"en": "bud", "zh": "芽"},
        ],
        "questions": [
            {"prompt": "Why do leaves fall in winter?",
             "options": ["To save water and energy", "To look beautiful", "To feed the birds"], "answer": 0},
            {"prompt": "Where does the tree keep its food under the snow?",
             "options": ["In its trunk and roots", "In its fallen leaves", "On its branches"], "answer": 0},
            {"prompt": "What wakes the tree up in spring?",
             "options": ["Warm rain", "Cold wind", "Bright snow"], "answer": 0},
        ],
    },
    {
        "id": "r-fire", "itemId": "shield", "title": "A Visit to the Fire Station",
        "passage": "Class 2 visits a fire station. The firefighters show them their red truck and heavy coats. \"Fire is dangerous,\" says Uncle Li. \"But we train every day so we can stay safe and help people quickly.\" The children try on the big helmets and learn how to call 119. It is an exciting day.",
        "translation": "二班参观消防站。消防员给他们看红色的消防车和厚重的外套。\"火很危险，\"李叔叔说，\"但我们每天训练，这样才能保证安全、快速救人。\"孩子们试戴大头盔，还学会了怎么拨打 119。真是激动人心的一天。",
        "words": [
            {"en": "firefighter", "zh": "消防员"},
            {"en": "helmet", "zh": "头盔"},
            {"en": "dangerous", "zh": "危险的"},
            {"en": "train", "zh": "训练"},
        ],
        "questions": [
            {"prompt": "What color is the fire truck?",
             "options": ["Red", "Blue", "Yellow"], "answer": 0},
            {"prompt": "What do the children try on?",
             "options": ["The big helmets", "The heavy coats", "The strong boots"], "answer": 0},
            {"prompt": "Why do firefighters train every day?",
             "options": ["To stay safe and help people quickly", "To drive the truck faster", "To visit more schools"], "answer": 0},
        ],
    },
    {
        "id": "r-market", "itemId": "double", "title": "At the Farmers' Market",
        "passage": "On Saturday morning, Mum takes Leo to the farmers' market. The stalls are full of fresh fruit and vegetables. Mum picks red tomatoes and long cucumbers. Leo helps sell sweet corn to the customers. After shopping, they sit down and share a hot bowl of noodle soup. It smells wonderful.",
        "translation": "星期六早上，妈妈带莱奥去农贸市场。摊位上摆满新鲜的水果和蔬菜。妈妈挑了红番茄和长黄瓜，莱奥帮着把甜玉米卖给顾客。买完东西，他们坐下来分享一碗热汤面，闻起来香极了。",
        "words": [
            {"en": "market", "zh": "市场"},
            {"en": "stall", "zh": "摊位"},
            {"en": "cucumber", "zh": "黄瓜"},
            {"en": "customer", "zh": "顾客"},
        ],
        "questions": [
            {"prompt": "What day do Mum and Leo go to the market?",
             "options": ["Saturday", "Monday", "Sunday"], "answer": 0},
            {"prompt": "What does Leo help sell to the customers?",
             "options": ["Sweet corn", "Red tomatoes", "Long cucumbers"], "answer": 0},
            {"prompt": "What do Mum and Leo share after shopping?",
             "options": ["A bowl of noodle soup", "A plate of rice", "A cup of tea"], "answer": 0},
        ],
    },
    {
        "id": "r-stars", "itemId": "translate", "title": "Why Do Stars Twinkle?",
        "passage": "At night, stars seem to dance and twinkle. But stars do not really move. Their light travels a long way through the air to reach our eyes. The air above us keeps moving, so the light bends a little here and there. That is why stars look like they are blinking. The Moon does not twinkle because it only reflects the Sun's light.",
        "translation": "夜里星星似乎在舞动闪烁，但星星其实并没有动。星光穿过空气，走很远的路才到达我们的眼睛。我们头顶的空气一直在流动，光一会儿往这边弯、一会儿往那边弯，所以星星看起来在一闪一闪。月亮不会闪烁，因为它只是反射太阳的光。",
        "words": [
            {"en": "twinkle", "zh": "闪烁"},
            {"en": "light", "zh": "光"},
            {"en": "reflect", "zh": "反射"},
            {"en": "blink", "zh": "眨眼"},
        ],
        "questions": [
            {"prompt": "Do stars really move when they twinkle?",
             "options": ["No, they do not really move", "Yes, they dance in the sky", "Yes, they fly very fast"], "answer": 0},
            {"prompt": "Why do stars look like they are blinking?",
             "options": ["Moving air bends the light", "Stars are too far and too small", "The Moon blocks their light"], "answer": 0},
            {"prompt": "「reflect」的意思是？",
             "options": ["反射", "吸收", "消失"], "answer": 0},
        ],
    },
    {
        "id": "r-cake", "itemId": "heal", "title": "Grandma's Birthday Cake",
        "passage": "Today is Grandma's birthday. Amy and her brother bake a cake in the kitchen. They mix flour, eggs, and sugar, then wait for the oven. While the cake bakes, they draw a card with flowers and write \"Happy Birthday\" in big letters. Grandma blows out seven candles and smiles. The cake tastes sweet, but love tastes sweeter.",
        "translation": "今天是奶奶的生日。艾米和哥哥在厨房烤蛋糕。他们把面粉、鸡蛋和糖拌好，放进烤箱。烤蛋糕的时候，他们画了一张带花的卡片，用大字写上\"生日快乐\"。奶奶吹灭七根蜡烛，笑了。蛋糕甜甜的，但爱更甜。",
        "words": [
            {"en": "bake", "zh": "烘焙"},
            {"en": "flour", "zh": "面粉"},
            {"en": "candle", "zh": "蜡烛"},
            {"en": "oven", "zh": "烤箱"},
        ],
        "questions": [
            {"prompt": "Whose birthday is it today?",
             "options": ["Grandma's", "Amy's", "Mum's"], "answer": 0},
            {"prompt": "What do Amy and her brother draw while the cake bakes?",
             "options": ["A card with flowers", "A map of the kitchen", "A picture of the oven"], "answer": 0},
            {"prompt": "How many candles does Grandma blow out?",
             "options": ["Seven", "Five", "Three"], "answer": 0},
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
    if any(r["id"] in {x["id"] for x in NEW_READINGS} for r in data):
        print("已扩容过，跳过")
        return 0
    problems = self_check(data, NEW_READINGS)
    if problems:
        print(f"自检失败 {len(problems)} 项：")
        for p in problems:
            print("  ", p)
        return 1
    data.extend(NEW_READINGS)
    RFILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"扩容完成：共 {len(data)} 篇（新增 {len(NEW_READINGS)} 篇）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
