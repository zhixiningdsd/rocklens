# 素描提示词规范（照片 → 地质素描）

> 来源：[地质素描常识汇总](https://www.sohu.com/a/793801912_463571)（轮廓线/阴影线两类线、透视法则的适用范围、露头作图八步、合理取舍与夸张）、[岩浆岩如何观察与描述](https://www.sohu.com/a/737206684_463571)（具特殊结构构造的手标本要绘素描图、薄片鉴定末项含绘图、目镜微尺换算式）、本 skill drawing-spec.md（线型/图签/比例尺）[判据表]。
> 配套脚本：scripts/sketch_prompt.py（按图种拼提示词）、scripts/sketch_check.py（出图后核验）。

## 0. 三十秒版

直接说"把这张照片画成地质素描"一定不对。提示词必须写清四件事：**图种、投影方式、线型规则、必须出现的要素**。少一样，模型就退回"写实铅笔速写"。

## 1. 为什么通用提示词会画错（三条根因）

1. **默认风格错**。模型默认画"美术素描"：明暗渐变、投影、纸纹、背景、签名。地质素描是单色线条图，线条只有两类——**轮廓线**（抓关键部位外形）与**结构线/阴影线**（表起伏与明暗，明处疏、暗处密，最暗可涂黑）。
2. **图种混用**。透视法则（近高远低、近大远小、近宽远窄、近清远蒙）只适用于**野外露头、剖面、地貌**。手标本、薄片、化石是**正投影平面图**：一加透视和阴影，比例就失真，画出来不能量、不能当证据。
3. **缺要素**。没有比例尺、图签、放大倍数、偏光条件、方位、花纹图例，图就只是一张画。地质图的说服力在标注，不在笔触。

## 2. 先选图种（四类规范互不通用）

| 图种 | 投影 | 线型 | 必须出现 | 禁止出现 |
|---|---|---|---|---|
| P1 手标本 specimen | 正投影，正视或约 15° 俯视 | 外轮廓粗（≈0.5mm）／晶面与颗粒边界中（0.3）／解理纹细（0.15）；相邻矿物只用花纹与线密度区分 | 比例尺（cm）与数字、标本号、图名、方位或"正视"标记、矿物缩写标注 | 透视、投影阴影、渐变、写实颜色、背景、纸纹 |
| P2 镜下薄片 section | 圆形视域，正投影 | 颗粒闭合轮廓按粒级分线粗；解理＝一组平行细线；双晶纹＝成对平行带；消光域留白 | 视域直径（mm）、放大倍数、偏光条件（单偏光/正交偏光/锥光）、矿物代号、比例尺 | 立体感、颗粒高光、真实干涉色照片风、渐变 |
| P3 化石 fossil | 正投影，指定定向视图（正视/侧视/背视/口视） | 生长线、放射肋、缝合线、壳饰、断面为连续线 | 比例尺、定向说明、图名（属种名不确定就留空） | 装饰性美化、透视变形、打光烘托 |
| P4 露头/剖面 outcrop | **允许透视** | 轮廓线（先近后远，近浓远清）＋阴影线（随面走、明疏暗密）；不同期次岩体或岩脉用地质图例**花纹**区分 | 方位箭头 N、比例尺（人/锤/米牌）、地层代号、花纹图例、图名与地点 | 平涂色块、剪影式构图、孤立标本感 |

P4 允许"合理取舍与适度夸张"：舍去杂草等干扰物、夸张节理组与交错层理、夸张整合/假整合面的微细特征；但**不能**改变接触关系、先后顺序与产状。

## 3. 出图后核验 8 条（与 scripts/sketch_check.py 一致）

1 比例尺画出并标了数字｜2 比例尺数值与实际视域/标本尺寸对得上｜3 有图签（图名+图号+标本号）｜4 薄片图有放大倍数或视域直径｜5 薄片图有偏光条件｜6 有图例且编号与图内标注一致｜7 至少有 3 条边界线/分区线｜8 有"AI 辅助生成，细节经本人核验"标注。

缺任何一条，这张图就不能交。

## 4. 五段式组装

[1 图种与任务] → [2 对象与结构] → [3 投影与线型规则] → [4 必须出现的要素] → [5 负向词]

中文写需求、**英文写提示词**（生图模型对英文的约束遵从更好），出图后用中文核验。直接用脚本拼：

    python scripts/sketch_prompt.py --kind specimen --sample 方铅矿 --scale-mm 20 --minerals "Gn,Sp" --title "图1 方铅矿手标本素描"

## 5. 模板骨架（脚本输出的即为此结构）

P1 手标本（EN）：Geological hand-specimen sketch, orthographic front view of a single {sample}, monochrome black-ink line drawing on plain white background, flat even lighting, no perspective; two line types only: continuous crisp outline for silhouette and crystal faces, fine parallel hatching inside each mineral domain so adjacent minerals differ by line density alone; line hierarchy outer boundary / grain and crystal-face edges / cleavage traces; require a scale bar with numeric label, a title block, an orientation mark, and leader lines to at least three labelled mineral domains; textbook geological drawing style, high contrast, clean geometry.

P2 薄片（EN）：Petrographic thin-section sketch, circular field of view of {field} mm diameter, {polarization} condition, monochrome black-line drawing, no colour and no relief shading; grains as closed outlines with line weight following grain size, cleavage as sets of straight parallel fine lines, twinning as paired parallel bands, extinct domains left blank; label mineral abbreviations with leader lines; require field boundary circle, diameter scale bar, magnification {mag}, polarization label, title block.

P3 化石（EN）：Fossil specimen sketch, {view} view, orthographic, monochrome ink line drawing; growth lines, radial ribs, suture lines, aperture and ornamentation kept as continuous lines; sections filled with hatching only where cut; require scale bar, orientation note, title block; no decorative shading.

P4 露头（EN）：Field outcrop sketch, perspective allowed (distant objects smaller, higher and paler; near objects larger and crisper), monochrome pencil line drawing; outline first, then shadow hatching that follows surface relief, dense in shade and sparse in light; irrelevant vegetation omitted, joint sets emphasised; different intrusive phases separated by standard geological hatch patterns; require north arrow, scale (hammer or figure), stratigraphic symbols, legend, title and locality.

## 6. 负向词库（分类贴，按需取）

- 风格：photorealistic, 3d render, digital painting, watercolour, oil painting, anime, concept art, sketchy scribbles, ink splatter, signature, watermark, decorative border
- 光影：gradient shading, soft shading, cast shadow, specular highlight, dramatic lighting, bokeh, vignette, hdr
- 构图：background scenery, extra objects, human hands, floating object, perspective distortion, vanishing point（P4 删掉后两项）
- 内容：虚构的双晶纹/解理/化石构造、未观测的矿物、添加的化石、错误文字
- 文字：中文错字、乱码、伪文字——**图中汉字一律出图后手写覆盖**

## 7. 参考图（图生图）参数

- 用原照片作参考图，重绘强度 **0.35–0.5**。低于 0.35 会把颜色和阴影带进来；高于 0.6 会改结构，比例尺就不可信了。
- 参考图先裁：去掉手指、桌面、反光，只留标本；薄片裁剪到视域圆边界。
- 一次只出一种图种，不要"顺便画个剖面"。

## 8. 退图 → 改哪句

| 症状 | 改哪一句 |
|---|---|
| 变成写实铅笔速写、有阴影 | 第 3 段加 "no perspective, no cast shadow, flat even lighting"，负向词加 cast shadow / gradient shading |
| 标本比例被拉歪 | 第 1 段写 "orthographic front view, whole specimen fully inside frame, no foreshortening" |
| 相邻矿物分不开 | 第 3 段写 "adjacent minerals separated by hatch pattern and line density only" |
| 没比例尺/图签 | 必须在正向词里逐项列出，模型不会自己想到 |
| 汉字是乱码 | 期望值降低：让模型留空位，汉字手写；或把图名改成英文缩写 |
| 薄片画成了彩色照片风 | 第 1 段写 "monochrome, no interference colours, no colour gradient"，负向词加 rainbow interference colours |

## 9. 出图之后三件事

1. 用 scripts/sketch_check.py 核 8 项（缺项就重出，别手工硬改）；
2. 手写补齐：图名、比例尺数字、方位、偏光条件、标本号——AI 写的汉字基本是错的；
3. 标注"AI 辅助生成骨架，细节经本人观测核验"。课程与赛事都要求 AI 生成内容标注，这一条不能省。

## 双轨适配（v2.2）

同一份提示词规范，两种宿主走两条路：

| 宿主能力 | 走法 | 交付 |
|---|---|---|
| **有生图模型**（TeleAgent 等） | 拼提示词 → 直接调用生图 → 出图后回 `sketch_check.py` 核验 | 生成图 + 核验表 |
| **无生图模型**（DSH、纯文本 Agent） | 只用本规范**拼提示词**，把完整提示词交给学生 | 可复制提示词 + 骨架 SVG + 描摹顺序 |

**降级话术（照说）**：「当前平台没有生图模型，我把它换成可复制的提示词，你粘到有生图能力的工具里就能出图；出图后回来我帮你按 8 项核验。」

两条路的**核验标准完全一样**（`sketch_check.py` 8+2 项），不许因为降级就放松。

