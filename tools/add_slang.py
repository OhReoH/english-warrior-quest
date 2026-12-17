#!/usr/bin/env python3
"""新增「英语俚语」题型（100 道）并入 questions.json。

题干给英语俚语原文（带简短语境），四个选项都是中文意思，答案位置按 i%4 轮换，
使全库答案位置分布继续保持均匀。干扰项取自同批其它俚语的中文解释，
保证「看起来都对」而不是明显荒谬。

用法：
  python3 tools/add_slang.py            # 追加并写回（自动校验 + 备份）
  python3 tools/add_slang.py --revert   # 恢复上一次备份
"""
from __future__ import annotations

import argparse
import json
import shutil
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QFILE = ROOT / "src" / "core" / "questions.json"
BACKUP_DIR = ROOT / "backups"

# (俚语原文, 中文意思, 一句话提示) —— 中文意思必须全局唯一
SLANG: list[tuple[str, str, str]] = [
    ("It's raining cats and dogs.", "雨下得非常大", "字面是猫和狗，其实说的是天气"),
    ("It's a piece of cake.", "这件事很容易", "蛋糕一小块，事情轻松"),
    ("Break a leg!", "祝你好运", "演出前常说，不是真的让你摔"),
    ("I hit the sack.", "我要去睡觉了", "sack 指睡袋／床"),
    ("He has cold feet.", "他吓得不敢做了", "脚变冷，胆子没了"),
    ("I'm feeling under the weather.", "我身体不舒服", "待在天气下面＝状态不佳"),
    ("It's a blessing in disguise.", "坏事其实是好事", "好运 disguise 伪装成坏事"),
    ("Once in a blue moon.", "极少发生", "蓝月亮非常罕见"),
    ("It costs an arm and a leg.", "这东西非常贵", "要赔上胳膊和腿"),
    ("Let the cat out of the bag.", "不小心说出秘密", "把袋子里的猫放出来"),
    ("Add insult to injury.", "雪上加霜", "受伤之后又被侮辱"),
    ("After all is said and done.", "归根到底", "话说完、事做完之后"),
    ("Long time no see.", "好久不见", "老朋友见面时打招呼"),
    ("A single parent must do double duty.", "一个人干两份活", "double duty 双重任务"),
    ("My mind went blank.", "我脑子一片空白", "blank 是空白的"),
    ("Let's call it a day.", "今天就到这里吧", "call it a day 收工"),
    ("I'm on my way.", "我马上就到", "在路上"),
    ("No pain, no gain.", "不付出就没有收获", "健身时常见的激励语"),
    ("It drives me crazy.", "让我抓狂", "drive crazy 把人逼疯"),
    ("She is the top banana.", "她是老大／最重要的人", "top banana 一把手"),
    ("He is a couch potato.", "他是个整天躺着看电视的人", "couch 沙发 + potato 土豆"),
    ("I got the sack.", "我被解雇了", "got the sack 卷铺盖走人"),
    ("That's a tough call.", "这个决定很难做", "tough call 难做的判断"),
    ("Wash your mouth out with soap!", "说脏话该受罚", "大人罚小孩清洗嘴"),
    ("Keep it on the down-low.", "低调保密，别到处说", "down-low 秘密状态"),
    ("I'm feeling blue.", "我心情低落", "blue 表示忧伤"),
    ("Time flies.", "时间过得真快", "flies 像飞一样"),
    ("Don't beat around the bush.", "别绕弯子，直说", "bush 灌木丛，绕着打不外露"),
    ("It's not my cup of tea.", "这不是我喜欢的东西", "cup of tea 喜好"),
    ("Spill the beans.", "把秘密说出来", "豆子洒出来＝秘密泄露"),
    ("Kill two birds with one stone.", "一举两得", "一块石头打死两只鸟"),
    ("Hang in there.", "坚持住，别放弃", "hang 挂住不掉"),
    ("It's a dark horse situation.", "意外获胜的对手", "dark horse 黑马"),
    ("Break the ice.", "破冰，让气氛不再尴尬", "初见时先说句话"),
    ("I'm all ears.", "我全神贯注地听", "两只耳朵都竖起来"),
    ("Pull my finger!", "别逗我了（我在开玩笑）", "经典恶作剧：拉手指"),
    ("It's a hot potato.", "棘手又麻烦的问题", "热土豆烫手不敢拿"),
    ("He is a night owl.", "他是夜猫子", "owl 猫头鹰，夜里活动"),
    ("She is an early bird.", "她起得很早", "early bird 早起鸟"),
    ("I'm burning the candle at both ends.", "我过度劳累，早晩都在拼命干", "蜡烛两头烧"),
    ("It's the last straw.", "这已经是我能忍耐的极限", "最后一根稻草"),
    ("You got it!", "没问题／你说对了", "爽快同意或确认"),
    ("That's a no-brainer.", "决定起来非常容易", "不用动脑"),
    ("Let's play it by ear.", "到时候见机行事", "by ear 临场决定"),
    ("I'll sleep on it.", "让我考虑一晚再答复", "睡一觉再决定"),
    ("He is buttering me up.", "他在拍我马屁", "butter 抹黄油讨好"),
    ("The ball is in your court.", "现在轮到你做决定了", "球在你这边的球场"),
    ("Nice guys finish last.", "老好人往往最后才成功", "常用来提醒别太软弱"),
    ("I have ants in my pants.", "我坐立不安", "裤子里有蚂蚁"),
    ("He is a wet blanket.", "他扫大家的兴", "湿毯子灭掉热闹"),
    ("Get the hang of it.", "掌握诀窍", "hang 是门道"),
    ("It's a far cry from...", "和……差得远", "far cry 差距很大"),
    ("A watched pot never boils.", "越盼的事情越感觉慢", "盯着看的锅不开"),
    ("I'll be there in a jiffy.", "我一会儿就到", "in a jiffy 极短时间"),
    ("Keep your chin up.", "振作起来，别灰心", "抬起下巴"),
    ("Let me sleep on the matter.", "让我再想想这件事", "同 sleep on it"),
    ("I'm on cloud nine.", "我开心极了", "云端第九层"),
    ("He made a big deal out of nothing.", "他为小事大做文章", "big deal 大事"),
    ("Face the music.", "硬着头皮承担后果", "face the music 面对音乐"),
    ("The cat is out of the bag.", "秘密已经传开了", "猫已经出袋，瞒不住了"),
    ("Don't count your chickens before they hatch.", "别高兴得太早", "小鸡还没出壳"),
    ("Every cloud has a silver lining.", "困境中总有希望", "每朵云都有银边"),
    ("I'm in the same boat.", "我的处境和你一样难", "同一条船上"),
    ("That's the best thing since sliced bread.", "那是非常棒的新发明", "极高的夸奖"),
    ("My jaw dropped.", "我惊讶得目瞪口呆", "下巴掉下来了"),
    ("I don't give a fig.", "我一点也不在乎", "fig 无花果，表示毫无价值"),
    ("She has stars in her eyes.", "她满怀憧憬", "眼里有星星"),
    ("It's apples and pears.", "完全是两回事，没有可比性", "苹果和梨不同类"),
    ("He is all thumbs.", "他笨手笨脚", "全是拇指没法做事"),
    ("Play it safe.", "稳妥行事，不冒险", "safe 安全"),
    ("I'm having second thoughts.", "我开始重新考虑", "second thoughts 再次想法"),
    ("Speak of the devil!", "说曹操曹操到", "刚提到他他就来了"),
    ("Take with a grain of salt.", "别全信，要有保留", "grain of salt 一小撮盐"),
    ("The ball is in your court now.", "该你出招了", "同 ball in your court"),
    ("I'm on a diet.", "我在节食", "diet 节食"),
    ("It's up to you.", "由你决定", "up to you 取决于你"),
    ("That's on the house!", "这顿免费，店家请客", "on the house 店里买单"),
    ("Let's grab a bite.", "我们随便吃点东西", "grab a bite 快餐式吃一点"),
    ("I'm starving!", "我快饿死了", "starving 极饿"),
    ("Keep an eye on the bags.", "帮忙看一下行李", "keep an eye 照看"),
    ("Cut me some slack.", "对我宽容一点", "slack 松弛的空间"),
    ("She is on the ball.", "她很机灵、办事很利索", "on the ball 反应快"),
    ("I got it wrong by a mile.", "我错得很离谱", "by a mile 差得远"),
    ("That's a close call.", "好险，差点就失败了", "close call 险胜"),
    ("It's my bad.", "是我的错", "口语道歉"),
    ("My bad — I'll fix it.", "我的失误，我来处理", "同 my bad，更负责的说法"),
    ("Let's hit the road.", "我们出发吧", "hit the road 上路"),
    ("Slow down, hold your horses.", "别急，耐心等一等", "hold your horses 拉住马"),
    ("He is just fuming.", "他气得快冒烟了", "fume 冒出怒气"),
    ("I'm not a big fan of horror films.", "我不太喜欢恐怖片", "not a big fan 不太喜欢"),
    ("That movie was a rip-off.", "那电影票价太坑了", "rip-off 坑钱"),
    ("She got a raw deal.", "她受到了不公平待遇", "raw deal 不公平"),
    ("It's a steal!", "这价格便宜得像白捡", "steal 偷，指超值"),
    ("Money talks.", "有钱就有话语权", "talks 会说话"),
    ("Keep it real.", "做真实的自己，别装", "keep real 真诚"),
    ("Chill out!", "冷静一点，放松", "chill 冷静"),
    ("I'm beat.", "我累坏了", "beat 被打败＝疲惫"),
    ("It's not rocket science.", "这事儿没那么难理解", "not rocket science 不是高深学问"),
    ("That's a game changer.", "那件事彻底改变了局面", "game changer 改变规则的事物"),
    ("Let's wing it.", "我们即兴来做，不作准备", "wing it 临场发挥"),
    ("He shot from the hip.", "他凭直觉脱口而出", "shot from the hip 不假思索"),
    ("I'm out of practice.", "我生疏了，手生了", "out of practice 生疏"),
    ("You're pulling my leg.", "你在开玩笑逗我", "pull my leg 逗人"),
    ("It's a white lie.", "这是无伤大雅的善意谎言", "white lie 白色谎言"),
    ("She has a sweet tooth.", "她特别爱吃甜食", "sweet tooth 甜牙"),
    ("He works around the clock.", "他日夜不停地工作", "around the clock 昼夜"),
]


