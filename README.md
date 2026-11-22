# 石镜 RockLens · 地质实验课助教 skill · v0.2.0

**不赌识别，赌流程。**

给地质专业低年级学生一套「先问清条件 → 看什么 → 按什么顺序看 → 看到什么算证据 → 怎么交叉验证 → 怎么画 → 回到课本哪一条」的可执行程序：
给出可描摹的素描骨架、照片圈注覆盖层、图面规范检查表，以及实验后的复盘框架。

## 为什么做这个

地质专业的低年级学生，课本知识学过但不成体系，一到实验课就卡住：手标本拿在手里不知道先看哪个面，镜下薄片转了一圈也不知道该找什么，古生物标本更认不出来；写报告要画素描，不知道比例尺、图例、定向怎么标。

市面上的 AI 工具在这个场景通常会犯三个错：

1. **硬下鉴定结论**。视觉模型对矿物、化石的置信度远低于它的口吻，学生信了就学错。
2. **给结论不给过程**。学生真正缺的不是答案，是「下一步看哪里」的方法。
3. **做完实验就散**。实验课和课本知识之间没有闭环，下次还是不会。

RockLens 反过来：只给程序、判据、验证路径与骨架，把判断留给本人，并把实验现象接回课本知识点。

## 五个动作入口

按学生开口时说的那句话路由，不按教材目录：

| 学生说 | 入口 | 交付 |
|---|---|---|
| 「我明天要认手标本，分不清 X 和 Y」 | E1 课前定位 | 限时观察流程卡 + 关键判据对照 |
| 「我在镜下，正交全黑／接下来看什么」 | E2 现场分步 | 澄清六问 → 当前一步 + 判据 + 分支 + 初步判断（带验证矩阵） |
| 「帮我画这块薄片／把这张照片标一下」 | E3 制图 | 素描骨架 SVG 或圈注覆盖层 + 描摹顺序 + 规范检查 |
| 「我说我不会 X」 | E4 缺口直补 | 缺口名 + 三句最小知识 + 一个 2 分钟动作 |
| 「复盘一下／这跟课本哪块有关」 | E5 实验复盘 | 四段式复盘 + 三题自测 + 错题归档格式 |

## 三个让它不一样的设计

**① 开场先问清。** 学生不会写完整提示词，所以鉴定前必须过六问（材料 / 偏光条件 / 已知信息 / 目的 / 资料 / 时限）。三项缺失就不进鉴定，只发澄清卡和填空模板。

**② 结论必须过验证矩阵。** 任何候选至少 2 项独立证据，其中 1 项来自正交偏光；干涉色必须说明是否插过试板（石膏板 / 云母板 / 石英楔），没插就标「未插板，级序为目估」。结论形式固定为：候选排序 + 置信度 + 支持证据 + 反证/未测 + 下一步。

**③ 实验后接课本。** E5 把观察事实翻译成知识点（消光类型、双晶、解理与对称、化石定向、结构构造），给三条链路和三题自测，不和实验脱节。

## 安装

skill 目录名即 skill 名，SKILL.md 带 YAML 头。

- DeepSeek Harness：把 `skills/geo-lab-coach` 整个目录复制到 `%USERPROFILE%\.dsh\skills\geo-lab-coach`
- 其他支持 Agent Skills 的客户端：复制到对应的 skills 目录

脚本只依赖 Python 3 标准库，无需 pip 安装；资料库是 Markdown，离线可用。

## 两分钟演示

```text
我在镜下，这片认不出，正交下有些颗粒灰白
```
→ 先发六问澄清卡；答完（薄片/正交/10×/认矿物）后从第一步开始：数消光次数 → 读最亮色 → 插石膏板判升降 → 给候选与验证矩阵。

```text
正交下这颗灰白，插石膏板变黄了，能定什么
```
→ 一级灰白 + 升高 = 快光平行板慢光方向（正延性方向确定）；再让你插云母板细分，并写成「插石膏板升高（一级灰白→一级黄）」。

