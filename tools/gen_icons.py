#!/usr/bin/env python3
"""儿童手绘风图标生成器 —— 生成 web/src/icons.ts。

风格规范与调参手册：见 tools/ICON_STYLE.md（七条规则、旋钮说明、
验证流程、硬校验清单、历史教训）。改风格前先读它。

为什么用脚本而不是手写路径：小朋友的「粗糙」是有规律的随机，手写 22 个图标很容易
又滑回规整的矢量味。脚本把观察到的儿童画法固化成几条规则，再对每个图标用
**固定种子**（种子 = 图标名）随机，所以结果可复现、可重跑。

模仿的规则（按对观感的影响排序）：
1. 不规整的构图：物件在格子里有大有小（±10%）、偏左偏右（±1.4）、整图歪 ±4°、
   竖边轻微错切。所有图标一样大、一样居中，正是「过于规整」的来源。
2. 形状本身不对称：屋顶顶点不在中线、门偏右、奖杯两只耳朵不一样大、
   柱子宽窄不一间距不等、滑杆三根长短不一。
3. 圆其实是六七个顶点、每段半径不同的多边形（孩子画不出真正的圆弧）。
4. 轮廓一笔到底、不闭合，收笔越过起点交叉（孩子停不住笔），续笔比主线淡。
5. 线条会抖但抖得「大折角」而非高频微颤：按概率在段中点折弯，顶点随机偏移。
6. 色块与墨线同源但压不住：同一份轮廓先涂色再描线，色块额外随机偏移并放大，
   所以颜色总是涂出界或留空隙。
7. 蜡笔没涂满：色块内部画 1–3 条斜向Scratch痕，比色块本身深一档。
8. 每条线粗细在基准 ±12% 浮动（笔压不均匀）。

用法：python3 tools/gen_icons.py            # 重新生成 icons.ts + /tmp/icon_gallery.html
      python3 tools/gen_icons.py --audit    # 打印每个图标的包围盒、笔画数、倾斜
      python3 tools/icons_ascii.py          # ASCII 光栅化，人工核对形状还认不认得出
"""
import math
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_TS = ROOT / "src" / "icons.ts"
GALLERY = pathlib.Path("/tmp/icon_gallery.html")

CX = CY = 16.0          # 32×32 网格中心
GRID = (-1.5, -1.5, 33.5, 33.5)   # 允许越界的手绘余量（minx, miny, maxx, maxy）
BASE_W = {"": 2.1, "bold": 2.6, "hair": 1.5}

# —— 粗糙度总旋钮：改这几个数就能整体调风格，不用逐个图标改 ——
AMP_SCALE = 0.62        # 顶点偏移幅度（孩子画不直，但不是高频手颤）
SUB_SCALE = 0.45        # 段中点折弯幅度
SUB_P = 0.55            # 折弯出现的概率：太高画成毛球，太低又回到工整
OVER_SCALE = 0.9        # 起笔/收笔出头长度
SCALE_RANGE = (0.88, 1.10)   # 整图大小
SHIFT_RANGE = 1.4       # 整图位置偏移
SKEW_RANGE = 0.075      # 轻微错切（竖边不垂直）
TILT_RANGE = 4.0        # 整图旋转
FILL_SHIFT = (0.9, 1.8)  # 色块相对墨线的额外偏移（保证涂出界）
GHOST_OPACITY = 0.34    # 越界续笔比主墨线淡（值写在 style.css 的 .ic-ghost）

# 蜡笔痕比色块深一档：米白用芥黄描痕，芥黄用赭黄
HATCH_OF = {"ochre": "ochre", "mustard": "ochre", "mint": "mint", "cream": "mustard"}

NAMES = [
    "profile", "shop", "home", "ranking", "settings", "book", "sword", "magnifier",
    "shield", "bolt", "potion", "bubble", "speaker", "vibrate", "clock", "cube",
    "trash", "chart", "back", "check", "lock", "star", "pen", "plus", "flame", "flag",
    # 成就徽章专属图案：每枚按命名单独构图，全部沿用儿童手绘规则
    "bg-stage5", "bg-stage10", "bg-answer100", "bg-answer500", "bg-combo10",
    "bg-read10", "bg-readAll", "bg-review10", "bg-streak7", "bg-days30",
    "bg-heroesAll", "bg-slang", "bg-perfect", "bg-combo20", "bg-correct500",
    "bg-read20", "bg-review50", "bg-streak14", "bg-dailySlam", "bg-challenge",
    "bg-vocab", "bg-streak30", "bg-perfectWeek", "bg-constAll",
]

ITEM_ICON = {
    "hint": "magnifier",
    "shield": "shield",
    "double": "bolt",
    "heal": "potion",
    "translate": "bubble",
}


# ---------------------------------------------------------------- 几何工具
def circle(cx, cy, r, n=8, a0=-0.3):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n),
             cy + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def egg(cx, cy, rx, ry, n=6, a0=-0.35,
        facs=(1.07, 0.92, 1.05, 0.89, 1.10, 0.95, 1.03)):
    """手绘的「圆」：每段半径不一样的多边形，而且只有 6–7 段。"""
    return [(cx + rx * facs[i % len(facs)] * math.cos(a0 + 2 * math.pi * i / n),
             cy + ry * facs[i % len(facs)] * math.sin(a0 + 2 * math.pi * i / n))
            for i in range(n)]


def rot(pts, deg, cx=CX, cy=CY):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca)
            for x, y in pts]


def centroid(pts):
    n = len(pts)
    return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)


def subdivide(pts, amp, rng, p=SUB_P):
    """按概率在段中点折弯 —— 孩子画直线时偶尔中间鼓一下，而不是每段都抖。"""
    out = []
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        out.append((x1, y1))
        if rng.random() > p:
            continue
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        off = rng.uniform(-amp, amp)
        out.append(((x1 + x2) / 2 + nx * off, (y1 + y2) / 2 + ny * off))
    out.append(pts[-1])
    return out


def jitter(pts, amp, rng):
    if amp <= 0:
        return list(pts)
    return [(x + rng.uniform(-amp, amp), y + rng.uniform(-amp, amp)) for x, y in pts]


def extend(pts, out_len, rng, amp):
    """起笔/收笔伸出形状外 —— 孩子收笔停不住。"""
    if out_len <= 0 or len(pts) < 2:
        return list(pts)
    x0, y0 = pts[0]
    x1, y1 = pts[1]
    length = math.hypot(x1 - x0, y1 - y0) or 1.0
    d = rng.uniform(out_len * 0.6, out_len * 1.4)
    start = (x0 - (x1 - x0) / length * d + rng.uniform(-amp * .4, amp * .4),
             y0 - (y1 - y0) / length * d + rng.uniform(-amp * .4, amp * .4))
    xn, yn = pts[-1]
    xm, ym = pts[-2]
    length = math.hypot(xn - xm, yn - ym) or 1.0
    d = rng.uniform(out_len * 0.6, out_len * 1.4)
    end = (xn + (xn - xm) / length * d + rng.uniform(-amp * .4, amp * .4),
           yn + (yn - ym) / length * d + rng.uniform(-amp * .4, amp * .4))
    return [start] + list(pts[1:-1]) + [end]


