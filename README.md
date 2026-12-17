# 英语勇士（English Warrior）

答对英语题、击败怪物、解锁角色的轻量网页闯关游戏。免费、开源、支持离线，打开浏览器即可玩。

[![CI](https://github.com/OhReoH/english-warrior-quest/actions/workflows/ci.yml/badge.svg)](https://github.com/OhReoH/english-warrior-quest/actions/workflows/ci.yml)

在线试玩：<https://english-warrior-quest.app.workbuddy.host/?sharecode=WDB3DQIYIQ>

## 玩法简介

- **闯关答题**：12 类题型循序渐进——元音辅音、听音辨字母、拼写单词、听音辨单词、中译英、连词成句、听句理解、反义词、分类、数学、英语俚语；第 25 关起在综合挑战里穿插时态题。题库共 **1426 题**，听力题使用免费神经语音合成。
- **战斗系统**：答对即攻击怪物，答错则自己掉血；连续答对触发暴击连击。76 位勇士 / 怪物角色（含 12 生肖勇士）随关卡解锁，儿童蜡笔手绘贴图。
- **道具系统**：智慧放大镜、守护盾牌、双倍能量、活力药水、翻译精灵，通过阅读理解或每日任务获得。
- **阅读理解**：**40 篇**英文短文（每道具 8 篇），附中文翻译、生词表与理解题，全对解锁道具。
- **错题本**：按 1-3-7 天间隔重复安排复习，薄弱题型一目了然。
- **多档案**：最多 6 个独立存档，各自进度互不干扰，适合多个孩子共用一台设备。
- **成就徽章**：11 枚可派生徽章（闯关、答题、连击、阅读、复习、连续打卡等），实时解锁提示。
- **每日任务**：每天 3 个目标——答对 8 题（活力药水）、复习 5 道（守护盾牌）、读 1 篇（双倍能量），跨天自动重置。
- **口语跟读**：80 句标准发音（免费神经语音合成），开口跟读后按词级相似度打分（0–100 分 + 三星）；在线识别不可用时自动降级为本地录音回放自评，无需联网。
- **学习报告**：14 天答题趋势、当月打卡日历、错题分布、阅读 / 成就成长进度，全部从本地存档派生；可一键导出 750×1200 分享图片或打印为 PDF。
- **成绩记录**：最高关卡、最长连对、答对率、累计学习时长与最近战绩。数据只保存在本机浏览器，不上传服务器。
- **无障碍**：标准 / 大 / 特大三档字号（全站实时生效）与高对比度模式，设置随档案独立保存。

## 快速开始

需要 Node.js 20.19+（Vite 7 要求，CI 使用 22）。

```bash
npm install        # 若官方源连接不稳，可用 npm install --registry=https://registry.npmmirror.com
npm run dev        # 本地开发，访问 http://127.0.0.1:5173
npm test           # 单元测试（78 项）
npm run build      # 类型检查 + 生产构建，产物在 dist/
npm run preview    # 预览生产构建
```

### 瘦包（无 3D 模型，推荐低配设备）

```bash
VITE_NO_3D=1 npx vite build --outDir dist-slim
rm -rf dist-slim/models dist-slim/draco
python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim
```

瘦包用 2.5D 蜡笔贴图替代 3D 场景，体积约 4 MB，功能完整。线上版本即为此形态。

### 二进制素材（音频 / 角色贴图）

本仓库只收录源码与生成脚本；`public/audios/` 与 `public/characters/` 等二进制素材由脚本免费重建，详见 [ASSETS.md](./ASSETS.md)。一句话版本：

```bash
pip install edge-tts playwright pillow
python3 tools/tts_edge.py --missing   # 生成听力音频（免费神经语音，无需 key）
python3 tools/trim_audio.py           # 裁掉首尾静音
python3 tools/gen_characters.py       # 生成 32 张透明底蜡笔角色贴图
python3 tools/gen_characters_png.py   # SVG → PNG 光栅化
```

## 移动端适配

- 竖屏手机：场景压缩到首屏 1/3 高度，题目与全部选项同屏可见；选项 ≥ 48 px 触控高度，禁用双击缩放与长按选中。
- 横屏手机：场景与答题面板左右分栏，选项恢复两列。
- 结算遮罩固定覆盖视口并锁定背景滚动；已适配刘海安全区（`viewport-fit=cover` + `env(safe-area-inset-*)`）。
- 不支持 WebGL 的老设备自动降级为纯答题模式，答题、道具、关卡与成绩记录全部正常。
- 移动端像素比上限 1.5，切到后台自动暂停渲染；首页预取当前角色与本关 / 下一关模型。

## 项目结构

- `src/core/` — 纯 TypeScript 逻辑层：题库、阅读、战斗规则、道具、存档、错题本、成就、每日任务、学习报告派生。不依赖 DOM / Three.js，方便只改数据的贡献者。
- `src/core/questions.json` — 1426 道题（11 类各 120 + 俚语 106），含 120 道时态选择题（第 25 关起穿插），同 prompt 下选项集合不重复，答案位置均衡。
- `src/core/readings.json` — 40 篇短文，每题 2–4 小题。
- `src/icons.ts` — 26 个儿童手绘风内联 SVG 图标，由 `tools/gen_icons.py` 生成，请勿手改路径。
- `src/main.ts` — 单页应用路由（首页 / 战斗 / 角色 / 阅读 / 成绩 / 报告 / 设置）与 Service Worker 注册。
- `src/scene/` — Three.js 战斗场景（完整版）与 2.5D 贴图场景（瘦包）。
- `tools/` — Python 脚本：题库 / 阅读生成与均衡、TTS、贴图生成、Playwright E2E 自检、Blender 3D 管线。
- `public/` — 构建时放入的二进制素材（音频、角色贴图、模型、Draco 解码器；见 ASSETS.md）。
- `public/sw.js` — Service Worker，缓存版本随内容变更递增（当前 v11）。

## 3D 模型管线

完整版英雄采用 Blender Rigify 绑定 + 程序化烘焙动画（idle 90 帧 / attack 30 帧 / hit 20 帧），导出为带蒙皮的 GLB，再经 Draco + JPEG 压缩；怪物为低多边形静态模型。GLB 素材不在本仓库内，可由 `tools/` 下的 Blender 脚本重建。线上运行的是无 3D 的瘦包，不需要模型。

## 技术栈

Vite + TypeScript + Three.js（可选）+ DRACOLoader + Service Worker（PWA 离线缓存）。3D 引擎独立分包；瘦包通过 `VITE_NO_3D=1` 完全排除 three.js 与 Draco。

## 测试

```bash
npm test                              # vitest 66 项
python3 tools/mobile_check.py http://127.0.0.1:4177
python3 tools/icon_check.py http://127.0.0.1:4177
python3 tools/character_check.py http://127.0.0.1:4177
python3 tools/review_check.py http://127.0.0.1:4177
python3 tools/impact_check.py http://127.0.0.1:4177
python3 tools/profile_check.py http://127.0.0.1:4177
python3 tools/achievements_check.py
python3 tools/dailytasks_check.py
python3 tools/report_check.py
```

E2E 脚本使用 Playwright。首次运行需 `python3 -m playwright install chromium`；默认地址 `http://127.0.0.1:4173`，如用 4177 端口请显式传入。

## 贡献

欢迎贡献题目、阅读理解、翻译、美术与 Bug 修复！优先修改数据文件即可，无需改动战斗引擎。请阅读 [CONTRIBUTING.md](./CONTRIBUTING.md) 了解数据格式与提交前检查（`npm test` / `npm run build`）。

## 授权

- 代码：[MIT](./LICENSE-CODE)
- 题库、音频、美术等内容：[CC BY-NC-SA 4.0](./LICENSE-CONTENT)

即代码可自由使用与修改；内容在署名、非商业、相同方式共享的前提下使用。新增素材默认沿用 CC BY-NC-SA 4.0，代码 patch 默认 MIT。
