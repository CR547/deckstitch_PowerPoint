# Deckstitch · 页序

用纯文本编排演示文稿。每一页用单独一行 `---` 分隔，`#` 写封面，`##` 写正文标题。用 `???` 标记只给讲者看的备注。

```sh
python -m deckstitch outline examples/shore.md
python -m unittest discover -s tests
```

[阅读五页示例《潮汐来信》](examples/shore.md)