def hatch_strokes(poly, n, rng):
    """色块内部的蜡笔Scratch痕：在旋转坐标系里按扫描线取多段，再转回原坐标。"""
    if n <= 0 or len(poly) < 3:
        return []
    th = math.radians(rng.uniform(14, 42)) * (1 if rng.random() < .5 else -1)
    ca, sa = math.cos(th), math.sin(th)
    rp = [(x * ca + y * sa, -x * sa + y * ca) for x, y in poly]
    ys = [p[1] for p in rp]
    y0, y1 = min(ys) + 1.4, max(ys) - 1.4
    if y1 <= y0:
        return []
    segs = []
    steps = n * 3 + 4
    for i in range(steps):
        y = y0 + (y1 - y0) * i / (steps - 1)
        xsec = []
        m = len(rp)
        for j in range(m):
            ax, ay = rp[j]
            bx, by = rp[(j + 1) % m]
            if (ay <= y < by) or (by <= y < ay):
                t = (y - ay) / (by - ay)
                xsec.append(ax + (bx - ax) * t)
        xsec.sort()
        for k in range(0, len(xsec) - 1, 2):
            a, b = xsec[k], xsec[k + 1]
            if b - a >= 2.6:
                segs.append([(a, y), (b, y)])
    if not segs:
        return []
    if len(segs) > n:
        segs = [segs[i] for i in sorted(rng.sample(range(len(segs)), n))]
    out = []
    for (a, y), (b, _) in segs:
        ext = rng.uniform(0.3, 1.1)
        pts = [(a - ext, y), (b + ext, y)]
        pts = subdivide(pts, 0.6, rng, 0.7)
        pts = jitter(pts, 0.4, rng)
        out.append([(x * ca - y * sa, x * sa + y * ca) for x, y in pts])
    return out


def bbox(pts_list):
    xs = [p[0] for ps in pts_list for p in ps]
    ys = [p[1] for ps in pts_list for p in ps]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def in_grid(*pts_lists):
    box = bbox(list(pts_lists))
    if not box:
        return True
    return box[0] >= GRID[0] and box[1] >= GRID[1] and box[2] <= GRID[2] and box[3] <= GRID[3]


def d_of(pts, close=False):
    parts = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    parts += [f"L{x:.1f} {y:.1f}" for x, y in pts[1:]]
    if close:
        parts.append("Z")
    return "".join(parts)


def F(pts, color, amp=2.0, hatch=0, opacity=None):
    return dict(pts=pts, role="fill", color=color, amp=amp, hatch=hatch, fill_opacity=opacity)


def K(pts, amp=2.0, over=1.6, cls="", ghost=False):
    return dict(pts=pts, role="ink", amp=amp, over=over, cls=cls, ghost=ghost)


def pair(pts, color, amp=2.0, over=2.2, hatch=0, ghost=True):
    """同一份轮廓先涂色再描线：颜色大致跟着轮廓但压不住它（孩子涂色就是这样）。"""
    return [F(pts, color, amp=amp, hatch=hatch), K(pts, amp=amp, over=over, ghost=ghost)]


