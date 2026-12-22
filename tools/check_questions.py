#!/usr/bin/env python3
"""题库 + 阅读数据质量门禁（进 CI）。

检查项：
1. 题目 id 全局唯一；
2. 每类题型答案位置均衡（最高占比 <= 30%，理论均衡 25%）；
3. 同一题型内题干不重复；同一题干下选项集合不重复；
4. 每题 answer 是合法索引、选项 >= 2 且互不重复；
5. 听力题（type=audio）必须有 audio 字段且文件存在；
6. 阅读判断题：每篇 <= 1 道、答案位 40/40。

退出码 0 = 通过；1 = 存在违规（打印明细，CI 直接红）。
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "core"
AUDIO_DIR = ROOT / "public" / "audios"

errors: list[str] = []
warnings: list[str] = []

bank = json.loads((SRC / "questions.json").read_text(encoding="utf-8"))

# 1) id 全局唯一
ids: Counter[str] = Counter()
for type_name, questions in bank.items():
    for question in questions:
        ids[question["id"]] += 1
dup_ids = [i for i, c in ids.items() if c > 1]
if dup_ids:
    errors.append(f"重复题目 id: {dup_ids[:10]}")

# 2) 答案位置均衡 + 4) 结构合法 + 同题干且同选项集查重
for type_name, questions in bank.items():
    positions: Counter[int] = Counter()
    prompt_option_sets: Counter[tuple[str, tuple[str, ...]]] = Counter()
    for question in questions:
        opts = question["options"]
        if len(opts) < 2:
            errors.append(f"{question['id']}: 选项少于 2 个")
        if len(set(opts)) != len(opts):
            errors.append(f"{question['id']}: 选项重复")
        if not 0 <= question["answer"] < len(opts):
            errors.append(f"{question['id']}: answer 越界")
        positions[question["answer"]] += 1
        # 模板题（同题干不同选项）合法；只有题干+选项集完全一致才算重复
        prompt_option_sets[(question["prompt"], tuple(sorted(opts)))] += 1
    total = sum(positions.values())
    if total >= 40:  # 大题库才查均衡，小池子波动属正常
        worst = max(positions.values()) / total
        if worst > 0.30:
            errors.append(f"{type_name}: 答案位置失衡，最高占比 {worst:.1%}（分布 {dict(positions)}）")
    dup = [k for k, c in prompt_option_sets.items() if c > 1]
    if dup:
        errors.append(f"{type_name}: 题干+选项集完全重复 {len(dup)} 组，如 {dup[0][0][:30]!r}")

# 5) 听力题音频文件存在
#    注意：public/audios/ 不进仓库（素材由脚本重建），CI checkout 后目录为空，
#    此时只校验 audio 字段存在，跳过文件存在性检查（本机开发时仍全量校验）。
audio_dir_ready = AUDIO_DIR.is_dir() and any(AUDIO_DIR.iterdir())
if not audio_dir_ready:
    warnings.append("public/audios/ 不存在或为空（CI 环境），跳过音频文件存在性检查")
for type_name, questions in bank.items():
    for question in questions:
        if question.get("type") == "audio":
            audio = question.get("audio", "")
            if not audio:
                errors.append(f"{question['id']}: 听力题缺 audio 字段")
            elif audio_dir_ready and not (AUDIO_DIR / audio.split("/")[-1]).exists():
                errors.append(f"{question['id']}: 音频文件不存在 {audio}")

# 6) 阅读判断题约束
readings = json.loads((SRC / "readings.json").read_text(encoding="utf-8"))
tf_true = 0
tf_false = 0
for article in readings:
    tf = [q for q in article["questions"] if q.get("tf")]
    if len(tf) > 1:
        errors.append(f"阅读 {article['id']}: 判断题 {len(tf)} 道（应为 1）")
    for question in tf:
        if question["options"][question["answer"]] == "True":
            tf_true += 1
        else:
            tf_false += 1
if tf_true != 40 or tf_false != 40:
    errors.append(f"判断题答案位不均衡 True={tf_true} False={tf_false}（应为 40/40）")

total_q = sum(len(questions) for questions in bank.values())
total_tf = sum(len(a["questions"]) for a in readings)
print(f"题库 {len(bank)} 类 {total_q} 题；阅读 {len(readings)} 篇 {total_tf} 题（含判断 {tf_true + tf_false}）")
for warning in warnings:
    print(f"WARN: {warning}")
if errors:
    print(f"\n共 {len(errors)} 处违规：")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)
print("题库质检：全部通过")
