# 儿童手绘图标风格规范

> 适用范围：`web/src/icons.ts`（22 个界面图标）**与 `web/public/characters/*.png`（32 个角色贴图）**。
> 两者都**不是手写的**，由 `tools/gen_icons.py` / `tools/gen_characters.py` 生成 ——
> 要改风格就改这份文档说的旋钮/几何，然后重跑生成器，
> **永远不要直接手改 `icons.ts` 里的路径，也不要手改角色 PNG**。

## 一、七条儿童画法规则（按对观感影响排序）

### 1. 构图不规整 —— 「过于规整」的主要来源
小朋友画的东西不会排排坐。每个图标独立随机：
- 大小 `SCALE_RANGE = (0.88, 1.10)`（±10%）
- 位置偏移 `SHIFT_RANGE = 1.4`（上下左右最多偏 1.4 个网格单位）
- 整图旋转 `TILT_RANGE = 4.0`（±4°）
- 竖边错切 `SKEW_RANGE = 0.075`（轻微平行四边形化，竖线不垂直）

**调法**：嫌整齐 → 调大这四个范围；嫌乱 → 调小。四个旋钮互相独立。

### 2. 形状本身不对称
抖动掩盖不了「左右对称」的工整感，所以几何定义阶段就刻意偏：
- 屋顶顶点偏左（`home` 顶点在 x=15.4 不在 16）
- 门偏右、奖杯两只耳朵一大一小、柱子宽窄间距不等
- 滑杆三根长短不一、表盘是蛋形（`egg()`，每段半径不同）
- 五角星每个角的半径/角度都在范围内随机（`wonky_star`）

**调法**：改 `gen_icons.py` 里 `BASE()` 对应图标的坐标点。这是逐图标的手工活。

### 3. 没有真正的圆弧 —— 全库 0 条贝塞尔
圆 = `egg()` 生成的 6–7 顶点多边形，每段半径乘不同系数
`facs=(1.07, 0.92, 1.05, 0.89, 1.10, 0.95, 1.03)`，所以圆看起来是「画出来的」。

**调法**：`facs` 偏离 1 越多越歪。测试 `icon_check.py` 有硬校验
`gallery_no_bezier_arcs`：路径里出现 `C/S/Q/A` 命令直接 FAIL，别用曲线命令。

### 4. 一笔到底、不闭合、收笔交叉
- 轮廓是开放折线，`d_of(pts, close=False)`，最后不补 `Z`
- 起笔/收笔各向外伸出 `OVER_SCALE = 0.9` × `over` 的长度（`extend()`），像孩子停不住笔
- 主轮廓还会带一条更淡的续笔（`.ic-ghost`，opacity 0.34，CSS 里调）：
  从轮廓前半段再拖出一笔，形成「回笔/交叉」的痕迹。要求 ≥11/22 个图标有续笔
  （`gallery_has_overrun_ghosts` 硬校验）。

**调法**：出头太长 → 降 `OVER_SCALE`；续笔太显眼 → 降 CSS `.ic-ghost` 的 opacity。

### 5. 线条抖动 = 大折角，不是高频手颤
- 抖动分两层：顶点偏移（`jitter`，幅度 `AMP_SCALE=0.62 × 各形状自己的 amp`）
  + 段中点按概率折弯（`subdivide`，概率 `SUB_P=0.55`、幅度 `SUB_SCALE=0.45`）
- **经验教训**：每段都折弯 + 大幅度 = 毛球（第一版翻车原因）。孩子的错误是
  偶尔画歪一大笔，不是帕金森式微颤。

**调法**：嫌不够歪 → 升 `AMP_SCALE` 或 `SUB_P`；嫌毛糙 → 降 `SUB_P`（先降概率再降幅度）。

### 6. 色块压不住墨线
- 同一份轮廓先涂色再描线（`pair()`），但色块额外随机：放大 `(-0.01, +0.07)`、
  平移 `FILL_SHIFT = (0.9, 1.8)`（四方向随机）→ 颜色总是涂出界或留空隙
- 色块 opacity 0.86–0.95 随机，不是实心
- 硬校验 `gallery_color_not_locked_to_ink`：色块与墨线包围盒完全重合的配对 <15%

**调法**：涂出界太夸张 → 降 `FILL_SHIFT` 上限；想更糊 → 升。

### 7. 蜡笔 Scratch 痕 + 笔压不均
- 每个有色块的图标内有 1–3 条斜向直线痕（`hatch_strokes()`，扫描线算法），
  颜色比色块深一档：`--ic-hatch-ochre #b0763c`、`--ic-hatch-mint #5fae95`、
  芥黄的痕直接用赭黄
