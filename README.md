# Deckstitch · 页序

用纯文本编排演示文稿。每一页用单独一行 `---` 分隔，`#` 写封面，`##` 写正文标题。用 `???` 标记只给讲者看的备注。

Windows 可以双击 `Deckstitch.cmd`。其他系统可运行 `python3 start.py`。首次使用需联网安装依赖。已有 Python 环境也可以执行下面的命令。

```sh
python -m pip install .
python -m deckstitch
```

打开本地编辑器后，可以拖入参考文件取色，调整页面顺序，写批注或导出。用「文件 → 保存项目」保留可继续编辑的 `.deck.json` 文件。

也可以直接从命令行制作幻灯片。

```sh
python -m deckstitch outline deckstitch/examples/shore.md
python -m deckstitch render deckstitch/examples/shore.md --style 海岸 -o work/shore.pptx
python -m unittest discover -s tests
```

导出器会在新路径生成 16∶9 的 PPTX。文字、图形和条形图可以逐项编辑，演讲备注写在 PowerPoint 备注区。需要保留旧稿时，换一个文件名即可。

## 大纲格式

`@ ` 写题签，`- ` 写要点，`- 名称 | 35%` 写百分比，`> ` 写引语。图片单独写成一行 `![说明](图.png)`，与大纲放在同一目录。

[阅读五页示例《潮汐来信》](deckstitch/examples/shore.md)
