# 贡献指南

社区贡献者优先修改数据文件，不需要改动战斗引擎。

## 新增一道题

编辑 `src/core/questions.json`。每个题型对应一个数组，字段如下：

```json
{
  "id": "v13",
  "prompt": "Which letter is a vowel?",
  "hint": "元音字母：a e i o u",
  "options": ["B", "E", "D", "F"],
  "answer": 1
}
```

规则：

- `id` 在该题型内唯一，建议使用题型缩写加序号。
- `answer` 是正确答案在 `options` 中的下标，从 0 开始。
- 听力题额外写 `"type": "audio"` 和 `"audio": "/audios/l_z.m4a"`，并把音频文件放进 `public/audios/`。
- 不要写死表情符号或 HTML 标签；界面只做文本转义渲染。

## 新增一篇阅读理解

编辑 `src/core/readings.json`：

```json
{
  "id": "r-new",
  "itemId": "hint",
  "title": "Article title",
  "passage": "English passage...",
  "translation": "中文翻译",
  "words": [{ "en": "word", "zh": "词义" }],
  "questions": [{ "prompt": "Question?", "options": ["A", "B"], "answer": 0 }]
}
```

`itemId` 必须是 `hint`、`shield`、`double`、`heal`、`translate` 之一。

## 新增怪物或角色

编辑 `src/core/data.ts` 中的 `MONSTERS` 或 `ROLES`。怪物用 `shape` 选择几何体造型：`blob`、`spike`、`tall`、`winged`、`horned`、`unicorn`。角色用 `color` 与 `accent` 指定配色。

若要修改英雄造型，编辑 `tools/create_hero_models_v3.py` 后运行 Blender 生成 GLB；怪物造型则在 `tools/create_models.py`。模型文件命名必须与 `data.ts` 中的 id 对应：`hero-<role.id>.glb`、`monster-<monster.id>.glb`。提交前用 `render_heroes_preview.py` / `render_preview.py` 检查造型，确认模型底部对齐地面、正面朝向镜头、武器贴合手部。

英雄造型请保持原创，借鉴 MOBA 通用美术语言即可，不要复制具体游戏角色的设计。新增角色时沿用 v3 模块：`detailed_body()` 负责体型、肌肉轮廓、分层护甲与手指，`detailed_face()` 负责立体五官，`hair_strands()` 负责发丝，`palette()` 提供 PBR 材质，再为每个角色单独添加发型与武器以形成独特剪影。

两个易踩的坑：① 无 HDR 环境贴图时金属度不要超过 0.4，否则配色发灰；② 武器的握持点必须与 `detailed_body()` 中对应姿势的手部坐标一致（guard 左手 `-0.44*bulk, -0.44, 1.0*height`，右手 `0.66*bulk, -0.12, 0.94*height`；cast 右手 `0.56*bulk, -0.38, 1.64*height`；axe 右手 `0.52*bulk, -0.46, 1.62*height`）。

`hero`（圣光骑士）与 `fox`（狐火术士）当前使用 AI text-to-3D 生成的模型，原始文件在 `ai-models/`（约 55 MB）。若要更新这两个角色：用多模态 3D 生成能力产出 GLB，下载到 `ai-models/`，再运行 `tools/optimize_ai_glb.py -- 输入.glb public/models/hero-<id>.glb 2.4 0.04` 压缩并归一化。AI 模型直接导出的尺寸、朝向不统一，未经压缩不要放进 `public/models/`——网页会因 50 万面 / 4K 贴图卡死。压缩效果可用 `render_ai_compare.py` 渲染检查。

## 提交前检查

```bash
npm test
npm run build
```

测试覆盖题库数量、连击暴击、受击扣血、护盾与胜利判定。新增规则时请同步补充测试。

## 素材授权

新增文本、音频或美术素材默认采用 CC BY-NC-SA 4.0，并需在 README 中标注来源。代码 patch 默认采用 MIT。
