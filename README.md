# 石镜 RockLens · 地质实验课助教 skill

**不赌识别，赌流程。** 让 AI 不当鉴定师，而当实验课助教与制图员。

给地质专业低年级学生一套「看什么 → 按什么顺序看 → 看到什么算证据 → 怎么画」的可执行程序，交出可直接描摹的素描骨架与图面规范检查表。

## 为什么做这个

地质专业的低年级学生，课本知识学过但不成体系，一到实验课就卡住：手标本拿在手里不知道先看哪个面，镜下薄片转了一圈也不知道该找什么，古生物标本更认不出来；写报告要画手标本素描和镜下素描，不知道比例尺、图例、定向怎么标。

市面上的 AI 工具在这个场景通常会犯两个错：

1. **硬下鉴定结论**。视觉模型对矿物、化石的置信度远低于它的口吻，学生信了就学错。
2. **给结论不给过程**。学生真正缺的不是答案，是「下一步看哪里」的方法。

RockLens 反过来：**只给流程、判据与制图骨架，把判断留给本人**。

## 四个动作入口

按学生开口时说的那句话路由，不按教材目录：

| 学生说 | 入口 | 交付 |
|---|---|---|
| 「我明天要认手标本，分不清 X 和 Y」 | 观察—记录 | 限时观察流程卡 + 关键判据对照 |
| 「镜下全黑／颜色不对，是我做错了还是它本来这样」 | 光性判据 | 排查分支树 + 每步该看到什么 |
| 「这是啥？属于哪个类」 | 分类检索 | 检索路径 + 检索表，不给结论 |
| 「帮我画刚才这块薄片／这张照片」 | 制图表达 | 素描骨架 SVG + 描摹顺序 + 规范检查 |

## 安装

skill 目录名即 skill 名，SKILL.md 带 YAML 头。

- DeepSeek Harness：把 `skills/geo-lab-coach` 整个目录复制到 `%USERPROFILE%\.dsh\skills\geo-lab-coach`
- 其他支持 Agent Skills 的客户端：复制到对应的 skills 目录

脚本只依赖 Python 3 标准库，无需 pip 安装。

## 两分钟演示

```text
我明天要认手标本，方铅矿和闪锌矿分不清
```
→ 出 15 分钟流程卡，第 4 步专攻这两者（解理组数、条痕、密度、光泽）。

```text
镜下正交偏光全黑，是我做错了还是它本来是均质体
```
→ 出排查分支：消光位 → 上偏光是否推入 → 玻璃/树胶 → 均质体判断。

```bash
# 生成一张可描摹的镜下素描底框
python skills/geo-lab-coach/scripts/sketch_frame.py --kind thin-section --out demo/薄片素描.svg
# 出图后按规范核对
python skills/geo-lab-coach/scripts/sketch_check.py --file demo/薄片素描.svg
```

```text
这张手标本照片帮我重画成素描
```
→ 先问图种，用 `sketch_prompt.py` 出规范的英文正向提示词＋负向词，出图后按 8 项核验；并解释普通「画成素描」为什么必错（不该有透视和阴影）。

示例产物见 `demo/`。

## 目录

```text
skills/geo-lab-coach/
  SKILL.md                    主 skill：定位、三不原则、四入口、硬规则、输出模板
  references/
    routing.md                四个动作入口的路由表
    gaps/                     五个缺口包（按能力切，不按章节切）
      observation.md          观察—记录
      optics.md               光性判据
      taxonomy.md             分类检索
      drawing.md              制图表达
      reading.md              文献转述
    cards/                    模块索引（查表单元）
      specimen-checklist.md   手标本 10 项观察顺序
      thin-section-steps.md   薄片三段步序
      mineral-optics-key.md   常见造岩矿物镜下检索
      paleo-key.md            古生物门类检索与定向描述
      drawing-spec.md         素描图规范
      sketch-prompt-spec.md   照片转素描的生图提示词规范
  scripts/
    sketch_frame.py           生成描摹底框 SVG（纯标准库）
    sketch_check.py           素描规范检查，出检查表
    sketch_prompt.py          按图种拼「照片→素描」生图提示词（纯标准库）
创意方案.md                    方案文档：需求痛点/创意思路/预期功能/应用价值/安全风险
demo/                         示例输出（SVG 素描与对话记录）
```

## 边界与安全

- **不提供鉴定结论**：模型对矿物与化石的识别只给大致猜测，必须本人用实物核验。
- **不代写实验报告**：只给方法与骨架，观察记录与结论由学生自己填。
- **不生成未观测的图像细节**：素描骨架是空框与比例尺，内容靠本人描摹。
- 所有 AI 生成内容需标注说明，严禁伪造数据；不上传含师生个人信息的材料。

## 协议

MIT，见 [LICENSE](LICENSE)。