# ---------------------------------------------------------------- 基础形状
# 每个形状都是刻意不对称的：屋顶顶点偏左、门偏右、奖杯双耳不等大、柱子宽窄不一……
def BASE():
    B = {}

    # 用户信息：头偏左一点、肩线一高一低、眼睛不在同一高度、嘴是歪的
    shoulder = [(6.4, 26.4), (7.2, 22.2), (10.4, 19.6), (15.4, 19.2),
                (21.0, 20.2), (24.4, 23.0), (25.6, 26.8)]
    head = egg(15.5, 11.2, 5.9, 5.6, 6, a0=-0.2)
    B["profile"] = (
        pair(shoulder, "mint", amp=2.0, over=2.6, hatch=2)
        + pair(head, "mustard", amp=2.0, over=2.8, hatch=2)
        + [K([(13.2, 10.8), (13.5, 12.7)], cls="hair", amp=0.7),
           K([(18.2, 11.2), (17.8, 13.0)], cls="hair", amp=0.7),
           K([(13.4, 14.2), (15.0, 15.7), (17.6, 15.2), (18.6, 13.9)], amp=1.1, over=0)]
    )

    # 商店：袋身是歪的梯形，提手偏左且不对称，袋上的小标也是斜的
    bag = [(8.6, 13.4), (23.4, 13.8), (22.4, 26.4), (9.2, 25.8)]
    label = [(13.0, 17.4), (19.4, 18.0), (18.8, 23.4), (13.6, 22.8)]
    B["shop"] = (
        pair(bag, "ochre", amp=2.2, over=2.6, hatch=3)
        + [K([(11.4, 13.6), (11.0, 9.8), (13.8, 8.2), (17.8, 8.4), (20.0, 10.4),
              (19.8, 13.9)], amp=1.6, over=1.8),
           F(label, "cream", amp=1.5, hatch=1),
           K(label, cls="hair", amp=1.2, over=1.2)]
    )

    # 主页：屋顶尖不在中线（偏左）、左右坡度不一样、墙是歪四边形、门偏右
    wall = [(8.0, 15.4), (24.2, 15.0), (23.4, 26.4), (8.8, 26.0)]
    door = [(14.6, 26.2), (14.7, 21.2), (16.4, 20.6), (18.2, 20.9), (18.4, 26.4)]
    win = [(9.8, 17.4), (13.6, 17.2), (13.8, 21.2), (10.0, 21.4)]
    B["home"] = (
        [F(wall, "mustard", amp=2.0, hatch=3)]
        + [K([(4.4, 16.6), (9.8, 11.4), (15.4, 5.2), (21.8, 11.0), (27.6, 16.0)],
             amp=1.8, over=2.6),
           K([(8.0, 15.2), (8.4, 20.6), (8.8, 26.2), (16.0, 26.6), (23.6, 26.2),
              (24.4, 20.4), (24.2, 14.8)], amp=1.8, over=2.2, ghost=True),
           F(door, "mint", amp=1.6, hatch=1),
           K(door, cls="hair", amp=1.2),
           F(win, "cream", amp=1.3),
           K(win, cls="hair", amp=1.1, over=1.0)]
    )

    # 排行榜：奖杯杯身歪、两只耳朵一大一小、底座梯形不平
    cup = [(11.0, 7.2), (10.6, 12.6), (12.8, 16.2), (16.2, 16.6),
           (19.4, 15.6), (21.2, 12.0), (20.8, 7.4)]
    base = [(12.2, 21.4), (19.8, 21.0), (21.6, 24.6), (10.8, 24.2)]
    B["ranking"] = (
        [F(cup, "mustard", amp=1.9, hatch=2)]
        + [K([(10.2, 7.0), (16.2, 6.6), (21.8, 7.4)], cls="bold", amp=1.4, over=2.2),
           K(cup, amp=1.6, over=1.8, ghost=True),
           K([(11.0, 8.4), (7.6, 9.2), (7.8, 13.0), (11.6, 13.4)], amp=1.4, over=0),
           K([(21.0, 8.6), (23.8, 8.8), (24.0, 12.2), (20.6, 13.0)], amp=1.4, over=0),
           K([(16.2, 16.6), (15.8, 19.2), (16.0, 21.2)], amp=1.1, over=0),
           F(base, "ochre", amp=1.8, hatch=2),
           K(base, cls="hair", amp=1.4, over=1.4)]
    )

    # 设置：三根滑杆长短不一、间距不等；三个旋钮大小位置都不同
    knob1 = egg(11.0, 8.8, 3.7, 3.6, 6, a0=-0.1)
    knob2 = egg(20.4, 15.4, 3.3, 3.4, 6, a0=0.4)
    knob3 = egg(14.4, 23.0, 3.9, 3.7, 6, a0=-0.5)
    B["settings"] = (
        [K([(5.2, 8.8), (15.4, 8.4), (26.4, 9.2)], amp=1.6, over=2.2),
         K([(5.6, 15.4), (16.6, 15.8), (27.0, 15.2)], amp=1.6, over=2.2),
         K([(4.8, 23.2), (14.8, 22.6), (25.6, 23.4)], amp=1.6, over=2.2)]
        + pair(knob1, "ochre", amp=1.7, over=2.2, hatch=1)
        + pair(knob2, "mint", amp=1.7, over=2.2, hatch=1)
        + pair(knob3, "mustard", amp=1.7, over=2.2, hatch=1)
    )

    # 阅读：左右两页不一样高、书脊是斜的、文字行长短不一
    cover = [(6.0, 8.6), (12.4, 7.4), (15.8, 9.4), (19.6, 7.2), (26.2, 8.0),
             (26.6, 17.4), (25.8, 26.0), (20.6, 24.6), (15.8, 26.8), (9.6, 25.4)]
    right_page = [(15.8, 9.4), (19.6, 7.2), (26.2, 8.0), (26.6, 17.4),
                  (25.8, 26.0), (20.6, 24.6), (15.8, 26.8)]
    B["book"] = (
        [F(cover, "cream", amp=2.0, hatch=3),
         F(right_page, "mustard", amp=1.8, hatch=2, opacity=0.55),
         K(cover, amp=1.8, over=2.6, ghost=True),
         K([(15.8, 9.4), (15.4, 18.0), (16.2, 26.8)], amp=1.1, over=0),
         K([(8.4, 12.4), (11.4, 11.8), (14.0, 12.6)], cls="hair", amp=0.9, over=0),
         K([(8.6, 16.2), (11.2, 15.6), (13.4, 16.4)], cls="hair", amp=0.9, over=0),
         K([(18.2, 12.8), (21.0, 12.0), (23.8, 12.6)], cls="hair", amp=0.9, over=0)]
    )

    # 出题：剑身往一侧弯、护手左边比右边长、握柄短粗
    blade = [(15.6, 3.6), (18.0, 8.4), (18.8, 13.4), (17.8, 17.8),
             (13.8, 17.6), (13.2, 12.6), (13.6, 8.2)]
    guard = [(8.2, 18.2), (13.2, 17.4), (18.8, 17.6), (23.8, 18.8),
             (23.4, 22.4), (18.4, 21.2), (13.4, 21.4), (8.8, 22.4)]
    grip = [(13.6, 22.8), (18.4, 22.6), (18.0, 27.6), (14.0, 27.2)]
    B["sword"] = (
        pair(blade, "cream", amp=1.9, over=2.8, hatch=2)
        + pair(guard, "mint", amp=1.8, over=2.2, hatch=2)
        + pair(grip, "ochre", amp=1.6, over=1.8, hatch=1)
    )

    # 智慧放大镜：镜片是不规则的蛋形多边形、手柄粗、斜向略有偏差
    lens = egg(13.4, 13.4, 6.9, 6.6, 7, a0=-0.2)
    B["magnifier"] = (
        pair(lens, "mint", amp=2.2, over=3.0, hatch=3)
        + [K([(18.6, 18.6), (21.2, 21.0), (23.0, 23.6), (25.6, 25.8)],
             cls="bold", amp=1.2, over=2.2),
           K([(10.4, 11.2), (12.4, 10.2), (14.6, 10.6)], cls="hair", amp=0.9, over=0)]
    )

    # 守护盾牌：左边鼓得比右边多、尖偏右、十字是斜的
    out = [(16.2, 4.6), (23.0, 6.8), (26.6, 6.0), (26.2, 12.8), (23.0, 21.2),
           (15.6, 28.4), (9.0, 20.6), (5.8, 12.0), (5.4, 6.4), (8.8, 7.0)]
    B["shield"] = (
        pair(out, "mint", amp=2.0, over=2.4, hatch=3)
        + [K([(16.4, 10.0), (15.8, 15.4), (16.2, 20.6)], cls="bold", amp=1.1, over=1.6),
           K([(10.8, 14.8), (16.0, 15.6), (21.2, 14.6)], cls="bold", amp=1.1, over=1.6)]
    )

    # 双倍能量：闪电只有 10 个顶点、上下两段折角不对称
    bolt = [(18.6, 3.6), (14.4, 9.8), (10.6, 16.2), (15.2, 16.4), (13.2, 22.0),
            (12.4, 27.8), (17.0, 21.0), (21.2, 14.2), (16.6, 14.2), (17.8, 7.6)]
    B["bolt"] = pair(bolt, "mustard", amp=1.6, over=2.2, hatch=2)

    # 活力药水：瓶身两肩不对称、瓶塞歪且偏右、气泡一大一小
    body = [(13.0, 8.2), (11.4, 12.0), (8.4, 15.6), (7.4, 19.8), (9.6, 25.8),
            (16.2, 27.4), (22.6, 25.0), (24.4, 19.2), (21.4, 13.6), (18.4, 8.2)]
    cork = [(12.4, 3.0), (17.2, 2.4), (19.8, 3.2), (19.2, 8.4), (14.8, 7.4), (13.0, 8.2)]
    B["potion"] = (
        pair(body, "mint", amp=2.0, over=2.2, hatch=3)
        + [F(cork, "ochre", amp=1.4, hatch=1),
           K(cork, cls="hair", amp=1.1),
           K(egg(12.4, 19.4, 1.7, 1.6, 5, a0=0.2), cls="hair", amp=0.7, over=0),
           K(egg(19.4, 22.4, 2.2, 2.0, 5, a0=-0.4), cls="hair", amp=0.7, over=0)]
    )

    # 翻译精灵：两个气泡明显一大一小、位置错开，A 是歪的
    big = [(6.6, 12.6), (7.8, 9.0), (11.2, 7.2), (15.6, 7.2), (19.8, 8.6),
           (22.8, 10.8), (22.4, 13.8), (19.4, 16.8), (15.2, 18.2), (11.8, 17.6),
           (5.8, 20.8), (9.4, 16.2), (7.2, 14.4)]
    small = [(20.0, 21.6), (21.0, 19.0), (23.4, 18.4), (26.2, 19.2), (28.0, 21.0),
             (27.2, 23.4), (24.6, 24.6), (22.4, 24.2), (18.6, 26.6), (21.4, 23.6),
             (20.2, 22.6)]
    B["bubble"] = (
        pair(big, "mint", amp=1.7, over=2.2, hatch=2)
        + [K([(9.0, 15.8), (10.2, 12.8), (11.2, 10.0), (12.0, 13.0), (13.0, 16.0)],
             cls="bold", amp=0.9, over=0),
           K([(9.8, 13.6), (12.3, 13.4)], cls="bold", amp=0.7, over=0)]
        + pair(small, "cream", amp=1.3, over=1.8, hatch=1)
    )

    # 音效：喇叭身歪、两道声波弧不一样、外侧那道只画了一半
    spk = [(6.4, 13.6), (11.6, 13.0), (17.8, 7.6), (19.8, 8.6),
           (19.2, 23.8), (17.2, 24.4), (11.2, 18.6), (6.8, 19.2)]
    B["speaker"] = (
        pair(spk, "ochre", amp=1.9, over=2.2, hatch=3)
        + [K([(22.4, 11.0), (24.4, 14.2), (24.0, 18.6), (22.2, 21.2)], amp=1.2, over=0),
           K([(25.2, 9.0), (27.6, 12.8), (27.2, 19.6), (24.8, 23.0)], cls="hair",
             amp=1.1, over=0)]
    )

    # 受击震动：手机是歪的圆角块、屏幕偏左上、震动线左右不对称
    phone = [(11.2, 5.6), (19.0, 5.0), (21.2, 5.8), (22.4, 8.8), (22.0, 23.8),
             (20.8, 26.6), (14.8, 27.0), (11.0, 26.2), (10.0, 23.2), (10.4, 8.4)]
    screen = [(13.4, 13.4), (19.2, 14.0), (18.6, 19.0), (13.8, 18.4)]
    B["vibrate"] = (
        pair(phone, "cream", amp=1.9, over=2.2, hatch=2)
        + [F(screen, "mustard", amp=1.4, hatch=1)]
        + [K([(7.4, 11.2), (5.8, 14.2), (6.2, 18.6), (7.8, 21.0)], amp=1.1, over=0),
           K([(25.0, 11.6), (26.6, 13.8), (26.2, 18.2), (24.6, 20.6)], amp=1.1, over=0),
           K([(4.4, 13.4), (3.6, 15.4), (4.2, 17.4)], cls="hair", amp=0.8, over=0),
           K([(27.8, 13.8), (28.6, 15.2), (28.0, 17.2)], cls="hair", amp=0.8, over=0)]
    )

    # 时长提醒：表盘是蛋形、两根指针长短差很多、上方两根短线不对称
    face = egg(16.0, 16.0, 8.9, 8.6, 7, a0=-0.25)
    B["clock"] = (
        pair(face, "cream", amp=2.2, over=3.0, hatch=3)
        + [K([(16.2, 11.0), (16.0, 14.2), (15.8, 16.4), (18.4, 17.8), (20.4, 19.2)],
             cls="bold", amp=1.0, over=1.4),
           K([(12.6, 4.2), (13.6, 5.8), (14.4, 7.2)], cls="hair", amp=0.8, over=0),
           K([(19.6, 4.0), (18.6, 5.4), (17.8, 7.2)], cls="hair", amp=0.8, over=0)]
    )

    # 画面模式：轴测方块但三个面高矮不一样，中线不水平
    top = [(16.4, 4.4), (26.2, 9.8), (15.8, 15.0), (6.0, 9.4)]
    left = [(6.0, 9.4), (15.8, 15.0), (16.2, 26.6), (6.4, 21.2)]
    right = [(26.2, 9.8), (15.8, 15.0), (16.2, 26.6), (26.6, 21.6)]
    outline = [(16.4, 4.4), (26.2, 9.8), (26.6, 21.6), (16.2, 26.6), (6.4, 21.2), (6.0, 9.4)]
    B["cube"] = (
        [F(top, "mustard", amp=2.0, hatch=2),
         F(left, "cream", amp=2.0, hatch=1),
         F(right, "mint", amp=2.0, hatch=2),
         K(outline, amp=1.8, over=2.6, ghost=True),
         K([(6.0, 9.4), (15.8, 15.2), (26.2, 9.8)], amp=1.4, over=0),
         K([(15.8, 15.0), (15.4, 20.8), (16.2, 26.6)], amp=1.2, over=0)]
    )

    # 重置进度：桶是歪梯形、盖线一边长一边短、提梁偏右、桶身两条痕不等长
    bin_ = [(8.4, 10.6), (23.6, 11.2), (22.0, 26.4), (9.8, 25.8)]
    B["trash"] = (
        pair(bin_, "ochre", amp=2.2, over=2.4, hatch=3)
        + [K([(5.8, 8.4), (16.4, 7.8), (26.4, 8.8)], cls="bold", amp=1.5, over=2.2),
           K([(13.2, 8.2), (13.0, 5.8), (16.2, 5.4), (18.8, 6.2), (18.6, 8.4)],
             amp=1.1, over=0),
           K([(12.8, 13.6), (13.6, 23.2)], cls="hair", amp=0.9, over=0),
           K([(19.2, 14.0), (18.4, 22.6)], cls="hair", amp=0.9, over=0)]
    )

    # 我的成绩：三根柱子宽窄不一、间距不等、高矮错落，底線長長地出头
    def bar(x0, x1, top, color):
        pts = [(x0, 25.6), (x0 + 0.3, top), (x1, top - 0.4), (x1 - 0.2, 25.4)]
        return pair(pts, color, amp=1.8, over=1.8, hatch=2)

    B["chart"] = (
        bar(5.2, 9.0, 18.4, "mint")
        + bar(12.0, 16.8, 11.0, "mustard")
        + bar(19.6, 23.6, 15.2, "ochre")
        + [K([(3.6, 26.6), (14.0, 26.0), (27.4, 26.8)], cls="bold", amp=1.5, over=2.4)]
    )

    # 返回：横杆略斜、箭头两边一长一短
    B["back"] = [
        K([(26.4, 17.2), (20.6, 18.8), (15.2, 18.0), (9.8, 18.4)], cls="bold",
          amp=1.4, over=2.2),
        K([(16.8, 10.8), (13.0, 14.8), (9.8, 18.4), (12.6, 21.6), (17.0, 25.0)],
          cls="bold", amp=1.4, over=2.2),
    ]

    # 使用中 / 全部答对：一笔画的对勾，长边拖得老长并出头
    B["check"] = [
        K([(6.4, 17.6), (9.4, 20.2), (11.6, 22.6), (12.8, 23.6), (16.6, 19.2),
           (21.2, 13.4), (26.0, 8.6)], cls="bold", amp=1.5, over=2.6),
    ]

    # 未解锁：锁身歪斜、锁环只在一边勾住、钥匙孔偏右
    lock_body = [(9.2, 14.6), (22.8, 14.2), (23.2, 20.2), (22.4, 25.8),
                 (9.6, 25.4), (9.0, 19.8)]
    B["lock"] = (
        [K([(12.2, 14.4), (11.6, 9.4), (16.2, 8.4), (20.6, 9.8), (20.2, 14.2)],
           amp=1.5, over=2.2)]
        + pair(lock_body, "ochre", amp=2.1, over=2.4, hatch=3)
        + [K([(16.4, 17.2), (16.0, 20.0), (16.2, 22.8)], cls="bold", amp=0.9, over=0)]
    )

    # 强调用星：五角星的每个角半径都不同，且收笔交叉
    def wonky_star(rng):
        pts = []
        for i in range(5):
            ao = -math.pi / 2 + 2 * math.pi * i / 5 + rng.uniform(-0.13, 0.13)
            ai = ao + math.pi / 5 + rng.uniform(-0.15, 0.15)
            ro = rng.uniform(8.4, 10.4)
            ri = rng.uniform(4.0, 6.1)
            pts.append((16 + ro * math.cos(ao), 15.4 + ro * math.sin(ao)))
            pts.append((16 + ri * math.cos(ai), 15.4 + ri * math.sin(ai)))
        return pts

    B["star"] = [F(wonky_star, "mustard", amp=1.6, hatch=2),
                 K(wonky_star, amp=1.5, over=3.0, ghost=True)]

    # 铅笔：笔杆歪斜、笔尖偏心、橡皮头压不住墨线
    def pen_icon():
        body = [(8.6, 24.4), (19.4, 6.8), (23.6, 9.2), (12.8, 26.6), (7.4, 26.9)]
        tip = [(19.4, 6.8), (23.6, 9.2), (25.4, 4.6)]
        eraser = [(8.6, 24.4), (7.4, 26.9), (4.6, 26.2), (5.6, 23.4)]
        return (
            pair(body, "mustard", amp=1.9, over=2.2, hatch=2)
            + pair(tip, "ochre", amp=1.4, over=1.8, hatch=1)
            + pair(eraser, "mint", amp=1.4, over=1.8, hatch=1)
            + [K([(13.4, 15.2), (17.2, 17.4)], cls="hair", amp=0.9, over=0)]
        )
    B["pen"] = pen_icon()

    # 加号：两笔交叉、长短不一、出头明显
    B["plus"] = [
        K([(6.8, 17.6), (25.8, 16.4)], cls="bold", amp=1.5, over=2.6),
        K([(16.8, 6.8), (17.4, 26.2)], cls="bold", amp=1.5, over=2.6),
    ]

    # 火苗（连续打卡）：外焰左右不对称、右肩带一个小折角，内焰偏左下
    flame_out = [(15.8, 4.8), (21.4, 11.2), (20.2, 13.8), (23.8, 16.6),
                 (22.6, 22.8), (17.2, 26.6), (10.4, 24.2), (8.2, 18.4),
                 (12.8, 14.8), (11.6, 9.6)]
    flame_in = [(15.6, 13.6), (18.4, 17.8), (16.2, 22.4), (12.8, 20.2), (13.6, 16.2)]
    B["flame"] = (
        pair(flame_out, "ochre", amp=2.0, over=2.4, hatch=3)
        + pair(flame_in, "mustard", amp=1.4, over=1.6, hatch=1, ghost=False)
    )

    # 小旗（里程碑）：旗杆略歪，旗面是右尖歪四边形，靠杆处高低不平
    B["flag"] = (
        [K([(10.2, 5.6), (11.4, 27.2)], cls="bold", amp=1.3, over=2.4)]
        + pair([(11.0, 6.6), (24.6, 8.4), (21.8, 13.8), (24.2, 17.2), (11.8, 15.2)],
               "mint", amp=1.8, over=2.2, hatch=2)
    )

    # ===== 成就徽章专属图案：每枚按命名单独构图，全部沿用上面的儿童手绘规则 =====

    # 闯关达人（第 9 关）：旗杆 + 飘旗 + 旗面小星
    pole = [(9.6, 5.2), (10.8, 27.2)]
    banner = [(11.0, 6.4), (24.2, 8.0), (20.8, 12.8), (23.4, 17.0), (11.2, 15.2)]
    B["bg-stage5"] = (
        [K(pole, cls="bold", amp=1.4, over=2.4)]
        + pair(banner, "mint", amp=1.8, over=2.2, hatch=2)
        + [F(circle(15.8, 11.0, 2.0, 6), "mustard", amp=0.9)]
    )

    # 勇士传说（第 20 关）：歪皇冠 + 冠上宝石 + 底边
    crown = [(6.2, 21.0), (7.6, 8.6), (12.0, 14.6), (16.0, 6.8),
             (20.6, 14.2), (25.0, 8.2), (25.8, 21.0)]
    crown_base = [(7.4, 21.0), (24.6, 21.0), (23.6, 24.8), (8.4, 24.8)]
    B["bg-stage10"] = (
        pair(crown, "mustard", amp=1.9, over=2.4, hatch=2)
        + [F(crown_base, "ochre", amp=1.3, hatch=1),
           F(circle(16.0, 17.8, 2.0, 6), "mint", amp=0.9),
           K([(7.6, 21.2), (24.4, 21.0)], cls="hair", amp=0.8)]
    )

    # 百题斩（答对 100 题）：交叉双剑 + 中心星
    B["bg-answer100"] = (
        [K([(8.2, 6.4), (23.4, 23.0)], cls="bold", amp=1.3, over=2.0),
         K([(23.8, 6.2), (8.6, 23.2)], cls="bold", amp=1.3, over=2.0),
         K([(6.0, 5.0), (11.0, 9.4), (7.0, 11.0)], amp=1.1, over=1.4),
         K([(26.0, 5.0), (21.0, 9.4), (25.0, 11.0)], amp=1.1, over=1.4)]
        + [F(circle(16.0, 15.0, 2.4, 6), "mustard", amp=1.0, hatch=1)]
    )

    # 题海泛舟（作答 500 题）：摊开的书 + 下方书海波浪
    pg_l = [(4.6, 8.6), (15.0, 7.4), (15.8, 10.0), (15.8, 20.4), (5.6, 21.4)]
    pg_r = [(27.4, 8.6), (17.0, 7.4), (16.2, 10.0), (16.2, 20.4), (26.4, 21.4)]
    sea = [(3.8, 25.2), (8.0, 23.8), (12.0, 25.4), (16.0, 23.8),
           (20.0, 25.4), (24.0, 23.8), (28.4, 25.2)]
    B["bg-answer500"] = (
        pair(pg_l, "cream", amp=1.6, over=2.0, hatch=2)
        + pair(pg_r, "mustard", amp=1.6, over=2.0, hatch=2)
        + [K(sea, cls="bold", amp=1.2, over=0)]
    )

    # 连击大师（连对 10 题）：两道一大一小的闪电
    bolt_a = [(13.4, 3.2), (8.4, 12.4), (12.6, 12.4), (10.2, 20.4),
              (17.2, 10.2), (13.2, 10.2), (15.2, 4.0)]
    bolt_b = [(24.0, 8.0), (20.0, 15.0), (23.0, 15.0), (21.0, 22.6),
              (26.8, 14.0), (24.0, 14.0), (25.6, 9.0)]
    B["bg-combo10"] = (
        pair(bolt_a, "mustard", amp=1.3, over=1.8, hatch=2)
        + pair(bolt_b, "ochre", amp=1.2, over=1.8, hatch=1)
    )

    # 小书虫（读 10 篇）：翻开的书 + 爬行的毛毛虫
    worm_book = [(6.0, 8.0), (26.0, 9.0), (25.0, 23.0), (7.0, 22.0)]
    worm = [(10.5, 15.0), (13.5, 13.4), (16.0, 15.6), (18.5, 13.4), (21.0, 15.6)]
    B["bg-read10"] = (
        pair(worm_book, "cream", amp=1.8, over=2.2, hatch=3)
        + [K([(16.0, 8.5), (16.0, 22.5)], cls="hair", amp=0.9),
           K(worm, cls="bold", amp=1.0, over=1.0),
           F(circle(10.5, 15.0, 1.8, 6), "mint", amp=0.7)]
    )

    # 阅读家（读完全部短文）：三本叠放的书 + 顶上一颗星
    st_b1 = [(7.0, 20.2), (24.0, 19.2), (25.0, 22.2), (8.0, 23.2)]
    st_b2 = [(8.0, 15.2), (23.0, 14.2), (24.0, 17.2), (9.0, 18.2)]
    st_b3 = [(10.0, 10.2), (22.0, 9.2), (23.0, 12.2), (11.0, 13.2)]
    B["bg-readAll"] = (
        pair(st_b1, "mint", amp=1.2, over=1.6, hatch=1)
        + pair(st_b2, "ochre", amp=1.2, over=1.6, hatch=1)
        + pair(st_b3, "mustard", amp=1.2, over=1.6, hatch=1)
        + [F(circle(16.0, 5.4, 2.6, 5), "cream", amp=0.9)]
    )

    # 温故知新（错题掌握 10 道）：环绕箭头 + 中心的勾
    loop_a = [(9.0, 10.4), (6.8, 16.0), (9.6, 21.6), (15.4, 24.0)]
    loop_b = [(23.0, 21.6), (25.2, 16.0), (22.4, 10.4), (16.6, 8.0)]
    B["bg-review10"] = [
        K(loop_a, cls="bold", amp=1.3, over=1.8),
        K(loop_b, cls="bold", amp=1.3, over=1.8),
        K([(15.4, 24.0), (13.0, 21.2), (16.4, 23.4)], amp=1.0, over=1.2),
        K([(16.6, 8.0), (19.0, 10.8), (16.0, 10.4)], amp=1.0, over=1.2),
        K([(10.6, 16.2), (14.0, 19.4), (21.0, 12.6)], cls="bold", amp=1.1, over=1.8),
    ]

    # 七日之火（连续 7 天）：火焰 + 日历格
    streak_cal = [(6.0, 10.0), (21.0, 9.4), (22.0, 24.0), (7.0, 24.6)]
    streak_flame = [(14.6, 3.0), (17.8, 8.2), (16.4, 10.2), (19.0, 12.6),
                    (16.4, 16.4), (12.0, 13.2), (13.6, 9.0)]
    B["bg-streak7"] = (
        pair(streak_cal, "cream", amp=1.5, over=1.8, hatch=2)
        + [K([(6.4, 13.4), (21.4, 12.8)], cls="hair", amp=0.8),
           F(circle(11.0, 18.0, 1.4, 5), "mint", amp=0.6),
           F(circle(17.0, 18.0, 1.4, 5), "mint", amp=0.6)]
        + pair(streak_flame, "ochre", amp=1.4, over=1.8, hatch=1)
    )

    # 月度坚持（累计 30 天）：整页日历 + 日期点阵 + 两个挂环
    month_cal = [(6.0, 8.0), (25.0, 7.6), (26.0, 26.0), (7.0, 26.4)]
    B["bg-days30"] = (
        pair(month_cal, "cream", amp=1.8, over=2.2, hatch=3)
        + [K([(6.4, 13.0), (25.4, 12.6)], cls="bold", amp=1.0, over=1.2),
           K([(11.0, 5.0), (11.5, 10.0)], amp=1.1, over=1.6),
           K([(21.0, 5.0), (20.5, 10.0)], amp=1.1, over=1.6)]
        + [F(circle(x, y, 1.4, 5), "mint", amp=0.6)
           for x, y in ((12.0, 17.0), (19.5, 17.0), (12.0, 22.0), (19.5, 22.0))]
    )

    # 英雄全录（解锁全部英雄）：三面盾牌（中大边小）
    def mini_shield(cx, cy, w, h):
        return [(cx, cy - h / 2), (cx + w / 2, cy - h / 3), (cx + w / 2, cy + h / 6),
                (cx, cy + h / 2), (cx - w / 2, cy + h / 6), (cx - w / 2, cy - h / 3)]
    B["bg-heroesAll"] = (
        pair(mini_shield(9.5, 18.0, 7.0, 12.0), "mint", amp=1.0, over=1.4, hatch=1)
        + pair(mini_shield(22.5, 18.0, 7.0, 12.0), "ochre", amp=1.0, over=1.4, hatch=1)
        + pair(mini_shield(16.0, 14.0, 9.0, 15.0), "mustard", amp=1.3, over=1.8, hatch=2)
        + [K([(16.0, 10.0), (16.0, 18.0)], cls="bold", amp=0.9, over=1.2)]
    )

    # 俚语大师（俚语关）：对话气泡 + 引号 + 小星
    slang_bub = [(5.0, 11.0), (6.4, 7.0), (11.0, 5.0), (18.0, 6.0),
                 (22.0, 9.6), (21.0, 14.4), (16.0, 17.6), (9.0, 17.6), (5.0, 19.6)]
    B["bg-slang"] = (
        pair(slang_bub, "mint", amp=1.7, over=2.0, hatch=2)
        + [K([(10.6, 9.0), (9.6, 13.0)], cls="bold", amp=0.8),
           K([(15.6, 9.0), (14.6, 13.0)], cls="bold", amp=0.8),
           F(circle(24.0, 22.0, 2.6, 6), "mustard", amp=0.9)]
    )

    # 零失误通关：盾牌 + 盾心大勾
    perfect_shield = [(16.0, 4.0), (24.2, 7.0), (25.8, 8.2), (24.8, 19.0),
                      (16.0, 27.0), (7.2, 19.0), (6.2, 8.2), (7.8, 7.0)]
    B["bg-perfect"] = (
        pair(perfect_shield, "mint", amp=1.9, over=2.4, hatch=3)
        + [K([(10.0, 15.0), (14.0, 19.2), (22.0, 10.2)], cls="bold", amp=1.2, over=2.0)]
    )

    # 连击宗师（连对 20 题）：三道闪电（比连击大师多一道）
    master_bolt1 = [(8.0, 10.0), (4.6, 16.0), (7.4, 16.0), (5.4, 22.0), (10.8, 15.0), (8.0, 15.0)]
    master_bolt2 = [(16.0, 6.0), (12.0, 14.0), (15.2, 14.0), (12.8, 23.0), (19.2, 13.0), (16.0, 13.0)]
    master_bolt3 = [(24.0, 10.0), (20.6, 16.0), (23.4, 16.0), (21.4, 22.0), (26.8, 15.0), (24.0, 15.0)]
    B["bg-combo20"] = (
        pair(master_bolt1, "ochre", amp=1.1, over=1.6, hatch=1)
        + pair(master_bolt2, "mustard", amp=1.3, over=1.8, hatch=2)
        + pair(master_bolt3, "ochre", amp=1.1, over=1.6, hatch=1)
    )

    # 五百斩（答对 500 题）：一把竖立的大剑 + 两侧星光
    big_blade = [(16.0, 3.0), (18.4, 8.0), (18.0, 18.0), (14.0, 18.0), (13.6, 8.0)]
    big_guard = [(9.0, 18.4), (23.0, 18.0), (22.6, 21.2), (9.4, 21.6)]
    big_grip = [(14.4, 22.0), (18.0, 21.8), (17.6, 27.4), (14.8, 27.2)]
    B["bg-correct500"] = (
        pair(big_blade, "cream", amp=1.7, over=2.2, hatch=2)
        + pair(big_guard, "mint", amp=1.5, over=1.8, hatch=1)
        + pair(big_grip, "ochre", amp=1.4, over=1.8, hatch=1)
        + [F(circle(6.0, 6.0, 1.8, 5), "mustard", amp=0.7),
           F(circle(26.0, 6.0, 1.8, 5), "mustard", amp=0.7)]
    )

    # 小小书迷（读 20 篇）：合上的书 + 书签 + 星
    fav_book = [(7.0, 8.0), (24.0, 8.6), (24.6, 24.0), (7.6, 23.4)]
    bookmark = [(17.0, 6.0), (21.0, 6.0), (20.4, 17.0), (19.0, 14.4), (17.6, 17.0)]
    B["bg-read20"] = (
        pair(fav_book, "cream", amp=1.8, over=2.2, hatch=3)
        + [K([(10.0, 12.0), (16.0, 12.4)], cls="hair", amp=0.8),
           K([(10.0, 16.0), (15.0, 16.4)], cls="hair", amp=0.8)]
        + pair(bookmark, "ochre", amp=1.2, over=1.6, hatch=1)
        + [F(circle(8.0, 5.0, 2.2, 5), "mustard", amp=0.8)]
    )

    # 错题克星（错题掌握 50 道）：放大镜罩住被划掉的错题 + 勾
    review_lens = egg(13.0, 13.0, 6.4, 6.2, 7, a0=-0.3)
    B["bg-review50"] = (
        pair(review_lens, "mint", amp=1.8, over=2.4, hatch=2)
        + [K([(17.6, 17.8), (23.6, 24.0)], cls="bold", amp=1.2, over=2.0),
           K([(10.0, 10.0), (16.0, 16.0)], amp=1.0, over=1.4),
           K([(16.0, 10.0), (10.0, 16.0)], amp=1.0, over=1.4),
           K([(20.0, 22.0), (23.0, 25.0), (28.0, 19.0)], cls="bold", amp=1.0, over=1.6)]
    )

    # 两周之火（连续 14 天）：一大一小两簇火 + 星
    fire_big = [(12.0, 3.0), (16.4, 9.0), (14.6, 11.0), (17.6, 14.0),
                (13.6, 20.0), (8.0, 16.0), (10.0, 11.0)]
    fire_small = [(23.0, 9.0), (26.0, 14.0), (24.6, 15.6), (26.4, 18.0),
                  (22.4, 22.0), (19.0, 18.0), (20.6, 14.0)]
    B["bg-streak14"] = (
        pair(fire_big, "ochre", amp=1.5, over=1.9, hatch=2)
        + pair(fire_small, "mustard", amp=1.2, over=1.6, hatch=1)
        + [F(circle(27.0, 6.0, 2.0, 5), "mint", amp=0.8)]
    )

    # 每日大满贯（3 个每日任务全领）：奖杯 + 三颗星
    cup = [(10.0, 7.0), (9.4, 13.0), (12.6, 17.6), (19.4, 17.6), (22.6, 13.0), (22.0, 7.0)]
    cup_base = [(13.0, 21.0), (19.0, 21.0), (21.0, 24.4), (11.0, 24.4)]
    B["bg-dailySlam"] = (
        pair(cup, "mustard", amp=1.7, over=2.2, hatch=2)
        + [K([(10.0, 8.0), (5.6, 9.0), (6.6, 13.4), (10.2, 13.6)], amp=1.2, over=1.4),
           K([(22.0, 8.0), (26.4, 9.0), (25.4, 13.4), (21.8, 13.6)], amp=1.2, over=1.4),
           K([(16.0, 17.6), (16.0, 21.0)], cls="bold", amp=1.0, over=1.2),
           F(cup_base, "ochre", amp=1.4, hatch=1)]
        + [F(circle(x, 5.0, 1.6, 5), "cream", amp=0.7) for x in (11.0, 16.0, 21.0)]
    )

    # 挑战读者（5 次阅读挑战）：书本 + 插在书上的小旗
    chal_book = [(6.0, 12.0), (25.0, 11.0), (25.6, 23.0), (6.6, 24.0)]
    chal_flag = [(18.0, 4.0), (18.8, 14.0)]
    chal_banner = [(18.6, 4.6), (26.0, 6.0), (23.2, 9.2), (25.6, 11.6), (18.8, 10.6)]
    B["bg-challenge"] = (
        pair(chal_book, "cream", amp=1.8, over=2.2, hatch=3)
        + [K(chal_flag, cls="bold", amp=1.2, over=2.0)]
        + pair(chal_banner, "mint", amp=1.5, over=1.8, hatch=1)
    )

    # 词汇新星（词汇量测试）：字母方块 A + 右上小星
    tile = [(6.0, 8.0), (23.0, 7.6), (24.0, 25.0), (7.0, 25.4)]
    letter_a = [(10.0, 21.0), (15.0, 10.0), (20.5, 21.0)]
    letter_bar = [(12.0, 17.0), (18.5, 16.6)]
    B["bg-vocab"] = (
        pair(tile, "cream", amp=1.8, over=2.2, hatch=3)
        + [K(letter_a, cls="bold", amp=1.2, over=1.8),
           K(letter_bar, cls="bold", amp=1.0, over=1.4)]
        + [F(circle(24.5, 5.5, 2.6, 5), "mustard", amp=0.9)]
    )

    # 一月不熄（连续 30 天）：大火焰 + 三十字样横幅 + 两颗火星
    flame = [(16.0, 2.6), (21.0, 9.0), (19.4, 11.4), (22.6, 15.6),
             (24.0, 22.0), (8.0, 22.0), (9.6, 14.0), (12.0, 11.0), (11.0, 7.0)]
    flame_inner = [(16.0, 12.0), (19.0, 17.0), (17.4, 21.0), (13.4, 21.0), (12.6, 17.0)]
    banner = [(6.0, 24.0), (26.0, 23.4), (26.4, 28.0), (6.4, 28.6)]
    B["bg-streak30"] = (
        pair(flame, "ochre", amp=1.6, over=2.0, hatch=2)
        + pair(flame_inner, "mustard", amp=1.2, over=1.6, hatch=1)
        + pair(banner, "cream", amp=1.2, over=1.5, hatch=1)
        + [F(circle(25.0, 5.0, 1.8, 5), "mint", amp=0.8),
           F(circle(6.0, 8.0, 1.5, 5), "mustard", amp=0.7)]
    )

    # 完美一周（连续 7 天高质量）：日历牌 + 七颗星围成圈
    cal = [(6.0, 8.0), (26.0, 7.4), (26.6, 25.0), (6.6, 25.6)]
    cal_top = [(6.0, 13.0), (26.2, 12.4)]
    B["bg-perfectWeek"] = (
        pair(cal, "cream", amp=1.8, over=2.2, hatch=3)
        + [K(cal_top, cls="bold", amp=1.0, over=1.4)]
        + [F(circle(x, y, 2.0, 5), "mustard", amp=0.7)
           for x, y in ((11.0, 18.0), (16.0, 17.0), (21.0, 18.0),
                        (12.0, 22.0), (20.0, 22.0))]
    )

    # 集齐十二星座：星环 + 环上八星 + 中心大星（对应星座主题）
    ring = circle(16.0, 15.5, 10.5, 12, a0=-0.25)
    ring_stars = [
        [(16.0, 2.8), (16.6, 4.2), (18.1, 4.3), (16.9, 5.3), (17.3, 6.8), (16.0, 6.0), (14.7, 6.8), (15.1, 5.3), (13.9, 4.3), (15.4, 4.2)],
        [(23.4, 5.9), (24.0, 7.3), (25.5, 7.4), (24.3, 8.4), (24.7, 9.9), (23.4, 9.1), (22.1, 9.9), (22.5, 8.4), (21.3, 7.4), (22.8, 7.3)],
        [(26.5, 13.3), (27.1, 14.7), (28.6, 14.8), (27.4, 15.8), (27.8, 17.3), (26.5, 16.5), (25.2, 17.3), (25.6, 15.8), (24.4, 14.8), (25.9, 14.7)],
        [(23.4, 20.7), (24.0, 22.1), (25.5, 22.2), (24.3, 23.2), (24.7, 24.7), (23.4, 23.9), (22.1, 24.7), (22.5, 23.2), (21.3, 22.2), (22.8, 22.1)],
        [(16.0, 23.8), (16.6, 25.2), (18.1, 25.3), (16.9, 26.3), (17.3, 27.8), (16.0, 27.0), (14.7, 27.8), (15.1, 26.3), (13.9, 25.3), (15.4, 25.2)],
        [(8.6, 20.7), (9.2, 22.1), (10.7, 22.2), (9.5, 23.2), (9.9, 24.7), (8.6, 23.9), (7.3, 24.7), (7.7, 23.2), (6.5, 22.2), (8.0, 22.1)],
        [(5.5, 13.3), (6.1, 14.7), (7.6, 14.8), (6.4, 15.8), (6.8, 17.3), (5.5, 16.5), (4.2, 17.3), (4.6, 15.8), (4.9, 14.7)],
        [(8.6, 5.9), (9.2, 7.3), (10.7, 7.4), (9.5, 8.4), (9.9, 9.9), (8.6, 9.1), (7.3, 9.9), (7.7, 8.4), (6.5, 7.4), (8.0, 7.3)],
    ]
    center_star = [(16.0, 11.9), (17.0, 14.2), (19.4, 14.4), (17.5, 16.0), (18.1, 18.4), (16.0, 17.1), (13.9, 18.4), (14.5, 16.0), (12.6, 14.4), (15.0, 14.2)]
    B["bg-constAll"] = (
        pair(ring, "mint", amp=1.6, over=2.0, hatch=2)
        + [F(pts, "mustard", amp=0.7) for pts in ring_stars]
        + [F(center_star, "ochre", amp=1.0)]
    )

    return B


