#!/usr/bin/env python3
"""儿童蜡笔风角色生成器 —— 生成 public/characters/*.png（100 张透明贴图：52 勇士（含 12 生肖 + 12 星座）+ 48 怪物）。

风格规则与图标同源：直接复用 tools/gen_icons.py 的抖动/不对称/出头/蜡笔痕工具，
规则解释与调参见 tools/ICON_STYLE.md（七条规则同样适用于角色）。

角色同时被两处使用（src/scene/character-images.ts）：
  - 2.5D 战斗场景立绘（battle-scene-2d.ts 按内容高度 178/156 单位贴地绘制）
  - 界面头像（首页立绘 200px、角色卡 84px、个人信息 64px）
3D 模式渲染的是 GLB 模型，与本贴图无关。

用法：
  python3 tools/gen_characters.py             # 生成 SVG 渲染页
  python3 tools/gen_characters.py --audit     # 打印每张的覆盖率/笔画统计
  ASCII_SCALE=1 python3 tools/chars_ascii.py  # ASCII 光栅化人工核对形状

设计约定：
  - viewBox 340×430，脚基线 y≈412；蜘蛛/章鱼是多足怪，整体略矮
  - 墨线统一 #4f4c2e（与图标一致），细线 #8b8869
  - 每个角色配色取自 src/core/data.ts 的 color/accent
  - 小孩画法：大头、身体比例随机不一致、轮廓不闭合且交叉出头、
    色块压不住墨线、块内蜡笔痕、无贝塞尔（全折线）、线宽不均
  - 种子 = 角色 id，结果可复现
"""
import math
import random
import sys

sys.path.insert(0, ".")
from gen_icons import (  # noqa: E402
    SUB_P,
    SUB_SCALE,
    d_of,
    egg,
    extend,
    hatch_strokes,
    jitter,
    rot,
    subdivide,
)

INK = "#4f4c2e"
INK_SOFT = "#8b8869"
W, H = 340, 430
CX, CY = W / 2, H / 2

# 角色粗糙度旋钮（对应 ICON_STYLE.md 规则 1/5/6）
AMP = 3.2            # 顶点偏移（角色大、抖也要大）
SUB_P_CH = 0.5
OVER_CH = 4.5        # 起收笔出头
TILT_CH = 2.5        # 整图歪
SCALE_CH = (0.94, 1.06)
SKEW_CH = 0.035
FILL_SHIFT_CH = 4.5  # 色块相对墨线的偏移