def build() -> list[dict]:
    zh_list = [zh for _, zh, _ in SLANG]
    assert len(set(zh_list)) == len(zh_list), "中文意思有重复"
    questions = []
    for i, (slang, zh, note) in enumerate(SLANG):
        # 干扰项：同批其它俚语的中文解释，按固定偏移取三条
        offsets = (7, 23, 41)
        distractors = [zh_list[(i + o) % len(zh_list)] for o in offsets]
        assert len({zh, *distractors}) == 4, f"第 {i+1} 条选项重复: {zh} {distractors}"
        pos = i % 4
        options = [zh] + distractors
        options[0], options[pos] = options[pos], options[0]
        questions.append({
            "id": f"sl{1 + i:03d}",
            "prompt": f"{slang} 是什么意思？",
            "hint": note,
            "options": options,
            "answer": pos,
        })
    return questions


def validate(bank: dict) -> list[str]:
    problems: list[str] = []
    seen: set[tuple] = set()
    for key, items in bank.items():
        for q in items:
            tag = f"{key}/{q['id']}"
            opts = q.get("options")
            if not isinstance(opts, list) or len(opts) < 2:
                problems.append(f"{tag}: options 少于 2 个")
                continue
            if len(set(opts)) != len(opts):
                problems.append(f"{tag}: 选项重复 {opts}")
            if not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < len(opts):
                problems.append(f"{tag}: answer 越界 {q.get('answer')}")
                continue
            pk = (q["prompt"], tuple(sorted(opts)))
            if pk in seen:
                problems.append(f"{tag}: prompt+选项集合重复")
            seen.add(pk)
            if q.get("type") == "audio" and not q.get("audio", "").startswith("/audios/"):
                problems.append(f"{tag}: 音频题缺少 audio 路径")
    dist = Counter(q["answer"] for items in bank.values() for q in items)
    total = sum(dist.values())
    if max(dist.values()) / total >= 0.5:
        problems.append(f"答案位置过于集中：{dict(dist)}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--revert", action="store_true")
    args = ap.parse_args()

    if args.revert:
        marks = sorted(BACKUP_DIR.glob("questions-pre-slang-*.json"))
        if not marks:
            print("没有找到加俚语前的备份")
            return 1
        shutil.copyfile(marks[-1], QFILE)
        print(f"已恢复到 {marks[-1].name}")
        return 0

    bank = json.loads(QFILE.read_text(encoding="utf-8"))
    if "slang" in bank:
        print("题库里已有 slang 题型，跳过（如需重跑请先 --revert）")
        return 0
    before = sum(len(v) for v in bank.values())
    bank["slang"] = build()
    problems = validate(bank)
    if problems:
        print("校验失败，未写入：")
        for p in problems:
            print("  -", p)
        return 1
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copyfile(QFILE, BACKUP_DIR / f"questions-pre-slang-{stamp}.json")
    QFILE.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    after = {k: len(v) for k, v in bank.items()}
    print("俚语题已加入：")
    for k, n in after.items():
        print(f"  {k:16s} {n:4d}")
    print(f"总计 {before} → {sum(after.values())} 题；备份 questions-pre-slang-{stamp}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