# ---------------------------------------------------------------- 生成
def build_icon(name, shapes, audit):
    rng = random.Random(name)
    # —— 整图变形：小朋友不会把每个物件都画得一样大、一样正、一样居中 ——
    tilt = rng.uniform(-TILT_RANGE, TILT_RANGE)
    scale = rng.uniform(*SCALE_RANGE)
    shift = (rng.uniform(-SHIFT_RANGE, SHIFT_RANGE), rng.uniform(-SHIFT_RANGE, SHIFT_RANGE))
    skew = rng.uniform(-SKEW_RANGE, SKEW_RANGE)   # 轻微错切，竖边不垂直

    def place(pts):
        out = rot(pts, tilt)
        cx, cy = centroid(out)
        out = [(cx + (x - cx) * scale, cy + (y - cy) * scale) for x, y in out]
        out = [(x + skew * (y - CY), y) for x, y in out]
        return [(x + shift[0], y + shift[1]) for x, y in out]

    frag = []
    stats = {"paths": 0, "hatch": 0, "boxes": []}

    for sh in shapes:
        raw = sh["pts"](rng) if callable(sh["pts"]) else list(sh["pts"])
        pts = place(raw)
        amp = sh["amp"] * AMP_SCALE
        # 墨线与色块共用同一次「底抖」，色块再额外偏一点：
        # 颜色大致跟着轮廓走但压不住线（孩子涂色就是这样），而不是各画各的。
        base = jitter(pts, amp * 0.7, rng)

        if sh["role"] == "fill":
            for attempt in range(3):
                cx, cy = centroid(base)
                grow = rng.uniform(-0.01, 0.07)
                dx = rng.choice((-1, 1)) * rng.uniform(*FILL_SHIFT)
                dy = rng.choice((-1, 1)) * rng.uniform(*FILL_SHIFT)
                grown = [(cx + (x - cx) * (1 + grow) + dx, cy + (y - cy) * (1 + grow) + dy)
                         for x, y in base]
                body = jitter(subdivide(grown, amp * SUB_SCALE, rng), amp * 0.5, rng)
                hs = hatch_strokes(pts, sh["hatch"], rng)
                hs = [jitter(subdivide(h, 0.6, rng, 0.7), 0.4, rng) for h in hs]
                if in_grid(body, *hs):
                    break
                amp *= 0.85
            hcls = HATCH_OF[sh["color"]]
            op = sh["fill_opacity"] if sh["fill_opacity"] is not None else round(rng.uniform(0.86, 0.95), 2)
            frag.append(f'<path class="ic-fill ic-fill--{sh["color"]}" opacity="{op}" d="{d_of(body, True)}" />')
            for h in hs:
                w = round(1.4 + rng.uniform(-0.25, 0.5), 2)
                frag.append(f'<path class="ic-hatch ic-hatch--{hcls}" style="--w:{w}" d="{d_of(h)}" />')
                stats["hatch"] += 1
            stats["paths"] += 1 + len(hs)
            for ps in [body] + hs:
                stats["boxes"].append(bbox([ps]))

        else:  # ink
            over = (sh["over"] or 1.6) * OVER_SCALE
            for attempt in range(3):
                line = jitter(subdivide(base, amp * SUB_SCALE, rng), amp * 0.4, rng)
                if sh["cls"] != "hair":
                    line = extend(line, over, rng, amp)
                if in_grid(line):
                    break
                amp *= 0.85
            # 越界续笔：从轮廓起笔处多拖出来一小段（孩子起笔重、收尾拖出去）。
            # 它是「附加痕」，只在自己的越界预算里试，不够长就削短，不能反过来
            # 把主线幅度也压低（否则续笔永远生成不出来）。
            ghost = None
            if sh["ghost"] and len(base) >= 4:
                gcut = max(3, int(len(base) * rng.uniform(0.35, 0.5)))
                for _ in range(6):
                    cand = jitter(subdivide(base[:gcut], amp * SUB_SCALE * 0.8, rng),
                                  amp * 0.35, rng)
                    cand = extend(cand, over * 1.2, rng, amp)
                    gb = bbox([cand])
                    if gb and gb[0] >= GRID[0] and gb[1] >= GRID[1] and gb[2] <= GRID[2] and gb[3] <= GRID[3]:
                        ghost = cand
                        break
                    gcut -= 1
                    if gcut < 3:
                        break
            w = round(BASE_W[sh["cls"]] * rng.uniform(0.88, 1.14), 2)
            cls = "ic-line" + (f" ic-line--{sh['cls']}" if sh["cls"] else "")
            frag.append(f'<path class="{cls}" style="--w:{w}" d="{d_of(line)}" />')
            stats["paths"] += 1
            stats["boxes"].append(bbox([line]))
            if ghost:
                gw = round(BASE_W[sh["cls"]] * rng.uniform(0.72, 0.92), 2)
                frag.append(f'<path class="ic-line ic-ghost" style="--w:{gw}" d="{d_of(ghost)}" />')
                stats["paths"] += 1
                stats["boxes"].append(bbox([ghost]))

    box = bbox([[(x, y)] for b in stats["boxes"] if b for (x, y) in [(b[0], b[1]), (b[2], b[3])]])
    if audit is not None:
        audit[name] = dict(stats, box=box, tilt=round(tilt, 2), scale=round(scale, 3))
    return "\n    ".join(frag)


