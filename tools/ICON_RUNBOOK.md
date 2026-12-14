# 图标调整一页流程（Runbook）

> 改图标风格照着做，从上到下一步不能跳。全部绿了才算完成。
> 规则原理见 `ICON_STYLE.md`，本页只管操作。
> 工作目录：`web/`。前提：`vite preview` 已在 4173 端口
> （没有就先 `npm run preview`，另开一个终端）。

---

## 第 0 步：确认起点是绿的

```bash
python3 tools/icon_check.py        # 应输出 "30 checks, 0 failures"
```

起点就是红的 → 先修红，别叠改。

## 第 1 步：只改生成器，不碰 icons.ts

打开 `tools/gen_icons.py`，按需求选改法：

| 想要… | 动哪里 |
| --- | --- |
| 整体更乱/更收敛 | 顶部旋钮：`AMP_SCALE`（抖幅）、`SUB_P`（折弯概率）、`SCALE_RANGE`（大小差）、`SHIFT_RANGE`（位置偏）、`TILT_RANGE`（歪）、`SKEW_RANGE`（错切）、`OVER_SCALE`（出头）、`FILL_SHIFT`（涂出界） |
| 单个图标形状不对 | `BASE()` 里该图标的坐标点 |
| 续笔太显眼/没有 | 该形状的 `ghost=` 开关；CSS `.ic-ghost` 的 opacity |
| Scratch 痕多/少 | 该形状的 `hatch=` 数量；CSS `.ic-hatch` 的 opacity |
| 痕/线颜色 | `style.css` 的 `--ic-hatch-*`；`BASE_W` 与 `style="--w"` |

一次只调一类旋钮，方便归因。**禁止**手改 `src/icons.ts`、禁止用 `C/S/Q/A` 曲线命令。

## 第 2 步：重新生成

```bash
python3 tools/gen_icons.py --audit
```

看 audit 表：每个图标应有 `hatch ≥ 1`（有色块的）、`paths ≥ 2`、box 大致在 0–32。
`check`/`back` 没有色块属正常。

## 第 3 步：构建

```bash
npm run build
```

必须 `✓ built`，`tsc` 无 error。TS1005 → 生成器输出的模板字符串坏了，回查第 1 步。

## 第 4 步：单测

```bash
npx vitest run          # 应 21/21（questions 8 / battle 5 / readings 8）
```

这步防误伤数据文件；图标改动通常不影响它，红了说明改错文件了。

## 第 5 步：图标 E2E（核心关口）

```bash
python3 tools/icon_check.py   # 应 30 checks, 0 failures
```

红了按名字归因：

| 失败项 | 含义 | 回到 |
| --- | --- | --- |
| `gallery_no_bezier_arcs` | 滑回矢量平滑 | 第 1 步 |
| `gallery_crayon_hatching` / `_hatch_not_ink_color` | 蜡笔痕缺失/变色 | 第 1 步 |
| `gallery_line_width_varies` | 笔压感丢失 | 第 1 步 |
| `gallery_color_not_locked_to_ink` | 色块与墨线严丝合缝 | `FILL_SHIFT` |
| `gallery_has_overrun_ghosts` | 续笔 <11 个 | `ghost=` 开关 |
| `gallery_icons_in_grid` / `_fill_canvas` | 形状冲出/缩成团 | `AMP_SCALE` 等 |
| `tabbar_*`、`shop_*`、`reading_*`、`battle_*` | 界面集成问题 | `main.ts` / `style.css` |

## 第 6 步：总览图 + 配色审计

```bash
python3 tools/icon_sheet.py
```

应输出「核对通过…蜡笔Scratch痕共 N 条…激活态 rgb(79,76,46) vs 未激活 rgb(143,154,168)」，
产出 `tools/shots/handdrawn_icons.png`。

## 第 7 步：小尺寸可读性

```bash
python3 tools/icon_legibility.py
```

22 图标 × 20/22/26px，均不得过淡/糊团/细节过碎。红了先调该脚本顶部阈值
（`check` 单线图标覆盖率天然低，是已知假阳性），再考虑真降 `AMP_SCALE`。

## 第 8 步：形状肉眼核对（本机模型看不了图，靠这个）

```bash
ASCII_SCALE=1 python3 tools/icons_ascii.py 图标名...   # 重点看刚改过的那几个
```

`@`=墨线 `+`=蜡笔。轮廓散了但「还认得出是什么」= 合格；认不出 = 抖过头，降参数重跑 2–8。

## 第 9 步：页面实拍 + 同步部署目录

```bash
python3 tools/final_shots.py        # 三张：手机首页/阅读 + 桌面战斗
# 部署同步（tar 管道整目录替换，不逐个拷）：
tar -C dist -cf - . | (mkdir -p /tmp/deploy_new && tar -C /tmp/deploy_new -xf -)
rm -rf ../deploy/english-quest-web && mv /tmp/deploy_new ../deploy/english-quest-web
find ../deploy/english-quest-web -type f | wc -l   # 应与 dist 文件数一致（当前 181）
```

SW 缓存版本号**不用动**（图标在 hash 后的 JS 里；只有改了 `/audios/`、`/models/`
这类运行时缓存前缀下的内容才升 `sw.js` 的 `CACHE` 版本）。

---

## 完成后

- 给用户看：`handdrawn_icons.png` + 三张 `final_*.png`
- 追加一行到 `.workbuddy/memory/当天.md`：调了哪个旋钮、从多少到多少
- **发布等用户通知**，不要主动调发布工具

## 已知坑（改生成器时留意）

1. `GRID` 必须是四元组 `(minx, miny, maxx, maxy)`——2 元组会让越界判断永远 False
2. 续笔（ghost）要在自己的预算内独立降级，不能和主线一起判越界
3. 先降 `SUB_P`（折弯概率）再降幅度，否则出毛球
4. `icons.ts` 里相邻模板字符串之间要有逗号（生成器 `",\n".join`，别改坏）