```bash
# 生成一张可描摹的镜下素描底框
python skills/geo-lab-coach/scripts/sketch_frame.py --out demo/薄片素描.svg --field-mm 2.8 --grid 5 --legend "Qz,Pl,Bt"
# 出图后按规范核对
python skills/geo-lab-coach/scripts/sketch_check.py --file demo/薄片素描.svg
# 把这张照片上要说明的位置圈出来（原图不改）
python skills/geo-lab-coach/scripts/annotate.py --img thin.jpg --marks marks.json --out thin.annotated.svg --md thin.marks.md
```

```text
这张手标本照片帮我重画成素描
```
→ 先问图种，用 `sketch_prompt.py` 出规范的英文正向提示词＋负向词，出图后按 8 项核验；并解释普通「画成素描」为什么必错（不该有透视和阴影）。

示例产物见 `demo/`。

## 一次真实调用

7 步：装 → 报场景 → 答六问 → 按步做 → 插板 → 看图核对 → 复盘。
完整对话示例（薄片认矿物 / 手标本素描 / 信息不足）与常见卡点见
[skills/geo-lab-coach/references/runbook.md](skills/geo-lab-coach/references/runbook.md)。

## 目录

```text
skills/geo-lab-coach/
  SKILL.md                    主 skill：定位、三不原则、五入口、交叉验证、硬规则、输出模板
  references/
    routing.md                入口路由表（含 intake 门槛与转跳）
    intake.md                 开场六问澄清卡与准入规则
    learning-loop.md          E5 四段式复盘与错题归档
    web-research.md           联网检索规范（优先级、引用格式、冲突、降级、禁止）
    runbook.md                用户视角的完整调用流程
    gaps/                     五个缺口包（按能力切，不按章节切）
      observation.md / optics.md / taxonomy.md / drawing.md / reading.md
    cards/                    模块索引（查表单元）
      specimen-checklist.md   手标本 10 项观察顺序
      thin-section-steps.md   薄片三段步序（含干涉色四小步）
      interference-color.md   干涉色级序与石膏板/云母板/石英楔判读
      mineral-optics-key.md   常见造岩矿物镜下检索
      paleo-key.md            古生物门类检索与定向描述
      drawing-spec.md         素描图规范
      sketch-prompt-spec.md   照片转素描的生图提示词规范
      knowledge-map.md        现象 → 课本知识点
    data/                     离线最小资料库
      minerals-30.md          30 种常见造岩矿物判据
      interference-colors.md  色序与试板速查
      fossil-taxa.md          古生物 20 组二分问题
      glossary.md             术语中英对照
      textbook-index.md       通用教材章节索引
  scripts/
    sketch_frame.py           生成描摹底框 SVG（纯标准库）
    sketch_check.py           素描规范检查，出检查表
    sketch_prompt.py          按图种拼「照片→素描」生图提示词（纯标准库）
    annotate.py               照片圈注覆盖层 SVG + 标注清单（纯标准库，原图不改）
创意方案.md                    方案文档：需求痛点/创意思路/预期功能/应用价值/安全风险
demo/                         示例输出（SVG 素描与对话记录）
```

## 边界与安全

- **不给单一鉴定结论**：只给 1–3 个候选 + 验证矩阵 + 缺的那一项，必须本人用实物核验。
- **不代写实验报告**：只给方法与骨架，观察记录与结论由学生自己填。
- **不生成未观测的图像细节**：素描骨架是空框与比例尺，圈注只标「位置与依据」，内容靠本人描摹。
- **资料库为自编摘要**：判据以教材为准，章节名写通用名、不冒充页码；联网信息必须带 URL 与访问日期。
- 所有 AI 生成内容需标注说明，严禁伪造数据；不上传含师生个人信息的材料。

## 协议

MIT，见 [LICENSE](LICENSE)。
