# Deckstitch · 页序

用纯文本编排演示文稿。每一页用单独一行 `---` 分隔，`#` 写封面，`##` 写正文标题。用 `???` 标记只给讲者看的备注。

```sh
python -m pip install .
python -m deckstitch outline examples/shore.md
python -m deckstitch render examples/shore.md --style 海岸 -o work/shore.pptx
python -m unittest discover -s tests
```

导出器会在新路径生成 16∶9 的 PPTX。文字、图形和条形图可以逐项编辑，演讲备注写在 PowerPoint 备注区。需要保留旧稿时，换一个文件名即可。

[阅读五页示例《潮汐来信》](examples/shore.md)
