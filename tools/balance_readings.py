"""把阅读题的选项顺序轮换，使正确答案的位置均匀分布。

轮换安全：选项之间没有语义顺序（"哪个对"与排列无关），只把 options 循环左移、
answer 同步换算，题面与正确答案的内容都不变。

分配策略（按可用位贪心）：先处理选项数少的题（可去的位置少），每题分配到
「目前计数最小的可用位置」（0..n-1），再旋转到该位置。这样 3 选项题与 4 选项题
混在一起时，4 选项题会自动补满第 4 位，整体分布最均匀。
幂等：分配只取决于选项数与处理顺序，与当前 answer 无关；重跑时已在目标位的题
旋转步数为 0，结果稳定。
"""
import json
from collections import Counter
from pathlib import Path

READINGS = Path(__file__).resolve().parent.parent / "src" / "core" / "readings.json"


def main() -> None:
    data = json.loads(READINGS.read_text(encoding="utf-8"))

    # 分配目标位：选项少的先排，每题去计数最小的可用位
    order = sorted(
        ((i, j) for i, item in enumerate(data) for j, q in enumerate(item["questions"])),
        key=lambda pos: len(data[pos[0]]["questions"][pos[1]]["options"]),
    )
    counts = Counter()
    targets = {}
    for i, j in order:
        n = len(data[i]["questions"][j]["options"])
        target = min(range(n), key=lambda p: (counts[p], p))
        counts[target] += 1
        targets[(i, j)] = target

    moved = 0
    for (i, j), target in targets.items():
        q = data[i]["questions"][j]
        n = len(q["options"])
        k = (q["answer"] - target) % n
        if k:
            q["options"] = q["options"][k:] + q["options"][:k]
            q["answer"] = target
            moved += 1

    c = Counter()
    for item in data:
        for q in item["questions"]:
            c[q["answer"]] += 1
    total = sum(c.values())
    READINGS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"轮换 {moved} 题 / 共 {total} 题")
    print("答案位置分布：", {k: f"{v * 100 / total:.0f}%" for k, v in sorted(c.items())})
    print("最高位占比：", f"{max(c.values()) * 100 / total:.1f}%")


if __name__ == "__main__":
    main()