- 每条线宽 = 基准(2.1/2.6/1.5) × `uniform(0.88, 1.14)`，经 `style="--w:x"` 写进
  `stroke-width: var(--w)`。硬校验 `gallery_line_width_varies`：≥3 条线的图标
  线宽必须不只有一种。

**调法**：痕太多 → 减 `BASE()` 里各形状的 `hatch=` 参数；痕太淡 → 升 CSS
`.ic-hatch` 的 opacity。

## 二、颜色系统（CSS 变量，`src/style.css` 的 `:root`）

| 变量 | 值 | 用途 |
| --- | --- | --- |
| `--hand-ink` | `#4f4c2e` | 墨线（橄榄墨） |
| `--hand-ink-soft` | `#8b8869` | 细线（.ic-line--hair） |
| `--ic-ochre` | `#d79a55` | 赭黄色块 |
| `--ic-mustard` | `#f2cf83` | 芥黄色块 |
| `--ic-mint` | `#8ad4bc` | 薄荷色块 |
| `--ic-cream` | `#fdf8e9` | 米白色块 |
| `--ic-hatch-ochre` | `#b0763c` | 赭黄的 Scratch 痕 |
| `--ic-hatch-mint` | `#5fae95` | 薄荷的 Scratch 痕 |

状态配色（不要直接改 `.ic` 的 stroke）：
- 未激活（tabbar）：墨线 `#8f9aa8`、色块退浅灰变体
- 激活：`scale(1.14)` + 完整蜡笔色
- 主按钮反白：`.btn.primary .ic` 覆盖变量为白

## 三、改风格的完整流程

> **操作版单页见 `ICON_RUNBOOK.md`**（照做即可，含每步预期输出与红了的归因表）。
> 本节保留原理摘要：

```
1. 改 gen_icons.py（旋钮或 BASE 几何）
2. python3 tools/gen_icons.py          # 重新生成 icons.ts + /tmp/icon_gallery.html
3. npm run build                       # icons.ts 进 bundle，tsc 顺带类型检查
4. npx vitest run                      # 21/21（questions/battle/readings，防误伤）
5. python3 tools/icon_check.py         # 30 项 E2E，含全部粗糙度硬校验
6. python3 tools/icon_sheet.py         # 总览图 + 激活/未激活对比审计
7. python3 tools/icon_legibility.py    # 20/22/26px 实际尺寸不糊不淡不碎
8. python3 tools/icons_ascii.py        # ASCII 光栅化，肉眼核对形状还认得出
9. python3 tools/final_shots.py        # 三张页面实拍（需 vite preview 在 4173）
```

全部绿了才算改完。任何一步红了先看它名字：`gallery_*` 是图标本体问题，
`tabbar_*` / 页面名开头是集成问题。

## 四、硬校验清单（icon_check.py 会拦的回退行为）

| 校验 | 拦住什么 |
| --- | --- |
| `gallery_no_bezier_arcs` | 有人手写路径用了 C/S/Q/A 曲线（滑回矢量味） |
| `gallery_crayon_hatching` | 有色块的图标没画 Scratch 痕 |
| `gallery_hatch_not_ink_color` | 痕颜色被改成墨线色 |
| `gallery_line_width_varies` | 线宽全一致（笔压感丢失） |
| `gallery_color_not_locked_to_ink` | 色块与墨线严丝合缝（矢量填质感） |
| `gallery_has_overrun_ghosts` | 续笔 <11 个（收笔交叉感丢失） |
| `gallery_icons_in_grid` / `_fill_canvas` | 形状失控冲出 34×34 / 或缩成一团 |

## 五、历史教训（踩过的坑）

1. **只抖线条没用**：第一版线条在抖，但构图仍居中对称等大，用户一眼看出
   「过于规整」。规则 1（构图）的影响远大于规则 5（抖动）。
2. **抖动幅度过大 = 毛球**：profile 曾糊成一团。先降 `SUB_P`（概率）再降幅度。
3. **`GRID` 元组长度 bug**：写成 2 元组却按 4 元组索引，短路求值导致越界判断
   永远 False，所有形状白白降级三轮、续笔一个都生不出来。改 `in_grid` 时
   注意 GRID 必须是 (minx, miny, maxx, maxy) 四元组。
4. **续笔别和主线一起判越界**：续笔本来就更容易越界，一起判永远被裁。
   要在自己的越界预算内独立降级（削短 gcut 重试）。
5. **小尺寸可读性单独验**：26px（底部菜单）下单线条图标（check）覆盖率天然低，
   是假阳性；多折角图标（home/settings）段数天然高。阈值放宽在
   `icon_legibility.py` 顶部。