def hex2(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
    return (c >> 16 & 255, c >> 8 & 255, c & 255)


def mix(a, b, t):
    ra, ga, ba = a if isinstance(a, tuple) else hex2(a)
    rb, gb, bb = b if isinstance(b, tuple) else hex2(b)
    return "#%02x%02x%02x" % (round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def darker(c, t=0.34):
    return mix(c, hex2(INK), t)


def frag_fill(pts, color, rng, hatch=3, opacity=None):
    """色块：独立抖动 + 随机偏移放大 + Scratch 痕。"""
    amp = AMP * rng.uniform(0.8, 1.2)
    grow = rng.uniform(1.0, 1.06)
    dx = rng.choice((-1, 1)) * rng.uniform(FILL_SHIFT_CH * 0.4, FILL_SHIFT_CH)
    dy = rng.choice((-1, 1)) * rng.uniform(FILL_SHIFT_CH * 0.4, FILL_SHIFT_CH)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    grown = [(cx + (x - cx) * grow + dx, cy + (y - cy) * grow + dy) for x, y in pts]
    body = jitter(subdivide(grown, amp * SUB_SCALE, rng, SUB_P_CH), amp * 0.5, rng)
    out = [f'<path d="{d_of(body, True)}" fill="{color}" '
           f'opacity="{opacity if opacity is not None else round(rng.uniform(0.86, 0.95), 2)}"/>']
    for h in hatch_strokes(pts, hatch, rng):
        hw = round(rng.uniform(2.4, 4.2), 1)
        hj = jitter(subdivide(h, 0.9, rng, 0.7), 0.5, rng)
        out.append(f'<path d="{d_of(hj)}" fill="none" stroke="{darker(color)}" '
                   f'stroke-width="{hw}" stroke-linecap="round" opacity="0.6"/>')
    return out


def frag_ink(pts, rng, close=False, bold=False, width=None, soft=False, over=OVER_CH):
    """墨线：抖动 + 出头；close 时不补 Z，而是画过起点继续（交叉感）。"""
    amp = AMP * rng.uniform(0.75, 1.25)
    line = jitter(subdivide(list(pts), amp * SUB_SCALE, rng, SUB_P_CH), amp * 0.45, rng)
    if close and len(line) >= 4:
        line = line + [pts[0], pts[1]]  # 画回起点再过头，像孩子收笔停不住
        line = jitter(line, amp * 0.35, rng)
    elif not close:
        line = extend(line, over, rng, amp)
    if width is None:
        width = round((5.5 if bold else 4.2) * rng.uniform(0.85, 1.15), 1)
    col = INK_SOFT if soft else INK
    return [f'<path d="{d_of(line)}" fill="none" stroke="{col}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>']


def frag_dot(cx, cy, r, rng, color=INK):
    pts = egg(cx, cy, r, r, 5, a0=rng.uniform(0, 1))
    pts = jitter(pts, 0.8, rng)
    return [f'<path d="{d_of(pts, True)}" fill="{color}"/>']


def frag_line(pts, rng, width=None, color=INK):
    amp = AMP * 0.5
    line = jitter(subdivide(list(pts), amp * SUB_SCALE, rng, 0.5), amp * 0.4, rng)
    if width is None:
        width = round(3.6 * rng.uniform(0.85, 1.15), 1)
    return [f'<path d="{d_of(line)}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>']


def star(cx, cy, R, r, n=5, rot=0.0):
    pts = []
    for i in range(n * 2):
        ang = rot + i * math.pi / n - math.pi / 2
        rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def finalize(parts, seed):
    """整图歪一点、大小不一、轻微错切（规则 1）。"""
    rng = random.Random(f"global:{seed}")
    tilt = rng.uniform(-TILT_CH, TILT_CH)
    scale = rng.uniform(*SCALE_CH)
    skew = rng.uniform(-SKEW_CH, SKEW_CH)
    dx = rng.uniform(-6, 6)
    return tilt, scale, skew, dx


SVG_HEAD = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')


def build(body_fn, seed):
    rng = random.Random(seed)
    parts = body_fn(rng)
    body = "\n".join(parts)
    tilt, scale, skew, dx = finalize(parts, seed)
    inner = (f'<g transform="translate({dx:.1f} 0) skewX({skew:.3f}) '
             f'rotate({tilt:.2f} {CX} {CY}) translate({CX * (1 - scale):.1f} {CY * (1 - scale):.1f}) '
             f'scale({scale:.3f})">' + body + "</g>")
    return SVG_HEAD + inner + "</svg>"


# ---------------------------------------------------------------- 勇士 8 个
def wizard(rng):
    body = "#5b8ff9"
    accent = "#ffd166"
    f = []
    f += frag_fill([(170, 38), (118, 122), (228, 118)], body, rng, hatch=2)
    f += frag_ink([(170, 38), (118, 122), (228, 118)], rng, close=True)
    f += frag_ink([(126, 116), (160, 108), (206, 112), (222, 118)], rng, width=3.4)
    f += frag_fill([(205, 52), (210, 66), (224, 68), (213, 77), (217, 91), (205, 82), (193, 90), (197, 76), (186, 67), (200, 66)], accent, rng, hatch=0)
    f += frag_ink([(170, 38), (124, 118)], rng, width=3)
    f += frag_fill(egg(168, 168, 46, 44, 7), "#ffdcb8", rng, hatch=1)
    f += frag_ink(egg(168, 168, 46, 44, 7), rng, close=True)
    f += frag_fill([(128, 218), (212, 214), (254, 402), (88, 406)], body, rng, hatch=4)
    f += frag_ink([(128, 218), (212, 214), (254, 402), (88, 406)], rng, close=True)
    f += frag_line([(130, 250), (102, 300), (96, 330)], rng)
    f += frag_line([(212, 248), (248, 236), (262, 226)], rng)
    f += frag_line([(262, 226), (276, 186), (282, 166)], rng, width=5)
    f += frag_fill([(282, 138), (286, 152), (300, 154), (289, 163), (293, 177), (281, 168), (269, 176), (273, 162), (262, 153), (276, 152)], accent, rng, hatch=0)
    f += frag_ink([(170, 40), (168, 44)], rng, width=2.6) if False else []
    f += frag_dot(152, 164, 3.6, rng)
    f += frag_dot(186, 161, 3.6, rng)
    f += frag_line([(154, 184), (168, 190), (182, 182)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(142, 404), (142, 416)], rng, width=4)
    f += frag_line([(200, 404), (202, 417)], rng, width=4)
    return f


def superhero(rng):
    cape = "#e05a4f"
    bolt = "#4dabf7"
    suit = "#f3efe3"
    f = []
    f += frag_fill([(150, 150), (58, 224), (92, 336), (246, 338), (288, 214), (216, 146)], cape, rng, hatch=4)
    f += frag_ink([(150, 150), (58, 224), (92, 336), (246, 338), (288, 214), (216, 146)], rng, close=True)
    f += frag_fill(egg(170, 122, 42, 40, 7), "#ffdcb8", rng, hatch=1)
    f += frag_ink(egg(170, 122, 42, 40, 7), rng, close=True)
    f += frag_fill([(128, 166), (214, 164), (224, 332), (120, 334)], suit, rng, hatch=2)
    f += frag_ink([(128, 166), (214, 164), (224, 332), (120, 334)], rng, close=True)
    f += frag_fill([(188, 190), (162, 238), (182, 236), (156, 288), (206, 226), (184, 228), (208, 188)], bolt, rng, hatch=1)
    f += frag_ink([(188, 190), (162, 238), (182, 236), (156, 288), (206, 226), (184, 228), (208, 188)], rng, close=True, width=3.6)
    f += frag_line([(128, 186), (104, 250), (100, 300)], rng)
    f += frag_line([(214, 184), (238, 248), (242, 298)], rng)
    f += frag_fill([(140, 334), (168, 334), (166, 410), (142, 410)], cape, rng, hatch=1)
    f += frag_fill([(180, 334), (208, 334), (210, 412), (184, 412)], cape, rng, hatch=1)
    f += frag_ink([(140, 334), (168, 334), (166, 410), (142, 410)], rng, close=True)
    f += frag_ink([(180, 334), (208, 334), (210, 412), (184, 412)], rng, close=True)
    f += frag_dot(156, 118, 3.6, rng)
    f += frag_dot(188, 116, 3.6, rng)
    f += frag_line([(158, 140), (172, 146), (186, 138)], rng, width=2.6, color=INK_SOFT)
    return f


def astronaut(rng):
    suit = "#845ef7"
    helmet = "#f1eee1"
    visor = "#5b8ff9"
    f = []
    f += frag_fill([(86, 192), (124, 186), (126, 322), (84, 318)], "#c9cbd8", rng, hatch=2)
    f += frag_ink([(86, 192), (124, 186), (126, 322), (84, 318)], rng, close=True)
    f += frag_fill([(122, 192), (224, 190), (238, 360), (106, 364)], suit, rng, hatch=4)
    f += frag_ink([(122, 192), (224, 190), (238, 360), (106, 364)], rng, close=True)
    f += frag_fill([(140, 240), (206, 238), (208, 288), (142, 290)], helmet, rng, hatch=1)
    f += frag_ink([(140, 240), (206, 238), (208, 288), (142, 290)], rng, close=True, width=3.4)
    f += frag_fill(egg(172, 130, 58, 55, 7), helmet, rng, hatch=2)
    f += frag_ink(egg(172, 130, 58, 55, 7), rng, close=True)
    f += frag_fill([(138, 108), (208, 106), (216, 160), (136, 162)], visor, rng, hatch=2)
    f += frag_ink([(138, 108), (208, 106), (216, 160), (136, 162)], rng, close=True)
    f += frag_line([(172, 72), (182, 52)], rng)
    f += frag_dot(184, 46, 4.5, rng)
    f += frag_line([(146, 124), (160, 122)], rng, width=3, color=INK_SOFT)
    f += frag_line([(190, 122), (204, 126)], rng, width=3, color=INK_SOFT)
    f += frag_line([(138, 362), (140, 408)], rng, width=4.5)
    f += frag_line([(208, 362), (210, 410)], rng, width=4.5)
    f += frag_line([(128, 408), (156, 408)], rng, width=4)
    f += frag_line([(198, 410), (226, 410)], rng, width=4)
    return f


def detective(rng):
    coat = "#495057"
    accent = "#f4db6a"
    f = []
    f += frag_fill([(120, 112), (170, 66), (224, 114), (204, 130), (140, 132)], coat, rng, hatch=2)
    f += frag_ink([(120, 112), (170, 66), (224, 114), (204, 130), (140, 132)], rng, close=True)
    f += frag_fill([(116, 118), (98, 140), (128, 144)], coat, rng, hatch=1)
    f += frag_fill([(226, 116), (244, 138), (214, 142)], coat, rng, hatch=1)
    f += frag_fill(egg(170, 162, 40, 38, 7), "#ffdcb8", rng, hatch=1)
    f += frag_ink(egg(170, 162, 40, 38, 7), rng, close=True)
    f += frag_fill([(118, 206), (224, 204), (248, 382), (96, 386)], coat, rng, hatch=4)
    f += frag_ink([(118, 206), (224, 204), (248, 382), (96, 386)], rng, close=True)
    f += frag_fill([(140, 210), (202, 208), (196, 232), (146, 234)], accent, rng, hatch=1)
    f += frag_line([(122, 250), (98, 312)], rng)
    f += frag_line([(222, 248), (252, 282), (258, 296)], rng)
    f += frag_fill(egg(280, 262, 25, 24, 7), "#ffe9a8", rng, hatch=1)
    f += frag_ink(egg(280, 262, 25, 24, 7), rng, close=True, bold=True)
    f += frag_line([(266, 284), (248, 324), (244, 334)], rng, width=5)
    f += frag_dot(156, 158, 3.6, rng)
    f += frag_dot(186, 156, 3.6, rng)
    f += frag_line([(158, 180), (170, 185), (184, 178)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(142, 384), (144, 412)], rng, width=4.5)
    f += frag_line([(204, 384), (206, 413)], rng, width=4.5)
    return f


def cat_scholar(rng):
    fur = "#f59e0b"
    cream = "#fff3bf"
    f = []
    f += frag_fill([(118, 108), (106, 56), (152, 94)], fur, rng, hatch=1)
    f += frag_fill([(220, 106), (234, 54), (188, 92)], fur, rng, hatch=1)
    f += frag_ink([(118, 108), (106, 56), (152, 94)], rng, close=True)
    f += frag_ink([(220, 106), (234, 54), (188, 92)], rng, close=True)
    f += frag_fill([(118, 88), (170, 62), (224, 88), (170, 108)], INK, rng, hatch=1)
    f += frag_ink([(118, 88), (170, 62), (224, 88), (170, 108)], rng, close=True)
    f += frag_line([(224, 88), (244, 122)], rng, width=3.2)
    f += frag_dot(246, 128, 5, rng)
    f += frag_fill(egg(168, 142, 55, 49, 7), fur, rng, hatch=3)
    f += frag_ink(egg(168, 142, 55, 49, 7), rng, close=True)
    f += frag_fill(egg(168, 160, 27, 19, 6), cream, rng, hatch=1)
    f += frag_dot(150, 138, 4, rng)
    f += frag_dot(188, 136, 4, rng)
    f += frag_line([(162, 156), (168, 160), (175, 155)], rng, width=2.8, color=INK_SOFT)
    f += frag_line([(118, 150), (92, 146)], rng, width=2.4, color=INK_SOFT)
    f += frag_line([(118, 160), (94, 164)], rng, width=2.4, color=INK_SOFT)
    f += frag_line([(222, 148), (248, 144)], rng, width=2.4, color=INK_SOFT)
    f += frag_line([(222, 158), (246, 162)], rng, width=2.4, color=INK_SOFT)
    f += frag_fill([(128, 194), (212, 192), (226, 342), (114, 346)], fur, rng, hatch=3)
    f += frag_ink([(128, 194), (212, 192), (226, 342), (114, 346)], rng, close=True)
    f += frag_line([(226, 300), (272, 258), (290, 302), (272, 332)], rng, width=4.5)
    f += frag_line([(140, 346), (140, 410)], rng, width=4.5)
    f += frag_line([(200, 346), (202, 411)], rng, width=4.5)
    return f


def fox_doctor(rng):
    fur = "#f76707"
    white = "#ffffff"
    f = []
    f += frag_fill([(112, 112), (96, 44), (154, 90)], fur, rng, hatch=1)
    f += frag_fill([(232, 110), (248, 42), (192, 88)], fur, rng, hatch=1)
    f += frag_ink([(112, 112), (96, 44), (154, 90)], rng, close=True)
    f += frag_ink([(232, 110), (248, 42), (192, 88)], rng, close=True)
    f += frag_fill(egg(170, 142, 53, 47, 7), fur, rng, hatch=3)
    f += frag_ink(egg(170, 142, 53, 47, 7), rng, close=True)
    f += frag_fill([(140, 152), (202, 150), (172, 192)], white, rng, hatch=1)
    f += frag_ink([(140, 152), (202, 150), (172, 192)], rng, close=True, width=3.2)
    f += frag_dot(171, 156, 3.6, rng)
    f += frag_ink(egg(149, 134, 16, 15, 7), rng, bold=True, width=3.4)
    f += frag_ink(egg(196, 132, 16, 15, 7), rng, bold=True, width=3.4)
    f += frag_line([(165, 132), (180, 131)], rng, width=3)
    f += frag_fill([(130, 196), (210, 194), (224, 346), (116, 348)], fur, rng, hatch=3)
    f += frag_ink([(130, 196), (210, 194), (224, 346), (116, 348)], rng, close=True)
    f += frag_fill([(216, 268), (272, 262), (274, 314), (220, 318)], "#d79a55", rng, hatch=1)
    f += frag_ink([(216, 268), (272, 262), (274, 314), (220, 318)], rng, close=True, width=3.2)
    f += frag_line([(245, 264), (247, 314)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(212, 236), (224, 262)], rng)
    f += frag_line([(142, 348), (142, 411)], rng, width=4.5)
    f += frag_line([(202, 348), (204, 412)], rng, width=4.5)
    return f


def panda_student(rng):
    white = "#f8f9fa"
    dark = "#343a40"
    f = []
    f += frag_fill([(228, 232), (270, 228), (272, 304), (230, 306)], dark, rng, hatch=1)
    f += frag_ink([(228, 232), (270, 228), (272, 304), (230, 306)], rng, close=True)
    f += frag_fill(egg(126, 90, 17, 16, 6), dark, rng, hatch=0)
    f += frag_fill(egg(214, 88, 17, 16, 6), dark, rng, hatch=0)
    f += frag_fill(egg(170, 132, 53, 49, 7), white, rng, hatch=1)
    f += frag_ink(egg(170, 132, 53, 49, 7), rng, close=True)
    f += frag_fill(egg(148, 130, 14, 18, 6), dark, rng, hatch=0)
    f += frag_fill(egg(192, 128, 14, 18, 6), dark, rng, hatch=0)
    f += frag_dot(148, 134, 3.4, rng, color=white)
    f += frag_dot(192, 132, 3.4, rng, color=white)
    f += frag_dot(170, 154, 4.2, rng)
    f += frag_line([(158, 170), (170, 176), (183, 168)], rng, width=2.6, color=INK_SOFT)
    f += frag_fill(egg(170, 292, 63, 66, 8), white, rng, hatch=2)
    f += frag_ink(egg(170, 292, 63, 66, 8), rng, close=True)
    f += frag_line([(112, 250), (98, 300), (100, 330)], rng, width=5)
    f += frag_line([(228, 248), (244, 298), (242, 328)], rng, width=5)
    f += frag_line([(138, 348), (136, 406)], rng, width=5)
    f += frag_line([(204, 348), (206, 407)], rng, width=5)
    return f


def tiger_cub(rng):
    fur = "#ffa94d"
    dark = "#3b2a1a"
    f = []
    f += frag_fill([(122, 104), (108, 62), (152, 92)], fur, rng, hatch=1)
    f += frag_fill([(218, 102), (234, 60), (190, 90)], fur, rng, hatch=1)
    f += frag_ink([(122, 104), (108, 62), (152, 92)], rng, close=True)
    f += frag_ink([(218, 102), (234, 60), (190, 90)], rng, close=True)
    f += frag_fill(egg(170, 130, 51, 47, 7), fur, rng, hatch=3)
    f += frag_ink(egg(170, 130, 51, 47, 7), rng, close=True)
    f += frag_line([(140, 96), (146, 110)], rng, width=3, color=dark)
    f += frag_line([(170, 90), (171, 106)], rng, width=3, color=dark)
    f += frag_line([(200, 96), (194, 110)], rng, width=3, color=dark)
    f += frag_fill(egg(170, 150, 26, 18, 6), "#ffe8c2", rng, hatch=1)
    f += frag_dot(152, 128, 4, rng)
    f += frag_dot(190, 126, 4, rng)
    f += frag_line([(162, 148), (170, 152), (179, 146)], rng, width=2.8, color=INK_SOFT)
    f += frag_fill([(128, 184), (214, 182), (228, 338), (114, 342)], fur, rng, hatch=3)
    f += frag_ink([(128, 184), (214, 182), (228, 338), (114, 342)], rng, close=True)
    f += frag_line([(130, 218), (210, 214)], rng, width=3, color=dark)
    f += frag_line([(128, 252), (212, 248)], rng, width=3, color=dark)
    f += frag_fill([(156, 272), (188, 270), (186, 296), (172, 308), (158, 296)], "#8ad4bc", rng, hatch=1)
    f += frag_ink([(156, 272), (188, 270), (186, 296), (172, 308), (158, 296)], rng, close=True, width=3.2)
    f += frag_line([(142, 342), (142, 410)], rng, width=4.5)
    f += frag_line([(204, 342), (206, 411)], rng, width=4.5)
    return f


# ---------------------------------------------------------------- 怪物 8 个
def letter_blob(rng):
    body = "#8b7cf6"
    accent = "#f7c948"
    f = []
    f += frag_fill(egg(170, 240, 86, 92, 8), body, rng, hatch=5)
    f += frag_ink(egg(170, 240, 86, 92, 8), rng, close=True)
    f += frag_line([(170, 148), (182, 118)], rng, width=4.5)
    f += frag_line([(140, 156), (128, 128)], rng, width=4.5)
    f += frag_line([(110, 250), (78, 226), (64, 252)], rng, width=4.5)
    f += frag_line([(232, 248), (266, 224), (282, 250)], rng, width=4.5)
    f += frag_line([(140, 328), (136, 402)], rng, width=5)
    f += frag_line([(206, 328), (210, 404)], rng, width=5)
    f += frag_line([(120, 404), (158, 404)], rng, width=4)
    f += frag_line([(192, 406), (230, 406)], rng, width=4)
    f += frag_fill([(150, 288), (171, 196), (196, 290), (182, 290), (172, 246), (162, 288)], accent, rng, hatch=1)
    f += frag_ink([(150, 288), (171, 196), (196, 290)], rng, bold=True, width=4.6)
    f += frag_line([(158, 258), (188, 256)], rng, width=4)
    f += frag_dot(120, 214, 4.2, rng)
    f += frag_dot(222, 210, 4.2, rng)
    f += frag_line([(146, 322), (170, 330), (196, 320)], rng, width=3, color=INK_SOFT)
    return f


def dino(rng):
    body = "#56b97a"
    belly = "#f2e6c8"
    f = []
    f += frag_fill([(112, 250), (232, 240), (252, 400), (120, 408)], body, rng, hatch=4)
    f += frag_ink([(112, 250), (232, 240), (252, 400), (120, 408)], rng, close=True)
    f += frag_fill([(208, 242), (252, 142), (302, 120), (312, 162), (272, 192), (246, 246)], body, rng, hatch=2)
    f += frag_ink([(208, 242), (252, 142), (302, 120), (312, 162), (272, 192), (246, 246)], rng, close=True)
    f += frag_line([(292, 150), (306, 156)], rng, width=3, color=INK_SOFT)
    f += frag_dot(288, 142, 4, rng)
    f += frag_fill([(112, 246), (132, 208), (152, 244), (172, 204), (192, 240), (212, 202), (232, 240)], belly, rng, hatch=1)
    f += frag_ink([(112, 246), (132, 208), (152, 244), (172, 204), (192, 240), (212, 202), (232, 240)], rng, width=3.4)
    f += frag_fill([(112, 300), (58, 332), (42, 300), (68, 268), (110, 262)], body, rng, hatch=2)
    f += frag_ink([(112, 300), (58, 332), (42, 300), (68, 268), (110, 262)], rng, close=True)
    f += frag_line([(146, 312), (150, 356)], rng, width=2.8, color=INK_SOFT)
    f += frag_line([(190, 310), (194, 354)], rng, width=2.8, color=INK_SOFT)
    f += frag_line([(140, 408), (140, 418)], rng, width=4)
    f += frag_line([(216, 406), (218, 417)], rng, width=4)
    return f


def word_wolf(rng):
    fur = "#7f8c9b"
    light = "#e8eef5"
    f = []
    f += frag_fill([(124, 120), (110, 58), (152, 96)], fur, rng, hatch=1)
    f += frag_fill([(222, 118), (240, 56), (196, 94)], fur, rng, hatch=1)
    f += frag_ink([(124, 120), (110, 58), (152, 96)], rng, close=True)
    f += frag_ink([(222, 118), (240, 56), (196, 94)], rng, close=True)
    f += frag_fill([(120, 122), (170, 82), (226, 120), (214, 172), (170, 192), (126, 174)], fur, rng, hatch=2)
    f += frag_ink([(120, 122), (170, 82), (226, 120), (214, 172), (170, 192), (126, 174)], rng, close=True)
    f += frag_fill([(150, 152), (208, 148), (200, 180), (160, 186)], light, rng, hatch=1)
    f += frag_ink([(150, 152), (208, 148), (200, 180), (160, 186)], rng, close=True, width=3)
    f += frag_dot(178, 156, 4, rng)
    f += frag_dot(148, 128, 4, rng)
    f += frag_dot(196, 126, 4, rng)
    f += frag_line([(150, 172), (168, 178), (186, 170)], rng, width=2.8, color=INK_SOFT)
    f += frag_fill([(122, 194), (218, 192), (240, 372), (104, 376)], fur, rng, hatch=4)
    f += frag_ink([(122, 194), (218, 192), (240, 372), (104, 376)], rng, close=True)
    f += frag_fill([(140, 244), (212, 240), (224, 362), (128, 366)], light, rng, hatch=2)
    f += frag_ink([(140, 244), (212, 240), (224, 362), (128, 366)], rng, close=True, width=3.2)
    f += frag_line([(240, 300), (288, 262), (302, 306), (284, 334)], rng, width=4.5)
    f += frag_line([(140, 376), (140, 410)], rng, width=4.5)
    f += frag_line([(206, 374), (208, 411)], rng, width=4.5)
    return f


def sentence_spider(rng):
    body = "#4f5b6e"
    red = "#f55f5f"
    f = []
    legs_l = [[(96, 202), (52, 168), (30, 212)], [(90, 234), (42, 236), (22, 286)],
             [(94, 268), (46, 292), (36, 340)], [(104, 296), (66, 332), (62, 378)]]
    legs_r = [[(246, 200), (290, 166), (312, 210)], [(252, 232), (300, 234), (320, 284)],
             [(248, 266), (296, 290), (306, 338)], [(238, 294), (276, 330), (280, 376)]]
    for leg in legs_l + legs_r:
        f += frag_ink(leg, rng, bold=True, width=4.8, over=3.5)
    f += frag_fill(egg(171, 238, 80, 76, 8), body, rng, hatch=4)
    f += frag_ink(egg(171, 238, 80, 76, 8), rng, close=True)
    f += frag_line([(120, 214), (171, 236), (222, 212)], rng, width=3.2, color=red)
    f += frag_line([(112, 248), (171, 268), (230, 246)], rng, width=3.2, color=red)
    f += frag_dot(146, 196, 4.2, rng, color=red)
    f += frag_dot(196, 194, 4.2, rng, color=red)
    f += frag_dot(158, 212, 3.2, rng, color=red)
    f += frag_dot(184, 210, 3.2, rng, color=red)
    f += frag_line([(160, 244), (171, 252), (182, 242)], rng, width=2.8, color=INK_SOFT)
    return f


def grammar_dragon(rng):
    body = "#e05a4f"
    gold = "#ffd166"
    f = []
    f += frag_fill([(132, 222), (62, 122), (122, 152), (106, 100), (178, 182)], gold, rng, hatch=3)
    f += frag_ink([(132, 222), (62, 122), (122, 152), (106, 100), (178, 182)], rng, close=True)
    f += frag_fill([(120, 244), (226, 238), (246, 398), (114, 402)], body, rng, hatch=4)
    f += frag_ink([(120, 244), (226, 238), (246, 398), (114, 402)], rng, close=True)
    f += frag_fill([(210, 240), (254, 144), (306, 124), (314, 166), (274, 194), (248, 244)], body, rng, hatch=2)
    f += frag_ink([(210, 240), (254, 144), (306, 124), (314, 166), (274, 194), (248, 244)], rng, close=True)
    f += frag_line([(288, 128), (298, 96)], rng, width=4.5)
    f += frag_dot(292, 146, 4, rng)
    f += frag_line([(300, 158), (312, 162)], rng, width=3, color=INK_SOFT)
    f += frag_fill([(122, 240), (142, 206), (162, 238), (182, 204), (202, 236), (222, 202)], gold, rng, hatch=1)
    f += frag_ink([(122, 240), (142, 206), (162, 238), (182, 204), (202, 236), (222, 202)], rng, width=3.4)
    f += frag_fill([(118, 320), (56, 352), (42, 318), (70, 288), (114, 284)], body, rng, hatch=2)
    f += frag_ink([(118, 320), (56, 352), (42, 318), (70, 288), (114, 284)], rng, close=True)
    f += frag_line([(146, 312), (150, 352)], rng, width=2.8, color=INK_SOFT)
    f += frag_line([(192, 310), (196, 350)], rng, width=2.8, color=INK_SOFT)
    f += frag_line([(142, 402), (142, 416)], rng, width=4)
    f += frag_line([(214, 400), (216, 415)], rng, width=4)
    return f


def listening_owl(rng):
    body = "#b57a4a"
    cream = "#ffe0a3"
    f = []
    f += frag_fill([(110, 92), (100, 52), (138, 80)], body, rng, hatch=1)
    f += frag_fill([(232, 90), (244, 50), (206, 78)], body, rng, hatch=1)
    f += frag_ink([(110, 92), (100, 52), (138, 80)], rng, close=True)
    f += frag_ink([(232, 90), (244, 50), (206, 78)], rng, close=True)
    f += frag_fill(egg(170, 142, 70, 64, 8), body, rng, hatch=3)
    f += frag_ink(egg(170, 142, 70, 64, 8), rng, close=True)
    f += frag_fill(egg(140, 136, 27, 27, 7), cream, rng, hatch=1)
    f += frag_fill(egg(202, 134, 27, 27, 7), cream, rng, hatch=1)
    f += frag_ink(egg(140, 136, 27, 27, 7), rng, close=True, width=3.4)
    f += frag_ink(egg(202, 134, 27, 27, 7), rng, close=True, width=3.4)
    f += frag_dot(141, 137, 6, rng)
    f += frag_dot(202, 135, 6, rng)
    f += frag_fill([(164, 162), (180, 186), (158, 184)], "#d79a55", rng, hatch=0)
    f += frag_ink([(164, 162), (180, 186), (158, 184)], rng, close=True, width=3)
    f += frag_line([(98, 116), (170, 60), (242, 112)], rng, width=5.5)
    f += frag_fill(egg(96, 142, 16, 21, 6), "#4f5b6e", rng, hatch=1)
    f += frag_fill(egg(246, 140, 16, 21, 6), "#4f5b6e", rng, hatch=1)
    f += frag_ink(egg(96, 142, 16, 21, 6), rng, close=True, width=3.2)
    f += frag_ink(egg(246, 140, 16, 21, 6), rng, close=True, width=3.2)
    f += frag_fill([(128, 202), (214, 200), (230, 348), (112, 352)], body, rng, hatch=4)
    f += frag_ink([(128, 202), (214, 200), (230, 348), (112, 352)], rng, close=True)
    f += frag_fill(egg(171, 276, 40, 46, 7), cream, rng, hatch=2)
    f += frag_ink(egg(171, 276, 40, 46, 7), rng, close=True, width=3.2)
    f += frag_line([(112, 240), (84, 268), (92, 300), (116, 310)], rng, width=4)
    f += frag_line([(230, 238), (258, 266), (250, 298), (226, 308)], rng, width=4)
    f += frag_line([(140, 352), (134, 408)], rng, width=4)
    f += frag_line([(200, 352), (206, 408)], rng, width=4)
    f += frag_line([(118, 410), (156, 408)], rng, width=3.4)
    f += frag_line([(190, 410), (228, 408)], rng, width=3.4)
    return f


def translate_octopus(rng):
    body = "#d2679b"
    pink = "#ffd1e5"
    f = []
    arms = [[(104, 226), (86, 292), (108, 356), (92, 400)],
            [(138, 240), (122, 312), (142, 380), (130, 414)],
            [(171, 246), (172, 320), (162, 392)],
            [(204, 242), (216, 308), (198, 376), (212, 412)],
            [(236, 230), (256, 296), (238, 358), (252, 398)]]
    for arm in arms:
        f += frag_ink(arm, rng, bold=True, width=7, over=3)
    f += frag_fill(egg(170, 168, 80, 74, 8), body, rng, hatch=4)
    f += frag_ink(egg(170, 168, 80, 74, 8), rng, close=True)
    f += frag_dot(146, 158, 5.5, rng)
    f += frag_dot(196, 156, 5.5, rng)
    f += frag_line([(156, 190), (170, 198), (185, 188)], rng, width=3, color=INK_SOFT)
    f += frag_fill(egg(122, 186, 12, 10, 6), pink, rng, hatch=0)
    f += frag_fill(egg(220, 184, 12, 10, 6), pink, rng, hatch=0)
    f += frag_fill(egg(278, 108, 32, 27, 7), "#fdf8e9", rng, hatch=1)
    f += frag_ink(egg(278, 108, 32, 27, 7), rng, close=True)
    f += frag_line([(268, 116), (276, 96), (285, 117)], rng, width=3.4)
    f += frag_line([(271, 108), (282, 107)], rng, width=3)
    for x, y in [(96, 320), (126, 350), (158, 366), (192, 348), (224, 322)]:
        f += frag_dot(x, y, 3.4, rng, color=pink)
    return f


def rainbow_unicorn(rng):
    body = "#f4f0ff"
    gold = "#ffc857"
    rainbow = ["#d79a55", "#8ad4bc", "#f2cf83"]
    f = []
    f += frag_fill([(215, 242), (252, 152), (292, 122), (306, 168), (272, 208), (246, 246)], body, rng, hatch=2)
    f += frag_ink([(215, 242), (252, 152), (292, 122), (306, 168), (272, 208), (246, 246)], rng, close=True)
    f += frag_fill([(112, 242), (232, 236), (244, 352), (114, 356)], body, rng, hatch=3)
    f += frag_ink([(112, 242), (232, 236), (244, 352), (114, 356)], rng, close=True)
    f += frag_dot(282, 142, 4, rng)
    f += frag_line([(296, 152), (308, 156)], rng, width=3, color=INK_SOFT)
    mane_pts = [(244, 150), (218, 138), (236, 128), (210, 118), (230, 106)]
    f += frag_ink(mane_pts, rng, width=4.2)
    for i, seg in enumerate([(mane_pts[j], mane_pts[j + 1]) for j in range(len(mane_pts) - 1)]):
        f += frag_line([seg[0], seg[1]], rng, width=4.2, color=rainbow[i % 3])
    f += frag_fill([(284, 122), (295, 56), (304, 122)], gold, rng, hatch=1)
    f += frag_ink([(284, 122), (295, 56), (304, 122)], rng, close=True, width=3.4)
    f += frag_line([(287, 106), (301, 104)], rng, width=2.6, color=darker(gold))
    f += frag_line([(289, 90), (299, 88)], rng, width=2.6, color=darker(gold))
    tail = [(112, 262), (62, 232), (76, 282), (44, 302)]
    for j in range(len(tail) - 1):
        f += frag_line([tail[j], tail[j + 1]], rng, width=4.4, color=rainbow[j % 3])
    f += frag_ink(tail, rng, width=3.6)
    for x in (132, 164, 200, 230):
        f += frag_line([(x, 354), (x + rng.uniform(-3, 3), 410)], rng, width=4.4)
        f += frag_line([(x - 13, 412), (x + 13, 412)], rng, width=3.4)
    return f


# ---------------------------------------------------------------- 勇士第二批 8 个
def legs2(rng, x1=142, x2=204, top=342, bottom=410, width=4.5):
    """两条腿 + 脚底横线，重复结构但每次都抖得不一样。"""
    f = frag_line([(x1, top), (x1 + rng.uniform(-2.5, 2.5), bottom)], rng, width=width)
    f += frag_line([(x2, top), (x2 + rng.uniform(-2.5, 2.5), bottom + rng.uniform(-1, 2))], rng, width=width)
    f += frag_line([(x1 - 14, bottom + 3), (x1 + 14, bottom + 3)], rng, width=3.4)
    f += frag_line([(x2 - 14, bottom + 4), (x2 + 14, bottom + 4)], rng, width=3.4)
    return f


def knight(rng):
    steel = "#9fb3c8"
    crest = "#e05a4f"
    blade = "#e4ecf5"
    f = []
    # 披风先画，被身体压住（层次感）
    f += frag_fill([(146, 176), (64, 232), (88, 344), (212, 346), (246, 222), (200, 172)], crest, rng, hatch=4)
    f += frag_ink([(146, 176), (64, 232), (88, 344), (212, 346), (246, 222), (200, 172)], rng, close=True)
    # 头盔 + 盔缨
    f += frag_fill(egg(170, 128, 46, 44, 7), steel, rng, hatch=2)
    f += frag_ink(egg(170, 128, 46, 44, 7), rng, close=True)
    f += frag_fill([(166, 88), (150, 44), (182, 36), (198, 60), (188, 88)], crest, rng, hatch=1)
    f += frag_ink([(166, 88), (150, 44), (182, 36), (198, 60), (188, 88)], rng, close=True)
    # 面罩缝 + 眼
    f += frag_line([(134, 126), (208, 121)], rng, width=3.4)
    f += frag_dot(154, 141, 3.6, rng)
    f += frag_dot(188, 139, 3.6, rng)
    # 铠甲躯干 + 胸前 V 纹
    f += frag_fill([(128, 190), (214, 188), (232, 338), (112, 342)], steel, rng, hatch=3)
    f += frag_ink([(128, 190), (214, 188), (232, 338), (112, 342)], rng, close=True)
    f += frag_line([(138, 214), (172, 246), (206, 212)], rng, width=3.2)
    # 裙甲
    f += frag_fill([(118, 336), (226, 334), (234, 384), (110, 388)], steel, rng, hatch=2)
    f += frag_ink([(118, 336), (226, 334), (234, 384), (110, 388)], rng, close=True)
    # 手臂
    f += frag_line([(128, 212), (98, 244)], rng)
    f += frag_line([(214, 210), (244, 238)], rng)
    # 盾（左手）+ 十字
    f += frag_fill([(84, 236), (130, 228), (136, 306), (106, 338), (76, 300)], "#5b8ff9", rng, hatch=2)
    f += frag_ink([(84, 236), (130, 228), (136, 306), (106, 338), (76, 300)], rng, close=True)
    f += frag_line([(90, 282), (132, 280)], rng, width=3, color="#fdf8e9")
    f += frag_line([(110, 246), (112, 316)], rng, width=3, color="#fdf8e9")
    # 剑（右手，指向怪物）
    f += frag_fill([(246, 248), (300, 154), (312, 162), (258, 254)], blade, rng, hatch=1)
    f += frag_ink([(246, 248), (300, 154), (312, 162), (258, 254)], rng, close=True, width=3.4)
    f += frag_line([(240, 254), (266, 240)], rng, width=4.2)
    f += legs2(rng, top=384, bottom=412)
    return f


def mermaid(rng):
    tail = "#2f9e8f"
    hair = "#56b97a"
    gold = "#f7c948"
    f = []
    # 鱼尾（下摆扇形）
    f += frag_fill([(122, 244), (224, 240), (246, 372), (288, 402), (216, 412), (160, 414), (96, 404), (114, 372)], tail, rng, hatch=4)
    f += frag_ink([(122, 244), (224, 240), (246, 372), (288, 402), (216, 412), (160, 414), (96, 404), (114, 372)], rng, close=True)
    f += frag_line([(128, 300), (232, 296)], rng, width=2.8, color=INK_SOFT)
    f += frag_line([(124, 340), (238, 336)], rng, width=2.8, color=INK_SOFT)
    # 头发（头两侧一大坨）
    f += frag_fill([(112, 118), (92, 202), (128, 214), (124, 148)], hair, rng, hatch=2)
    f += frag_ink([(112, 118), (92, 202), (128, 214), (124, 148)], rng, close=True)
    f += frag_fill([(228, 116), (248, 200), (212, 212), (218, 146)], hair, rng, hatch=2)
    f += frag_ink([(228, 116), (248, 200), (212, 212), (218, 146)], rng, close=True)
    # 头
    f += frag_fill(egg(170, 138, 45, 43, 7), "#ffdcb8", rng, hatch=1)
    f += frag_ink(egg(170, 138, 45, 43, 7), rng, close=True)
    f += frag_dot(154, 134, 3.6, rng)
    f += frag_dot(188, 132, 3.6, rng)
    f += frag_line([(158, 158), (170, 163), (183, 156)], rng, width=2.6, color=INK_SOFT)
    # 贝壳上衣
    f += frag_fill(egg(146, 212, 21, 18, 6), "#ffd1e5", rng, hatch=1)
    f += frag_ink(egg(146, 212, 21, 18, 6), rng, close=True, width=3.2)
    f += frag_fill(egg(196, 210, 21, 18, 6), "#ffd1e5", rng, hatch=1)
    f += frag_ink(egg(196, 210, 21, 18, 6), rng, close=True, width=3.2)
    f += frag_line([(124, 214), (104, 242)], rng)
    f += frag_line([(218, 210), (240, 236)], rng)
    # 海星
    star = [(286, 122), (296, 144), (320, 146), (302, 161), (309, 184), (286, 169), (263, 184), (271, 161), (252, 146), (277, 144)]
    f += frag_fill(star, gold, rng, hatch=1)
    f += frag_ink(star, rng, close=True, width=3.4)
    # 泡泡
    for bx, by, br in [(84, 108, 8), (108, 74, 6), (72, 158, 5)]:
        f += frag_ink(egg(bx, by, br, br - 1, 6), rng, close=True, width=2.6, soft=True)
    return f


def robot(rng):
    steel = "#c9cfd8"
    red = "#f55f5f"
    f = []
    # 方脑袋 + 天线
    f += frag_fill([(124, 96), (218, 92), (226, 176), (122, 180)], steel, rng, hatch=2)
    f += frag_ink([(124, 96), (218, 92), (226, 176), (122, 180)], rng, close=True)
    f += frag_line([(172, 92), (178, 56)], rng, width=3.6)
    f += frag_dot(180, 50, 5, rng, color=red)
    # 圆眼 + 栅格嘴
    f += frag_fill(egg(148, 130, 16, 16, 7), "#ffe9a8", rng, hatch=0)
    f += frag_ink(egg(148, 130, 16, 16, 7), rng, close=True, width=3.4)
    f += frag_fill(egg(194, 128, 16, 16, 7), "#ffe9a8", rng, hatch=0)
    f += frag_ink(egg(194, 128, 16, 16, 7), rng, close=True, width=3.4)
    f += frag_dot(148, 130, 6, rng)
    f += frag_dot(194, 128, 6, rng)
    for gx in (154, 166, 178, 190):
        f += frag_line([(gx, 156), (gx + rng.uniform(-1, 1), 168)], rng, width=2.8, color=INK_SOFT)
    # 脖子 + 躯干
    f += frag_line([(162, 180), (164, 198)], rng, width=4)
    f += frag_line([(188, 178), (186, 196)], rng, width=4)
    f += frag_fill([(118, 200), (226, 198), (240, 336), (108, 340)], steel, rng, hatch=4)
    f += frag_ink([(118, 200), (226, 198), (240, 336), (108, 340)], rng, close=True)
    # 胸前面板 + 螺栓
    f += frag_fill([(148, 232), (202, 230), (204, 276), (146, 278)], red, rng, hatch=1)
    f += frag_ink([(148, 232), (202, 230), (204, 276), (146, 278)], rng, close=True, width=3.2)
    for bx, by in [(128, 210), (218, 208), (130, 322), (222, 320)]:
        f += frag_dot(bx, by, 3.4, rng)
    # 分段手臂 + 夹爪
    f += frag_line([(118, 222), (84, 250), (88, 292)], rng, width=6)
    f += frag_line([(88, 292), (72, 312)], rng, width=4)
    f += frag_line([(88, 292), (102, 314)], rng, width=4)
    f += frag_line([(226, 220), (262, 246), (258, 288)], rng, width=6)
    f += frag_line([(258, 288), (244, 310)], rng, width=4)
    f += frag_line([(258, 288), (274, 308)], rng, width=4)
    # 腿 + 横脚板
    f += frag_line([(142, 340), (140, 404)], rng, width=6.5)
    f += frag_line([(206, 340), (208, 404)], rng, width=6.5)
    f += frag_line([(120, 406), (166, 406)], rng, width=4.5)
    f += frag_line([(186, 407), (232, 407)], rng, width=4.5)
    return f


def chef(rng):
    toque = "#fff8ec"
    apron = "#8ad4bc"
    tray = "#d79a55"
    f = []
    # 厨师帽（云朵状）+ 帽带
    f += frag_fill([(122, 98), (112, 46), (152, 30), (172, 22), (198, 32), (234, 48), (224, 100)], toque, rng, hatch=2)
    f += frag_ink([(122, 98), (112, 46), (152, 30), (172, 22), (198, 32), (234, 48), (224, 100)], rng, close=True)
    f += frag_fill([(118, 96), (228, 92), (230, 118), (116, 122)], toque, rng, hatch=1)
    f += frag_ink([(118, 96), (228, 92), (230, 118), (116, 122)], rng, close=True, width=3.4)
    # 头 + 胡子
    f += frag_fill(egg(170, 154, 42, 40, 7), "#ffdcb8", rng, hatch=1)
    f += frag_ink(egg(170, 154, 42, 40, 7), rng, close=True)
    f += frag_dot(152, 148, 3.6, rng)
    f += frag_dot(188, 146, 3.6, rng)
    f += frag_line([(156, 178), (170, 174), (184, 179)], rng, width=3, color=INK_SOFT)
    f += frag_line([(158, 190), (172, 196), (186, 189)], rng, width=2.6, color=INK_SOFT)
    # 厨师服 + 纽扣
    f += frag_fill([(126, 198), (214, 196), (230, 340), (112, 344)], "#f8f9fa", rng, hatch=2)
    f += frag_ink([(126, 198), (214, 196), (230, 340), (112, 344)], rng, close=True)
    for by in (230, 258, 286):
        f += frag_dot(168 + rng.uniform(-2, 2), by, 3.4, rng)
    # 围裙
    f += frag_fill([(138, 242), (206, 240), (220, 342), (126, 346)], apron, rng, hatch=3)
    f += frag_ink([(138, 242), (206, 240), (220, 342), (126, 346)], rng, close=True)
    # 手臂
    f += frag_line([(126, 214), (94, 252)], rng)
    f += frag_line([(214, 212), (250, 244)], rng)
    # 托盘 + 面包
    f += frag_fill([(52, 256), (126, 248), (130, 274), (58, 282)], tray, rng, hatch=1)
    f += frag_ink([(52, 256), (126, 248), (130, 274), (58, 282)], rng, close=True, width=3.4)
    f += frag_fill([(70, 244), (84, 226), (102, 238), (90, 250)], "#f2cf83", rng, hatch=0)
    f += frag_ink([(70, 244), (84, 226), (102, 238), (90, 250)], rng, close=True, width=3)
    # 锅铲
    f += frag_line([(250, 244), (288, 198)], rng, width=4.5)
    f += frag_fill([(286, 196), (304, 176), (318, 190), (300, 212)], "#9fb3c8", rng, hatch=1)
    f += frag_ink([(286, 196), (304, 176), (318, 190), (300, 212)], rng, close=True, width=3.2)
    f += legs2(rng, top=344, bottom=410)
    return f


def ninja(rng):
    suit = "#37415c"
    red = "#f55f5f"
    f = []
    # 兜帽
    f += frag_fill(egg(170, 132, 46, 44, 8), suit, rng, hatch=3)
    f += frag_ink(egg(170, 132, 46, 44, 8), rng, close=True)
    # 脸部开口
    f += frag_fill([(140, 132), (202, 130), (198, 168), (144, 170)], "#ffdcb8", rng, hatch=1)
    f += frag_ink([(140, 132), (202, 130), (198, 168), (144, 170)], rng, close=True, width=3.2)
    f += frag_dot(154, 146, 3.6, rng)
    f += frag_dot(188, 144, 3.6, rng)
    # 头巾 + 飘带
    f += frag_line([(126, 118), (216, 113)], rng, width=5.5, color=red)
    f += frag_line([(216, 114), (254, 138), (246, 168)], rng, width=4, color=red)
    f += frag_line([(214, 120), (244, 126), (238, 152)], rng, width=3.4, color=red)
    # 躯干 + 腰带
    f += frag_fill([(126, 192), (214, 190), (230, 336), (112, 340)], suit, rng, hatch=4)
    f += frag_ink([(126, 192), (214, 190), (230, 336), (112, 340)], rng, close=True)
    f += frag_fill([(118, 266), (228, 262), (230, 288), (116, 292)], red, rng, hatch=1)
    f += frag_ink([(118, 266), (228, 262), (230, 288), (116, 292)], rng, close=True, width=3.2)
    f += frag_line([(150, 214), (192, 212)], rng, width=3, color="#8b8869")
    # 手臂
    f += frag_line([(126, 214), (96, 250), (92, 286)], rng)
    f += frag_line([(214, 212), (250, 238), (262, 222)], rng)
    # 飞镖
    shuriken = [(288, 166), (298, 186), (320, 196), (298, 206), (288, 228), (278, 206), (256, 196), (278, 186)]
    f += frag_fill(shuriken, "#c9cbd8", rng, hatch=1)
    f += frag_ink(shuriken, rng, close=True, width=3.4)
    f += frag_dot(288, 196, 3.6, rng)
    f += legs2(rng, top=340, bottom=410)
    return f


def bunny(rng):
    white = "#f8f9fa"
    pink = "#ffd1e5"
    book = "#5b8ff9"
    f = []
    # 长耳朵（一歪一直）
    f += frag_fill([(132, 98), (118, 24), (160, 86)], white, rng, hatch=1)
    f += frag_ink([(132, 98), (118, 24), (160, 86)], rng, close=True)
    f += frag_fill([(134, 88), (126, 44), (150, 80)], pink, rng, hatch=0)
    f += frag_fill([(210, 96), (230, 26), (182, 84)], white, rng, hatch=1)
    f += frag_ink([(210, 96), (230, 26), (182, 84)], rng, close=True)
    f += frag_fill([(208, 86), (220, 46), (192, 80)], pink, rng, hatch=0)
    # 头 + 圆眼镜
    f += frag_fill(egg(170, 142, 45, 42, 7), white, rng, hatch=1)
    f += frag_ink(egg(170, 142, 45, 42, 7), rng, close=True)
    f += frag_ink(egg(150, 138, 18, 17, 7), rng, close=True, width=3, bold=True)
    f += frag_ink(egg(192, 136, 18, 17, 7), rng, close=True, width=3, bold=True)
    f += frag_line([(168, 137), (174, 136)], rng, width=2.6)
    f += frag_dot(150, 138, 3.6, rng)
    f += frag_dot(192, 136, 3.6, rng)
    f += frag_dot(171, 158, 3.6, rng, color="#d2679b")
    for wx, wy in [(124, 152), (126, 164), (216, 150), (214, 162)]:
        f += frag_line([(wx, wy), (wx + (18 if wx < 170 else -18), wy + rng.uniform(-3, 3))], rng, width=2.4, color=INK_SOFT)
    # 圆滚滚身体 + 口袋
    f += frag_fill(egg(170, 292, 60, 62, 8), white, rng, hatch=2)
    f += frag_ink(egg(170, 292, 60, 62, 8), rng, close=True)
    f += frag_fill([(140, 302), (204, 300), (200, 338), (144, 340)], "#fff3bf", rng, hatch=1)
    f += frag_ink([(140, 302), (204, 300), (200, 338), (144, 340)], rng, close=True, width=3)
    # 手臂 + 书
    f += frag_line([(112, 252), (98, 296)], rng, width=5)
    f += frag_line([(230, 250), (244, 292)], rng, width=5)
    f += frag_fill([(238, 268), (298, 258), (304, 302), (244, 310)], book, rng, hatch=1)
    f += frag_ink([(238, 268), (298, 258), (304, 302), (244, 310)], rng, close=True, width=3.2)
    f += frag_line([(270, 258), (274, 304)], rng, width=2.6, color="#fdf8e9")
    # 腿
    f += frag_line([(140, 350), (138, 406)], rng, width=5)
    f += frag_line([(204, 350), (206, 406)], rng, width=5)
    f += frag_line([(122, 408), (158, 408)], rng, width=4)
    f += frag_line([(190, 409), (226, 409)], rng, width=4)
    return f


def miner(rng):
    hat = "#f2cf83"
    brim = "#d79a55"
    overall = "#5b8ff9"
    steel = "#c9cbd8"
    f = []
    # 矿灯帽
    f += frag_fill([(122, 112), (132, 66), (172, 54), (214, 68), (224, 114)], hat, rng, hatch=2)
    f += frag_ink([(122, 112), (132, 66), (172, 54), (214, 68), (224, 114)], rng, close=True)
    f += frag_fill([(106, 110), (238, 104), (240, 126), (104, 132)], brim, rng, hatch=1)
    f += frag_ink([(106, 110), (238, 104), (240, 126), (104, 132)], rng, close=True, width=3.4)
    f += frag_fill(egg(171, 80, 13, 12, 6), "#ffe9a8", rng, hatch=0)
    f += frag_ink(egg(171, 80, 13, 12, 6), rng, close=True, width=3.2)
    for rx, ry in [(150, 62), (192, 60), (171, 50)]:
        f += frag_line([(rx, ry), (rx + rng.uniform(-2, 2), ry - 12)], rng, width=2.4, color=INK_SOFT)
    # 头 + 脸上煤灰
    f += frag_fill(egg(170, 160, 40, 38, 7), "#ffdcb8", rng, hatch=1)
    f += frag_ink(egg(170, 160, 40, 38, 7), rng, close=True)
    f += frag_dot(154, 156, 3.6, rng)
    f += frag_dot(188, 154, 3.6, rng)
    f += frag_line([(158, 180), (170, 185), (183, 178)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(144, 168), (152, 172)], rng, width=2.4, color=INK_SOFT)
    # 背带裤
    f += frag_fill([(128, 208), (212, 206), (228, 342), (114, 346)], overall, rng, hatch=4)
    f += frag_ink([(128, 208), (212, 206), (228, 342), (114, 346)], rng, close=True)
    f += frag_line([(142, 208), (146, 244)], rng, width=3.2)
    f += frag_line([(200, 206), (196, 242)], rng, width=3.2)
    f += frag_fill([(160, 264), (200, 262), (202, 296), (162, 298)], "#8fb8f5", rng, hatch=1)
    f += frag_ink([(160, 264), (200, 262), (202, 296), (162, 298)], rng, close=True, width=3)
    # 手臂
    f += frag_line([(128, 228), (98, 262)], rng)
    f += frag_line([(212, 226), (252, 248)], rng)
    # 镐
    f += frag_line([(246, 252), (306, 170)], rng, width=5)
    f += frag_fill([(276, 150), (304, 124), (328, 152), (304, 158)], steel, rng, hatch=1)
    f += frag_ink([(276, 150), (304, 124), (328, 152), (304, 158)], rng, close=True, width=3.4)
    f += legs2(rng, top=346, bottom=410)
    return f


def pirate(rng):
    coat = "#e05a4f"
    dark = "#3d4a5c"
    gold = "#f7c948"
    f = []
    # 三角帽 + 骷髅徽
    f += frag_fill([(96, 114), (170, 56), (248, 116), (212, 130), (126, 132)], dark, rng, hatch=3)
    f += frag_ink([(96, 114), (170, 56), (248, 116), (212, 130), (126, 132)], rng, close=True)
    f += frag_fill(egg(171, 96, 12, 11, 6), "#f8f9fa", rng, hatch=0)
    f += frag_ink(egg(171, 96, 12, 11, 6), rng, close=True, width=2.8)
    f += frag_line([(156, 112), (186, 118)], rng, width=2.4, color="#f8f9fa")
    f += frag_line([(186, 112), (156, 118)], rng, width=2.4, color="#f8f9fa")
    # 头 + 眼罩
    f += frag_fill(egg(170, 158, 43, 41, 7), "#ffdcb8", rng, hatch=1)
    f += frag_ink(egg(170, 158, 43, 41, 7), rng, close=True)
    f += frag_dot(152, 154, 3.8, rng)
    f += frag_fill(egg(191, 152, 15, 14, 6), dark, rng, hatch=0)
    f += frag_ink(egg(191, 152, 15, 14, 6), rng, close=True, width=3)
    f += frag_line([(148, 132), (176, 144)], rng, width=2.6)
    f += frag_line([(206, 142), (228, 132)], rng, width=2.6)
    f += frag_line([(158, 184), (172, 190), (186, 182)], rng, width=2.8, color=INK_SOFT)
    # 外套 + 腰带扣
    f += frag_fill([(124, 206), (216, 204), (234, 350), (108, 354)], coat, rng, hatch=4)
    f += frag_ink([(124, 206), (216, 204), (234, 350), (108, 354)], rng, close=True)
    f += frag_fill([(116, 264), (228, 260), (230, 286), (114, 290)], dark, rng, hatch=1)
    f += frag_ink([(116, 264), (228, 260), (230, 286), (114, 290)], rng, close=True, width=3.2)
    f += frag_fill([(166, 262), (188, 261), (189, 288), (167, 289)], gold, rng, hatch=0)
    # 肩上的鹦鹉
    f += frag_fill(egg(242, 196, 15, 13, 6), "#56b97a", rng, hatch=1)
    f += frag_ink(egg(242, 196, 15, 13, 6), rng, close=True, width=3)
    f += frag_fill([(232, 192), (220, 196), (232, 202)], gold, rng, hatch=0)
    f += frag_dot(246, 190, 2.8, rng)
    # 手臂 + 钩子
    f += frag_line([(124, 226), (96, 262)], rng)
    f += frag_line([(96, 262), (84, 288)], rng, width=4)
    f += frag_line([(84, 288), (94, 300), (106, 292)], rng, width=3.4)
    # 举剑
    f += frag_line([(216, 224), (254, 244)], rng)
    f += frag_fill([(250, 240), (306, 152), (318, 162), (262, 248)], "#e4ecf5", rng, hatch=1)
    f += frag_ink([(250, 240), (306, 152), (318, 162), (262, 248)], rng, close=True, width=3.4)
    f += frag_line([(242, 248), (266, 234)], rng, width=4.2)
    # 木腿 + 正常腿
    f += frag_line([(142, 350), (138, 412)], rng, width=6)
    f += frag_line([(206, 350), (208, 410)], rng, width=4.5)
    f += frag_line([(192, 412), (228, 412)], rng, width=4)
    return f


# ------------------------------------------------- 怪物第二批 8 个
def cactus_monster(rng):
    body = "#3f9e5f"
    flower = "#f55f5f"
    f = []
    f += frag_fill(egg(170, 300, 54, 104, 9), body, rng, hatch=5)
    f += frag_ink(egg(170, 300, 54, 104, 9), rng, close=True)
    # 两只手臂
    arm_l = [(120, 274), (96, 246), (98, 194), (124, 190), (126, 244)]
    arm_r = [(220, 268), (244, 242), (242, 188), (216, 186), (214, 240)]
    f += frag_fill(arm_l, body, rng, hatch=2)
    f += frag_ink(arm_l, rng, close=True)
    f += frag_fill(arm_r, body, rng, hatch=2)
    f += frag_ink(arm_r, rng, close=True)
    # 刺（短斜线，疏密不均）
    for sx, sy in [(140, 240), (200, 232), (150, 296), (196, 300), (136, 348), (206, 350), (170, 372), (172, 216)]:
        f += frag_line([(sx - 7, sy - 6), (sx + 7, sy + 2)], rng, width=2.4, color=INK_SOFT)
        f += frag_line([(sx + 6, sy - 7), (sx - 6, sy + 3)], rng, width=2.2, color=INK_SOFT)
    # 头顶花
    f += frag_fill(egg(170, 178, 15, 13, 6), flower, rng, hatch=0)
    f += frag_ink(egg(170, 178, 15, 13, 6), rng, close=True, width=3.2)
    # 脸
    f += frag_dot(152, 282, 4.2, rng)
    f += frag_dot(190, 280, 4.2, rng)
    f += frag_line([(156, 314), (170, 322), (186, 312)], rng, width=3, color=INK_SOFT)
    return f


def ghost_monster(rng):
    body = "#c3cee0"
    dark = "#4f5b6e"
    f = []
    outline = [(106, 250), (116, 176), (170, 138), (226, 174), (236, 250), (234, 302), (208, 286),
               (188, 322), (162, 292), (140, 328), (114, 300)]
    f += frag_fill(outline, body, rng, hatch=3)
    f += frag_ink(outline, rng, close=True)
    # 眼洞 + 张嘴
    f += frag_fill(egg(148, 214, 14, 18, 6), dark, rng, hatch=0)
    f += frag_ink(egg(148, 214, 14, 18, 6), rng, close=True, width=3)
    f += frag_fill(egg(192, 212, 14, 18, 6), dark, rng, hatch=0)
    f += frag_ink(egg(192, 212, 14, 18, 6), rng, close=True, width=3)
    f += frag_fill(egg(170, 262, 11, 15, 6), dark, rng, hatch=0)
    f += frag_ink(egg(170, 262, 11, 15, 6), rng, close=True, width=3)
    # 短手
    f += frag_line([(106, 250), (76, 272), (90, 294)], rng, width=4)
    f += frag_line([(236, 248), (268, 270), (254, 292)], rng, width=4)
    # 飘忽的小尾巴纹
    for wx, wy in [(128, 172), (204, 168)]:
        f += frag_line([(wx, wy), (wx + 10, wy + 8), (wx + 2, wy + 16)], rng, width=2.6, color=INK_SOFT)
    # 悬浮小点
    for px, py in [(72, 168), (272, 158), (94, 360), (258, 356)]:
        f += frag_dot(px, py, 3.2, rng, color=INK_SOFT)
    return f


def crab_monster(rng):
    body = "#e86a3a"
    claw = "#ffb347"
    f = []
    f += frag_fill(egg(170, 272, 86, 54, 8), body, rng, hatch=4)
    f += frag_ink(egg(170, 272, 86, 54, 8), rng, close=True)
    # 六条腿
    legs = [[(104, 292), (66, 322), (52, 368)], [(112, 308), (76, 344), (64, 388)],
            [(122, 322), (92, 360), (84, 400)],
            [(238, 290), (276, 320), (292, 366)], [(230, 306), (266, 342), (280, 386)],
            [(220, 320), (250, 358), (258, 398)]]
    for leg in legs:
        f += frag_ink(leg, rng, bold=True, width=4.8, over=3.2)
    # 两只大钳
    arm_l = [(100, 254), (72, 232)]
    arm_r = [(242, 252), (270, 230)]
    f += frag_ink(arm_l, rng, bold=True, width=6, over=2.6)
    f += frag_ink(arm_r, rng, bold=True, width=6, over=2.6)
    jaw_l = [(72, 232), (38, 202), (56, 244)]
    jaw_r = [(270, 230), (306, 200), (286, 242)]
    f += frag_fill(jaw_l, claw, rng, hatch=1)
    f += frag_ink(jaw_l, rng, close=True, width=3.6)
    f += frag_fill(jaw_r, claw, rng, hatch=1)
    f += frag_ink(jaw_r, rng, close=True, width=3.6)
    # 眼柄
    f += frag_line([(150, 224), (146, 190)], rng, width=3.6)
    f += frag_line([(192, 222), (196, 188)], rng, width=3.6)
    f += frag_dot(146, 184, 5, rng)
    f += frag_dot(196, 182, 5, rng)
    f += frag_line([(156, 296), (170, 304), (186, 294)], rng, width=3, color=INK_SOFT)
    # 壳裂纹
    f += frag_line([(122, 250), (136, 272), (128, 292)], rng, width=2.6, color=INK_SOFT)
    return f


def bat_monster(rng):
    body = "#5d5a86"
    gold = "#ffd166"
    f = []
    wing_l = [(128, 204), (52, 168), (36, 214), (64, 210), (50, 250), (96, 246)]
    wing_r = [(214, 202), (292, 166), (308, 212), (280, 208), (294, 248), (248, 244)]
    f += frag_fill(wing_l, body, rng, hatch=3)
    f += frag_ink(wing_l, rng, close=True)
    f += frag_fill(wing_r, body, rng, hatch=3)
    f += frag_ink(wing_r, rng, close=True)
    # 尖耳
    ear_l = [(140, 198), (128, 150), (162, 186)]
    ear_r = [(202, 196), (214, 148), (180, 184)]
    f += frag_fill(ear_l, body, rng, hatch=1)
    f += frag_ink(ear_l, rng, close=True)
    f += frag_fill(ear_r, body, rng, hatch=1)
    f += frag_ink(ear_r, rng, close=True)
    # 身体
    f += frag_fill(egg(170, 250, 44, 50, 7), body, rng, hatch=3)
    f += frag_ink(egg(170, 250, 44, 50, 7), rng, close=True)
    f += frag_dot(152, 238, 4.6, rng, color=gold)
    f += frag_dot(190, 236, 4.6, rng, color=gold)
    # 小獠牙
    f += frag_fill([(160, 268), (166, 284), (172, 268)], "#f8f9fa", rng, hatch=0)
    f += frag_ink([(160, 268), (166, 284), (172, 268)], rng, close=True, width=2.6)
    # 爪脚
    f += frag_line([(154, 298), (148, 340)], rng, width=4.5)
    f += frag_line([(188, 298), (194, 340)], rng, width=4.5)
    f += frag_line([(140, 342), (160, 344)], rng, width=3.2)
    f += frag_line([(182, 344), (202, 342)], rng, width=3.2)
    return f


def bear_monster(rng):
    fur = "#9c6b3f"
    light = "#f5e3c0"
    f = []
    f += frag_fill(egg(126, 96, 18, 17, 6), fur, rng, hatch=1)
    f += frag_ink(egg(126, 96, 18, 17, 6), rng, close=True)
    f += frag_fill(egg(214, 94, 18, 17, 6), fur, rng, hatch=1)
    f += frag_ink(egg(214, 94, 18, 17, 6), rng, close=True)
    f += frag_fill(egg(170, 144, 52, 48, 7), fur, rng, hatch=3)
    f += frag_ink(egg(170, 144, 52, 48, 7), rng, close=True)
    f += frag_fill(egg(170, 172, 25, 19, 6), light, rng, hatch=1)
    f += frag_ink(egg(170, 172, 25, 19, 6), rng, close=True, width=3)
    f += frag_dot(170, 162, 4.6, rng)
    f += frag_dot(152, 134, 4.2, rng)
    f += frag_dot(190, 132, 4.2, rng)
    # 大身子 + 肚皮
    f += frag_fill(egg(170, 300, 68, 72, 8), fur, rng, hatch=5)
    f += frag_ink(egg(170, 300, 68, 72, 8), rng, close=True)
    f += frag_fill(egg(170, 314, 38, 44, 7), light, rng, hatch=2)
    f += frag_ink(egg(170, 314, 38, 44, 7), rng, close=True, width=3.2)
    # 手臂 + 爪痕
    f += frag_line([(106, 260), (88, 312), (94, 344)], rng, width=6)
    f += frag_line([(236, 258), (254, 310), (248, 342)], rng, width=6)
    for cx in (86, 96, 106):
        f += frag_line([(cx, 346), (cx + 2, 362)], rng, width=2.4, color=INK_SOFT)
    for cx in (236, 246, 256):
        f += frag_line([(cx, 344), (cx + 2, 360)], rng, width=2.4, color=INK_SOFT)
    f += legs2(rng, x1=140, x2=204, top=368, bottom=406, width=5.5)
    return f


def snake_monster(rng):
    body = "#4fb3a1"
    accent = "#fff2b8"
    red = "#f55f5f"
    f = []
    # 盘成一团的蛇身（中间一个洞）
    f += frag_fill(egg(170, 288, 74, 66, 9), body, rng, hatch=4)
    f += frag_ink(egg(170, 288, 74, 66, 9), rng, close=True)
    hole = egg(170, 288, 26, 22, 7)
    f += frag_fill(hole, "#fdf8e9", rng, hatch=0)
    f += frag_ink(hole, rng, close=True, width=3.2)
    # 尾巴从左下角绕出来
    tail = [(108, 328), (66, 346), (54, 384), (86, 396), (102, 362)]
    f += frag_fill(tail, body, rng, hatch=2)
    f += frag_ink(tail, rng, close=True)
    # 头在右上
    f += frag_fill(egg(226, 168, 35, 29, 7), body, rng, hatch=2)
    f += frag_ink(egg(226, 168, 35, 29, 7), rng, close=True)
    f += frag_dot(236, 162, 4.4, rng)
    f += frag_line([(244, 178), (256, 182)], rng, width=2.8, color=INK_SOFT)
    # 信子
    f += frag_line([(206, 182), (190, 196), (178, 188)], rng, width=3.2, color=red)
    # 身上斑点
    for sx, sy in [(122, 250), (216, 246), (136, 332), (206, 336), (170, 350)]:
        f += frag_dot(sx, sy, 4, rng, color=accent)
    # 记忆问号
    for qx, qy in [(72, 128), (288, 320)]:
        f += frag_line([(qx - 8, qy - 14), (qx + 4, qy - 20), (qx + 14, qy - 8),
                        (qx + 4, qy + 4), (qx + 3, qy + 16)], rng, width=4, color=accent)
        f += frag_dot(qx + 3, qy + 28, 3.6, rng, color=accent)
    return f


def robot_monster(rng):
    steel = "#8a93a6"
    red = "#f55f5f"
    f = []
    # 方头 + 天线
    f += frag_fill([(128, 104), (216, 100), (224, 182), (124, 186)], steel, rng, hatch=2)
    f += frag_ink([(128, 104), (216, 100), (224, 182), (124, 186)], rng, close=True)
    f += frag_line([(172, 100), (166, 58)], rng, width=3.6)
    f += frag_dot(165, 52, 5.5, rng, color="#ffd166")
    # 红方眼
    f += frag_fill([(146, 128), (168, 127), (169, 153), (147, 154)], red, rng, hatch=0)
    f += frag_ink([(146, 128), (168, 127), (169, 153), (147, 154)], rng, close=True, width=3)
    f += frag_fill([(186, 126), (208, 125), (209, 151), (187, 152)], red, rng, hatch=0)
    f += frag_ink([(186, 126), (208, 125), (209, 151), (187, 152)], rng, close=True, width=3)
    for gx in (152, 164, 176, 188):
        f += frag_line([(gx, 166), (gx + rng.uniform(-1, 1), 176)], rng, width=2.8, color=INK_SOFT)
    # 躯干 + 面板上的红叉
    f += frag_fill([(112, 196), (232, 192), (246, 352), (102, 356)], steel, rng, hatch=4)
    f += frag_ink([(112, 196), (232, 192), (246, 352), (102, 356)], rng, close=True)
    panel = [(144, 240), (202, 238), (204, 296), (142, 298)]
    f += frag_fill(panel, "#c9cbd8", rng, hatch=1)
    f += frag_ink(panel, rng, close=True, width=3.2)
    f += frag_line([(154, 250), (194, 288)], rng, width=4.6, color=red)
    f += frag_line([(194, 250), (154, 288)], rng, width=4.6, color=red)
    for bx, by in [(124, 210), (224, 206), (126, 336), (228, 334)]:
        f += frag_dot(bx, by, 3.6, rng)
    # 分段手臂 + 夹爪
    f += frag_line([(112, 224), (74, 252), (78, 300)], rng, width=6.5)
    f += frag_line([(78, 300), (62, 322)], rng, width=4)
    f += frag_line([(78, 300), (94, 322)], rng, width=4)
    f += frag_line([(232, 222), (272, 250), (266, 298)], rng, width=6.5)
    f += frag_line([(266, 298), (252, 320)], rng, width=4)
    f += frag_line([(266, 298), (282, 320)], rng, width=4)
    # 粗腿 + 宽脚板
    f += frag_line([(142, 356), (140, 408)], rng, width=7)
    f += frag_line([(206, 356), (208, 408)], rng, width=7)
    f += frag_line([(118, 410), (168, 410)], rng, width=4.6)
    f += frag_line([(184, 411), (234, 411)], rng, width=4.6)
    return f


def gargoyle_monster(rng):
    stone = "#6f7683"
    horn = "#ffb347"
    f = []
    wing_l = [(126, 212), (48, 176), (32, 226), (62, 222), (46, 260), (96, 254)]
    wing_r = [(216, 210), (294, 174), (310, 224), (280, 220), (296, 258), (248, 252)]
    f += frag_fill(wing_l, stone, rng, hatch=3)
    f += frag_ink(wing_l, rng, close=True)
    f += frag_fill(wing_r, stone, rng, hatch=3)
    f += frag_ink(wing_r, rng, close=True)
    # 石身 + 裂纹
    f += frag_fill([(120, 234), (224, 230), (244, 392), (104, 396)], stone, rng, hatch=5)
    f += frag_ink([(120, 234), (224, 230), (244, 392), (104, 396)], rng, close=True)
    f += frag_line([(140, 264), (156, 288), (148, 314)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(202, 260), (214, 284), (206, 308)], rng, width=2.6, color=INK_SOFT)
    # 扁宽头 + 角
    f += frag_fill(egg(172, 168, 52, 40, 7), stone, rng, hatch=3)
    f += frag_ink(egg(172, 168, 52, 40, 7), rng, close=True)
    horn_l = [(128, 142), (112, 96), (148, 126)]
    horn_r = [(216, 140), (234, 92), (200, 124)]
    f += frag_fill(horn_l, horn, rng, hatch=1)
    f += frag_ink(horn_l, rng, close=True)
    f += frag_fill(horn_r, horn, rng, hatch=1)
    f += frag_ink(horn_r, rng, close=True)
    # 眼 + 咧嘴獠牙
    f += frag_dot(156, 164, 4.4, rng, color=horn)
    f += frag_dot(192, 162, 4.4, rng, color=horn)
    f += frag_line([(152, 190), (172, 198), (194, 188)], rng, width=3.2)
    f += frag_fill([(158, 190), (168, 189), (168, 204), (158, 205)], "#f8f9fa", rng, hatch=0)
    f += frag_ink([(158, 190), (168, 189), (168, 204), (158, 205)], rng, close=True, width=2.4)
    f += frag_fill([(178, 191), (188, 190), (188, 205), (178, 206)], "#f8f9fa", rng, hatch=0)
    f += frag_ink([(178, 191), (188, 190), (188, 205), (178, 206)], rng, close=True, width=2.4)
    # 手臂 + 爪
    f += frag_line([(120, 254), (88, 288), (92, 320)], rng, width=6)
    f += frag_line([(224, 252), (258, 286), (254, 318)], rng, width=6)
    # 短腿
    f += frag_line([(142, 396), (140, 414)], rng, width=5)
    f += frag_line([(206, 396), (208, 414)], rng, width=5)
    f += frag_line([(126, 416), (162, 416)], rng, width=4)
    f += frag_line([(192, 417), (228, 417)], rng, width=4)
    return f


def snowman_monster(rng):
    body = "#eef4fb"
    accent = "#e05a4f"
    line = "#c3cee0"
    f = []
    # 三层雪球（下大上小）
    f += frag_fill(egg(170, 344, 70, 64, 9), body, rng, hatch=3)
    f += frag_ink(egg(170, 344, 70, 64, 9), rng, close=True)
    f += frag_fill(egg(170, 248, 52, 48, 8), body, rng, hatch=2)
    f += frag_ink(egg(170, 248, 52, 48, 8), rng, close=True)
    f += frag_fill(egg(170, 160, 40, 38, 7), body, rng, hatch=1)
    f += frag_ink(egg(170, 160, 40, 38, 7), rng, close=True)
    # 围巾（红色绕脖一圈，两端垂下）
    scarf = egg(170, 200, 44, 13, 7)
    f += frag_fill(scarf, accent, rng, hatch=1)
    f += frag_ink(scarf, rng, close=True, width=3.2)
    f += frag_fill([(196, 204), (212, 208), (206, 258), (192, 252)], accent, rng, hatch=1)
    f += frag_ink([(196, 204), (212, 208), (206, 258), (192, 252)], rng, close=True, width=2.8)
    # 树枝手臂
    f += frag_line([(116, 236), (74, 214), (52, 222)], rng, width=4)
    f += frag_line([(74, 214), (66, 194)], rng, width=2.8, color=INK_SOFT)
    f += frag_line([(226, 234), (268, 212), (290, 220)], rng, width=4)
    f += frag_line([(268, 212), (276, 192)], rng, width=2.8, color=INK_SOFT)
    # 胡萝卜鼻子（冷脸，鼻子歪一点）
    nose = [(170, 158), (196, 164), (172, 172)]
    f += frag_fill(nose, accent, rng, hatch=0)
    f += frag_ink(nose, rng, close=True, width=2.8)
    # 煤球眼 + 纽扣
    f += frag_dot(154, 146, 4.4, rng)
    f += frag_dot(188, 144, 4.4, rng)
    f += frag_dot(170, 240, 4.2, rng)
    f += frag_dot(170, 268, 4.2, rng)
    f += frag_dot(170, 340, 4.2, rng)
    # 冷淡的平嘴
    f += frag_line([(152, 180), (168, 178), (184, 181)], rng, width=2.8, color=INK_SOFT)
    # 落雪小点
    for px, py in [(78, 150), (266, 138), (96, 388), (256, 392)]:
        f += frag_dot(px, py, 3.2, rng, color=line)
    return f


def penguin_monster(rng):
    body = "#2f3b57"
    belly = "#f8f9fa"
    accent = "#f7a541"
    f = []
    f += frag_fill(egg(170, 268, 62, 108, 9), body, rng, hatch=5)
    f += frag_ink(egg(170, 268, 62, 108, 9), rng, close=True)
    f += frag_fill(egg(170, 292, 36, 72, 8), belly, rng, hatch=2)
    f += frag_ink(egg(170, 292, 36, 72, 8), rng, close=True, width=3.2)
    # 小翅膀（两侧短三角）
    wing_l = [(112, 250), (84, 286), (106, 314)]
    wing_r = [(230, 248), (258, 284), (236, 312)]
    f += frag_fill(wing_l, body, rng, hatch=1)
    f += frag_ink(wing_l, rng, close=True)
    f += frag_fill(wing_r, body, rng, hatch=1)
    f += frag_ink(wing_r, rng, close=True)
    # 倒读：头侧歪，喙朝左
    head = egg(162, 158, 38, 36, 7)
    f += frag_fill(head, body, rng, hatch=2)
    f += frag_ink(head, rng, close=True)
    beak = [(126, 156), (96, 164), (128, 172)]
    f += frag_fill(beak, accent, rng, hatch=0)
    f += frag_ink(beak, rng, close=True, width=2.8)
    f += frag_dot(152, 148, 4.2, rng, color=accent)
    f += frag_dot(182, 146, 4.2, rng, color=accent)
    # 橙色脚掌
    f += frag_line([(140, 374), (136, 402)], rng, width=5)
    f += frag_line([(200, 374), (204, 402)], rng, width=5)
    f += frag_line([(118, 406), (164, 404)], rng, width=4, color=accent)
    f += frag_line([(186, 405), (232, 407)], rng, width=4, color=accent)
    return f


def frog_monster(rng):
    body = "#7ab648"
    accent = "#ffe066"
    f = []
    f += frag_fill(egg(170, 302, 78, 62, 9), body, rng, hatch=4)
    f += frag_ink(egg(170, 302, 78, 62, 9), rng, close=True)
    # 头顶两只大鼓眼
    f += frag_fill(egg(138, 226, 22, 21, 6), body, rng, hatch=1)
    f += frag_ink(egg(138, 226, 22, 21, 6), rng, close=True, width=3.2)
    f += frag_fill(egg(204, 224, 22, 21, 6), body, rng, hatch=1)
    f += frag_ink(egg(204, 224, 22, 21, 6), rng, close=True, width=3.2)
    f += frag_dot(138, 226, 5, rng)
    f += frag_dot(204, 224, 5, rng)
    # 宽宽的笑嘴
    f += frag_line([(128, 274), (152, 288), (172, 290), (196, 286), (216, 272)], rng, width=3.4)
    # 前脚撑地
    f += frag_line([(116, 330), (96, 372), (82, 392)], rng, width=5)
    f += frag_line([(228, 328), (248, 370), (262, 390)], rng, width=5)
    # 后腿蹲姿
    f += frag_line([(132, 356), (126, 402)], rng, width=5.5)
    f += frag_line([(210, 354), (216, 400)], rng, width=5.5)
    # 黄色斑点
    for sx, sy in [(126, 306), (212, 312), (170, 340), (150, 268), (196, 262)]:
        f += frag_dot(sx, sy, 4, rng, color=accent)
    return f


def beetle_monster(rng):
    body = "#2d5f8f"
    accent = "#f2c94c"
    f = []
    # 硬壳椭圆 + 中线
    shell = egg(170, 278, 64, 84, 8)
    f += frag_fill(shell, body, rng, hatch=4)
    f += frag_ink(shell, rng, close=True)
    f += frag_line([(170, 200), (168, 358)], rng, width=3.4, color=accent)
    # 黄色横斑纹
    for sy in (244, 296, 336):
        f += frag_line([(122, sy), (218, sy - 3)], rng, width=3.6, color=accent)
    # 头 + 触须
    f += frag_fill(egg(170, 178, 30, 26, 6), body, rng, hatch=1)
    f += frag_ink(egg(170, 178, 30, 26, 6), rng, close=True)
    f += frag_line([(156, 158), (140, 128), (128, 116)], rng, width=3)
    f += frag_line([(186, 156), (202, 126), (214, 114)], rng, width=3)
    f += frag_dot(127, 112, 3.6, rng, color=accent)
    f += frag_dot(215, 110, 3.6, rng, color=accent)
    f += frag_dot(160, 174, 3.8, rng)
    f += frag_dot(182, 173, 3.8, rng)
    # 六条尖腿（左右各三）
    for (x0, y0, x1, y1, x2, y2) in [
        (116, 236, 78, 250, 60, 282), (112, 284, 68, 296, 52, 326), (118, 330, 80, 352, 66, 384),
        (226, 234, 264, 248, 282, 280), (230, 282, 274, 294, 290, 324), (224, 328, 262, 350, 276, 382),
    ]:
        f += frag_ink([(x0, y0), (x1, y1), (x2, y2)], rng, bold=True, width=4.4, over=3)
    return f


def eagle_monster(rng):
    body = "#44506b"
    accent = "#f3b23f"
    f = []
    # 大张的双翼
    wing_l = [(128, 210), (44, 164), (28, 214), (58, 212), (44, 258), (98, 252)]
    wing_r = [(216, 208), (300, 162), (314, 212), (284, 210), (298, 256), (246, 250)]
    f += frag_fill(wing_l, body, rng, hatch=3)
    f += frag_ink(wing_l, rng, close=True)
    f += frag_fill(wing_r, body, rng, hatch=3)
    f += frag_ink(wing_r, rng, close=True)
    # 翼上羽毛短纹
    for wx, wy in [(62, 196), (82, 232), (258, 194), (280, 230)]:
        f += frag_line([(wx, wy), (wx + 14, wy + 8)], rng, width=2.6, color=INK_SOFT)
    # 身体
    f += frag_fill(egg(170, 258, 44, 54, 7), body, rng, hatch=3)
    f += frag_ink(egg(170, 258, 44, 54, 7), rng, close=True)
    # 白头（鹰隼）+ 黄钩喙
    f += frag_fill(egg(170, 164, 34, 32, 7), "#f8f9fa", rng, hatch=1)
    f += frag_ink(egg(170, 164, 34, 32, 7), rng, close=True)
    beak = [(196, 160), (226, 168), (210, 178), (214, 188)]
    f += frag_fill(beak, accent, rng, hatch=0)
    f += frag_ink(beak, rng, close=True, width=2.8)
    f += frag_dot(158, 158, 4.4, rng)
    f += frag_dot(184, 156, 4.4, rng)
    # 利爪
    f += frag_line([(152, 308), (146, 358)], rng, width=4.6)
    f += frag_line([(190, 308), (196, 358)], rng, width=4.6)
    for cx in (132, 146, 160):
        f += frag_line([(cx, 360), (cx + 4, 378)], rng, width=3, color=accent)
    for cx in (184, 198, 212):
        f += frag_line([(cx, 360), (cx + 4, 378)], rng, width=3, color=accent)
    # 尾羽
    f += frag_line([(150, 314), (142, 344)], rng, width=3.2, color=INK_SOFT)
    f += frag_line([(170, 316), (170, 348)], rng, width=3.2, color=INK_SOFT)
    f += frag_line([(190, 314), (198, 344)], rng, width=3.2, color=INK_SOFT)
    return f


def rhino_monster(rng):
    body = "#5f7a86"
    accent = "#f55f5f"
    f = []
    f += frag_fill(egg(170, 288, 84, 70, 9), body, rng, hatch=5)
    f += frag_ink(egg(170, 288, 84, 70, 9), rng, close=True)
    # 皮褶
    for px in (138, 172, 208):
        f += frag_line([(px, 250), (px - 4, 322)], rng, width=2.8, color=INK_SOFT)
    # 头（右侧偏下）+ 大角
    f += frag_fill(egg(244, 224, 38, 32, 7), body, rng, hatch=2)
    f += frag_ink(egg(244, 224, 38, 32, 7), rng, close=True)
    horn = [(252, 196), (276, 140), (266, 200)]
    f += frag_fill(horn, accent, rng, hatch=1)
    f += frag_ink(horn, rng, close=True, width=3)
    horn2 = [(234, 198), (240, 172), (246, 198)]
    f += frag_fill(horn2, accent, rng, hatch=0)
    f += frag_ink(horn2, rng, close=True, width=2.6)
    # 小耳 + 眼
    f += frag_fill([(216, 200), (206, 180), (226, 188)], body, rng, hatch=0)
    f += frag_ink([(216, 200), (206, 180), (226, 188)], rng, close=True, width=2.6)
    f += frag_dot(246, 218, 4.2, rng)
    # 粗壮四腿
    for lx in (120, 152, 196, 228):
        f += frag_line([(lx, 348), (lx + rng.uniform(-2, 2), 404)], rng, width=7)
    f += frag_line([(104, 406), (140, 406)], rng, width=4.4)
    f += frag_line([(212, 406), (248, 406)], rng, width=4.4)
    # 短尾
    f += frag_line([(90, 292), (68, 312), (72, 334)], rng, width=3.6)
    return f


def camel_monster(rng):
    body = "#d9a066"
    accent = "#8c5a2b"
    f = []
    # 身子 + 双峰
    f += frag_fill(egg(170, 300, 74, 52, 8), body, rng, hatch=4)
    f += frag_ink(egg(170, 300, 74, 52, 8), rng, close=True)
    hump_l = [(126, 262), (142, 214), (164, 260)]
    hump_r = [(182, 260), (204, 212), (222, 262)]
    f += frag_fill(hump_l, accent, rng, hatch=1)
    f += frag_ink(hump_l, rng, close=True)
    f += frag_fill(hump_r, accent, rng, hatch=1)
    f += frag_ink(hump_r, rng, close=True)
    # 长脖子（左上方起，稍弯）
    neck = [(118, 274), (96, 222), (90, 164), (112, 158), (122, 216), (140, 268)]
    f += frag_fill(neck, body, rng, hatch=2)
    f += frag_ink(neck, rng, close=True)
    # 头 + 长脸
    head = egg(96, 138, 26, 22, 6)
    f += frag_fill(head, body, rng, hatch=1)
    f += frag_ink(head, rng, close=True)
    muzzle = [(74, 136), (48, 142), (72, 152)]
    f += frag_fill(muzzle, accent, rng, hatch=0)
    f += frag_ink(muzzle, rng, close=True, width=2.6)
    f += frag_dot(98, 132, 4, rng)
    # 小耳
    f += frag_line([(112, 118), (118, 104)], rng, width=2.8)
    # 细长腿
    for lx in (126, 150, 200, 224):
        f += frag_line([(lx, 346), (lx + rng.uniform(-2, 2), 404)], rng, width=4.6)
    f += frag_line([(112, 406), (138, 406)], rng, width=3.4)
    f += frag_line([(188, 406), (214, 406)], rng, width=3.4)
    # 尾巴
    f += frag_line([(244, 292), (266, 318), (262, 344)], rng, width=3.4)
    f += frag_dot(262, 350, 3.4, rng, color=accent)
    return f


def jelly_monster(rng):
    body = "#7fd1e8"
    accent = "#ffd166"
    line = "#5fae95"
    f = []
    # 半圆伞盖（底边水平）
    dome = [(88, 262), (98, 196), (140, 156), (200, 154), (244, 198), (254, 262)]
    f += frag_fill(dome, body, rng, hatch=4)
    f += frag_ink(dome, rng, close=True)
    # 伞内纹
    for wx in (126, 170, 214):
        f += frag_line([(wx, 190), (wx - 3, 244)], rng, width=2.6, color=line)
    # 走神的半闭眼
    f += frag_line([(140, 220), (158, 224)], rng, width=3.4)
    f += frag_line([(190, 218), (208, 222)], rng, width=3.4)
    # 小泡
    f += frag_dot(170, 250, 3.8, rng, color=accent)
    # 飘带触须（波浪折线）
    for base_x in (104, 140, 176, 212, 244):
        pts = [(base_x, 262)]
        y = 262
        for step in range(4):
            y += 34
            x = base_x + (12 if step % 2 == 0 else -12) * rng.uniform(0.8, 1.2)
            pts.append((x, y))
        f += frag_ink(pts, rng, width=3.4, over=2.4)
    # 触须尖小圆点
    for px, py in [(96, 396), (188, 400)]:
        f += frag_dot(px, py, 3.4, rng, color=accent)
    return f


# ------------------------------------------------- 勇士第三批 4 个
def pilot(rng):
    """飞行员小队长：皮飞行帽 + 风镜 + 白围巾 + 纸飞机。"""
    cap = "#8c5a2b"
    jacket = "#4dabf7"
    f = []
    # 飞行帽（带护耳垂片）
    cap_top = egg(170, 118, 46, 32, 7)
    f += frag_fill(cap_top, cap, rng, hatch=2)
    f += frag_ink(cap_top, rng, close=True)
    flap_l = [(128, 116), (112, 146), (120, 178), (138, 170), (134, 140)]
    flap_r = [(212, 114), (230, 144), (222, 176), (204, 168), (208, 138)]
    f += frag_fill(flap_l, cap, rng, hatch=1)
    f += frag_ink(flap_l, rng, close=True)
    f += frag_fill(flap_r, cap, rng, hatch=1)
    f += frag_ink(flap_r, rng, close=True)
    # 风镜推在帽子上
    for gx, gy in [(148, 96), (192, 94)]:
        g = egg(gx, gy, 16, 14, 6)
        f += frag_fill(g, "#ffd166", rng, hatch=0)
        f += frag_ink(g, rng, close=True, width=3.2)
    f += frag_line([(162, 94), (178, 92)], rng, width=3.2)
    # 脸
    face = egg(170, 168, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    f += frag_dot(154, 162, 3.8, rng)
    f += frag_dot(188, 160, 3.8, rng)
    f += frag_line([(158, 192), (172, 198), (186, 190)], rng, width=2.8, color=INK_SOFT)
    # 白围巾（两段）
    f += frag_fill([(128, 208), (214, 204), (220, 228), (122, 232)], "#f8f9fa", rng, hatch=2)
    f += frag_ink([(128, 208), (214, 204), (220, 228), (122, 232)], rng, close=True)
    f += frag_fill([(212, 216), (248, 236), (240, 254), (210, 240)], "#f8f9fa", rng, hatch=1)
    f += frag_ink([(212, 216), (248, 236), (240, 254), (210, 240)], rng, close=True)
    # 夹克
    body = [(124, 230), (216, 228), (234, 352), (108, 356)]
    f += frag_fill(body, jacket, rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    # 拉链
    f += frag_line([(170, 232), (168, 348)], rng, width=3, color=INK_SOFT)
    # 左臂挥手 + 右臂举纸飞机
    f += frag_line([(124, 244), (88, 284)], rng)
    f += frag_line([(216, 240), (252, 216)], rng)
    plane = [(248, 214), (314, 168), (300, 218)]
    f += frag_fill(plane, "#fdf8e9", rng, hatch=0)
    f += frag_ink(plane, rng, close=True, width=3)
    f += frag_line([(272, 196), (296, 236), (308, 224)], rng, width=2.6, color=INK_SOFT)
    # 飞行靴
    f += legs2(rng, x1=144, x2=200, top=352, bottom=404, width=5)
    f += frag_line([(126, 408), (162, 406)], rng, width=5.2)
    f += frag_line([(182, 406), (218, 408)], rng, width=5.2)
    return f


def artist(rng):
    """小画家：粉色贝雷帽 + 罩衫颜料点 + 画笔和调色盘。"""
    beret = "#f06595"
    smock = "#fdf8e9"
    f = []
    # 头（先画头，帽子压上面）
    face = egg(168, 162, 42, 40, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    # 贝雷帽（歪的）
    beret_pts = egg(158, 116, 50, 26, 8)
    f += frag_fill(beret_pts, beret, rng, hatch=2)
    f += frag_ink(beret_pts, rng, close=True)
    f += frag_dot(158, 92, 6.5, rng, color=beret)
    # 眼睛（一睁一眯）+ 腮红
    f += frag_dot(152, 156, 3.8, rng)
    f += frag_line([(180, 152), (196, 156)], rng, width=3.2)
    f += frag_dot(144, 178, 4.6, rng, color="#ffb3c8")
    f += frag_dot(194, 176, 4.6, rng, color="#ffb3c8")
    f += frag_line([(158, 188), (170, 194), (182, 186)], rng, width=2.8, color=INK_SOFT)
    # 罩衫 + 颜料点
    body = [(126, 208), (212, 206), (232, 352), (106, 356)]
    f += frag_fill(body, smock, rng, hatch=2)
    f += frag_ink(body, rng, close=True)
    for px, py, pc in [(146, 252, "#5b8ff9"), (192, 240, "#56b97a"),
                       (170, 300, "#ffd166"), (150, 326, "#f06595")]:
        f += frag_dot(px, py, 6.5, rng, color=pc)
    # 口袋
    f += frag_ink([(188, 300), (216, 298), (218, 330), (190, 332)], rng, close=True, width=3, soft=True)
    # 左臂拿调色盘
    f += frag_line([(126, 226), (92, 266)], rng)
    palette = egg(82, 296, 30, 22, 7)
    f += frag_fill(palette, "#e8c9a0", rng, hatch=1)
    f += frag_ink(palette, rng, close=True)
    for px, py, pc in [(72, 288, "#f06595"), (92, 284, "#5b8ff9"), (82, 306, "#56b97a")]:
        f += frag_dot(px, py, 4.2, rng, color=pc)
    # 右臂举画笔
    f += frag_line([(212, 222), (246, 196)], rng)
    f += frag_line([(246, 196), (282, 156)], rng, width=4.4, color="#8c5a2b")
    tip = [(276, 162), (298, 140), (304, 150)]
    f += frag_fill(tip, "#4f4c2e", rng, hatch=0)
    f += frag_ink(tip, rng, close=True, width=2.6)
    # 腿
    f += legs2(rng)
    return f


def gardener(rng):
    """园丁小队：宽檐草帽 + 背带裤 + 洒水壶。"""
    straw = "#f2cf83"
    denim = "#4d7fc9"
    f = []
    # 脸
    face = egg(170, 160, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    f += frag_dot(154, 154, 3.8, rng)
    f += frag_dot(188, 152, 3.8, rng)
    f += frag_line([(160, 184), (172, 190), (184, 182)], rng, width=2.8, color=INK_SOFT)
    # 草帽：宽帽檐 + 帽冠 + 帽上小红花
    brim = egg(170, 122, 66, 16, 8)
    f += frag_fill(brim, straw, rng, hatch=2)
    f += frag_ink(brim, rng, close=True)
    crown = egg(170, 100, 36, 22, 7)
    f += frag_fill(crown, straw, rng, hatch=2)
    f += frag_ink(crown, rng, close=True)
    f += frag_dot(186, 94, 6.5, rng, color="#f55f5f")
    f += frag_dot(186, 94, 2.4, rng, color="#ffd166")
    # 短袖衫
    shirt = [(130, 202), (210, 200), (222, 260), (118, 262)]
    f += frag_fill(shirt, "#8ad4bc", rng, hatch=3)
    f += frag_ink(shirt, rng, close=True)
    # 背带裤
    pants = [(128, 258), (212, 256), (226, 366), (114, 368)]
    f += frag_fill(pants, denim, rng, hatch=4)
    f += frag_ink(pants, rng, close=True)
    f += frag_line([(148, 258), (144, 204)], rng, width=5)
    f += frag_line([(196, 256), (198, 202)], rng, width=5)
    # 胸袋 + 卷起的裤脚
    f += frag_ink([(152, 286), (192, 284), (194, 316), (154, 318)], rng, close=True, width=3, soft=True)
    # 左臂叉腰，右臂提洒水壶
    f += frag_line([(130, 218), (104, 256)], rng)
    f += frag_line([(212, 214), (248, 250)], rng)
    can_body = [(238, 258), (282, 254), (286, 300), (240, 304)]
    f += frag_fill(can_body, "#9fb3c8", rng, hatch=2)
    f += frag_ink(can_body, rng, close=True)
    f += frag_line([(284, 268), (306, 244)], rng, width=3.6)  # 壶嘴
    f += frag_dot(310, 240, 4, rng, color="#9fb3c8")
    f += frag_line([(244, 260), (244, 246)], rng, width=3.4)  # 壶把
    # 水滴
    for dx, dy in [(318, 258), (326, 274)]:
        drop = egg(dx, dy, 4.5, 6.5, 5)
        f += frag_fill(drop, "#4dabf7", rng, hatch=0)
    # 腿 + 小胶鞋
    f += legs2(rng, x1=146, x2=198, top=366, bottom=404, width=5.2)
    return f


def firefighter(rng):
    """消防勇士：红头盔 + 反光条外套 + 水枪。"""
    helmet = "#e05a4f"
    coat = "#d9480f"
    stripe = "#ffd166"
    f = []
    # 头盔：宽圆顶 + 前徽
    dome = [(112, 128), (134, 84), (206, 82), (230, 126), (170, 74)]
    f += frag_fill(dome, helmet, rng, hatch=2)
    f += frag_ink(dome, rng, close=True)
    f += frag_line([(104, 128), (240, 126)], rng, width=5)
    badge = egg(170, 106, 12, 10, 6)
    f += frag_fill(badge, "#ffd166", rng, hatch=0)
    f += frag_ink(badge, rng, close=True, width=2.6)
    # 脸
    face = egg(170, 166, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    f += frag_dot(154, 160, 3.8, rng)
    f += frag_dot(188, 158, 3.8, rng)
    f += frag_line([(160, 190), (172, 196), (184, 188)], rng, width=2.8, color=INK_SOFT)
    # 外套 + 双黄反光条
    body = [(122, 210), (218, 208), (236, 354), (106, 358)]
    f += frag_fill(body, coat, rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    f += frag_line([(146, 214), (142, 352)], rng, width=6, color=stripe)
    f += frag_line([(198, 212), (202, 350)], rng, width=6, color=stripe)
    # 左臂扶水带，右臂举水枪
    f += frag_line([(122, 240), (90, 280)], rng)
    f += frag_line([(218, 234), (254, 210)], rng)
    nozzle = [(250, 208), (298, 186), (306, 202), (262, 224)]
    f += frag_fill(nozzle, "#9fb3c8", rng, hatch=1)
    f += frag_ink(nozzle, rng, close=True, width=3.2)
    f += frag_line([(240, 226), (256, 216)], rng, width=6, color="#8c5a2b")  # 水带
    # 水花
    for wx, wy in [(316, 178), (328, 192), (322, 208)]:
        drop = egg(wx, wy, 4.5, 6, 5)
        f += frag_fill(drop, "#4dabf7", rng, hatch=0)
    # 胶靴
    f += legs2(rng, x1=144, x2=202, top=354, bottom=402, width=6)
    f += frag_line([(124, 406), (164, 404)], rng, width=6)
    f += frag_line([(182, 404), (222, 406)], rng, width=6)
    return f


# ------------------------------------------------- 勇士第四批 8 个
def scientist(rng):
    """科学小达人：白大褂 + 护目镜推额头 + 冒泡烧瓶。"""
    coat = "#f4f6f8"
    flask = "#5fb8c9"
    f = []
    # 头发 + 脸
    hair = egg(170, 128, 44, 26, 7)
    f += frag_fill(hair, "#5c4a34", rng, hatch=2)
    f += frag_ink(hair, rng, close=True)
    face = egg(170, 164, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    # 护目镜推在额头
    for gx, gy in [(150, 128), (192, 126)]:
        g = egg(gx, gy, 15, 13, 6)
        f += frag_fill(g, "#bfe6ef", rng, hatch=0)
        f += frag_ink(g, rng, close=True, width=2.8)
    f += frag_line([(164, 126), (178, 124)], rng, width=2.8)
    # 眼睛 + 笑
    f += frag_dot(154, 162, 3.8, rng)
    f += frag_dot(188, 160, 3.8, rng)
    f += frag_line([(158, 188), (172, 194), (186, 186)], rng, width=2.8, color=INK_SOFT)
    # 白大褂（翻领）
    body = [(124, 208), (216, 206), (234, 356), (106, 358)]
    f += frag_fill(body, coat, rng, hatch=3)
    f += frag_ink(body, rng, close=True)
    f += frag_line([(150, 210), (146, 350)], rng, width=3, color=INK_SOFT)
    f += frag_line([(196, 208), (200, 350)], rng, width=3, color=INK_SOFT)
    # 口袋 + 笔
    f += frag_ink([(188, 262), (218, 260), (220, 296), (190, 298)], rng, close=True, width=3, soft=True)
    f += frag_line([(206, 258), (210, 240)], rng, width=3.4, color=flask)
    # 左臂托烧瓶
    f += frag_line([(124, 230), (92, 268)], rng)
    bulb = egg(80, 300, 26, 24, 7)
    f += frag_fill(bulb, flask, rng, hatch=1)
    f += frag_ink(bulb, rng, close=True)
    f += frag_line([(70, 284), (90, 284), (88, 268), (72, 268)], rng, width=2.8)
    for bx, by in [(80, 296), (74, 288), (88, 290)]:
        f += frag_dot(bx, by, 2.6, rng, color="#cfeef5")
    # 右臂举试管
    f += frag_line([(216, 224), (252, 196)], rng)
    tube = [(248, 194), (266, 148), (278, 152), (262, 198)]
    f += frag_fill(tube, "#cfeef5", rng, hatch=0)
    f += frag_ink(tube, rng, close=True, width=2.8)
    # 腿
    f += legs2(rng)
    return f


def musician(rng):
    """音符乐手：头戴大耳机 + 怀抱吉他 + 飘音符。"""
    guitar = "#d9a441"
    f = []
    # 头发 + 脸
    hair = egg(170, 126, 46, 28, 7)
    f += frag_fill(hair, "#7a3b2e", rng, hatch=2)
    f += frag_ink(hair, rng, close=True)
    face = egg(170, 164, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    # 耳机：两侧大耳罩 + 头梁
    beam = [(128, 120), (170, 96), (214, 118)]
    f += frag_ink(beam, rng, width=6)
    for ex, ey in [(124, 158), (216, 156)]:
        pad = egg(ex, ey, 18, 24, 7)
        f += frag_fill(pad, "#e05a4f", rng, hatch=1)
        f += frag_ink(pad, rng, close=True)
    # 眼睛 + 张嘴唱歌
    f += frag_dot(154, 162, 3.8, rng)
    f += frag_dot(188, 160, 3.8, rng)
    f += frag_fill(egg(170, 190, 8, 10, 6), "#c0576b", rng, hatch=0)
    f += frag_ink(egg(170, 190, 8, 10, 6), rng, close=True, width=2.4)
    # 上衣
    body = [(126, 210), (214, 208), (230, 350), (108, 354)]
    f += frag_fill(body, "#5b8ff9", rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    # 吉他（斜抱）：圆身 + 细颈 + 弦孔
    g_body = egg(120, 300, 40, 46, 8)
    f += frag_fill(g_body, guitar, rng, hatch=3)
    f += frag_ink(g_body, rng, close=True)
    neck = [(150, 274), (238, 210), (248, 220), (162, 288)]
    f += frag_fill(neck, "#8c5a2b", rng, hatch=1)
    f += frag_ink(neck, rng, close=True, width=2.8)
    head_box = egg(252, 208, 14, 12, 6)
    f += frag_fill(head_box, "#8c5a2b", rng, hatch=0)
    f += frag_ink(head_box, rng, close=True, width=2.4)
    hole = egg(120, 300, 12, 14, 6)
    f += frag_fill(hole, "#6b4423", rng, hatch=0)
    # 抱琴的手臂
    f += frag_line([(214, 232), (176, 274)], rng, width=4.6)
    f += frag_line([(126, 234), (98, 288)], rng, width=4.6)
    # 飘音符
    for nx, ny in [(276, 130), (300, 108)]:
        f += frag_dot(nx, ny, 5, rng, color=INK)
        f += frag_line([(nx + 4, ny - 4), (nx + 6, ny - 30)], rng, width=3, color=INK)
        f += frag_line([(nx + 6, ny - 30), (nx + 22, ny - 24)], rng, width=3, color=INK)
    # 腿
    f += legs2(rng)
    return f


def postman(rng):
    """送信邮差：邮帽 + 挎包邮袋 + 手里一封信。"""
    cap = "#4f7c66"
    bag = "#c99a5b"
    f = []
    # 邮帽
    cap_top = egg(170, 108, 42, 20, 7)
    f += frag_fill(cap_top, cap, rng, hatch=2)
    f += frag_ink(cap_top, rng, close=True)
    f += frag_line([(118, 124), (224, 120)], rng, width=4.5)
    f += frag_dot(170, 100, 5.5, rng, color="#ffd166")
    # 脸
    face = egg(170, 162, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    f += frag_dot(154, 158, 3.8, rng)
    f += frag_dot(188, 156, 3.8, rng)
    f += frag_line([(158, 184), (172, 190), (186, 182)], rng, width=2.8, color=INK_SOFT)
    # 制服上衣
    body = [(124, 204), (216, 202), (234, 354), (106, 356)]
    f += frag_fill(body, "#6ba3d6", rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    # 斜挎带 + 邮袋
    f += frag_line([(132, 210), (236, 300)], rng, width=5)
    mailbag = [(214, 288), (286, 284), (292, 348), (220, 352)]
    f += frag_fill(mailbag, bag, rng, hatch=3)
    f += frag_ink(mailbag, rng, close=True)
    f += frag_line([(220, 306), (286, 302)], rng, width=3, color="#8c5a2b")
    f += frag_fill([(244, 276), (268, 274), (270, 292), (246, 294)], "#fdf8e9", rng, hatch=0)
    # 右臂举信
    f += frag_line([(216, 224), (252, 202)], rng)
    letter = [(248, 200), (306, 176), (318, 202), (262, 226)]
    f += frag_fill(letter, "#fdf8e9", rng, hatch=1)
    f += frag_ink(letter, rng, close=True, width=3)
    f += frag_line([(262, 206), (300, 190)], rng, width=2.2, color=INK_SOFT)
    f += frag_line([(266, 214), (302, 198)], rng, width=2.2, color=INK_SOFT)
    # 左臂
    f += frag_line([(124, 226), (94, 268)], rng)
    # 腿
    f += legs2(rng)
    return f


def medic(rng):
    """急救小熊：白上衣红十字臂章 + 听诊器 + 药箱。"""
    coat = "#f7f5ef"
    red = "#e05a4f"
    f = []
    # 熊头（圆 + 圆耳）
    for ex in (130, 210):
        ear = egg(ex, 128, 18, 18, 6)
        f += frag_fill(ear, "#9c6b3f", rng, hatch=1)
        f += frag_ink(ear, rng, close=True)
    head = egg(170, 164, 46, 44, 8)
    f += frag_fill(head, "#b5834f", rng, hatch=3)
    f += frag_ink(head, rng, close=True)
    # 口鼻
    muzzle = egg(170, 188, 22, 16, 7)
    f += frag_fill(muzzle, "#e6c9a0", rng, hatch=1)
    f += frag_ink(muzzle, rng, close=True)
    f += frag_dot(170, 178, 4.5, rng)
    f += frag_line([(158, 196), (170, 202), (182, 196)], rng, width=2.6, color=INK_SOFT)
    # 眼
    f += frag_dot(152, 156, 3.8, rng)
    f += frag_dot(190, 154, 3.8, rng)
    # 白上衣
    body = [(124, 208), (218, 206), (236, 354), (104, 358)]
    f += frag_fill(body, coat, rng, hatch=3)
    f += frag_ink(body, rng, close=True)
    # 红十字臂章
    f += frag_fill(egg(116, 246, 16, 16, 6), "#ffffff", rng, hatch=0)
    f += frag_ink(egg(116, 246, 16, 16, 6), rng, close=True)
    f += frag_line([(116, 236), (116, 256)], rng, width=5, color=red)
    f += frag_line([(106, 246), (126, 246)], rng, width=5, color=red)
    # 胸前红十字
    f += frag_line([(170, 240), (170, 288)], rng, width=9, color=red)
    f += frag_line([(146, 264), (194, 264)], rng, width=9, color=red)
    # 听诊器
    f += frag_line([(150, 214), (140, 250), (156, 300)], rng, width=3, color=INK_SOFT)
    f += frag_line([(192, 214), (204, 250), (190, 300)], rng, width=3, color=INK_SOFT)
    f += frag_fill(egg(172, 312, 13, 12, 6), "#c9cfd8", rng, hatch=0)
    f += frag_ink(egg(172, 312, 13, 12, 6), rng, close=True)
    # 右臂拎药箱
    f += frag_line([(218, 230), (252, 258)], rng)
    box = [(240, 262), (304, 258), (308, 314), (244, 318)]
    f += frag_fill(box, "#d64545", rng, hatch=2)
    f += frag_ink(box, rng, close=True)
    f += frag_line([(272, 258), (272, 246)], rng, width=3.4)
    f += frag_line([(272, 282), (272, 300)], rng, width=5, color="#ffffff")
    f += frag_line([(260, 291), (284, 291)], rng, width=5, color="#ffffff")
    # 腿
    f += legs2(rng, x1=144, x2=200, top=354, bottom=404, width=5.5)
    return f


def builder(rng):
    """砌词建筑师：黄色安全帽 + 反光背心 + 锤子 + 砖堆。"""
    helmet = "#f7c948"
    vest = "#f28f2b"
    f = []
    # 安全帽
    dome = egg(170, 116, 44, 26, 7)
    f += frag_fill(dome, helmet, rng, hatch=2)
    f += frag_ink(dome, rng, close=True)
    f += frag_line([(116, 130), (226, 128)], rng, width=4.5)
    f += frag_line([(170, 90), (170, 128)], rng, width=4, color=INK_SOFT)
    # 脸
    face = egg(170, 166, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    f += frag_dot(154, 160, 3.8, rng)
    f += frag_dot(188, 158, 3.8, rng)
    f += frag_line([(158, 186), (172, 192), (186, 184)], rng, width=2.8, color=INK_SOFT)
    # 工装 + 反光背心
    body = [(126, 208), (216, 206), (234, 354), (106, 356)]
    f += frag_fill(body, "#5f7a86", rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    vest_pts = [(132, 212), (210, 210), (222, 340), (120, 344)]
    f += frag_fill(vest_pts, vest, rng, hatch=3)
    f += frag_ink(vest_pts, rng, close=True)
    f += frag_line([(150, 214), (146, 336)], rng, width=6, color="#f8f4d0")
    f += frag_line([(196, 212), (200, 334)], rng, width=6, color="#f8f4d0")
    # 右臂举锤
    f += frag_line([(216, 232), (252, 206)], rng)
    f += frag_line([(248, 208), (288, 168)], rng, width=4.4, color="#8c5a2b")
    head_h = [(280, 172), (322, 152), (330, 178), (290, 196)]
    f += frag_fill(head_h, "#9fb3c8", rng, hatch=1)
    f += frag_ink(head_h, rng, close=True, width=3)
    # 左臂叉腰
    f += frag_line([(126, 234), (100, 272)], rng)
    # 砖堆（左下三块）
    for bx, by in [(70, 350), (104, 352), (86, 322)]:
        brick = [(bx, by), (bx + 40, by - 2), (bx + 42, by + 26), (bx + 2, by + 28)]
        f += frag_fill(brick, "#cf6a4f", rng, hatch=1)
        f += frag_ink(brick, rng, close=True, width=2.6)
    # 腿
    f += legs2(rng)
    return f


def skater(rng):
    """轮滑小队：圆头盔 + 条纹衫 + 脚上旱冰鞋（带轮）。"""
    helmet = "#e8590c"
    f = []
    # 头盔
    dome = egg(170, 114, 44, 30, 7)
    f += frag_fill(dome, helmet, rng, hatch=2)
    f += frag_ink(dome, rng, close=True)
    f += frag_line([(124, 128), (218, 126)], rng, width=4)
    f += frag_line([(150, 86), (150, 128)], rng, width=3, color="#f8f4d0")
    f += frag_line([(190, 86), (190, 126)], rng, width=3, color="#f8f4d0")
    # 脸
    face = egg(170, 166, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    f += frag_dot(154, 160, 3.8, rng)
    f += frag_dot(188, 158, 3.8, rng)
    f += frag_line([(158, 186), (172, 192), (186, 184)], rng, width=2.8, color=INK_SOFT)
    # 条纹衫
    body = [(126, 208), (216, 206), (232, 350), (108, 354)]
    f += frag_fill(body, "#4dabf7", rng, hatch=3)
    f += frag_ink(body, rng, close=True)
    for wy in (244, 276, 308):
        f += frag_line([(120, wy), (224, wy - 4)], rng, width=6, color="#f8f9fa")
    # 张开的双臂（保持平衡）
    f += frag_line([(126, 228), (82, 214)], rng)
    f += frag_line([(216, 226), (262, 210)], rng)
    # 腿（微曲）
    f += frag_line([(146, 352), (138, 396)], rng, width=5)
    f += frag_line([(200, 350), (210, 396)], rng, width=5)
    # 旱冰鞋（鞋身 + 两轮）
    for sx in (130, 206):
        shoe = [(sx - 22, 396), (sx + 18, 394), (sx + 20, 414), (sx - 24, 416)]
        f += frag_fill(shoe, "#f8f9fa", rng, hatch=1)
        f += frag_ink(shoe, rng, close=True)
        for wx in (sx - 14, sx + 12):
            f += frag_fill(egg(wx, 420, 7, 7, 6), "#e05a4f", rng, hatch=0)
            f += frag_ink(egg(wx, 420, 7, 7, 6), rng, close=True, width=2.2)
    return f


def diver(rng):
    """深海潜水员：潜水面镜 + 呼吸管 + 脚蹼 + 小鱼。"""
    suit = "#3f7f8c"
    f = []
    # 头 + 面镜（大圆罩）+ 呼吸管
    head = egg(170, 158, 42, 42, 8)
    f += frag_fill(head, "#ffdcb8", rng, hatch=1)
    f += frag_ink(head, rng, close=True)
    mask = egg(170, 158, 36, 30, 8)
    f += frag_fill(mask, "#bfe6ef", rng, hatch=0, opacity=0.55)
    f += frag_ink(mask, rng, close=True, width=3.4)
    f += frag_dot(156, 158, 3.6, rng)
    f += frag_dot(186, 156, 3.6, rng)
    # 呼吸管（从头顶绕到侧面）
    f += frag_line([(204, 130), (228, 118), (232, 150)], rng, width=4.4, color="#ffd166")
    # 潜水服
    body = [(126, 204), (216, 202), (232, 344), (108, 348)]
    f += frag_fill(body, suit, rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    # 手臂（一只手打招呼）
    f += frag_line([(126, 224), (92, 256)], rng)
    f += frag_line([(216, 220), (250, 196)], rng)
    f += frag_fill(egg(256, 188, 12, 12, 6), "#ffdcb8", rng, hatch=0)
    # 腿 + 脚蹼
    f += frag_line([(146, 346), (142, 392)], rng, width=5.5)
    f += frag_line([(200, 344), (206, 392)], rng, width=5.5)
    flip_l = [(118, 392), (142, 392), (132, 424), (112, 418)]
    flip_r = [(198, 392), (224, 392), (244, 416), (220, 424)]
    f += frag_fill(flip_l, "#ffd166", rng, hatch=1)
    f += frag_ink(flip_l, rng, close=True)
    f += frag_fill(flip_r, "#ffd166", rng, hatch=1)
    f += frag_ink(flip_r, rng, close=True)
    # 小鱼 + 气泡
    fish = egg(282, 262, 18, 12, 6)
    f += frag_fill(fish, "#f06595", rng, hatch=1)
    f += frag_ink(fish, rng, close=True)
    f += frag_fill([(298, 258), (312, 250), (312, 274), (298, 266)], "#f06595", rng, hatch=0)
    f += frag_dot(274, 260, 2.8, rng)
    for bx, by, br in [(110, 150, 6), (96, 128, 4.5), (120, 116, 3.5)]:
        b = egg(bx, by, br, br, 5)
        f += frag_fill(b, "#cfe4f5", rng, hatch=0)
        f += frag_ink(b, rng, close=True, width=2)
    return f


def explorer(rng):
    """探险队长：遮阳探险帽 + 背包 + 望远镜挂脖。"""
    hat = "#c9a86b"
    pack = "#7a5c3e"
    f = []
    # 探险帽：宽檐 + 顶冠
    brim = egg(170, 122, 64, 16, 8)
    f += frag_fill(brim, hat, rng, hatch=2)
    f += frag_ink(brim, rng, close=True)
    crown = egg(170, 100, 34, 22, 7)
    f += frag_fill(crown, hat, rng, hatch=2)
    f += frag_ink(crown, rng, close=True)
    # 脸
    face = egg(170, 164, 40, 38, 7)
    f += frag_fill(face, "#ffdcb8", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    f += frag_dot(154, 158, 3.8, rng)
    f += frag_dot(188, 156, 3.8, rng)
    f += frag_line([(158, 184), (172, 190), (186, 182)], rng, width=2.8, color=INK_SOFT)
    # 卡其上衣
    body = [(124, 206), (216, 204), (234, 352), (106, 356)]
    f += frag_fill(body, "#b5924f", rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    # 背包带（双肩）+ 侧漏的背包
    f += frag_line([(144, 208), (140, 300)], rng, width=5)
    f += frag_line([(198, 206), (202, 300)], rng, width=5)
    pack_box = [(74, 250), (122, 248), (128, 330), (80, 334)]
    f += frag_fill(pack_box, pack, rng, hatch=3)
    f += frag_ink(pack_box, rng, close=True)
    f += frag_line([(82, 282), (122, 280)], rng, width=3, color="#a9875f")
    # 挂脖望远镜
    f += frag_line([(156, 210), (150, 250)], rng, width=3, color=INK_SOFT)
    f += frag_line([(186, 208), (192, 248)], rng, width=3, color=INK_SOFT)
    for lx in (148, 196):
        lens = [(lx - 12, 250), (lx + 12, 248), (lx + 12, 274), (lx - 12, 276)]
        f += frag_fill(lens, "#4f5b6e", rng, hatch=1)
        f += frag_ink(lens, rng, close=True, width=2.6)
    # 右臂拿地图
    f += frag_line([(216, 226), (252, 250)], rng)
    map_p = [(248, 246), (312, 232), (318, 268), (254, 282)]
    f += frag_fill(map_p, "#e8dcae", rng, hatch=1)
    f += frag_ink(map_p, rng, close=True, width=2.8)
    f += frag_line([(262, 258), (296, 250)], rng, width=2.2, color=INK_SOFT)
    f += frag_line([(266, 268), (300, 260)], rng, width=2.2, color=INK_SOFT)
    # 左臂
    f += frag_line([(124, 228), (96, 266)], rng)
    # 登山靴
    f += legs2(rng, x1=144, x2=200, top=352, bottom=404, width=5.5)
    return f


# ------------------------------------------------- 怪物第三批 4 只
def sloth_monster(rng):
    """慢半拍树懒：挂在树枝上，眼圈 + 慢吞吞的笑。"""
    body = "#8a9a7b"
    belly = "#c3d1a6"
    f = []
    # 树枝
    f += frag_line([(60, 92), (280, 74)], rng, width=6, color="#8c5a2b")
    f += frag_line([(60, 92), (120, 60)], rng, width=4, color="#8c5a2b")
    f += frag_line([(200, 80), (240, 52)], rng, width=4, color="#8c5a2b")
    # 身体（挂在枝下的椭圆）
    bod = egg(170, 250, 74, 96, 9)
    f += frag_fill(bod, body, rng, hatch=5)
    f += frag_ink(bod, rng, close=True)
    # 肚皮
    f += frag_fill(egg(170, 288, 44, 52, 7), belly, rng, hatch=2)
    # 前爪抓枝
    for px in (118, 222):
        arm = egg(px, 128, 16, 40, 6)
        f += frag_fill(arm, body, rng, hatch=1)
        f += frag_ink(arm, rng, close=True)
        for cx in range(3):
            f += frag_line([(px - 10 + cx * 9, 96), (px - 8 + cx * 9, 112)], rng, width=2.6)
    # 头 + 眼圈
    head = egg(170, 176, 46, 42, 8)
    f += frag_fill(head, body, rng, hatch=3)
    f += frag_ink(head, rng, close=True)
    for ex in (148, 194):
        patch = egg(ex, 168, 15, 13, 6)
        f += frag_fill(patch, "#e8e2c8", rng, hatch=0)
        f += frag_ink(patch, rng, close=True, width=2.6)
    f += frag_dot(150, 168, 3.6, rng)
    f += frag_dot(196, 166, 3.6, rng)
    # 慢吞吞的笑 + 鼻
    f += frag_line([(164, 190), (176, 196)], rng, width=3)
    f += frag_line([(156, 208), (170, 214), (184, 206)], rng, width=2.8, color=INK_SOFT)
    # 后爪
    for px in (128, 214):
        foot = egg(px, 348, 18, 12, 6)
        f += frag_fill(foot, body, rng, hatch=1)
        f += frag_ink(foot, rng, close=True)
        for cx in range(3):
            f += frag_line([(px - 9 + cx * 8, 348), (px - 7 + cx * 8, 358)], rng, width=2.2)
    # Zzz（睡着一半）
    f += frag_line([(258, 140), (276, 140), (258, 162), (278, 162)], rng, width=2.8, color=INK_SOFT)
    return f


def mushroom_monster(rng):
    """耳背蘑菇：红帽子白点 + 矮胖菌柄身。"""
    cap = "#cf6a4f"
    stem = "#f8f4e3"
    f = []
    # 菌柄身（矮胖）
    body = [(118, 220), (222, 218), (238, 386), (102, 390)]
    f += frag_fill(body, stem, rng, hatch=3)
    f += frag_ink(body, rng, close=True)
    # 菌柄褶皱纹
    for wy in (300, 342):
        f += frag_line([(140, wy), (204, wy - 4)], rng, width=2.4, color=INK_SOFT)
    # 大红帽
    cap_pts = [(76, 224), (110, 128), (170, 100), (232, 126), (266, 222), (170, 244)]
    f += frag_fill(cap_pts, cap, rng, hatch=5)
    f += frag_ink(cap_pts, rng, close=True)
    # 帽檐下沿
    f += frag_line([(84, 218), (256, 214)], rng, width=3.6, color=INK_SOFT)
    # 白点（大小不一）
    for sx, sy, sr in [(128, 172, 13), (186, 148, 10), (224, 186, 9), (156, 206, 7)]:
        dot = egg(sx, sy, sr, sr * 0.85, 6)
        f += frag_fill(dot, "#fdf8e9", rng, hatch=0)
        f += frag_ink(dot, rng, close=True, width=2.2)
    # 脸（长在菌柄上，帽子压着眉）
    f += frag_dot(146, 268, 4.2, rng)
    f += frag_dot(192, 266, 4.2, rng)
    # 歪嘴（没听清的表情）
    f += frag_line([(148, 302), (166, 294), (190, 306)], rng, width=3.2)
    # 小短手
    f += frag_line([(112, 262), (84, 288)], rng, width=4.4)
    f += frag_line([(230, 258), (258, 284)], rng, width=4.4)
    # 脚
    f += frag_line([(146, 388), (144, 408)], rng, width=5)
    f += frag_line([(196, 386), (198, 408)], rng, width=5)
    f += frag_line([(126, 410), (164, 410)], rng, width=4)
    f += frag_line([(178, 410), (216, 410)], rng, width=4)
    return f


def scorpion_monster(rng):
    """拼写蝎子：弯尾毒针 + 双钳 + 甲壳纹。"""
    body = "#d9a441"
    dark = "#8c5a2b"
    f = []
    # 分节的身躯（三段椭圆，越往尾越小）
    seg1 = egg(160, 320, 66, 50, 8)
    f += frag_fill(seg1, body, rng, hatch=4)
    f += frag_ink(seg1, rng, close=True)
    seg2 = egg(228, 282, 38, 32, 7)
    f += frag_fill(seg2, body, rng, hatch=2)
    f += frag_ink(seg2, rng, close=True)
    seg3 = egg(254, 230, 28, 26, 6)
    f += frag_fill(seg3, body, rng, hatch=2)
    f += frag_ink(seg3, rng, close=True)
    # 弯钩尾巴 + 毒针
    tail = [(272, 206), (292, 172), (276, 140), (248, 130)]
    f += frag_ink(tail, rng, width=6)
    sting = [(252, 138), (232, 118), (250, 110)]
    f += frag_fill(sting, dark, rng, hatch=0)
    f += frag_ink(sting, rng, close=True, width=2.8)
    # 头部前伸 + 两只小眼
    head = egg(120, 288, 30, 26, 7)
    f += frag_fill(head, body, rng, hatch=2)
    f += frag_ink(head, rng, close=True)
    f += frag_dot(112, 278, 3.4, rng)
    f += frag_dot(132, 274, 3.4, rng)
    # 双钳（大 C 形）
    for mx, flip in [(84, 1), (156, -1)]:
        claw = [(mx, 262), (mx - 22 * flip, 236), (mx - 44 * flip, 252),
                (mx - 40 * flip, 278), (mx - 16 * flip, 288)]
        f += frag_fill(claw, body, rng, hatch=1)
        f += frag_ink(claw, rng, close=True)
        f += frag_line([(mx - 38 * flip, 258), (mx - 20 * flip, 264)], rng, width=2.6, color=dark)
    # 甲壳横纹
    for wy in (300, 326):
        f += frag_line([(128, wy), (196, wy - 6)], rng, width=2.6, color=dark)
    # 六条小短腿
    for lx in (130, 164, 198):
        f += frag_line([(lx, 362), (lx - 14, 402)], rng, width=4.2)
        f += frag_line([(lx + 26, 360), (lx + 38, 400)], rng, width=4.2)
    return f


def shark_monster(rng):
    """忘词鲨鱼：大背鳍 + 一排钝牙 + 肚皮反白。"""
    body = "#5a7d9a"
    belly = "#eef4fb"
    f = []
    # 主体（流线体，头朝左）
    body_pts = [(60, 260), (110, 196), (200, 176), (280, 214), (300, 268),
                (270, 330), (170, 352), (84, 322)]
    f += frag_fill(body_pts, body, rng, hatch=5)
    f += frag_ink(body_pts, rng, close=True)
    # 大背鳍
    fin = [(180, 180), (216, 108), (240, 184)]
    f += frag_fill(fin, body, rng, hatch=2)
    f += frag_ink(fin, rng, close=True)
    # 尾鳍（月牙双叉）
    tail = [(294, 240), (330, 186), (322, 262), (334, 330), (292, 300)]
    f += frag_fill(tail, body, rng, hatch=2)
    f += frag_ink(tail, rng, close=True)
    # 胸鳍
    pect = [(160, 320), (140, 376), (196, 336)]
    f += frag_fill(pect, body, rng, hatch=1)
    f += frag_ink(pect, rng, close=True)
    # 肚皮反白
    belly_pts = [(92, 300), (180, 318), (262, 300), (268, 326), (170, 350), (86, 320)]
    f += frag_fill(belly_pts, belly, rng, hatch=1)
    # 鳃线
    for gx in (214, 230, 246):
        f += frag_line([(gx, 244), (gx - 6, 282)], rng, width=2.6, color=INK_SOFT)
    # 眼
    f += frag_dot(118, 238, 4.6, rng)
    # 张嘴 + 一排钝牙
    mouth = [(76, 282), (150, 300)]
    f += frag_ink(mouth, rng, width=3.6)
    for tx in range(5):
        bx = 84 + tx * 14
        tooth = [(bx, 286 + tx), (bx + 5, 296 + tx * 0.6), (bx + 10, 287 + tx)]
        f += frag_fill(tooth, "#fdf8e9", rng, hatch=0)
        f += frag_ink(tooth, rng, close=True, width=1.8)
    # 气泡（忘了词）
    for bx, by, br in [(96, 158, 7), (120, 132, 5), (140, 112, 3.5)]:
        b = egg(bx, by, br, br, 5)
        f += frag_fill(b, "#cfe4f5", rng, hatch=0)
        f += frag_ink(b, rng, close=True, width=2)
    return f


# ------------------------------------------------- 怪物第四批 8 只
def snail_monster(rng):
    """拖延蜗牛：螺旋壳 + 两根眼柄 + 慢吞吞的腹足。"""
    shell = "#d98b5f"
    body = "#c9b98a"
    f = []
    # 腹足（底下一长条）
    foot = [(70, 372), (258, 366), (266, 396), (64, 402)]
    f += frag_fill(foot, body, rng, hatch=3)
    f += frag_ink(foot, rng, close=True)
    # 身体颈
    neck = [(120, 300), (150, 280), (170, 360), (110, 360)]
    f += frag_fill(neck, body, rng, hatch=2)
    f += frag_ink(neck, rng, close=True)
    # 螺旋壳（一圈圈折线）
    shell_o = egg(200, 280, 78, 74, 10)
    f += frag_fill(shell_o, shell, rng, hatch=5)
    f += frag_ink(shell_o, rng, close=True)
    spiral = [(200, 280)]
    for k in range(6):
        r = 12 + k * 11
        a = k * 1.1
        spiral.append((200 + r * math.cos(a), 280 + r * math.sin(a)))
    f += frag_line(spiral, rng, width=3, color="#8c5a2b")
    # 头 + 两根眼柄
    head = egg(108, 288, 26, 24, 7)
    f += frag_fill(head, body, rng, hatch=1)
    f += frag_ink(head, rng, close=True)
    for tx, ty in [(98, 262), (122, 258)]:
        f += frag_line([(tx, 272), (tx - 2, ty)], rng, width=3)
        f += frag_fill(egg(tx - 2, ty - 6, 6, 6, 6), "#fdf8e9", rng, hatch=0)
        f += frag_ink(egg(tx - 2, ty - 6, 6, 6, 6), rng, close=True, width=2)
        f += frag_dot(tx - 2, ty - 6, 2.4, rng)
    # 黏液尾迹
    f += frag_line([(64, 406), (44, 408)], rng, width=2.4, color=INK_SOFT)
    # Zzz（拖延打盹）
    f += frag_line([(300, 210), (318, 210), (300, 232), (320, 232)], rng, width=2.8, color=INK_SOFT)
    return f


def monkey_monster(rng):
    """粗心猴：圆耳 + 长卷尾 + 歪咧嘴。"""
    fur = "#a86a3d"
    face = "#e6c091"
    f = []
    # 身体
    body = egg(168, 300, 58, 66, 8)
    f += frag_fill(body, fur, rng, hatch=4)
    f += frag_ink(body, rng, close=True)
    # 肚皮
    f += frag_fill(egg(168, 320, 34, 40, 7), face, rng, hatch=1)
    # 长卷尾
    tail = [(220, 340), (280, 330), (306, 288), (286, 262), (300, 244)]
    f += frag_ink(tail, rng, width=5)
    # 两只圆耳
    for ex in (128, 212):
        ear = egg(ex, 156, 22, 22, 6)
        f += frag_fill(ear, fur, rng, hatch=1)
        f += frag_ink(ear, rng, close=True)
        f += frag_fill(egg(ex, 158, 11, 11, 6), face, rng, hatch=0)
    # 头
    head = egg(170, 178, 44, 42, 8)
    f += frag_fill(head, fur, rng, hatch=3)
    f += frag_ink(head, rng, close=True)
    # 心形脸盘
    f += frag_fill(egg(170, 190, 30, 28, 7), face, rng, hatch=1)
    # 眼（一大一小，粗心）
    f += frag_fill(egg(154, 176, 9, 9, 6), "#fdf8e9", rng, hatch=0)
    f += frag_dot(154, 176, 4, rng)
    f += frag_fill(egg(190, 172, 7, 7, 6), "#fdf8e9", rng, hatch=0)
    f += frag_dot(192, 172, 3, rng)
    # 歪咧嘴
    f += frag_line([(156, 206), (172, 212), (190, 202)], rng, width=3, color=INK_SOFT)
    # 两只手臂
    f += frag_line([(120, 268), (88, 296)], rng, width=4.6)
    f += frag_line([(216, 264), (248, 250)], rng, width=4.6)
    # 脚
    for fx in (140, 200):
        f += frag_fill(egg(fx, 362, 16, 12, 6), face, rng, hatch=0)
        f += frag_ink(egg(fx, 362, 16, 12, 6), rng, close=True)
    return f


def parrot_monster(rng):
    """复读鹦鹉：大弯钩嘴 + 头冠 + 大翅膀。"""
    body = "#4caf6d"
    beak = "#f2a00c"
    f = []
    # 身体
    body_o = egg(176, 288, 56, 72, 8)
    f += frag_fill(body_o, body, rng, hatch=4)
    f += frag_ink(body_o, rng, close=True)
    # 大翅膀（左侧一片）
    wing = [(120, 250), (70, 300), (96, 368), (160, 340)]
    f += frag_fill(wing, "#3d8b56", rng, hatch=3)
    f += frag_ink(wing, rng, close=True)
    for wx in (92, 112, 132):
        f += frag_line([(wx, 300), (wx + 8, 344)], rng, width=2.4, color=INK_SOFT)
    # 尾巴
    tail = [(210, 344), (256, 392), (228, 350), (200, 356)]
    f += frag_fill(tail, "#e05a4f", rng, hatch=1)
    f += frag_ink(tail, rng, close=True)
    # 头
    head = egg(170, 168, 42, 40, 8)
    f += frag_fill(head, body, rng, hatch=3)
    f += frag_ink(head, rng, close=True)
    # 头冠（几根竖毛）
    for cx in (150, 168, 186):
        f += frag_line([(cx, 130), (cx - 4, 108)], rng, width=3, color=INK_SOFT)
    # 弯钩大嘴
    hook = [(196, 168), (238, 176), (230, 210), (210, 196)]
    f += frag_fill(hook, beak, rng, hatch=1)
    f += frag_ink(hook, rng, close=True)
    f += frag_line([(210, 182), (226, 190)], rng, width=2.6)
    # 眼
    f += frag_fill(egg(168, 160, 9, 9, 6), "#fdf8e9", rng, hatch=0)
    f += frag_ink(egg(168, 160, 9, 9, 6), rng, close=True, width=2.2)
    f += frag_dot(168, 160, 4, rng)
    # 抓爪
    for fx in (150, 200):
        f += frag_line([(fx, 356), (fx - 8, 384)], rng, width=3.4)
        f += frag_line([(fx, 356), (fx + 8, 384)], rng, width=3.4)
    # 复读气泡（同一句话重复）
    for bx, by in [(276, 120), (302, 150)]:
        b = egg(bx, by, 12, 11, 6)
        f += frag_fill(b, "#fdf8e9", rng, hatch=0)
        f += frag_ink(b, rng, close=True, width=2.2)
        f += frag_line([(bx - 5, by), (bx + 5, by)], rng, width=2, color=INK_SOFT)
    return f


def hippo_monster(rng):
    """吞页河马：宽大嘴 + 两颗獠牙 + 矮胖身。"""
    body = "#7a8899"
    mouth = "#c06577"
    f = []
    # 矮胖身体
    body_o = egg(170, 300, 86, 78, 10)
    f += frag_fill(body_o, body, rng, hatch=6)
    f += frag_ink(body_o, rng, close=True)
    # 大脑袋（前倾）
    head = egg(150, 200, 66, 54, 9)
    f += frag_fill(head, body, rng, hatch=4)
    f += frag_ink(head, rng, close=True)
    # 宽嘴（一条大横线 + 下面张开）
    f += frag_line([(96, 236), (212, 230)], rng, width=4.2)
    mouth_o = [(104, 238), (206, 232), (200, 272), (112, 276)]
    f += frag_fill(mouth_o, mouth, rng, hatch=2)
    f += frag_ink(mouth_o, rng, close=True)
    # 两颗獠牙
    for tx in (120, 178):
        tooth = [(tx, 240), (tx + 8, 262), (tx + 16, 240)]
        f += frag_fill(tooth, "#fdf8e9", rng, hatch=0)
        f += frag_ink(tooth, rng, close=True, width=2)
    # 小眼（长在头上）
    for ex in (122, 178):
        f += frag_fill(egg(ex, 168, 8, 8, 6), "#fdf8e9", rng, hatch=0)
        f += frag_ink(egg(ex, 168, 8, 8, 6), rng, close=True, width=2)
        f += frag_dot(ex, 168, 3.4, rng)
    # 两只小圆耳
    for ex in (108, 196):
        ear = egg(ex, 148, 12, 12, 6)
        f += frag_fill(ear, body, rng, hatch=0)
        f += frag_ink(ear, rng, close=True, width=2.4)
    # 四条短腿
    for lx in (112, 152, 196, 232):
        f += frag_line([(lx, 362), (lx - 2, 396)], rng, width=6)
        f += frag_line([(lx - 12, 398), (lx + 12, 398)], rng, width=4)
    # 吃剩的书页
    f += frag_fill([(256, 300), (300, 294), (304, 328), (260, 334)], "#e8dcae", rng, hatch=1)
    f += frag_ink([(256, 300), (300, 294), (304, 328), (260, 334)], rng, close=True, width=2.4)
    return f


def puffer_monster(rng):
    """易怒河豚：鼓圆身子 + 周身尖刺 + 鼓起的腮。"""
    body = "#7fb0c9"
    belly = "#eaf3f8"
    f = []
    # 鼓圆身体
    body_o = egg(170, 260, 80, 82, 12)
    f += frag_fill(body_o, body, rng, hatch=6)
    f += frag_ink(body_o, rng, close=True)
    # 肚皮
    f += frag_fill(egg(170, 292, 52, 52, 9), belly, rng, hatch=2)
    # 周身尖刺
    import math as _m
    for k in range(11):
        a = _m.pi * 0.15 + k * (_m.pi * 1.5 / 10)
        cx = 170 + 80 * _m.cos(a)
        cy = 260 + 82 * _m.sin(a)
        ox = 170 + 100 * _m.cos(a)
        oy = 260 + 102 * _m.sin(a)
        f += frag_line([(cx, cy), (ox, oy)], rng, width=3, color="#4f7a94")
    # 小胸鳍
    fin = [(96, 262), (66, 288), (100, 296)]
    f += frag_fill(fin, body, rng, hatch=1)
    f += frag_ink(fin, rng, close=True)
    # 眼（瞪得溜圆）
    for ex in (146, 198):
        f += frag_fill(egg(ex, 220, 12, 12, 6), "#fdf8e9", rng, hatch=0)
        f += frag_ink(egg(ex, 220, 12, 12, 6), rng, close=True, width=2.4)
        f += frag_dot(ex, 220, 4.5, rng)
    # 生气撇嘴
    f += frag_line([(150, 300), (170, 292), (192, 300)], rng, width=3.4)
    # 腮帮（鼓起两团）
    for ex in (118, 226):
        f += frag_fill(egg(ex, 260, 14, 12, 6), "#bfe6ef", rng, hatch=0)
    # 头顶生气的青筋符号
    f += frag_line([(160, 148), (168, 132), (176, 148)], rng, width=2.6, color="#c0576b")
    return f


def moth_monster(rng):
    """啃书飞蛾：两扇大粉翅 + 羽毛触角 + 毛茸茸身子。"""
    wing = "#c99ad4"
    body = "#8a7a5c"
    f = []
    # 两扇大翅膀
    wl = [(164, 220), (78, 180), (60, 280), (120, 330), (162, 296)]
    wr = [(176, 220), (262, 180), (282, 280), (220, 330), (178, 296)]
    f += frag_fill(wl, wing, rng, hatch=4)
    f += frag_ink(wl, rng, close=True)
    f += frag_fill(wr, wing, rng, hatch=4)
    f += frag_ink(wr, rng, close=True)
    for wx in (96, 116, 132):
        f += frag_line([(wx, 214), (wx - 6, 296)], rng, width=2.2, color=INK_SOFT)
    for wx in (210, 232, 250):
        f += frag_line([(wx, 214), (wx + 6, 296)], rng, width=2.2, color=INK_SOFT)
    # 翅膀上的眼斑
    for ex in (96, 246):
        f += frag_fill(egg(ex, 244, 12, 12, 6), "#5f4b6e", rng, hatch=0)
    # 毛茸茸身子（分节）
    for sy, sr in [(210, 22), (262, 26), (314, 20)]:
        seg = egg(170, sy, 26, sr, 7)
        f += frag_fill(seg, body, rng, hatch=2)
        f += frag_ink(seg, rng, close=True)
    # 羽毛触角
    for side in (-1, 1):
        ant = [(170, 188), (170 + side * 34, 148), (170 + side * 52, 132)]
        f += frag_ink(ant, rng, width=3)
        for ax, ay in [(170 + side * 24, 162), (170 + side * 44, 140)]:
            f += frag_line([(ax, ay), (ax - side * 8, ay - 10)], rng, width=1.8, color=INK_SOFT)
    # 头 + 眼
    head = egg(170, 200, 22, 20, 7)
    f += frag_fill(head, body, rng, hatch=1)
    f += frag_ink(head, rng, close=True)
    f += frag_dot(160, 198, 3.4, rng)
    f += frag_dot(182, 198, 3.4, rng)
    # 被啃的书（下方）
    book = [(128, 356), (214, 352), (218, 392), (132, 396)]
    f += frag_fill(book, "#e8dcae", rng, hatch=1)
    f += frag_ink(book, rng, close=True, width=2.4)
    f += frag_line([(150, 372), (196, 368)], rng, width=2, color=INK_SOFT)
    return f


def walrus_monster(rng):
    """健忘海象：大圆鼻 + 两颗长牙 + 两把鳍。"""
    body = "#8f97a8"
    f = []
    # 大身子
    body_o = egg(170, 290, 80, 84, 10)
    f += frag_fill(body_o, body, rng, hatch=6)
    f += frag_ink(body_o, rng, close=True)
    # 大圆鼻（中间一团）
    nose = egg(170, 210, 34, 28, 8)
    f += frag_fill(nose, "#a4aebd", rng, hatch=2)
    f += frag_ink(nose, rng, close=True)
    # 胡须点
    for sx in (146, 154, 186, 194):
        f += frag_dot(sx, 236, 2.4, rng, color=INK_SOFT)
    # 眼（迷糊）
    for ex in (148, 194):
        f += frag_line([(ex - 8, 186), (ex + 8, 186)], rng, width=3)
    # 两颗长牙
    for tx in (146, 190):
        tusk = [(tx, 244), (tx + 4, 316), (tx + 14, 314), (tx + 12, 244)]
        f += frag_fill(tusk, "#f4f0e0", rng, hatch=1)
        f += frag_ink(tusk, rng, close=True, width=2.4)
    # 两把鳍
    fl = [(92, 300), (58, 344), (104, 352)]
    fr = [(250, 300), (286, 344), (238, 352)]
    f += frag_fill(fl, body, rng, hatch=1)
    f += frag_ink(fl, rng, close=True)
    f += frag_fill(fr, body, rng, hatch=1)
    f += frag_ink(fr, rng, close=True)
    # 头顶问号（健忘）
    q = [(256, 130), (272, 118), (286, 132), (272, 150), (272, 162)]
    f += frag_line(q, rng, width=3, color=INK_SOFT)
    f += frag_dot(272, 176, 3, rng, color=INK_SOFT)
    return f


def hedgehog_monster(rng):
    """乱序刺猬：满背尖刺 + 小圆脸 + 短腿。"""
    body = "#b0895a"
    f = []
    # 身子（前半圆脸区、后半刺区）
    body_o = egg(170, 296, 74, 64, 9)
    f += frag_fill(body_o, body, rng, hatch=4)
    f += frag_ink(body_o, rng, close=True)
    # 满背尖刺（后半圈朝外的三角）
    import math as _m
    for k in range(9):
        a = -_m.pi * 0.85 + k * (_m.pi * 1.4 / 8)
        bx = 200 + 60 * _m.cos(a)
        by = 296 + 58 * _m.sin(a)
        tx = 210 + 86 * _m.cos(a)
        ty = 296 + 84 * _m.sin(a)
        sp = [(bx - 6, by), (tx, ty), (bx + 8, by + 6)]
        f += frag_fill(sp, "#6b4a2c", rng, hatch=0)
        f += frag_ink(sp, rng, close=True, width=2)
    # 小圆脸（前左下）
    face = egg(110, 314, 34, 32, 7)
    f += frag_fill(face, "#e0c290", rng, hatch=1)
    f += frag_ink(face, rng, close=True)
    # 鼻
    f += frag_dot(82, 320, 5, rng)
    # 眼 + 眯嘴
    f += frag_dot(112, 306, 3.4, rng)
    f += frag_line([(100, 330), (120, 328)], rng, width=2.6, color=INK_SOFT)
    # 短腿
    for lx in (120, 160, 200, 236):
        f += frag_line([(lx, 356), (lx - 2, 388)], rng, width=5)
    # 混乱的字母（乱序）
    for cx, cy in [(250, 210), (278, 240), (240, 250)]:
        f += frag_line([(cx - 8, cy + 8), (cx, cy - 8), (cx + 8, cy + 8)], rng, width=2.6, color=INK_SOFT)
    return f


# ---------------------------------------------------------------- 十二生肖勇士 12 个
def zodiac_rat(rng):
    fur = "#8b95a5"
    pink = "#ffd1e5"
    gold = "#f7c948"
    f = []
    # 大圆耳朵
    f += frag_fill(egg(118, 86, 26, 25, 7), pink, rng, hatch=1)
    f += frag_ink(egg(118, 86, 26, 25, 7), rng, close=True)
    f += frag_fill(egg(224, 84, 26, 25, 7), pink, rng, hatch=1)
    f += frag_ink(egg(224, 84, 26, 25, 7), rng, close=True)
    # 头与尖鼻
    f += frag_fill(egg(170, 136, 50, 46, 7), fur, rng, hatch=2)
    f += frag_ink(egg(170, 136, 50, 46, 7), rng, close=True)
    f += frag_fill([(150, 150), (192, 148), (172, 176)], "#e8ecf2", rng, hatch=0)
    f += frag_ink([(150, 150), (192, 148), (172, 176)], rng, close=True, width=3.2)
    f += frag_dot(153, 126, 4, rng)
    f += frag_dot(189, 124, 4, rng)
    f += frag_dot(172, 158, 4.2, rng, color=INK)
    # 王冠（鼠王）
    f += frag_fill([(144, 80), (150, 50), (164, 68), (176, 44), (190, 68), (202, 48), (204, 82)], gold, rng, hatch=1)
    f += frag_ink([(144, 80), (150, 50), (164, 68), (176, 44), (190, 68), (202, 48), (204, 82)], rng, close=True, width=3.4)
    # 身体 + 元音字母 A 的笔划
    f += frag_fill([(128, 190), (214, 188), (228, 340), (114, 344)], fur, rng, hatch=3)
    f += frag_ink([(128, 190), (214, 188), (228, 340), (114, 344)], rng, close=True)
    f += frag_line([(152, 290), (172, 244), (194, 290)], rng, width=4, color=gold)
    f += frag_line([(160, 272), (186, 270)], rng, width=3.4, color=gold)
    # 长尾巴
    f += frag_line([(226, 320), (266, 296), (280, 326), (268, 358)], rng, width=4.2)
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_ox(rng):
    hide = "#a86a3d"
    cream = "#f2e6c8"
    gold = "#f7c948"
    f = []
    # 牛角 + 耳朵
    f += frag_fill([(124, 98), (100, 56), (146, 80)], cream, rng, hatch=1)
    f += frag_ink([(124, 98), (100, 56), (146, 80)], rng, close=True)
    f += frag_fill([(218, 96), (242, 54), (196, 78)], cream, rng, hatch=1)
    f += frag_ink([(218, 96), (242, 54), (196, 78)], rng, close=True)
    f += frag_fill(egg(120, 112, 16, 13, 6), hide, rng, hatch=0)
    f += frag_fill(egg(222, 110, 16, 13, 6), hide, rng, hatch=0)
    # 头与口鼻
    f += frag_fill(egg(170, 140, 52, 48, 7), hide, rng, hatch=2)
    f += frag_ink(egg(170, 140, 52, 48, 7), rng, close=True)
    f += frag_fill(egg(170, 166, 32, 22, 7), cream, rng, hatch=1)
    f += frag_ink(egg(170, 166, 32, 22, 7), rng, close=True, width=3.2)
    f += frag_dot(158, 164, 3.6, rng)
    f += frag_dot(184, 162, 3.6, rng)
    f += frag_dot(148, 130, 4, rng)
    f += frag_dot(192, 128, 4, rng)
    # 鼻环
    f += frag_ink(egg(171, 182, 9, 8, 6), rng, close=True, width=3, soft=True)
    # 身体 + 闯关旗
    f += frag_fill([(126, 192), (216, 190), (230, 340), (114, 344)], hide, rng, hatch=3)
    f += frag_ink([(126, 192), (216, 190), (230, 340), (114, 344)], rng, close=True)
    f += frag_line([(244, 158), (244, 322)], rng, width=4)
    f += frag_fill([(246, 160), (300, 172), (246, 196)], gold, rng, hatch=1)
    f += frag_ink([(246, 160), (300, 172), (246, 196)], rng, close=True, width=3.2)
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_tiger(rng):
    fur = "#f28f2b"
    dark = "#4a2e14"
    cream = "#fff0cc"
    f = []
    f += frag_fill([(122, 104), (108, 62), (152, 92)], fur, rng, hatch=1)
    f += frag_fill([(218, 102), (234, 60), (190, 90)], fur, rng, hatch=1)
    f += frag_ink([(122, 104), (108, 62), (152, 92)], rng, close=True)
    f += frag_ink([(218, 102), (234, 60), (190, 90)], rng, close=True)
    f += frag_fill(egg(170, 132, 51, 47, 7), fur, rng, hatch=3)
    f += frag_ink(egg(170, 132, 51, 47, 7), rng, close=True)
    # 王字纹 + 虎须
    f += frag_line([(162, 96), (178, 96)], rng, width=3, color=dark)
    f += frag_line([(170, 88), (170, 106)], rng, width=3, color=dark)
    f += frag_fill(egg(170, 152, 26, 18, 6), cream, rng, hatch=1)
    f += frag_dot(152, 128, 4, rng)
    f += frag_dot(190, 126, 4, rng)
    f += frag_line([(148, 154), (116, 150)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(192, 152), (224, 148)], rng, width=2.6, color=INK_SOFT)
    f += frag_fill([(128, 186), (214, 184), (228, 340), (114, 344)], fur, rng, hatch=3)
    f += frag_ink([(128, 186), (214, 184), (228, 340), (114, 344)], rng, close=True)
    for sy in (222, 252, 284):
        f += frag_line([(136, sy), (158, sy - 4)], rng, width=3, color=dark)
        f += frag_line([(184, sy - 4), (208, sy)], rng, width=3, color=dark)
    # 单词书
    f += frag_fill([(214, 268), (276, 264), (278, 316), (216, 320)], "#5b8ff9", rng, hatch=1)
    f += frag_ink([(214, 268), (260, 264), (258, 318), (216, 320)], rng, close=True, width=3.2)
    f += frag_line([(260, 264), (262, 318)], rng, width=2.6, color="#fdf8e9")
    f += frag_line([(226, 282), (252, 280)], rng, width=2.4, color="#fdf8e9")
    f += frag_line([(226, 294), (250, 292)], rng, width=2.4, color="#fdf8e9")
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_rabbit(rng):
    white = "#f8f9fa"
    pink = "#ffd1e5"
    gold = "#f7c948"
    f = []
    # 长耳朵
    f += frag_fill([(142, 120), (126, 24), (162, 26), (166, 118)], white, rng, hatch=1)
    f += frag_ink([(142, 120), (126, 24), (162, 26), (166, 118)], rng, close=True)
    f += frag_fill([(188, 118), (188, 28), (224, 30), (210, 122)], white, rng, hatch=1)
    f += frag_ink([(188, 118), (188, 28), (224, 30), (210, 122)], rng, close=True)
    f += frag_fill([(144, 108), (136, 52), (154, 52), (152, 110)], pink, rng, hatch=0)
    f += frag_fill([(196, 106), (196, 52), (214, 54), (208, 108)], pink, rng, hatch=0)
    # 头
    f += frag_fill(egg(170, 144, 50, 44, 7), white, rng, hatch=1)
    f += frag_ink(egg(170, 144, 50, 46, 7), rng, close=True)
    f += frag_dot(154, 142, 4, rng)
    f += frag_dot(188, 140, 4, rng)
    f += frag_fill(egg(170, 162, 7, 6, 6), pink, rng, hatch=0)
    f += frag_line([(164, 174), (170, 178), (177, 172)], rng, width=2.6, color=INK_SOFT)
    # 身体 + 音符（韵律）
    f += frag_fill([(128, 194), (214, 192), (228, 340), (114, 344)], white, rng, hatch=3)
    f += frag_ink([(128, 194), (214, 192), (228, 340), (114, 344)], rng, close=True)
    f += frag_fill(egg(140, 264, 11, 9, 6), gold, rng, hatch=0)
    f += frag_line([(150, 262), (150, 220)], rng, width=3.4, color=gold)
    f += frag_fill(egg(152, 216, 11, 8, 6), gold, rng, hatch=0)
    # 尾巴
    f += frag_fill(egg(228, 322, 13, 12, 6), white, rng, hatch=0)
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_dragon(rng):
    green = "#56b97a"
    gold = "#ffd166"
    cream = "#f2e6c8"
    f = []
    # 龙角 + 须
    f += frag_fill([(132, 98), (112, 48), (148, 78)], gold, rng, hatch=1)
    f += frag_ink([(132, 98), (112, 48), (148, 78)], rng, close=True)
    f += frag_fill([(210, 96), (232, 46), (196, 76)], gold, rng, hatch=1)
    f += frag_ink([(210, 96), (232, 46), (196, 76)], rng, close=True)
    # 头
    f += frag_fill(egg(170, 136, 50, 46, 7), green, rng, hatch=2)
    f += frag_ink(egg(170, 136, 50, 46, 7), rng, close=True)
    f += frag_fill([(136, 150), (204, 148), (176, 180)], cream, rng, hatch=1)
    f += frag_dot(148, 128, 4.2, rng)
    f += frag_dot(192, 126, 4.2, rng)
    f += frag_line([(146, 158), (112, 170)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(194, 156), (228, 168)], rng, width=2.6, color=INK_SOFT)
    # 小翅膀
    f += frag_fill([(120, 204), (60, 168), (92, 250)], green, rng, hatch=2)
    f += frag_ink([(120, 204), (60, 168), (92, 250)], rng, close=True)
    f += frag_fill([(220, 204), (280, 168), (248, 250)], green, rng, hatch=2)
    f += frag_ink([(220, 204), (280, 168), (248, 250)], rng, close=True)
    # 身体 + 肚皮鳞纹
    f += frag_fill([(126, 188), (216, 186), (230, 340), (114, 344)], green, rng, hatch=3)
    f += frag_ink([(126, 188), (216, 186), (230, 340), (114, 344)], rng, close=True)
    for sy in (236, 272, 308):
        f += frag_line([(148, sy), (192, sy - 3)], rng, width=3, color=gold)
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_snake(rng):
    teal = "#4fb3a1"
    pale = "#eef4fb"
    f = []
    # 盘起来的身体（无腿）
    f += frag_fill(egg(170, 344, 92, 58, 9), teal, rng, hatch=4)
    f += frag_ink(egg(170, 344, 92, 58, 9), rng, close=True)
    f += frag_fill(egg(170, 300, 66, 40, 8), teal, rng, hatch=2)
    f += frag_ink(egg(170, 300, 66, 40, 8), rng, close=True)
    f += frag_line([(112, 344), (228, 340)], rng, width=3, color=pale)
    f += frag_line([(124, 368), (216, 364)], rng, width=3, color=pale)
    # 头 + 眼镜（学者）
    f += frag_fill(egg(170, 170, 52, 46, 7), teal, rng, hatch=2)
    f += frag_ink(egg(170, 170, 52, 46, 7), rng, close=True)
    f += frag_ink(egg(148, 168, 17, 15, 6), rng, close=True, width=3.4, soft=True)
    f += frag_ink(egg(194, 166, 17, 15, 6), rng, close=True, width=3.4, soft=True)
    f += frag_line([(165, 166), (177, 166)], rng, width=3, color=pale)
    f += frag_dot(148, 168, 3, rng)
    f += frag_dot(194, 166, 3, rng)
    f += frag_line([(162, 196), (170, 200), (180, 194)], rng, width=2.6, color=INK_SOFT)
    # 信子
    f += frag_line([(170, 206), (172, 226)], rng, width=2.6, color="#f55f5f")
    f += frag_line([(172, 226), (164, 236)], rng, width=2, color="#f55f5f")
    f += frag_line([(172, 226), (182, 234)], rng, width=2, color="#f55f5f")
    return f


def zodiac_horse(rng):
    coat = "#b57a4a"
    mane = "#6b4a2c"
    steel = "#9fb3c8"
    f = []
    # 长脸 + 耳朵
    f += frag_fill([(150, 106), (144, 58), (166, 88)], coat, rng, hatch=0)
    f += frag_ink([(150, 106), (144, 58), (166, 88)], rng, close=True)
    f += frag_fill([(190, 104), (196, 56), (174, 86)], coat, rng, hatch=0)
    f += frag_ink([(190, 104), (196, 56), (174, 86)], rng, close=True)
    f += frag_fill([(138, 96), (172, 84), (206, 98), (208, 196), (132, 198)], coat, rng, hatch=3)
    f += frag_ink([(138, 96), (172, 84), (206, 98), (208, 196), (132, 198)], rng, close=True)
    # 鬃毛
    f += frag_fill([(208, 96), (238, 112), (222, 136), (248, 152), (216, 174)], mane, rng, hatch=2)
    f += frag_ink([(208, 96), (238, 112), (222, 136), (248, 152), (216, 174)], rng, close=True)
    f += frag_dot(156, 132, 4, rng)
    f += frag_dot(188, 130, 4, rng)
    # 骑士头盔 + 身体
    f += frag_fill(egg(170, 110, 54, 26, 7), steel, rng, hatch=2)
    f += frag_ink(egg(170, 110, 54, 26, 7), rng, close=True)
    f += frag_fill([(126, 204), (216, 202), (230, 342), (114, 346)], coat, rng, hatch=3)
    f += frag_ink([(126, 204), (216, 202), (230, 342), (114, 346)], rng, close=True)
    f += frag_line([(152, 246), (190, 244)], rng, width=3.4, color=steel)
    f += frag_line([(152, 246), (152, 300)], rng, width=3, color=steel)
    f += frag_line([(190, 244), (190, 300)], rng, width=3, color=steel)
    # 马尾
    f += frag_fill([(122, 220), (80, 270), (108, 320), (136, 276)], mane, rng, hatch=2)
    f += frag_ink([(122, 220), (80, 270), (108, 320), (136, 276)], rng, close=True)
    f += legs2(rng, top=346, bottom=412)
    return f


def zodiac_goat(rng):
    wool = "#f2e6c8"
    horn = "#9c6b3f"
    gold = "#f7c948"
    f = []
    # 卷角
    f += frag_line([(128, 104), (102, 80), (116, 52), (142, 62), (134, 84)], rng, width=5.5, color=horn)
    f += frag_line([(214, 102), (240, 78), (226, 50), (200, 60), (208, 82)], rng, width=5.5, color=horn)
    # 蓬松羊毛头
    f += frag_fill(egg(170, 142, 54, 48, 9), wool, rng, hatch=3)
    f += frag_ink(egg(170, 142, 54, 48, 9), rng, close=True)
    for hx, hy in [(130, 112), (170, 94), (210, 112), (144, 178), (198, 178)]:
        f += frag_ink(egg(hx, hy, 11, 10, 6), rng, close=True, width=2.8, soft=True)
    f += frag_dot(152, 140, 4, rng)
    f += frag_dot(190, 138, 4, rng)
    f += frag_line([(160, 160), (170, 164), (181, 158)], rng, width=2.6, color=INK_SOFT)
    # 身体 + 学士卷轴
    f += frag_fill([(126, 196), (216, 194), (230, 342), (114, 346)], wool, rng, hatch=4)
    f += frag_ink([(126, 196), (216, 194), (230, 342), (114, 346)], rng, close=True)
    f += frag_fill([(206, 260), (274, 256), (276, 302), (208, 306)], "#fdf8e9", rng, hatch=1)
    f += frag_ink([(206, 260), (274, 256), (276, 302), (208, 306)], rng, close=True, width=3.2)
    f += frag_line([(218, 274), (262, 272)], rng, width=2.6, color=gold)
    f += frag_line([(218, 288), (256, 286)], rng, width=2.6, color=gold)
    f += legs2(rng, top=346, bottom=411)
    return f


def zodiac_monkey(rng):
    fur = "#a86a3d"
    face = "#e6c091"
    blue = "#5b8ff9"
    f = []
    # 大耳朵
    f += frag_fill(egg(116, 128, 22, 21, 7), fur, rng, hatch=1)
    f += frag_ink(egg(116, 128, 22, 21, 7), rng, close=True)
    f += frag_fill(egg(226, 126, 22, 21, 7), fur, rng, hatch=1)
    f += frag_ink(egg(226, 126, 22, 21, 7), rng, close=True)
    # 桃心脸
    f += frag_fill(egg(170, 132, 50, 47, 7), fur, rng, hatch=2)
    f += frag_ink(egg(170, 132, 50, 47, 7), rng, close=True)
    f += frag_fill(egg(170, 152, 34, 28, 7), face, rng, hatch=1)
    f += frag_ink(egg(170, 152, 34, 28, 7), rng, close=True, width=3)
    f += frag_dot(156, 128, 4, rng)
    f += frag_dot(186, 126, 4, rng)
    f += frag_line([(160, 162), (170, 168), (181, 160)], rng, width=2.6, color=INK_SOFT)
    # 身体 + 翻译词典
    f += frag_fill([(128, 190), (214, 188), (228, 340), (114, 344)], fur, rng, hatch=3)
    f += frag_ink([(128, 190), (214, 188), (228, 340), (114, 344)], rng, close=True)
    f += frag_fill([(208, 258), (274, 254), (276, 316), (210, 320)], blue, rng, hatch=1)
    f += frag_ink([(208, 258), (274, 254), (276, 316), (210, 320)], rng, close=True, width=3.2)
    f += frag_line([(242, 258), (242, 318)], rng, width=2.6, color="#fdf8e9")
    f += frag_line([(218, 278), (234, 276)], rng, width=2.4, color="#fdf8e9")
    f += frag_line([(250, 276), (266, 274)], rng, width=2.4, color="#fdf8e9")
    # 卷尾
    f += frag_line([(120, 320), (78, 300), (68, 332), (92, 348)], rng, width=4.2)
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_rooster(rng):
    red = "#e8590c"
    gold = "#f7c948"
    cream = "#f2e6c8"
    f = []
    # 鸡冠
    f += frag_fill([(148, 94), (144, 60), (166, 78), (176, 48), (192, 78), (204, 58), (202, 96)], red, rng, hatch=1)
    f += frag_ink([(148, 94), (144, 60), (166, 78), (176, 48), (192, 78), (204, 58), (202, 96)], rng, close=True, width=3.2)
    # 头 + 尖喙 + 肉垂
    f += frag_fill(egg(170, 138, 46, 42, 7), cream, rng, hatch=2)
    f += frag_ink(egg(170, 138, 46, 42, 7), rng, close=True)
    f += frag_fill([(202, 142), (250, 154), (202, 166)], gold, rng, hatch=0)
    f += frag_ink([(202, 142), (250, 154), (202, 166)], rng, close=True, width=3.2)
    f += frag_fill(egg(196, 174, 9, 12, 6), red, rng, hatch=0)
    f += frag_dot(158, 132, 4, rng)
    f += frag_dot(186, 130, 4, rng)
    # 身体 + 翅膀
    f += frag_fill([(126, 190), (216, 188), (228, 340), (114, 344)], red, rng, hatch=3)
    f += frag_ink([(126, 190), (216, 188), (228, 340), (114, 344)], rng, close=True)
    f += frag_fill(egg(152, 258, 30, 38, 8), gold, rng, hatch=2)
    f += frag_ink(egg(152, 258, 30, 38, 8), rng, close=True, width=3.2)
    # 尾羽
    f += frag_fill([(216, 238), (282, 190), (292, 250), (236, 286)], gold, rng, hatch=2)
    f += frag_ink([(216, 238), (282, 190), (292, 250), (236, 286)], rng, close=True)
    # 唱将麦克风
    f += frag_line([(108, 250), (86, 202)], rng, width=4)
    f += frag_fill(egg(82, 190, 12, 14, 6), "#8b95a5", rng, hatch=1)
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_dog(rng):
    fur = "#c99a5b"
    cream = "#f2e6c8"
    blue = "#5b8ff9"
    f = []
    # 垂耳
    f += frag_fill([(120, 104), (86, 112), (96, 186), (136, 152)], fur, rng, hatch=2)
    f += frag_ink([(120, 104), (86, 112), (96, 186), (136, 152)], rng, close=True)
    f += frag_fill([(220, 102), (254, 110), (244, 184), (204, 150)], fur, rng, hatch=2)
    f += frag_ink([(220, 102), (254, 110), (244, 184), (204, 150)], rng, close=True)
    # 头 + 口鼻
    f += frag_fill(egg(170, 138, 48, 44, 7), fur, rng, hatch=2)
    f += frag_ink(egg(170, 138, 48, 44, 7), rng, close=True)
    f += frag_fill(egg(170, 162, 28, 20, 7), cream, rng, hatch=1)
    f += frag_dot(170, 156, 4.6, rng)
    f += frag_dot(152, 130, 4, rng)
    f += frag_dot(190, 128, 4, rng)
    f += frag_line([(158, 174), (170, 180), (182, 172)], rng, width=2.6, color=INK_SOFT)
    # 身体 + 守护盾牌
    f += frag_fill([(128, 190), (214, 188), (228, 340), (114, 344)], fur, rng, hatch=3)
    f += frag_ink([(128, 190), (214, 188), (228, 340), (114, 344)], rng, close=True)
    f += frag_fill([(146, 250), (196, 248), (198, 306), (171, 322), (144, 306)], blue, rng, hatch=2)
    f += frag_ink([(146, 250), (196, 248), (198, 306), (171, 322), (144, 306)], rng, close=True)
    f += frag_line([(146, 278), (196, 276)], rng, width=2.8, color="#fdf8e9")
    f += legs2(rng, top=344, bottom=411)
    return f


def zodiac_pig(rng):
    pink = "#f8a5c2"
    gold = "#f7c948"
    pale = "#ffd1e5"
    f = []
    # 大耳朵
    f += frag_fill([(126, 108), (104, 66), (156, 94)], pale, rng, hatch=1)
    f += frag_ink([(126, 108), (104, 66), (156, 94)], rng, close=True)
    f += frag_fill([(214, 106), (236, 64), (184, 92)], pale, rng, hatch=1)
    f += frag_ink([(214, 106), (236, 64), (184, 92)], rng, close=True)
    # 头 + 猪鼻
    f += frag_fill(egg(170, 138, 50, 46, 7), pink, rng, hatch=2)
    f += frag_ink(egg(170, 138, 50, 46, 7), rng, close=True)
    f += frag_fill(egg(170, 160, 28, 20, 7), pale, rng, hatch=1)
    f += frag_ink(egg(170, 160, 28, 20, 7), rng, close=True, width=3.2)
    f += frag_dot(162, 158, 3.4, rng)
    f += frag_dot(180, 156, 3.4, rng)
    f += frag_dot(150, 126, 4, rng)
    f += frag_dot(192, 124, 4, rng)
    # 博士帽
    f += frag_fill([(118, 82), (222, 78), (222, 94), (118, 98)], "#37415c", rng, hatch=1)
    f += frag_fill([(140, 52), (200, 50), (226, 78), (114, 82)], "#37415c", rng, hatch=1)
    f += frag_ink([(140, 52), (200, 50), (226, 78), (114, 82)], rng, close=True)
    f += frag_line([(210, 80), (216, 118)], rng, width=3, color=gold)
    # 身体 + 金奖章
    f += frag_fill([(126, 190), (216, 188), (228, 340), (114, 344)], pink, rng, hatch=3)
    f += frag_ink([(126, 190), (216, 188), (228, 340), (114, 344)], rng, close=True)
    f += frag_fill(egg(170, 266, 22, 22, 7), gold, rng, hatch=1)
    f += frag_ink(egg(170, 266, 22, 22, 7), rng, close=True, width=3.2)
    f += frag_fill([(164, 258), (172, 258), (174, 276), (162, 276)], pink, rng, hatch=0)
    f += legs2(rng, top=344, bottom=411)
    return f


# ============================================================
# 十二星座勇士（持明显武器）+ 十二星座怪兽（动物化形态）
# 勇士 = 直立人形 + 大尺寸武器（占画面一侧）；
# 怪兽 = 四足 / 甲壳 / 鱼蛇 / 昆虫等动物轮廓，不直立、不持器械。
# ============================================================

def w_sword(rng, cx, top, bottom, blade, hilt="#8d633a", width=20):
    """竖立宽剑：尖刃 + 十字护手 + 握柄。"""
    f = []
    guard = bottom - 58
    pts = [(cx, top), (cx + width, top + 32), (cx + width - 2, guard),
           (cx - width + 2, guard), (cx - width, top + 32)]
    f += frag_fill(pts, blade, rng, hatch=2)
    f += frag_ink(pts, rng, close=True)
    f += frag_line([(cx, top + 12), (cx, guard - 6)], rng, width=3, color=INK_SOFT)
    f += frag_fill([(cx - 30, guard), (cx + 30, guard - 2), (cx + 28, guard + 12), (cx - 28, guard + 14)], hilt, rng, hatch=1)
    f += frag_ink([(cx - 30, guard), (cx + 30, guard - 2), (cx + 28, guard + 12), (cx - 28, guard + 14)], rng, close=True)
    f += frag_fill([(cx - 7, guard + 13), (cx + 7, guard + 13), (cx + 7, bottom), (cx - 7, bottom)], hilt, rng, hatch=1)
    f += frag_ink([(cx - 7, guard + 13), (cx + 7, guard + 13), (cx + 7, bottom), (cx - 7, bottom)], rng, close=True)
    f += frag_dot(cx, bottom + 4, 6, rng, color="#ffd166")
    return f

def w_axe(rng, cx, top, bottom, blade, hilt="#8d633a", double=True):
    """长柄战斧：双刃斧头 + 长木柄。"""
    f = []
    f += frag_fill([(cx - 6, top + 26), (cx + 6, top + 26), (cx + 7, bottom), (cx - 7, bottom)], hilt, rng, hatch=2)
    f += frag_ink([(cx - 6, top + 26), (cx + 6, top + 26), (cx + 7, bottom), (cx - 7, bottom)], rng, close=True)
    head = [(cx - 4, top + 24), (cx + 30, top + 6), (cx + 42, top + 34),
            (cx + 32, top + 68), (cx - 4, top + 58)]
    f += frag_fill(head, blade, rng, hatch=2)
    f += frag_ink(head, rng, close=True)
    if double:
        head2 = [(cx + 4, top + 24), (cx - 30, top + 6), (cx - 42, top + 34),
                 (cx - 32, top + 68), (cx + 4, top + 58)]
        f += frag_fill(head2, blade, rng, hatch=2)
        f += frag_ink(head2, rng, close=True)
    return f

def w_spear(rng, cx, top, bottom, blade, hilt="#8d633a", barbed=False):
    """长矛 / 毒刺枪。"""
    f = []
    f += frag_fill([(cx - 5, top + 50), (cx + 5, top + 50), (cx + 6, bottom), (cx - 6, bottom)], hilt, rng, hatch=2)
    f += frag_ink([(cx - 5, top + 50), (cx + 5, top + 50), (cx + 6, bottom), (cx - 6, bottom)], rng, close=True)
    tip = [(cx, top), (cx + 16, top + 52), (cx, top + 44), (cx - 16, top + 52)]
    if barbed:
        tip = [(cx, top), (cx + 20, top + 44), (cx + 9, top + 40),
               (cx + 22, top + 60), (cx, top + 50), (cx - 22, top + 60),
               (cx - 9, top + 40), (cx - 20, top + 44)]
    f += frag_fill(tip, blade, rng, hatch=1)
    f += frag_ink(tip, rng, close=True)
    return f

def w_trident(rng, cx, top, bottom, blade, hilt="#8d633a"):
    """三叉戟。"""
    f = []
    f += frag_fill([(cx - 6, top + 56), (cx + 6, top + 56), (cx + 7, bottom), (cx - 7, bottom)], hilt, rng, hatch=2)
    f += frag_ink([(cx - 6, top + 56), (cx + 6, top + 56), (cx + 7, bottom), (cx - 7, bottom)], rng, close=True)
    f += frag_line([(cx - 28, top + 56), (cx + 28, top + 56)], rng, width=7, color=blade)
    for dx in (-28, 0, 28):
        t = top if dx == 0 else top + 8
        tip = [(cx + dx, t), (cx + dx + 9, top + 30), (cx + dx - 9, top + 30)]
        f += frag_fill(tip, blade, rng, hatch=1)
        f += frag_ink(tip, rng, close=True)
    return f

def w_hammer(rng, cx, top, bottom, blade, hilt="#8d633a"):
    """重型战锤。"""
    f = []
    f += frag_fill([(cx - 7, top + 52), (cx + 7, top + 52), (cx + 7, bottom), (cx - 7, bottom)], hilt, rng, hatch=2)
    f += frag_ink([(cx - 7, top + 52), (cx + 7, top + 52), (cx + 7, bottom), (cx - 7, bottom)], rng, close=True)
    head = [(cx - 40, top + 4), (cx + 40, top + 2), (cx + 44, top + 50), (cx - 44, top + 52)]
    f += frag_fill(head, blade, rng, hatch=3)
    f += frag_ink(head, rng, close=True)
    f += frag_line([(cx - 26, top + 14), (cx - 26, top + 42)], rng, width=3, color=INK_SOFT)
    f += frag_line([(cx + 26, top + 14), (cx + 26, top + 42)], rng, width=3, color=INK_SOFT)
    return f

def w_staff(rng, cx, top, bottom, orb, hilt="#8d633a", shape="orb"):
    """法杖：顶端水晶 / 水壶 / 麦穗。"""
    f = []
    f += frag_fill([(cx - 6, top + 44), (cx + 6, top + 44), (cx + 7, bottom), (cx - 7, bottom)], hilt, rng, hatch=2)
    f += frag_ink([(cx - 6, top + 44), (cx + 6, top + 44), (cx + 7, bottom), (cx - 7, bottom)], rng, close=True)
    if shape == "orb":
        f += frag_fill(egg(cx, top + 20, 22, 24, 7), orb, rng, hatch=2)
        f += frag_ink(egg(cx, top + 20, 22, 24, 7), rng, close=True)
        f += frag_dot(cx - 6, top + 14, 3, rng, color="#fff8e9")
    elif shape == "jug":
        jug = [(cx - 22, top), (cx + 22, top), (cx + 16, top + 46), (cx - 16, top + 46)]
        f += frag_fill(jug, orb, rng, hatch=2)
        f += frag_ink(jug, rng, close=True)
        f += frag_line([(cx + 16, top + 22), (cx + 40, top + 34), (cx + 44, top + 56)], rng, width=4, color="#4dabf7")
        f += frag_line([(cx + 12, top + 30), (cx + 30, top + 48), (cx + 28, top + 68)], rng, width=4, color="#4dabf7")
    else:  # wheat
        f += frag_line([(cx, top + 44), (cx + 2, top)], rng, width=4, color="#82c91e")
        for dy in (6, 20, 34):
            f += frag_fill(egg(cx - 12, top + dy, 8, 10, 6), orb, rng, hatch=1)
            f += frag_fill(egg(cx + 12, top + dy + 5, 8, 10, 6), orb, rng, hatch=1)
    return f

def w_bow(rng, cx, top, bottom, blade="#a47551"):
    """拉满的长弓 + 搭箭。"""
    f = []
    mid = (top + bottom) / 2
    arc = [(cx + 18, top), (cx - 18, top + (mid - top) * 0.45), (cx - 24, mid),
           (cx - 18, bottom - (bottom - mid) * 0.45), (cx + 18, bottom)]
    f += frag_ink(arc, rng, bold=True, width=6)
    f += frag_line([(cx + 18, top), (cx + 56, mid), (cx + 18, bottom)], rng, width=2.6, color=INK_SOFT)
    f += frag_line([(cx - 20, mid), (cx + 66, mid)], rng, width=4, color=blade)
    tip = [(cx + 78, mid), (cx + 56, mid - 11), (cx + 56, mid + 11)]
    f += frag_fill(tip, "#ffd166", rng, hatch=1)
    f += frag_ink(tip, rng, close=True)
    return f

def w_shield(rng, cx, cy, r, color, emblem=None):
    """六边形圆盾。"""
    pts = [(cx - r, cy - r * 0.7), (cx, cy - r), (cx + r, cy - r * 0.7),
           (cx + r, cy + r * 0.6), (cx, cy + r), (cx - r, cy + r * 0.6)]
    f = frag_fill(pts, color, rng, hatch=3) + frag_ink(pts, rng, close=True)
    if emblem:
        f += frag_fill(star(cx, cy, r * 0.42, r * 0.2, 5), emblem, rng, hatch=0)
    return f

def hero_hand(rng, x, y):
    return frag_fill(egg(x, y, 10, 10, 6), "#ffdcb8", rng, hatch=1) + frag_ink(egg(x, y, 10, 10, 6), rng, close=True, width=3)


def const_aries(rng):
    gold = "#ffd166"; cream = "#fff3d6"; red = "#ff7b7b"
    f = []
    # 羊角
    f += frag_line([(120,120),(100,70),(130,60),(150,90)], rng, width=7, color=gold)
    f += frag_line([(220,120),(240,70),(210,60),(190,90)], rng, width=7, color=gold)
    f += frag_fill(egg(170,150,55,52,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,150,55,52,8), rng, close=True)
    f += frag_dot(152,145,4.2, rng); f += frag_dot(188,143,4.2, rng)
    f += frag_line([(162,168),(170,174),(178,168)], rng, width=3.2)
    f += frag_fill(star(170,96,14,6,5,rot=-0.2), gold, rng, hatch=1)
    f += frag_ink(star(170,96,14,6,5,rot=-0.2), rng, close=True)
    # 武器：左侧圆盾 + 右侧金色长矛
    f += w_shield(rng, 66, 268, 32, "#d98b5f", gold)
    f += w_spear(rng, 278, 74, 398, gold)
    f += frag_fill([(128,198),(214,196),(228,338),(114,342)], red, rng, hatch=3)
    f += frag_ink([(128,198),(214,196),(228,338),(114,342)], rng, close=True)
    f += frag_fill([(158,230),(182,230),(186,270),(154,270)], cream, rng, hatch=1)
    f += hero_hand(rng, 230, 270)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_taurus(rng):
    tan = "#d8b07a"; green = "#7ed9a3"; cream = "#fff3d6"; gold = "#ffd166"
    f = []
    f += frag_line([(130,120),(110,78),(95,88)], rng, width=7, color="#c9a06a")
    f += frag_line([(210,120),(230,78),(245,88)], rng, width=7, color="#c9a06a")
    f += frag_fill(egg(170,152,56,52,8), tan, rng, hatch=3)
    f += frag_ink(egg(170,152,56,52,8), rng, close=True)
    f += frag_dot(152,146,4.2, rng); f += frag_dot(188,144,4.2, rng)
    f += frag_fill(egg(170,170,18,12,6), cream, rng, hatch=1)
    f += frag_ink(egg(170,170,18,12,6), rng, close=True)
    f += frag_fill(star(170,118,10,4.5,5), gold, rng, hatch=1)
    f += frag_ink(star(170,118,10,4.5,5), rng, close=True)
    # 武器：右侧重型战锤
    f += w_hammer(rng, 278, 70, 404, "#9aa3ad")
    f += frag_fill([(126,200),(216,198),(228,338),(114,342)], green, rng, hatch=3)
    f += frag_ink([(126,200),(216,198),(228,338),(114,342)], rng, close=True)
    f += frag_fill(egg(170,262,20,16,7), tan, rng, hatch=1)
    f += hero_hand(rng, 230, 276)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_gemini(rng):
    blue = "#74b9ff"; yellow = "#ffd166"; cream = "#fff3d6"
    f = []
    for cx in (145,195):
        f += frag_fill(egg(cx,92,18,16,7), yellow, rng, hatch=1)
        f += frag_ink(egg(cx,92,18,16,7), rng, close=True)
    f += frag_fill(egg(170,150,54,52,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,150,54,52,8), rng, close=True)
    f += frag_dot(152,144,4.0, rng); f += frag_dot(188,142,4.0, rng)
    f += frag_line([(160,166),(180,166)], rng, width=3)
    f += frag_line([(158,112),(158,132)], rng, width=3, color=blue)
    f += frag_line([(182,112),(182,132)], rng, width=3, color=blue)
    f += frag_line([(154,114),(186,114)], rng, width=3, color=blue)
    f += frag_line([(154,130),(186,130)], rng, width=3, color=blue)
    # 武器：左右各一把短剑（双子双刃）
    f += w_sword(rng, 62, 150, 376, "#ced4da", width=13)
    f += w_sword(rng, 280, 150, 376, "#ced4da", width=13)
    f += frag_fill([(126,198),(216,196),(228,338),(114,342)], blue, rng, hatch=3)
    f += frag_ink([(126,198),(216,196),(228,338),(114,342)], rng, close=True)
    f += frag_fill([(150,224),(170,224),(170,300),(150,300)], yellow, rng, hatch=1)
    f += frag_fill([(172,224),(192,224),(192,300),(172,300)], cream, rng, hatch=1)
    f += hero_hand(rng, 112, 282); f += hero_hand(rng, 232, 282)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_cancer(rng):
    sea = "#7fd3d8"; pink = "#f7a5c4"; cream = "#fff3d6"; gold = "#ffd166"
    f = []
    f += frag_line([(108,150),(78,130),(72,110)], rng, width=6, color=sea)
    f += frag_line([(72,110),(88,104)], rng, width=5, color=sea)
    f += frag_line([(232,150),(262,130),(268,110)], rng, width=6, color=sea)
    f += frag_line([(268,110),(252,104)], rng, width=5, color=sea)
    f += frag_fill(egg(170,152,56,50,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,152,56,50,8), rng, close=True)
    f += frag_dot(152,146,4.2, rng); f += frag_dot(188,144,4.2, rng)
    f += frag_line([(160,170),(170,176),(180,170)], rng, width=3.2)
    f += frag_fill([(130,96),(170,72),(210,96)], sea, rng, hatch=2)
    f += frag_ink([(130,96),(170,72),(210,96)], rng, close=True)
    # 武器：左侧巨蟹大盾 + 右侧三叉戟
    f += w_shield(rng, 62, 270, 34, "#e05565", cream)
    f += w_trident(rng, 278, 66, 406, gold)
    f += frag_fill([(126,198),(216,196),(230,338),(112,342)], sea, rng, hatch=3)
    f += frag_ink([(126,198),(216,196),(230,338),(112,342)], rng, close=True)
    f += frag_fill(egg(170,260,26,20,7), pink, rng, hatch=1)
    f += hero_hand(rng, 230, 278)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_leo(rng):
    gold = "#ffd166"; orange = "#f4a261"; cream = "#fff3d6"
    f = []
    mane = [(170,60),(200,78),(228,108),(236,150),(222,190),(118,190),(104,150),(112,108),(140,78)]
    f += frag_fill(mane, orange, rng, hatch=3)
    f += frag_ink(mane, rng, close=True)
    f += frag_fill(egg(170,148,46,44,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,148,46,44,8), rng, close=True)
    f += frag_dot(154,142,4.2, rng); f += frag_dot(186,140,4.2, rng)
    f += frag_fill(egg(170,162,14,10,6), gold, rng, hatch=1)
    f += frag_ink(egg(170,162,14,10,6), rng, close=True)
    f += frag_fill([(150,74),(160,58),(170,74),(180,58),(190,74),(186,96),(154,96)], gold, rng, hatch=1)
    f += frag_ink([(150,74),(160,58),(170,74),(180,58),(190,74),(186,96),(154,96)], rng, close=True)
    # 武器：右侧宽大火焰剑
    f += w_sword(rng, 278, 56, 404, "#ff922b", width=22)
    f += frag_fill([(126,198),(216,196),(228,338),(114,342)], gold, rng, hatch=3)
    f += frag_ink([(126,198),(216,196),(228,338),(114,342)], rng, close=True)
    f += frag_fill(star(170,262,16,7,5), orange, rng, hatch=1)
    f += hero_hand(rng, 230, 274)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_virgo(rng):
    lilac = "#c4b5fd"; green = "#7ed9a3"; cream = "#fff3d6"; gold = "#ffd166"
    f = []
    f += frag_fill([(120,110),(170,80),(220,110),(230,200),(210,210),(130,210),(110,200)], "#8b6f5a", rng, hatch=3)
    f += frag_ink([(120,110),(170,80),(220,110),(230,200),(210,210),(130,210),(110,200)], rng, close=True)
    f += frag_fill(egg(170,150,46,48,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,150,46,48,8), rng, close=True)
    f += frag_dot(154,144,3.8, rng); f += frag_dot(186,142,3.8, rng)
    f += frag_line([(160,168),(170,172),(180,168)], rng, width=2.8)
    # 武器：右侧麦穗法杖
    f += w_staff(rng, 276, 56, 404, gold, shape="wheat")
    f += frag_fill([(128,200),(214,198),(226,338),(116,342)], lilac, rng, hatch=3)
    f += frag_ink([(128,200),(214,198),(226,338),(116,342)], rng, close=True)
    f += frag_fill([(150,240),(190,240),(186,320),(154,320)], green, rng, hatch=1)
    f += hero_hand(rng, 228, 278)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_libra(rng):
    blue = "#74b9ff"; gold = "#ffd166"; cream = "#fff3d6"
    f = []
    f += frag_fill(egg(170,150,52,50,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,150,52,50,8), rng, close=True)
    f += frag_dot(152,144,4.0, rng); f += frag_dot(188,142,4.0, rng)
    f += frag_line([(162,168),(178,168)], rng, width=3)
    # 头顶尖塔天平冠
    f += frag_line([(170,80),(170,118)], rng, width=3.5, color=gold)
    f += frag_line([(130,100),(210,100)], rng, width=3.5, color=gold)
    for x in (130,210):
        f += frag_line([(x,100),(x,124)], rng, width=2.5, color=gold)
        f += frag_fill([(x-14,124),(x+14,124),(x+10,136),(x-10,136)], gold, rng, hatch=1)
    # 武器：右侧正义之剑 + 左侧小天平盾
    f += w_sword(rng, 280, 64, 404, "#d0ebff", width=17)
    f += w_shield(rng, 62, 272, 30, gold, "#74b9ff")
    f += frag_fill([(126,198),(216,196),(228,338),(114,342)], blue, rng, hatch=3)
    f += frag_ink([(126,198),(216,196),(228,338),(114,342)], rng, close=True)
    f += frag_fill(egg(170,260,18,18,7), gold, rng, hatch=1)
    f += hero_hand(rng, 230, 276)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_scorpio(rng):
    purple = "#8b5cf6"; dark = "#5b3a8a"; cream = "#fff3d6"; gold = "#ffd166"
    f = []
    f += frag_line([(230,200),(270,160),(286,130)], rng, width=6, color=dark)
    f += frag_line([(286,130),(276,118),(292,114)], rng, width=4, color=dark)
    f += frag_fill(egg(170,152,52,50,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,152,52,50,8), rng, close=True)
    f += frag_dot(152,146,4.2, rng); f += frag_dot(188,144,4.2, rng)
    f += frag_line([(160,170),(170,166),(180,170)], rng, width=3)
    f += frag_line([(140,108),(126,78)], rng, width=5, color=purple)
    f += frag_line([(200,108),(214,78)], rng, width=5, color=purple)
    f += frag_fill(egg(170,102,22,10,6), purple, rng, hatch=1)
    # 武器：右侧倒钩毒刺枪
    f += w_spear(rng, 282, 60, 406, dark, barbed=True)
    f += frag_fill([(126,198),(216,196),(232,338),(110,342)], purple, rng, hatch=3)
    f += frag_ink([(126,198),(216,196),(232,338),(110,342)], rng, close=True)
    f += frag_fill(star(170,258,14,6,5), gold, rng, hatch=1)
    f += hero_hand(rng, 232, 278)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_sagittarius(rng):
    green = "#7cb342"; brown = "#a47551"; cream = "#fff3d6"; gold = "#ffd166"
    f = []
    f += frag_fill(egg(170,150,50,48,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,150,50,48,8), rng, close=True)
    f += frag_dot(152,144,4.0, rng); f += frag_dot(188,142,4.0, rng)
    f += frag_line([(162,166),(178,168)], rng, width=3)
    f += frag_fill([(150,98),(158,66),(166,98)], green, rng, hatch=1)
    f += frag_fill([(166,96),(178,68),(188,98)], gold, rng, hatch=1)
    # 武器：右侧大弓 + 搭箭
    f += w_bow(rng, 258, 76, 380)
    f += frag_fill([(126,196),(216,194),(228,338),(114,342)], green, rng, hatch=3)
    f += frag_ink([(126,196),(216,194),(228,338),(114,342)], rng, close=True)
    f += frag_fill([(156,238),(184,238),(180,292),(160,292)], brown, rng, hatch=2)
    f += hero_hand(rng, 232, 232)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_capricorn(rng):
    gray = "#9aa3ad"; gold = "#ffd166"; cream = "#fff3d6"
    f = []
    f += frag_line([(132,120),(120,86),(134,70),(146,92)], rng, width=6, color=gold)
    f += frag_line([(208,120),(220,86),(206,70),(194,92)], rng, width=6, color=gold)
    f += frag_fill(egg(170,152,52,50,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,152,52,50,8), rng, close=True)
    f += frag_dot(152,146,4.0, rng); f += frag_dot(190,144,4.0, rng)
    f += frag_fill(egg(170,172,16,10,6), "#e8c9a8", rng, hatch=1)
    f += frag_line([(162,184),(170,196),(178,184)], rng, width=2.5, color=gray)
    # 武器：右侧双刃登山战斧
    f += w_axe(rng, 278, 68, 404, "#b8c4d0")
    f += frag_fill([(126,200),(216,198),(228,338),(114,342)], gray, rng, hatch=3)
    f += frag_ink([(126,200),(216,198),(228,338),(114,342)], rng, close=True)
    f += frag_fill([(150,230),(190,230),(194,280),(146,280)], gold, rng, hatch=1)
    f += frag_ink([(150,230),(190,230),(194,280),(146,280)], rng, close=True)
    f += hero_hand(rng, 230, 278)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_aquarius(rng):
    blue = "#4dabf7"; aqua = "#a5d8ff"; cream = "#fff3d6"
    f = []
    f += frag_fill([(228,120),(252,120),(262,170),(218,170)], aqua, rng, hatch=2)
    f += frag_ink([(228,120),(252,120),(262,170),(218,170)], rng, close=True)
    f += frag_line([(220,170),(200,190),(186,200)], rng, width=3.5, color=blue)
    f += frag_line([(226,176),(210,198),(198,212)], rng, width=3.5, color=blue)
    f += frag_fill(egg(170,150,50,48,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,150,50,48,8), rng, close=True)
    f += frag_dot(152,144,4.0, rng); f += frag_dot(188,142,4.0, rng)
    f += frag_line([(162,168),(178,166)], rng, width=3)
    f += frag_line([(130,104),(150,96),(170,104),(190,96),(210,104)], rng, width=4, color=blue)
    # 武器：右侧水瓶水流法杖
    f += w_staff(rng, 282, 62, 404, aqua, shape="jug")
    f += frag_fill([(126,198),(216,196),(228,338),(114,342)], blue, rng, hatch=3)
    f += frag_ink([(126,198),(216,196),(228,338),(114,342)], rng, close=True)
    f += frag_fill(egg(170,258,20,24,7), aqua, rng, hatch=1)
    f += hero_hand(rng, 232, 278)
    f += legs2(rng, top=342, bottom=412)
    return f

def const_pisces(rng):
    sea = "#74c0fc"; pink = "#f7a5c4"; cream = "#fff3d6"; gold = "#ffd166"
    f = []
    for cx, cy, col, flip in [(118,96, sea, 1), (222,96, pink, -1)]:
        body = [(cx-26*flip,cy),(cx,cy-14),(cx+26*flip,cy),(cx,cy+14)]
        f += frag_fill(body, col, rng, hatch=1)
        f += frag_ink(body, rng, close=True)
        tail = [(cx+26*flip,cy),(cx+38*flip,cy-10),(cx+38*flip,cy+10)]
        f += frag_fill(tail, col, rng, hatch=1)
        f += frag_dot(cx-10*flip, cy-2, 2.5, rng)
    f += frag_line([(144,96),(196,96)], rng, width=2.5, color=gold)
    f += frag_fill(egg(170,152,50,48,8), cream, rng, hatch=2)
    f += frag_ink(egg(170,152,50,48,8), rng, close=True)
    f += frag_dot(152,146,4.0, rng); f += frag_dot(190,144,4.0, rng)
    f += frag_line([(162,168),(170,172),(178,168)], rng, width=2.8)
    # 武器：右侧鱼叉（三叉戟）
    f += w_trident(rng, 280, 74, 404, "#a5d8ff")
    f += frag_fill([(126,198),(216,196),(228,338),(114,342)], sea, rng, hatch=3)
    f += frag_ink([(126,198),(216,196),(228,338),(114,342)], rng, close=True)
    f += frag_fill(egg(156,262,14,18,7), sea, rng, hatch=1)
    f += frag_fill(egg(186,268,14,18,7), pink, rng, hatch=1)
    f += hero_hand(rng, 230, 278)
    f += legs2(rng, top=342, bottom=412)
    return f

# ---- 十二星座怪兽：全部动物化（四足 / 甲壳 / 昆虫 / 鱼蛇） ----

def beast_legs(rng, xs, top, bottom, width=7, color=INK):
    """多足动物的腿 + 爪。"""
    f = []
    for x in xs:
        bx = x + rng.uniform(-4, 4)
        f += frag_line([(x, top), (bx, bottom)], rng, width=width, color=color)
        f += frag_line([(bx - 11, bottom + 2), (bx + 11, bottom + 1)], rng, width=3.6, color=color)
    return f

def m_aries_monster(rng):
    """四足卷角公羊：蓬松羊毛身 + 四条腿 + 卷角 + 短尾。"""
    wool = "#f3e2d0"; dark = "#d9662b"; brown = "#b58459"
    f = []
    # 身体羊毛团（先轮廓，再盖上蓬松卷毛）
    f += frag_fill(egg(185, 272, 78, 56, 9), wool, rng, hatch=3)
    for cx, cy in [(140,238),(176,224),(216,232),(246,250),(152,276),(196,286),(236,282)]:
        f += frag_fill(egg(cx, cy, 26, 24, 7), wool, rng, hatch=2)
        f += frag_ink(egg(cx, cy, 26, 24, 7), rng, close=True, width=2.8)
    f += frag_ink(egg(185, 272, 78, 56, 9), rng, close=True)
    # 四条腿
    f += beast_legs(rng, [128, 165, 210, 244], top=318, bottom=408, width=8, color=brown)
    # 短尾
    f += frag_fill(egg(268, 250, 16, 14, 7), wool, rng, hatch=1)
    f += frag_ink(egg(268, 250, 16, 14, 7), rng, close=True)
    # 羊头（左侧）+ 大卷角
    f += frag_fill(egg(96, 236, 42, 38, 8), brown, rng, hatch=2)
    f += frag_ink(egg(96, 236, 42, 38, 8), rng, close=True)
    f += frag_line([(92,206),(64,184),(44,202),(58,228),(78,220)], rng, width=8, color=dark)
    f += frag_line([(116,204),(134,174),(158,186),(148,210)], rng, width=7, color=dark)
    f += frag_dot(84, 230, 5, rng); f += frag_dot(110, 228, 5, rng)
    f += frag_fill(egg(72, 258, 13, 10, 6), wool, rng, hatch=1)
    f += frag_line([(62, 252), (54, 258)], rng, width=3)
    return f

def m_taurus_monster(rng):
    """四足蛮牛：宽肩厚背 + 长牛角 + 鼻环 + 甩尾。"""
    brown = "#b5824a"; dark = "#8d633a"; green = "#8ce99a"; cream = "#ffe8cc"
    f = []
    f += frag_fill(egg(188, 276, 92, 62, 9), brown, rng, hatch=3)
    f += frag_ink(egg(188, 276, 92, 62, 9), rng, close=True)
    f += frag_fill(egg(208, 248, 46, 28, 8), green, rng, hatch=2)
    f += beast_legs(rng, [126, 168, 222, 262], top=322, bottom=408, width=10, color=dark)
    # 甩尾
    f += frag_line([(276,254),(302,282),(296,326)], rng, width=6, color=dark)
    f += frag_dot(296, 332, 9, rng, color=dark)
    # 牛头 + 长角 + 鼻环
    f += frag_fill(egg(92, 236, 48, 44, 8), brown, rng, hatch=3)
    f += frag_ink(egg(92, 236, 48, 44, 8), rng, close=True)
    f += frag_line([(70,208),(36,176),(22,192)], rng, width=8, color=cream)
    f += frag_line([(116,204),(146,172),(162,186)], rng, width=8, color=cream)
    f += frag_dot(78, 228, 5.5, rng); f += frag_dot(108, 226, 5.5, rng)
    f += frag_fill(egg(72, 262, 22, 16, 7), "#f2cc8f", rng, hatch=1)
    f += frag_ink(egg(72, 262, 22, 16, 7), rng, close=True)
    f += frag_ink(egg(68, 272, 9, 8, 6), rng, close=True, width=3)
    return f

def m_gemini_monster(rng):
    """双头兽：一条四足身躯上长出两颗兽头（双头狼/蛇颈兽）。"""
    a = "#91a7ff"; b = "#ffd43b"; body = "#d0bfff"
    f = []
    f += frag_fill(egg(170, 296, 94, 54, 9), body, rng, hatch=3)
    f += frag_ink(egg(170, 296, 94, 54, 9), rng, close=True)
    f += beast_legs(rng, [110, 150, 205, 245], top=336, bottom=408, width=8, color="#8c7bb8")
    f += frag_line([(260,278),(298,252),(290,214)], rng, width=6, color="#8c7bb8")
    # 两条长颈 + 两个兽头
    for cx, col, lean in [(118, a, -10), (222, b, 10)]:
        neck = [(cx - 20, 266), (cx + lean - 18, 166), (cx + lean + 18, 166), (cx + 20, 266)]
        f += frag_fill(neck, col, rng, hatch=2)
        f += frag_ink(neck, rng, close=True)
        hx = cx + lean
        f += frag_fill(egg(hx, 152, 36, 32, 8), col, rng, hatch=2)
        f += frag_ink(egg(hx, 152, 36, 32, 8), rng, close=True)
        # 尖耳
        f += frag_fill([(hx - 28, 132), (hx - 34, 98), (hx - 8, 122)], col, rng, hatch=1)
        f += frag_fill([(hx + 28, 132), (hx + 34, 98), (hx + 8, 122)], col, rng, hatch=1)
        f += frag_dot(hx - 12, 148, 4.5, rng); f += frag_dot(hx + 12, 146, 4.5, rng)
        f += frag_fill(egg(hx, 172, 14, 10, 6), "#fff3d6", rng, hatch=0)
        f += frag_line([(hx - 10, 168), (hx - 6, 178)], rng, width=2.6)
        f += frag_line([(hx + 10, 168), (hx + 6, 178)], rng, width=2.6)
    return f

def m_cancer_monster(rng):
    """巨型螃蟹：横宽甲壳 + 双大钳 + 六条侧腿，无直立躯干。"""
    shell = "#ff922b"; belly = "#fff4e6"; claw = "#e8590c"
    f = []
    # 六条侧腿
    for y, spread in [(250, 64), (282, 74), (312, 62)]:
        f += frag_line([(114, y), (114 - spread, y + 16), (100 - spread, y + 42)], rng, width=6, color=claw)
        f += frag_line([(226, y), (226 + spread, y + 16), (240 + spread, y + 42)], rng, width=6, color=claw)
    # 甲壳
    f += frag_fill(egg(170, 276, 92, 62, 9), shell, rng, hatch=4)
    f += frag_ink(egg(170, 276, 92, 62, 9), rng, close=True)
    f += frag_fill(egg(170, 300, 58, 30, 8), belly, rng, hatch=1)
    # 双大钳
    for sx, cx, cy, s in [(105, 58, 176, 1), (235, 282, 176, -1)]:
        f += frag_line([(sx, 240), (cx + 18 * s, 216), (cx, cy + 24)], rng, width=8, color=claw)
        pincer = [(cx, cy - 26), (cx + 34 * s, cy - 18), (cx + 40 * s, cy + 10),
                  (cx + 6 * s, cy + 26), (cx - 22 * s, cy + 8)]
        f += frag_fill(pincer, shell, rng, hatch=2)
        f += frag_ink(pincer, rng, close=True)
        f += frag_line([(cx - 18 * s, cy - 8), (cx + 8 * s, cy + 2)], rng, width=3.5)
        f += frag_line([(cx + 30 * s, cy - 12), (cx + 8 * s, cy + 2)], rng, width=3.5)
    # 柄眼
    for ex in (148, 192):
        f += frag_line([(ex, 226), (ex, 196)], rng, width=4.5, color=claw)
        f += frag_fill(egg(ex, 190, 11, 11, 7), belly, rng, hatch=1)
        f += frag_dot(ex, 190, 4, rng)
    return f

def m_leo_monster(rng):
    """四足雄狮：大鬃毛头 + 壮硕身躯 + 长尾毛球 + 利爪。"""
    mane = "#ffa94d"; face = "#ffe066"; body = "#f08c00"
    f = []
    f += frag_fill(egg(205, 282, 86, 54, 9), body, rng, hatch=3)
    f += frag_ink(egg(205, 282, 86, 54, 9), rng, close=True)
    f += beast_legs(rng, [146, 186, 232, 268], top=322, bottom=408, width=9)
    # 弯曲长尾 + 尾球
    f += frag_line([(284,262),(312,224),(300,178)], rng, width=6, color=body)
    f += frag_fill(egg(298, 168, 14, 14, 7), mane, rng, hatch=1)
    f += frag_ink(egg(298, 168, 14, 14, 7), rng, close=True)
    # 大鬃毛 + 狮脸（左侧）
    m = [(104,138),(140,156),(168,192),(168,242),(136,274),(88,274),(56,242),(52,192),(70,156)]
    f += frag_fill(m, mane, rng, hatch=4)
    f += frag_ink(m, rng, close=True)
    f += frag_fill(egg(108, 208, 44, 42, 8), face, rng, hatch=2)
    f += frag_ink(egg(108, 208, 44, 42, 8), rng, close=True)
    f += frag_dot(92, 200, 5, rng); f += frag_dot(124, 198, 5, rng)
    f += frag_fill(egg(108, 226, 14, 10, 6), "#e67700", rng, hatch=1)
    f += frag_line([(96,240),(108,246),(120,240)], rng, width=3)
    return f

def m_virgo_monster(rng):
    """巨型螳螂：三角头 + 复眼 + 一对镰刀捕捉足 + 四足 + 翅。"""
    green = "#a9e34b"; dark = "#66a80f"; pink = "#f7a5c4"
    f = []
    # 翅膀
    f += frag_fill([(170,240),(238,180),(300,214),(262,292),(180,300)], "#d8f5a2", rng, hatch=2)
    f += frag_ink([(170,240),(238,180),(300,214),(262,292),(180,300)], rng, close=True)
    # 分节腹部
    for cx, cy, rx in [(210,306,34),(238,336,28),(262,362,20)]:
        f += frag_fill(egg(cx, cy, rx, 22, 8), green, rng, hatch=2)
        f += frag_ink(egg(cx, cy, rx, 22, 8), rng, close=True)
    # 四足
    f += frag_line([(188,294),(156,356),(140,408)], rng, width=5, color=dark)
    f += frag_line([(226,304),(204,362),(192,408)], rng, width=5, color=dark)
    # 一对镰刀前肢
    for s in (-1, 1):
        base_x = 170 + 8 * s
        f += frag_line([(base_x, 232), (base_x + 62 * s, 250), (base_x + 78 * s, 194)], rng, width=7, color=dark)
        blade = [(base_x + 78 * s, 194), (base_x + 96 * s, 148),
                 (base_x + 62 * s, 168), (base_x + 68 * s, 204)]
        f += frag_fill(blade, green, rng, hatch=1)
        f += frag_ink(blade, rng, close=True)
    # 三角头 + 触角 + 复眼
    head = [(122,168),(170,108),(218,168),(170,196)]
    f += frag_fill(head, green, rng, hatch=2)
    f += frag_ink(head, rng, close=True)
    f += frag_line([(144,126),(124,84)], rng, width=3, color=dark)
    f += frag_line([(196,126),(216,84)], rng, width=3, color=dark)
    f += frag_fill(egg(142, 160, 13, 13, 7), pink, rng, hatch=1)
    f += frag_fill(egg(198, 160, 13, 13, 7), pink, rng, hatch=1)
    f += frag_dot(142, 160, 4, rng); f += frag_dot(198, 160, 4, rng)
    return f

def m_libra_monster(rng):
    """展翼鹰身兽（狮鹫）：双翼平展如天平 + 兽头尖喙 + 四爪。"""
    body = "#a5d8ff"; wing = "#74c0fc"; gold = "#ffd43b"
    f = []
    # 双翼（天平式平展）
    left = [(146,230),(90,168),(34,176),(48,232),(110,262)]
    right = [(194,230),(250,168),(306,176),(292,232),(230,262)]
    for w in (left, right):
        f += frag_fill(w, wing, rng, hatch=3)
        f += frag_ink(w, rng, close=True)
    f += frag_fill(egg(170, 278, 72, 52, 9), body, rng, hatch=3)
    f += frag_ink(egg(170, 278, 72, 52, 9), rng, close=True)
    f += beast_legs(rng, [132, 166, 202, 236], top=318, bottom=408, width=7, color=gold)
    # 尾羽
    f += frag_line([(236,282),(286,300),(308,338)], rng, width=6, color=wing)
    f += frag_fill([(308,338),(292,352),(320,360)], gold, rng, hatch=1)
    # 鹰头 + 尖喙 + 耳羽
    f += frag_fill(egg(170, 196, 40, 38, 8), body, rng, hatch=2)
    f += frag_ink(egg(170, 196, 40, 38, 8), rng, close=True)
    f += frag_fill([(140,164),(126,128),(158,158)], wing, rng, hatch=1)
    f += frag_fill([(200,164),(214,128),(182,158)], wing, rng, hatch=1)
    f += frag_dot(158, 190, 5, rng); f += frag_dot(182, 190, 5, rng)
    f += frag_fill([(160,206),(180,206),(170,232)], gold, rng, hatch=1)
    f += frag_ink([(160,206),(180,206),(170,232)], rng, close=True)
    return f

def m_scorpio_monster(rng):
    """巨型蝎子：高翘分节毒尾 + 双螯 + 八足，完全无腿形人躯。"""
    purple = "#9775fa"; dark = "#5f3dc4"
    f = []
    # 八足
    for y in (268, 294, 320, 344):
        f += frag_line([(126, y), (84, y + 18), (66, y + 44)], rng, width=5, color=dark)
        f += frag_line([(214, y), (256, y + 18), (274, y + 44)], rng, width=5, color=dark)
    # 分节尾（由身体右上翘起）
    tail = [(200,262),(246,238),(280,196),(296,146),(284,108)]
    f += frag_ink(tail, rng, bold=True, width=11)
    for tx, ty in [(246,238),(278,198),(294,152)]:
        f += frag_fill(egg(tx, ty, 16, 14, 7), purple, rng, hatch=1)
    f += frag_fill([(284,108),(264,92),(302,86),(298,116)], dark, rng, hatch=1)
    f += frag_ink([(284,108),(264,92),(302,86),(298,116)], rng, close=True)
    # 躯干
    f += frag_fill(egg(170, 300, 62, 44, 9), purple, rng, hatch=3)
    f += frag_ink(egg(170, 300, 62, 44, 9), rng, close=True)
    f += frag_fill(egg(170, 248, 40, 30, 8), purple, rng, hatch=2)
    # 双螯
    for s in (-1, 1):
        cx = 170 + 96 * s
        f += frag_line([(170 + 40 * s, 246), (170 + 76 * s, 214), (cx, 190)], rng, width=7, color=dark)
        p = [(cx, 156), (cx + 28 * s, 164), (cx + 30 * s, 200), (cx, 212), (cx - 18 * s, 190)]
        f += frag_fill(p, purple, rng, hatch=2)
        f += frag_ink(p, rng, close=True)
    f += frag_dot(158, 234, 4.5, rng); f += frag_dot(182, 234, 4.5, rng)
    return f

def m_sagittarius_monster(rng):
    """半人马兽：马身四蹄 + 昂起的马头与鬃毛 + 背负箭袋。"""
    horse = "#b2f2bb"; mane = "#a47551"; green = "#69db7c"
    f = []
    f += frag_fill(egg(196, 286, 92, 52, 9), horse, rng, hatch=3)
    f += frag_ink(egg(196, 286, 92, 52, 9), rng, close=True)
    f += beast_legs(rng, [134, 174, 226, 264], top=326, bottom=408, width=9, color=green)
    # 马尾
    f += frag_line([(282,262),(310,290),(298,358)], rng, width=9, color=mane)
    # 马颈 + 马头（左侧昂起）
    neck = [(122,268),(98,176),(146,158),(166,258)]
    f += frag_fill(neck, horse, rng, hatch=2)
    f += frag_ink(neck, rng, close=True)
    f += frag_fill(egg(112, 160, 44, 30, 8), horse, rng, hatch=2)
    f += frag_ink(egg(112, 160, 44, 30, 8), rng, close=True)
    f += frag_fill([(70,150),(42,162),(72,176)], "#ced4da", rng, hatch=1)
    f += frag_line([(138,132),(126,104)], rng, width=5, color=mane)
    f += frag_line([(152,138),(150,108)], rng, width=5, color=mane)
    f += frag_dot(104, 152, 5, rng)
    # 背上箭袋 + 三支箭羽
    f += frag_fill([(196,204),(226,204),(232,258),(190,258)], mane, rng, hatch=1)
    for dx in (-8, 0, 8):
        f += frag_line([(208 + dx, 204), (206 + dx, 152)], rng, width=3)
    f += frag_fill([(198,148),(206,136),(214,148)], "#ffd43b", rng, hatch=0)
    f += frag_fill([(206,148),(214,136),(222,148)], "#ff8787", rng, hatch=0)
    return f

def m_capricorn_monster(rng):
    """山羊鱼：前半山羊（角+前蹄），后半鱼尾大鳍，神话动物轮廓。"""
    gray = "#ced4da"; teal = "#63e6be"; gold = "#ffd166"
    f = []
    # 鱼尾躯干
    f += frag_fill(egg(202, 290, 86, 52, 9), teal, rng, hatch=3)
    f += frag_ink(egg(202, 290, 86, 52, 9), rng, close=True)
    # 大鱼尾鳍
    fin = [(274,290),(320,236),(312,290),(322,344)]
    f += frag_fill(fin, teal, rng, hatch=2)
    f += frag_ink(fin, rng, close=True)
    # 背鳍
    f += frag_fill([(196,244),(222,202),(246,244)], teal, rng, hatch=1)
    # 前山羊胸与两条前蹄
    f += frag_fill(egg(118, 288, 48, 48, 8), gray, rng, hatch=2)
    f += frag_ink(egg(118, 288, 48, 48, 8), rng, close=True)
    f += beast_legs(rng, [98, 138], top=326, bottom=408, width=8, color="#868e96")
    # 山羊头 + 螺旋角 + 胡须
    f += frag_fill(egg(96, 214, 42, 38, 8), gray, rng, hatch=2)
    f += frag_ink(egg(96, 214, 42, 38, 8), rng, close=True)
    f += frag_line([(78,186),(56,148),(74,126),(94,148)], rng, width=7, color=gold)
    f += frag_line([(118,184),(140,146),(124,124),(104,146)], rng, width=7, color=gold)
    f += frag_dot(84, 208, 4.5, rng); f += frag_dot(110, 206, 4.5, rng)
    f += frag_line([(96,246),(92,274),(102,286)], rng, width=4, color="#868e96")
    return f

def m_aquarius_monster(rng):
    """喷水海蛇：盘曲长蛇身 + 背鳍 + 大嘴利齿 + 头顶水柱。"""
    blue = "#74c0fc"; water = "#d0ebff"; deep = "#3b9dd9"
    f = []
    # 盘曲蛇身
    body = [(96,250),(140,208),(206,232),(264,278),(292,334),(246,376),(176,364),(126,322)]
    f += frag_fill(body, blue, rng, hatch=3)
    f += frag_ink(body, rng, close=True)
    # 背鳍
    for x, y in [(172,214),(214,230),(252,258)]:
        f += frag_fill([(x,y),(x+14,y-30),(x+28,y+8)], water, rng, hatch=1)
    # 蛇头（左侧）+ 大嘴利齿
    f += frag_fill(egg(92, 234, 46, 38, 8), blue, rng, hatch=2)
    f += frag_ink(egg(92, 234, 46, 38, 8), rng, close=True)
    f += frag_fill([(52,232),(96,236),(74,264)], deep, rng, hatch=1)
    f += frag_line([(62,238),(66,248)], rng, width=3, color="#fff8e9")
    f += frag_line([(76,238),(78,250)], rng, width=3, color="#fff8e9")
    f += frag_dot(90, 218, 5.5, rng)
    # 头顶喷出的水柱
    f += frag_line([(94,196),(96,154),(110,126)], rng, width=6, color=water)
    f += frag_line([(104,192),(120,158),(138,142)], rng, width=5, color=water)
    f += frag_fill(egg(110, 118, 12, 14, 7), water, rng, hatch=1)
    f += frag_fill(egg(142, 136, 9, 11, 7), water, rng, hatch=1)
    return f

def m_pisces_monster(rng):
    """双鱼巨兽：两条大鱼交错游动，大尾鳍 + 背鳍 + 泡泡，无腿。"""
    a = "#99e9f2"; b = "#fcc2d7"; fin = "#4dabf7"
    f = []
    # 上方大鱼（朝左）
    f += frag_fill(egg(134, 216, 68, 42, 9), a, rng, hatch=3)
    f += frag_ink(egg(134, 216, 68, 42, 9), rng, close=True)
    f += frag_fill([(196,216),(244,176),(244,256)], a, rng, hatch=2)
    f += frag_ink([(196,216),(244,176),(244,256)], rng, close=True)
    f += frag_fill([(110,176),(146,148),(170,180)], fin, rng, hatch=1)
    f += frag_dot(98, 208, 5.5, rng)
    f += frag_line([(70,224),(92,232)], rng, width=3)
    # 下方大鱼（朝右）
    f += frag_fill(egg(210, 316, 68, 42, 9), b, rng, hatch=3)
    f += frag_ink(egg(210, 316, 68, 42, 9), rng, close=True)
    f += frag_fill([(148,316),(100,276),(100,356)], b, rng, hatch=2)
    f += frag_ink([(148,316),(100,276),(100,356)], rng, close=True)
    f += frag_fill([(196,276),(232,248),(254,280)], "#f783ac", rng, hatch=1)
    f += frag_dot(246, 308, 5.5, rng)
    f += frag_line([(274,324),(252,332)], rng, width=3)
    # 泡泡
    for bx, by, r in [(70,132,11),(268,128,8),(292,224,9),(60,326,7)]:
        f += frag_ink(egg(bx,by,r,r,7), rng, close=True, width=2.8)
    return f


CHARS = {
    "hero-wizard": wizard,
    "hero-hero": superhero,
    "hero-astronaut": astronaut,
    "hero-detective": detective,
    "hero-cat": cat_scholar,
    "hero-fox": fox_doctor,
    "hero-panda": panda_student,
    "hero-tiger": tiger_cub,
    "hero-knight": knight,
    "hero-mermaid": mermaid,
    "hero-robot": robot,
    "hero-chef": chef,
    "hero-ninja": ninja,
    "hero-bunny": bunny,
    "hero-miner": miner,
    "hero-pirate": pirate,
    "monster-letter": letter_blob,
    "monster-dino": dino,
    "monster-wolf": word_wolf,
    "monster-spider": sentence_spider,
    "monster-dragon": grammar_dragon,
    "monster-owl": listening_owl,
    "monster-octopus": translate_octopus,
    "monster-unicorn": rainbow_unicorn,
    "monster-cactus": cactus_monster,
    "monster-ghost": ghost_monster,
    "monster-crab": crab_monster,
    "monster-bat": bat_monster,
    "monster-bear": bear_monster,
    "monster-snake": snake_monster,
    "monster-robotm": robot_monster,
    "monster-gargoyle": gargoyle_monster,
    "monster-snowman": snowman_monster,
    "monster-penguin": penguin_monster,
    "monster-frog": frog_monster,
    "monster-beetle": beetle_monster,
    "monster-eagle": eagle_monster,
    "monster-rhino": rhino_monster,
    "monster-camel": camel_monster,
    "monster-jelly": jelly_monster,
    "hero-pilot": pilot,
    "hero-artist": artist,
    "hero-gardener": gardener,
    "hero-firefighter": firefighter,
    "monster-sloth": sloth_monster,
    "monster-mushroom": mushroom_monster,
    "monster-scorpion": scorpion_monster,
    "monster-shark": shark_monster,
    "hero-scientist": scientist,
    "hero-musician": musician,
    "hero-postman": postman,
    "hero-medic": medic,
    "hero-builder": builder,
    "hero-skater": skater,
    "hero-diver": diver,
    "hero-explorer": explorer,
    "monster-snail": snail_monster,
    "monster-monkey": monkey_monster,
    "monster-parrot": parrot_monster,
    "monster-hippo": hippo_monster,
    "monster-puffer": puffer_monster,
    "monster-moth": moth_monster,
    "monster-walrus": walrus_monster,
    "monster-hedgehog": hedgehog_monster,
    "hero-zodiac-rat": zodiac_rat,
    "hero-zodiac-ox": zodiac_ox,
    "hero-zodiac-tiger": zodiac_tiger,
    "hero-zodiac-rabbit": zodiac_rabbit,
    "hero-zodiac-dragon": zodiac_dragon,
    "hero-zodiac-snake": zodiac_snake,
    "hero-zodiac-horse": zodiac_horse,
    "hero-zodiac-goat": zodiac_goat,
    "hero-zodiac-monkey": zodiac_monkey,
    "hero-zodiac-rooster": zodiac_rooster,
    "hero-zodiac-dog": zodiac_dog,
    "hero-zodiac-pig": zodiac_pig,
    "hero-const-aries": const_aries,
    "hero-const-taurus": const_taurus,
    "hero-const-gemini": const_gemini,
    "hero-const-cancer": const_cancer,
    "hero-const-leo": const_leo,
    "hero-const-virgo": const_virgo,
    "hero-const-libra": const_libra,
    "hero-const-scorpio": const_scorpio,
    "hero-const-sagittarius": const_sagittarius,
    "hero-const-capricorn": const_capricorn,
    "hero-const-aquarius": const_aquarius,
    "hero-const-pisces": const_pisces,
    "monster-m-aries": m_aries_monster,
    "monster-m-taurus": m_taurus_monster,
    "monster-m-gemini": m_gemini_monster,
    "monster-m-cancer": m_cancer_monster,
    "monster-m-leo": m_leo_monster,
    "monster-m-virgo": m_virgo_monster,
    "monster-m-libra": m_libra_monster,
    "monster-m-scorpio": m_scorpio_monster,
    "monster-m-sagittarius": m_sagittarius_monster,
    "monster-m-capricorn": m_capricorn_monster,
    "monster-m-aquarius": m_aquarius_monster,
    "monster-m-pisces": m_pisces_monster,
}


def render_html():
    cards = "".join(
        f'<div data-cell="{name}">{build(fn, name)}</div>'
        for name, fn in CHARS.items()
    )
    return ("<!DOCTYPE html><html><head><meta charset=\"utf-8\">"
            "<style>body{margin:0;background:transparent;display:flex;flex-wrap:wrap}</style>"
            "</head><body>" + cards + "</body></html>")


if __name__ == "__main__":
    import pathlib
    html = render_html()
    out = pathlib.Path("/tmp/characters_render.html")
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} with {len(CHARS)} characters; "
          "run tools/gen_characters_png.py to rasterize")
