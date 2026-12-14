"""把阅读短文从 10 篇扩到 20 篇（动物 / 职业 / 节日 / 简单科学 / 家庭）。

硬性约束（写完由 src/core/readings.test.ts 常驻校验）：
1. id 唯一、itemId 必须是 data.ts 里的五件道具之一（保证商店来源与解锁联动不断）；
2. 每题 options ≥2 且互不重复，answer 是合法索引；
3. 短文用词控制在小学难度（约 70–90 词），并附中文翻译与 4 个生词；
4. 不出现「同一 prompt + 同一选项集」的重复题面。

幂等：已存在的 id 直接跳过，可重复运行。
"""
import json
from pathlib import Path

READINGS = Path(__file__).resolve().parent.parent / "src" / "core" / "readings.json"

NEW = [
    {
        "id": "r-owl",
        "itemId": "hint",
        "title": "The Owl Who Asked Questions",
        "passage": "Barnaby is a small owl. Every night he asks a question. 'Why is the sky dark? Where does the river go?' The other animals sleep, but Barnaby listens and writes the answers in his book. One day a young fox reads the book and says, 'Asking questions is the best way to learn.' Barnaby smiles and asks one more question.",
        "translation": "巴纳比是一只小猫头鹰。每天晚上他都要问一个问题：‘为什么天是黑的？河流流向哪里？’别的动物都在睡觉，可巴纳比认真听，并把答案写进自己的本子。一天，一只小狐狸读了他的本子，说：‘提问是最好的学习方法。’巴纳比笑了，又问了一个问题。",
        "words": [
            {"en": "owl", "zh": "猫头鹰"},
            {"en": "night", "zh": "夜晚"},
            {"en": "listen", "zh": "倾听"},
            {"en": "learn", "zh": "学习"}
        ],
        "questions": [
            {"prompt": "What does Barnaby do every night?", "options": ["He sleeps", "He asks a question", "He flies south", "He eats fish"], "answer": 1},
            {"prompt": "Who reads Barnaby's book?", "options": ["A young fox", "A big bear", "A sleepy cat", "A rabbit"], "answer": 0},
            {"prompt": "What did the fox learn from the book?", "options": ["Owls can fly far", "Books are heavy", "Asking questions helps us learn", "Night is dangerous"], "answer": 2}
        ]
    },
    {
        "id": "r-shopday",
        "itemId": "shield",
        "title": "Mr Bear's Big Day",
        "passage": "Mr Bear works in a small shop. In the morning he carries heavy boxes. At noon he helps a customer find the right size. In the evening he counts the money and cleans the floor. He is tired, but he smiles because everything is in its place. 'A tidy shop is a happy shop,' he says.",
        "translation": "熊先生经营一家小店。早上他搬沉重的箱子；中午他帮顾客找到合适的尺码；晚上他数钱、打扫地板。他很累，但他在笑，因为每样东西都在它该在的位置。‘整洁的店就是快乐的店。’他说。",
        "words": [
            {"en": "shop", "zh": "商店"},
            {"en": "customer", "zh": "顾客"},
            {"en": "counts", "zh": "数，清点"},
            {"en": "tidy", "zh": "整齐的"}
        ],
        "questions": [
            {"prompt": "Where does Mr Bear work?", "options": ["In a school", "In a small shop", "On a farm", "In a kitchen"], "answer": 1},
            {"prompt": "What does he do at noon?", "options": ["He sleeps", "He counts the money", "He helps a customer", "He cleans the floor"], "answer": 2},
            {"prompt": "Why does Mr Bear smile?", "options": ["The shop is tidy", "It is raining", "He found a coin", "The boxes are empty"], "answer": 0}
        ]
    },
    {
        "id": "r-card",
        "itemId": "double",
        "title": "The Spring Festival Card",
        "passage": "Before the Spring Festival, Lan draws a card for her grandfather. She paints red lanterns and a golden horse. 'What should I write?' she asks. Her brother says, 'Write what you wish for him.' Lan writes: 'May you be healthy and happy every day.' Grandfather reads the card twice and puts it on his desk.",
        "translation": "春节之前，兰给爷爷画了一张卡片。她画了红灯笼和一匹金色的马。‘我该写什么？’她问。哥哥说：‘写下你对他的祝愿。’兰写道：‘愿你每天都健康、快乐。’爷爷把卡片读了两遍，然后放在自己的书桌上。",
        "words": [
            {"en": "festival", "zh": "节日"},
            {"en": "lanterns", "zh": "灯笼"},
            {"en": "wish", "zh": "祝愿"},
            {"en": "healthy", "zh": "健康的"}
        ],
        "questions": [
            {"prompt": "Who is the card for?", "options": ["Her teacher", "Her grandfather", "Her brother", "Her neighbour"], "answer": 1},
            {"prompt": "What does Lan paint on the card?", "options": ["Red lanterns and a golden horse", "Blue boats", "Green trees", "A yellow house"], "answer": 0},
            {"prompt": "What does Lan write on the card?", "options": ["'Come to my school'", "'I am sorry'", "'May you be healthy and happy every day'", "'See you tomorrow'"], "answer": 2}
        ]
    },
    {
        "id": "r-rain",
        "itemId": "translate",
        "title": "Where Does Rain Come From?",
        "passage": "Sunlight warms the sea. Tiny water rises into the sky, and you cannot see it. High up, the air is cold, so the water becomes little drops. Many drops make a cloud. When the cloud is full, the drops fall together. That is rain. The same water has visited the sky many, many times.",
        "translation": "阳光把海面晒暖。极小的水升上天空，你看不见它们。在高处空气很冷，水就变成小水滴。许多水滴聚成一朵云。云装满了，水滴就一起落下来，这就是雨。同样的水已经去过天空很多次、很多次了。",
        "words": [
            {"en": "sunlight", "zh": "阳光"},
            {"en": "rises", "zh": "上升"},
            {"en": "drops", "zh": "水滴"},
            {"en": "cloud", "zh": "云"}
        ],
        "questions": [
            {"prompt": "What warms the sea?", "options": ["The wind", "Sunlight", "The moon", "The sand"], "answer": 1},
            {"prompt": "Why do tiny drops form high up in the sky?", "options": ["The air is cold there", "The sea is deep", "Birds bring them", "It is night"], "answer": 0},
            {"prompt": "When does it rain?", "options": ["When the sun sets", "When the wind stops", "When the cloud is full", "When the sea is cold"], "answer": 2}
        ]
    },
    {
        "id": "r-hands",
        "itemId": "heal",
        "title": "Grandma's Hands",
        "passage": "Grandma's hands are quick. She peels an orange in one long strip. She ties a shoe lace without looking. When Tim hurts his knee, Grandma puts a cool cloth on it and sings a quiet song. The pain goes away. 'How do your hands know what to do?' Tim asks. Grandma says, 'They have practised for sixty years.'",
        "translation": "奶奶的手很麻利。她能把一个橘子剥成一整条不断。她不用看也能系好鞋带。蒂姆磕疼膝盖时，奶奶给他敷上一块凉布，还轻轻唱歌，疼痛就消失了。‘你的手怎么知道该做什么？’蒂姆问。奶奶说：‘它们已经练了六十年啦。’",
        "words": [
            {"en": "peels", "zh": "剥皮"},
            {"en": "lace", "zh": "鞋带"},
            {"en": "pain", "zh": "疼痛"},
            {"en": "practised", "zh": "练习过"}
        ],
        "questions": [
            {"prompt": "What can Grandma do very quickly?", "options": ["Run fast", "Peel an orange in one long strip", "Read a long book", "Drive a car"], "answer": 1},
            {"prompt": "What does Grandma do when Tim hurts his knee?", "options": ["She gives him milk", "She sings loudly", "She puts a cool cloth on it", "She takes him shopping"], "answer": 2},
            {"prompt": "Why are Grandma's hands so good?", "options": ["They have practised for sixty years", "She is a doctor", "She never rests", "She is very strong"], "answer": 0}
        ]
    },
    {
        "id": "r-moon",
        "itemId": "hint",
        "title": "The Cat Who Watched the Moon",
        "passage": "Nina the cat sits on the fence every evening. She watches the moon rise over the fields. One night the moon is round and bright. The next night it is thin, like a banana. 'Where did the rest go?' Nina thinks. Her friend the owl says, 'Nothing is gone. You only see the part that the sun lights up.'",
        "translation": "猫咪尼娜每天晚上坐在篱笆上，看月亮从田野上升起来。一天晚上月亮又圆又亮；第二天晚上它变得很细，像一根香蕉。‘其余的部分跑哪儿去了？’尼娜想着。她的朋友猫头鹰说：‘什么都没有丢。你只是看见了被太阳照亮的那一部分。’",
        "words": [
            {"en": "fence", "zh": "篱笆"},
            {"en": "rise", "zh": "升起"},
            {"en": "thin", "zh": "细的，薄的"},
            {"en": "rest", "zh": "其余部分"}
        ],
        "questions": [
            {"prompt": "Where does Nina sit every evening?", "options": ["On the fence", "In a basket", "Under a tree", "On the roof"], "answer": 0},
            {"prompt": "What does the thin moon look like?", "options": ["A plate", "A stone", "An egg", "A banana"], "answer": 3},
            {"prompt": "What does the owl say?", "options": ["The moon is hiding", "The moon is broken", "You only see the part the sun lights up", "Nina is dreaming"], "answer": 2}
        ]
    },
    {
        "id": "r-baker",
        "itemId": "shield",
        "title": "The Little Baker",
        "passage": "Ana bakes bread with her uncle. First she mixes flour and water. Then she waits, because the dough needs to grow. While they wait, she shapes twelve small rolls. The oven is hot, so her uncle handles it. When the rolls are golden, Ana sells one to every child on the street. 'Good bread takes time,' her uncle says.",
        "translation": "安娜和叔叔一起烤面包。她先把面粉和水拌在一起，然后等待，因为面团需要发起来。等的时候她搓出十二个小圆面包。烤箱很烫，所以由叔叔来操作。面包烤成金黄色后，安娜给街上每个孩子卖一个。‘好面包需要时间。’叔叔说。",
        "words": [
            {"en": "flour", "zh": "面粉"},
            {"en": "dough", "zh": "面团"},
            {"en": "oven", "zh": "烤箱"},
            {"en": "golden", "zh": "金黄的"}
        ],
        "questions": [
            {"prompt": "What does Ana mix first?", "options": ["Flour and water", "Milk and sugar", "Eggs and rice", "Salt and honey"], "answer": 0},
            {"prompt": "Why does Ana wait after mixing?", "options": ["The oven is cooling", "The dough needs to grow", "Her uncle is eating", "She is tired"], "answer": 1},
            {"prompt": "What does Ana do with the rolls?", "options": ["She keeps them all", "She gives them to a dog", "She feeds the birds", "She sells one to every child"], "answer": 3}
        ]
    },
    {
        "id": "r-mooncake",
        "itemId": "double",
        "title": "The Moon Cake Box",
        "passage": "It is Mid-Autumn night. Cong opens a box of moon cakes. There are four inside: one with beans, one with egg, and two with nuts. Cong's favourite is the one with egg. His sister takes the smallest cake without asking. Cong is angry, but their mother says nothing. Then Cong gives the egg cake to his sister and keeps the bean cake. His mother smiles.",
        "translation": "中秋夜，聪打开一盒月饼。盒里有四个：一个豆沙的、一个蛋黄的、两个果仁的。聪最喜欢蛋黄的那块。妹妹没问就拿走了最小的一块。聪很生气，但妈妈什么也没说。后来聪把蛋黄月饼让给妹妹，自己留下豆沙的。妈妈笑了。",
        "words": [
            {"en": "inside", "zh": "里面"},
            {"en": "nuts", "zh": "坚果"},
            {"en": "favourite", "zh": "最喜欢的"},
            {"en": "angry", "zh": "生气的"}
        ],
        "questions": [
            {"prompt": "How many moon cakes are in the box?", "options": ["Three", "Four", "Five", "Six"], "answer": 1},
            {"prompt": "Which cake does Cong like best?", "options": ["The one with beans", "The two with nuts", "The one with egg", "The smallest one"], "answer": 2},
            {"prompt": "What does Cong do at the end?", "options": ["He eats all the cakes", "He throws the box away", "He gets angry again", "He gives the egg cake to his sister"], "answer": 3}
        ]
    },
    {
        "id": "r-shiver",
        "itemId": "translate",
        "title": "Why Do We Shiver?",
        "passage": "When you are cold, your body works harder. First your skin closes to keep heat inside. Then your small muscles start to move very fast. Moving muscles make heat, so you become warmer. Shivering is not a mistake. It is your body's way of keeping you safe. If you shiver for a long time, go somewhere warm and tell an adult.",
        "translation": "当你冷的时候，身体会更努力地工作。先是皮肤收紧，把热量关在里面；然后你的小肌肉开始飞快地动。肌肉一动就产生热量，于是你变暖一点。发抖不是出错，而是身体保护自己的办法。如果你抖了很久，就去暖和的地方，并告诉大人。",
        "words": [
            {"en": "skin", "zh": "皮肤"},
            {"en": "heat", "zh": "热量"},
            {"en": "muscles", "zh": "肌肉"},
            {"en": "shiver", "zh": "发抖"}
        ],
        "questions": [
            {"prompt": "What does your skin do when you are cold?", "options": ["It opens", "It closes to keep heat inside", "It turns red", "It stops working"], "answer": 1},
            {"prompt": "Why do muscles move fast when you are cold?", "options": ["To make heat", "To make you tired", "To burn food", "To wake you up"], "answer": 0},
            {"prompt": "What is shivering?", "options": ["A mistake", "A kind of game", "Your body's way of keeping you safe", "A sign of anger"], "answer": 2}
        ]
    },
    {
        "id": "r-toolbox",
        "itemId": "heal",
        "title": "A Day with Dad's Toolbox",
        "passage": "Sam's chair leg is loose. Dad brings his toolbox and takes out a screwdriver. 'Hold this straight,' Dad says. Sam holds the chair while Dad turns the screw three times. The chair is steady now. Next they fix a bike bell and a small lamp. Sam learns two new words: screw and tight. At dinner he tells Mum, 'We made three things work today.'",
        "translation": "山姆的椅子腿松了。爸爸拿来工具箱，取出一把螺丝刀。‘扶直它。’爸爸说。山姆扶着椅子，爸爸把螺丝拧了三圈，椅子就稳了。接着他们又修好一个自行车铃和一盏小灯。山姆学到两个新词：screw（螺丝）和 tight（紧）。晚饭时他告诉妈妈：‘今天我们让三样东西又能用了。’",
        "words": [
            {"en": "loose", "zh": "松动的"},
            {"en": "screwdriver", "zh": "螺丝刀"},
            {"en": "steady", "zh": "稳的"},
            {"en": "tight", "zh": "紧的"}
        ],
        "questions": [
            {"prompt": "What is wrong with Sam's chair?", "options": ["Its leg is loose", "It is too heavy", "One leg is missing", "It is dirty"], "answer": 0},
            {"prompt": "Which tool does Dad use?", "options": ["A hammer", "A saw", "A screwdriver", "A ruler"], "answer": 2},
            {"prompt": "How many things do they fix today?", "options": ["Two", "Three", "Four", "One"], "answer": 1}
        ]
    }
]


def main() -> None:
    data = json.loads(READINGS.read_text(encoding="utf-8"))
    existing = {item["id"] for item in data}
    added = [item for item in NEW if item["id"] not in existing]
    data.extend(added)

    # 可见题面去重（同一 prompt + 同一选项集视为重复）
    seen, dup = set(), []
    for item in data:
        for q in item["questions"]:
            key = (q["prompt"], tuple(q["options"]))
            if key in seen:
                dup.append(f'{item["id"]}: {q["prompt"]}')
            seen.add(key)
    if dup:
        raise SystemExit("存在重复题面，请先修数据：\n" + "\n".join(dup))

    READINGS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    positions: dict[int, int] = {}
    for item in data:
        for q in item["questions"]:
            positions[q["answer"]] = positions.get(q["answer"], 0) + 1
    total = sum(positions.values())
    print(f"新增 {len(added)} 篇 / 共 {len(data)} 篇 / 共 {total} 道题")
    print("答案位置分布：", {k: f"{v * 100 // total}%" for k, v in sorted(positions.items())})


if __name__ == "__main__":
    main()
