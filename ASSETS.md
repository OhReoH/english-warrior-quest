# 二进制素材说明

本开源仓库**只收录源码、数据与生成脚本**，不收录二进制素材文件。原因是它们体积大（约 17 MB）、且全部可由仓库内的脚本用免费工具重建。这样做既保持仓库轻量，也保证任何人都能从源码完整复现游戏。

按 `CC BY-NC-SA 4.0` 授权，重建出的素材署名来源为「英语勇士」项目，非商业使用，演绎作品相同方式共享。

## 需要重建的素材

| 目录 | 内容 | 重建脚本 |
| --- | --- | --- |
| `public/audios/` | 听力题发音（字母 / 单词 / 句子，约 207 个 m4a） | `tools/tts_edge.py` + `tools/trim_audio.py` |
| `public/characters/` | 76 张透明底蜡笔风角色贴图（40 勇士含 12 生肖 + 36 怪兽） | `tools/gen_characters.py` + `tools/gen_characters_png.py` |
| `public/backgrounds/` | 场景背景图（含首页对峙区蜡笔宇宙） | `tools/gen_showdown_bg.py`（对峙区），其余见 `tools/` 下脚本 |
| `public/models/` | 16 个 Draco 压缩 GLB（仅完整版需要） | `tools/` 下的 Blender 管线脚本 |
| `public/draco/` | Draco 解码器（WASM，仅完整版需要） | 随 `@gltf-transform` / three.js 提供 |
| `public/icon.png` | PWA 图标 | 由仓库内置 SVG / 脚本生成 |

**线上与本地默认运行的瘦包不需要 `models/` 与 `draco/`**，只需要音频和角色贴图。

## 环境准备

```bash
python3 -m pip install edge-tts playwright pillow
python3 -m playwright install chromium
```

## 1. 重建听力音频（免费，无需 API key）

```bash
python3 tools/tts_edge.py --missing   # 只补缺失音频；去掉 --missing 则全部覆盖
python3 tools/trim_audio.py           # 裁掉首尾静音
```

`tts_edge.py` 使用微软 Edge 神经网络语音（`en-US-JennyNeural`），走公开端点，免费、无需注册、无积分消耗。脚本从 `src/core/questions.json` 的 `audio` 字段读取所需文件名，并从内置 `SENTENCES` 表取句子文本，输出文件名与游戏代码完全一致（如 `l_a.m4a`、`w_bag.m4a`、`s_ls43.m4a`），无需改动源码。

可用参数：

```bash
python3 tools/tts_edge.py --list                    # 只列出将要合成的内容
python3 tools/tts_edge.py --only s_ls43 w_bag l_z   # 只合成指定文件
```

`trim_audio.py` 检测并裁掉 m4a 首尾静音，让儿童听辨更干净。

## 2. 重建角色贴图（免费）

```bash
python3 tools/gen_characters.py        # 生成角色矢量稿
python3 tools/gen_characters_png.py    # SVG → 透明底 PNG（按内容裁切 + 2px 余量）
```

贴图全为儿童蜡笔手绘风：全折线无贝塞尔、构图歪斜不对称、轮廓不闭合收笔交叉、色块内有蜡笔痕。种子 = 角色 id，结果可复现。风格规则见 `tools/ICON_STYLE.md`，调参手册见 `web/tools/ICON_RUNBOOK.md`（若存在）。

`tools/gen_characters_png.py` 依赖 Playwright 无头 Chromium 光栅化 SVG（透明底），这是唯一需要浏览器的步骤。

## 2b. 首页对峙区背景（免费）

```bash
python3 tools/gen_showdown_bg.py   # 生成 public/backgrounds/showdown-space.svg
python3 tools/showdown_1v1.py      # 可选：重新生成工作区根目录的 1v1 对比图
```

背景是儿童蜡笔风宇宙：歪斜行星、星星、火箭、轨道与星球地面，种子固定，结果可复现。首页 `.hero-visual.showdown` 引用该 SVG；VS 圆牌已移除。`tools/character_check.py` 会校验背景生效、无 VS 圆牌、贴图数量正确。

## 3. 界面图标（无需重建）

所有界面图标是内联 SVG，唯一来源 `src/icons.ts`，由 `tools/gen_icons.py` 生成并已提交进仓库。添加新界面时请调用 `icon('name', size, extraClass)`，不要写 emoji。若调整风格，重跑生成器并核对 `tools/icon_check.py` / `icon_sheet.py` / `icon_legibility.py`。

## 4. 训练数据（已随仓库提供）

- `src/core/questions.json` — 1426 道题（11 类各 120 + 俚语 106），纯文本，已入库；其中时态题 120 道由 `tools/add_tense.py` 生成，第 25 关起穿插。
- `src/core/readings.json` — 40 篇短文，纯文本，已入库。

题库与阅读是项目最有价值的贡献入口。新增题目 / 短文请遵循 `CONTRIBUTING.md` 的格式与约束（同 prompt 下选项集合不重复、答案位置均衡、正文词数区间等）。

## 5. 完整 3D 版（可选）

线上发布的是瘦包。若要恢复完整 3D 场景，需要用 `tools/` 下的 Blender 脚本重建 GLB：

```bash
# 骨骼动画烘焙、蒙皮导出、Draco 压缩相关脚本均在 tools/ 下
# 需要 Blender 5.3（已验证环境）
```

然后将模型放入 `public/models/`、解码器放入 `public/draco/`，不带 `VITE_NO_3D=1` 构建即可。注意 16 个 GLB 共约 13 MB，首次加载较慢；低配设备建议使用瘦包。
