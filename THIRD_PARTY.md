# 第三方组件

## Ref-to-PPTX

[forguse/ref-to-pptx-skill](https://github.com/forguse/ref-to-pptx-skill/tree/490a1557efe116d19f27e7ef620ee2bb8d954139) 由 forguse 发布。Deckstitch 在 [deckstitch/skills/ref-to-pptx](deckstitch/skills/ref-to-pptx/) 收录了该版本的完整源码与离线资源。原项目的 Git 目录树为 `945c5d13b4203d339dfcfbca317598b5808e88dc`。组件的脚本、工作流、提示词和资源保持原样。Deckstitch 的入口、编辑器和集成代码放在组件目录之外。

- Copyright (c) 2026 forguse · [原项目 MIT 许可全文](deckstitch/skills/ref-to-pptx/LICENSE)
- [科研模板与图件的出处、授权和修改说明](deckstitch/skills/ref-to-pptx/TEMPLATE-CREDITS.md)
- [字样、字体索引和许可说明](deckstitch/skills/ref-to-pptx/docs/font-sources.md)

单独分发组件时保留上述文件。字体预览、字体文件、图片、论文和标识的授权各有范围，使用时请分别核对。

## 完整流程的运行依赖

上游安装器按[依赖记录](deckstitch/skills/ref-to-pptx/references/dependency-lock.json)检测或下载 [PPT Master](https://github.com/hugohe3/ppt-master)，并运行其署名检查。PPT Master 由 Hugo He 发布，沿用所安装版本的许可证、署名和赞助说明。Python、Node、Playwright、浏览器和第三方库按各自的许可使用。完整流程的 PDF 读取器 PyMuPDF 提供 AGPL 和商业许可选项。

Deckstitch 源码包不含安装后的虚拟环境、浏览器、PPT Master 下载包或用户提供的字体与素材。
