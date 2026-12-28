<p align="center">
  <img src="deckstitch/web/mark.svg" width="58" alt="">
</p>

<h1 align="center">Deckstitch · 页序</h1>

<p align="center">从一页参考稿取色，写一份大纲，交付可编辑的 PowerPoint 和离线放映网页。</p>
<p align="center"><a href="#开始使用">开始使用</a> · <a href="deckstitch/examples/shore.md">五页示例</a> · <a href="#保留原有模板">模板填字</a> · <a href="SKILL.md">Agent Skill</a></p>

![页序编辑器，左边是可拖动的页序，中间为《潮汐来信》封面，右侧为上传参考稿与主题设置](docs/studio.png)

## 开始使用

需要 **Python 3.10 或更新版本**。下载仓库并解压，Windows 双击 [Deckstitch.cmd](Deckstitch.cmd)，macOS 和 Linux 在项目目录运行 `python3 start.py`。首次启动会在项目里建立 `.venv` 并联网安装依赖。之后可以断网运行，无需模型密钥。

1. 在《潮汐来信》示例里双击预览，改掉封面标题。也可以从「文件」打开 Markdown 大纲。
2. 将截图、PDF 或 PPTX 拖到「设计 → 参考稿取色」。多页文件可选择需要的页码。检查颜色后，选择山海、折纸或留白。
3. 拖动左侧缩略图调整顺序。在「批注」逐页记录要改的地方，勾选已核对的页。修改正文会重新打开该页，改动全稿设计会重置所有页面的核对状态。
4. 按 `Ctrl+S` 或 `⌘S` 保存项目。右上角的「导出」提供 PPTX、HTML 和批注清单。

编辑器只监听本机的 `127.0.0.1`，关闭启动终端或按 `Ctrl+C` 即可结束服务。浏览器暂存只适合刷新恢复。关闭标签页前请保存项目，含大图的项目可能超出暂存容量。

### 哪份文件发给谁

| 文件 | 用途 | 包含的内容 |
| --- | --- | --- |
| `.html` | 给观众放映 | 页面和配图，方向键翻页，`G` 切换总览，也能打印 |
| `.pptx` | 给演讲者继续修改 | 原生文本框、形状、可换图片和讲者备注 |
| `.deck.json` | 留给下一轮编辑 | 全部页面、配色、使用中的配图、备注、批注和核对进度 |
| `.md` 大纲 | 协作改稿 | 文字、图片路径与备注，图片文件另存 |
| `-review.md` | 内部校对 | 每页标题、勾选状态和批注 |

参考稿只用于提取颜色和可识别的字体名。要把图片放进成稿，在「内容」中单独添加配图。字体由本机提供，文件不内嵌字体。换台电脑放映前请核对中文换行与字体替换。

## 大纲格式

[《潮汐来信》](deckstitch/examples/shore.md) 展示了封面、正文、列表、条形图和引语五种页型。每页写一个标题，用单独一行 `---` 换页。以下内容可直接保存为 UTF-8 的 `talk.md`。

```md
# 潮汐来信
@ COASTAL FIELD NOTES
一场写给海岸的夏日展览
??? 让观众想起最近一次听见海浪的地方。

---

## 把一半时间留给声音
预计停留 40 分钟，以下为策展方案中的建议占比。
- 听潮室 | 50%
- 地图墙 | 30%
- 寄信台 | 20%

---

## 离开展厅之前
> 如果只能带走一种海边的声音，你会带走什么？
把答案写在明信片背面。
```

- `# ` 写封面标题，`## ` 写正文标题，`@ ` 写题签，`??? ` 写讲者备注。段落可以分行。
- `- 要点` 生成普通列表。所有条目都以 `| 35%` 这样的百分比结尾时生成条形图。每页最多 6 项，取值在 0% 至 100% 之间。条形图由可编辑的矩形和文本框组成，修改数据后重新生成即可同步条长。
- `> ` 写引语。封面和普通文字页可以单独加一行 `![图片说明](images/shore.jpg)`。每页支持一张静态图片，等比缩放。命令行会在大纲所在目录及其子目录中读取图片，浏览器导入大纲后请再手动选择本地图片。
- 新稿使用 16∶9 画布，每份大纲最多 100 页。排版无法容纳内容时，会标出页码。优先精简文字、拆页，或把补充信息放到备注。

## 从命令行生成

以下命令在项目根目录执行。macOS 或 Linux 可将 `python` 换为 `python3`。导出时使用新文件名，现有文件不会被覆盖。

```sh
python start.py outline deckstitch/examples/shore.md
python start.py render deckstitch/examples/shore.md --style 海岸 -o work/shore.html
python start.py render deckstitch/examples/shore.md --style 海岸 -o work/shore.pptx
```

想沿用参考稿第 3 页的配色，可以先检查取色结果，再指定同一页生成演示文稿。图形样式来自 `--style`，可选海岸、蓝图、苔原或夜航。省略主题时，Markdown 使用蓝图，项目文件沿用保存的主题。

```sh
python start.py inspect reference.pdf --page 3
python start.py render talk.md --reference reference.pdf --page 3 --style 苔原 -o work/talk.pptx
python start.py render talk.deck.json -o work/revised.html
```

支持未加密的 PPTX、PDF、PNG、JPEG 和 WebP 参考稿，文件不超过 32 MiB。PDF 和图片按像素取样，PPTX 综合页面颜色、主题色与部分图片，并列出可读取的显式字体。字体需自行确认可用。自动取色不会复刻原稿构图，遇到复杂渐变或透明叠层时可以改用页面截图。

### 保留原有模板

学校或单位要求沿用母版时，用命令行读取已有 PPTX 的文字清单。

```sh
python start.py map template.pptx -o work/fields.runs.json
```

打开清单，按页码与原文找到目标行，只改 `replacement`。同一段落里不同格式的字会拆成多条记录。保存清单，再生成副本。

```sh
python start.py fill template.pptx work/fields.runs.json -o work/filled.pptx
```

此入口处理幻灯片正文文本段和表格单元格。模板指纹或原文不匹配时会停止。它不重排长文本，也不改图表数据、母版、动态字段或图片。原件里的历史备注、隐藏页和其他附带内容会保留，分享前请检查副本。

## 作为 Agent Skill 使用

把完整仓库放进支持 Agent Skills 的客户端可读取的技能目录，文件夹命名为 `deckstitch`。入口是 [SKILL.md](SKILL.md)。由智能体负责理解材料、选取参考页和组织文案，页序负责本地排版和导出。

> 用 $deckstitch 把讲稿整理为 5 页，参考 PDF 第 2 页的配色。先给我看预览，确认后导出可编辑的 PPTX，详细说明放进讲者备注。

## 开发与验证

在独立 Python 环境中安装测试依赖后运行下列命令。最后两条用于浏览器回归测试，已有 Edge 时可跳过 Chromium 安装，改用 `python tests/browser_check.py --channel msedge`。

```sh
python -m pip install -e ".[test]"
python -m unittest discover -s tests
python -m ruff check deckstitch tests start.py
python -m playwright install chromium
python tests/browser_check.py
```

[排版](deckstitch/layout.py)生成一组文字、几何形状和配图。[网页预览](deckstitch/preview.py)与 [PPTX 导出](deckstitch/powerpoint.py)共用这组对象。参考稿解析、模板填字与浏览器编辑器分别见 [reference.py](deckstitch/reference.py)、[template.py](deckstitch/template.py) 和 [studio.py](deckstitch/studio.py)。