def render_ts():
    B = BASE()
    audit = {}
    blocks = []
    for name in NAMES:
        body = build_icon(name, B[name], audit)
        blocks.append(f"  '{name}': `\n    {body}\n  `")
    type_block = "\n".join(f"  | '{n}'" for n in NAMES)
    item_lines = "\n".join(f"  {k}: '{v}'," for k, v in ITEM_ICON.items())
    ts = f"""/**
 * 儿童手绘风图标库（全部为内联 SVG，无外部依赖、无字体、无图片请求）。
 *
 * ⚠️ PATHS 由 tools/gen_icons.py 生成，请勿手改路径。要调整风格就改生成器里的
 *    BASE 几何或顶部的粗糙度旋钮，然后重跑：
 *      python3 tools/gen_icons.py
 *    核对形状还认不认得出：python3 tools/icons_ascii.py
 *
 * 风格是「小朋友画」而不是「矢量图」，靠这几条不规整特征：
 *   - 构图本身不规整：物件有大有小（±10%）、位置偏左偏右（±1.4）、整图歪 ±4°、
 *     竖边轻微错切；形状也刻意不对称（屋顶顶点偏左、奖杯双耳不等大、柱子宽窄不一）；
 *   - 圆其实是六七个顶点、每段半径不同的多边形，没有真正的圆弧（全库 0 条贝塞尔）；
 *   - 轮廓一笔到底、不闭合，收笔越过起点交叉（孩子停不住笔），续笔比主墨线淡；
 *   - 线条按概率在段中点折弯、顶点随机偏移：抖成「大折角」而不是高频手颤；
 *   - 色块与墨线同源但压不住：同一份轮廓先涂色再描线，色块额外偏移放大，
 *     所以颜色总是涂出界或留空隙；块内还有 1–3 条斜向蜡笔Scratch痕，比色块深一档；
 *   - 每条线粗细在基准 ±12% 浮动（笔压不均匀）。
 *   随机种子 = 图标名，所以每次生成结果完全一致。
 *
 * 墨线 #4f4c2e，蜡笔色块 赭黄 #d79a55 / 芥黄 #f2cf83 / 薄荷 #8ad4bc / 米白 #fdf8e9。
 * 用法：icon('home') 返回 <svg> 字符串，颜色全部走 CSS 变量（--hand-ink / --ic-*），
 * 因此同一份图标可以随界面状态（激活 / 未激活 / 主按钮反白）切换墨线与色块。
 */

export type IconName =
{type_block};

/** 道具 → 图标，商店 / 阅读 / 战斗道具栏共用。 */
export const ITEM_ICON: Record<string, IconName> = {{
{item_lines}
}};

const PATHS: Record<IconName, string> = {{
{",\n".join(blocks)}
}};

/**
 * 生成内联 SVG。
 * @param name 图标名
 * @param size 显示边长（px），默认 24；网格固定 32，靠 viewBox 缩放
 * @param extraClass 追加到 <svg> 上的类名，用于局部状态配色
 */
export function icon(name: IconName, size = 24, extraClass = ''): string {{
  const body = PATHS[name] ?? '';
  return `<svg class="ic${{extraClass ? ` ${{extraClass}}` : ''}}" viewBox="0 0 32 32" width="${{size}}" height="${{size}}" aria-hidden="true" focusable="false">${{body}}</svg>`;
}}
"""
    OUT_TS.write_text(ts, encoding="utf-8")
    return audit


