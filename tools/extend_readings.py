#!/usr/bin/env python3
"""把阅读理解从 5 篇扩到 10 篇，保持每篇对应一个道具、3 道题。"""
import json

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
RFILE = f"{ROOT}/src/core/readings.json"

r = json.load(open(RFILE, encoding="utf-8"))

NEW = [
    {
        "id": "r-hint2",
        "itemId": "hint",
        "title": "The Clever Fox and the Grapes",
        "passage": "A fox saw some grapes hanging high on a vine. He jumped again and again but could not reach them. Finally he walked away saying, 'Those grapes are sour anyway.' The rabbit who watched him smiled and thought, 'It is easy to despise what you cannot get.'",
        "translation": "一只狐狸看见藤上挂着葡萄。它一跳又一跳却够不着。最后它走开了，说：‘那些葡萄肯定是酸的。’旁边看着的兔子笑了，心想：‘得不到的东西，总爱说它不好。’",
        "words": [
            {"en": "vine", "zh": "藤蔓"},
            {"en": "reach", "zh": "够到"},
            {"en": "despise", "zh": "轻视，看不起"},
            {"en": "anyway", "zh": "无论如何"}
        ],
        "questions": [
            {"prompt": "Why did the fox say the grapes were sour?", "options": ["He tasted them.", "He could not reach them.", "The rabbit told him.", "He did not like fruit."], "answer": 1},
            {"prompt": "What did the rabbit think?", "options": ["The fox was smart.", "The grapes were sweet.", "It is easy to despise what you cannot get.", "The fox was hungry."], "answer": 2},
            {"prompt": "What is the moral of the story?", "options": ["Grapes are sour.", "Foxes cannot jump high.", "People often despise what they cannot have.", "Rabbits are smarter than foxes."], "answer": 2}
        ]
    },
    {
        "id": "r-shield2",
        "itemId": "shield",
        "title": "The Boy Who Cried Wolf",
        "passage": "A shepherd boy was bored. He shouted, 'Wolf! Wolf!' and the villagers ran to help. But there was no wolf. He laughed. The next day he did it again. Then a real wolf came. The boy cried, 'Wolf! Wolf!' but nobody came. The wolf ate all his sheep.",
        "translation": "一个牧羊男孩感到无聊。他大喊：‘狼来了！狼来了！’村民们跑来帮忙，却根本没有狼。他笑了。第二天他又骗了一次。后来真的来了一只狼。男孩拼命大喊：‘狼来了！狼来了！’但没人再来。狼把羊全吃了。",
        "words": [
            {"en": "shepherd", "zh": "牧羊人"},
            {"en": "villagers", "zh": "村民"},
            {"en": "lied", "zh": "撒谎"},
            {"en": "trust", "zh": "信任"}
        ],
        "questions": [
            {"prompt": "Why did the villagers stop believing the boy?", "options": ["He was too quiet.", "He lied twice before.", "The wolf was too fast.", "They did not like him."], "answer": 1},
            {"prompt": "What happened when the real wolf came?", "options": ["The villagers helped.", "The boy fought the wolf.", "Nobody came and the sheep were eaten.", "The wolf ran away."], "answer": 2},
            {"prompt": "What is the lesson?", "options": ["Wolves are dangerous.", "Don't shout too loud.", "If you lie, people will not trust you.", "Sheep are stupid."], "answer": 2}
        ]
    },
    {
        "id": "r-double2",
        "itemId": "double",
        "title": "The Ant and the Grasshopper",
        "passage": "All summer the ant worked hard, storing food for winter. The grasshopper sang and played. 'Why work so hard?' he asked. 'Winter is coming,' said the ant. When winter came, the grasshopper had no food. He begged the ant for help. The ant shared a little, but said, 'You should have worked in summer.'",
        "translation": "整个夏天蚂蚁辛苦劳作，为冬天储存食物。蚱蜢却在唱歌玩耍。‘干嘛这么累？’它问。‘冬天快到了，’蚂蚁说。冬天来了，蚱蜢没吃的。它求蚂蚁帮忙。蚂蚁分了一点，说：‘你夏天应该干活。’",
        "words": [
            {"en": "store", "zh": "储存"},
            {"en": "begged", "zh": "乞求"},
            {"en": "shared", "zh": "分享"},
            {"en": "summer", "zh": "夏天"}
        ],
        "questions": [
            {"prompt": "What did the ant do all summer?", "options": ["Sang songs.", "Played games.", "Stored food for winter.", "Slept."], "answer": 2},
            {"prompt": "What did the grasshopper do in winter?", "options": ["He had lots of food.", "He begged the ant for food.", "He worked hard.", "He flew south."], "answer": 1},
            {"prompt": "What did the ant say to the grasshopper?", "options": ["You are lazy.", "You should have worked in summer.", "I have no food.", "Go away."], "answer": 1}
        ]
    },
    {
        "id": "r-translate2",
        "itemId": "translate",
        "title": "The Tortoise and the Hare",
        "passage": "A hare laughed at a tortoise for being slow. They decided to race. The hare ran fast and soon was far ahead. He thought, 'I have time to rest.' He fell asleep. The tortoise kept walking slowly but steadily. When the hare woke up, the tortoise was at the finish line.",
        "translation": "一只兔子嘲笑乌龟跑得慢。它们决定赛跑。兔子跑得很快，很快就遥遥领先。它想：‘我有时间休息。’然后睡着了。乌龟慢但稳地走着。当兔子醒来，乌龟已经在终点了。",
        "words": [
            {"en": "race", "zh": "赛跑"},
            {"en": "ahead", "zh": "在前面"},
            {"en": "steadily", "zh": "稳步地"},
            {"en": "finish line", "zh": "终点线"}
        ],
        "questions": [
            {"prompt": "Why did the hare stop to rest?", "options": ["He was tired.", "He thought he had time.", "He hurt his leg.", "He wanted to eat."], "answer": 1},
            {"prompt": "How did the tortoise win?", "options": ["He ran faster.", "The hare helped him.", "He kept walking steadily.", "The hare got lost."], "answer": 2},
            {"prompt": "What is the moral?", "options": ["Fast always wins.", "Slow and steady wins the race.", "Don't race turtles.", "Sleeping is good."], "answer": 1}
        ]
    },
    {
        "id": "r-heal2",
        "itemId": "heal",
        "title": "The Lion and the Mouse",
        "passage": "A lion caught a mouse. The mouse begged, 'Let me go! One day I will help you.' The lion laughed and let it go. Days later, the lion was caught in a hunter's net. He roared. The mouse heard and gnawed the ropes until the lion was free. 'You laughed at me,' said the mouse, 'but even a small friend can help.'",
        "translation": "狮子抓住了一只老鼠。老鼠求饶：‘放了我吧！有一天我会帮你的。’狮子笑了，放了它。几天后，狮子落入猎人的网。它咆哮。老鼠听到了，咬断绳子救出狮子。老鼠说：‘你笑我，但小朋友也能帮大忙。’",
        "words": [
            {"en": "begged", "zh": "乞求"},
            {"en": "net", "zh": "网"},
            {"en": "gnawed", "zh": "啃咬"},
            {"en": "free", "zh": "自由"}
        ],
        "questions": [
            {"prompt": "Why did the lion let the mouse go?", "options": ["He was not hungry.", "The mouse promised to help.", "The mouse bit him.", "He was afraid."], "answer": 1},
            {"prompt": "How did the mouse help the lion?", "options": ["It called other mice.", "It gnawed the ropes of the net.", "It distracted the hunter.", "It found a key."], "answer": 1},
            {"prompt": "What is the lesson?", "options": ["Lions are king.", "Mice are smart.", "Even small friends can be helpful.", "Don't catch mice."], "answer": 2}
        ]
    }
]

# 合并
for item in NEW:
    # 避免重复
    if not any(existing["id"] == item["id"] for existing in r):
        r.append(item)

import json as _json
with open(RFILE, "w", encoding="utf-8") as f:
    _json.dump(r, f, ensure_ascii=False, indent=2)

print(f"阅读篇数: {len(r)}")
for x in r:
    print(f"  {x['id']}: {x['title'][:50]}")