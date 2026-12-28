---
name: deckstitch
description: Create editable PowerPoint presentations and offline HTML decks from a brief, Markdown or a visual reference. Use for Deckstitch projects, slide-by-slide design reviews, matching a supplied palette, or replacing specific text in a mandatory PPTX template.
---

# Deckstitch · 页序

先确认要交付的文件和可改动的范围。从用户提供的材料里分清内容来源、风格参考、必须保留的模板。只在缺少这些信息会实质改变结果时追问。将私有输入、文字清单和导出文件留在用户工作目录中。

在本 Skill 根目录执行以下命令。把示例中的输入输出参数换成实际文件的绝对路径。已有环境可用 `python -m deckstitch`，新环境运行 `python start.py --version` 会在本目录建立 Python 环境，首次需要联网安装依赖。不要把依赖或用户项目提交到 Skill 目录的版本库。

## 选择制作方式

- **沿用原件**。用户要求保留学校或公司模板时，用 `python start.py map original.pptx -o work/fields.runs.json` 提取文本段，按页码和原文定位，只改目标条目的 `replacement`。再执行 `python start.py fill original.pptx work/fields.runs.json -o work/revised.pptx`。保持模板原件不变。同一行可能有多段样式，按原有分段替换，别重复写入整行。检查原有备注、隐藏页面和批注是否适合交付。若要改的是母版、图表数据或图片，清楚指出此入口能处理的范围。
- **参考风格**。按用户选择的页码查看真实画面。执行 `python start.py inspect reference.pdf --page 2` 获取色样，PPTX 还可以读取显式指定的字体名。检查标题与正文比例、图文位置和留白，选择最接近的页型与页饰。取色只影响颜色。参考稿中的个案、数据和署名不应当自动成为新稿的事实依据。没有参考稿时，根据内容选择主题。
- **接续修改**。优先从用户交给你的 `.deck.json` 继续，保留其他页面的顺序、配图、备注和批注。变更内容的页面重置 `checked`，全稿改色后重新逐页检查。若收到的是手改过的 PPTX，以该文件为准。

## 编排和导出

1. 用听众需要了解的问题决定页面顺序。标题给出结论或清晰的提问。数字与引用回查原始材料，缺少依据的数字留空并明确说明。将较长的解释放进讲者备注。具体写法见[完整示例](deckstitch/examples/shore.md)和[输入格式](README.md#大纲格式)。
2. 在工作目录保存 UTF-8 大纲。每页只用一种主要结构。分隔行写 `---`，封面写 `# 标题`，正文写 `## 标题`，题签写 `@ 文字`，短列表写 `- 要点`，百分比写 `- 项目 | 35%`，引语写 `> 原文`，备注写 `??? 内容`。图片用 `![说明](images/figure.png)` 单独成行，文件放在大纲目录内。只用用户允许的素材。
3. 先运行 `python start.py outline work/talk.md` 核对页数。遇到放不下的文字先精简或拆页，保留证据与限定条件。选择海岸、蓝图、苔原、夜航之一。项目文件会默认沿用已保存的配色和字体。
4. 先导出 HTML 检查。需要 PPTX 时使用相同的参数重新导出，只改输出文件名。无参考稿时省略 `--reference` 和 `--page`。

```sh
python start.py render work/talk.md --style 蓝图 --reference reference.pdf --page 2 -o work/talk.html
python start.py render work/talk.md --style 蓝图 --reference reference.pdf --page 2 -o work/talk.pptx
```

## 交付前检查

逐页查看标题、图像比例、小字、百分比和分页。打开实际 PPTX 对照预览，检查替换字体、断行和可编辑性。模板替换后重点检查字数变长的文本框。没有 PowerPoint 或其他可用渲染器时，说明实际完成的检查范围。

PPTX 与大纲含演讲备注。HTML 不含演讲备注。项目文件还含批注和页面配图。按用户指定范围交付，对外分享前单独确认内部内容。修改时使用新文件名，避免覆盖上一版本。