def render_gallery():
    css = (ROOT / "src" / "style.css").read_text(encoding="utf-8")
    vars_block = css[css.index(":root {"):css.index("\n}", css.index(":root {")) + 1]
    icon_css = css[css.index("/* ===== 手绘图标"):css.index("/* 首页四张信息卡")]
    ts = OUT_TS.read_text(encoding="utf-8")
    body = ts[ts.index("const PATHS: Record<IconName, string> = {"):]
    cells = []
    for name in NAMES:
        m = body.index(f"  '{name}': `")
        start = m + len(f"  '{name}': `")
        end = body.index("`", start)
        cells.append(f'<svg data-icon="{name}" class="ic" viewBox="0 0 32 32" '
                     f'width="64" height="64">{body[start:end]}</svg>')
    html = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><style>"
            f"{vars_block}{icon_css}"
            "body{margin:0;padding:20px;background:#fff}"
            "svg{border:1px dashed #ccc;margin:4px}"
            "</style></head><body>" + "".join(cells) + "</body></html>")
    GALLERY.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    audit = render_ts()
    render_gallery()
    if "--audit" in sys.argv:
        for name in NAMES:
            a = audit[name]
            x0, y0, x1, y1 = a["box"]
            print(f"{name:10s} paths={a['paths']:2d} hatch={a['hatch']:2d} "
                  f"tilt={a['tilt']:+.2f} scale={a['scale']:.3f} "
                  f"box=({x0:5.1f},{y0:5.1f})-({x1:5.1f},{y1:5.1f})")
    print(f"OK -> {OUT_TS} ({OUT_TS.stat().st_size} bytes), {len(NAMES)} icons; gallery -> {GALLERY}")
