# 霸王茶姬可可系列大数据营销项目交付清单

## 一、核心交付物

| 序号 | 交付内容 | 文件路径 | 说明 |
| :---: | :--- | :--- | :--- |
| **1** | **分析报告** | [`deliverables/霸王茶姬可可系列大数据营销分析报告.docx`](霸王茶姬可可系列大数据营销分析报告.docx)<br>*(Markdown 版：[`deliverables/完整分析报告.md`](完整分析报告.md))* | 包含封面、目录索引、任务 1–4 完整分析过程、11 幅可视化图表、13 张数据表、C1–C7 营销方案，以及附录 A（三轮 OpenRouter LLM 对话交互记录）与附录 B（数据集字典）。 |
| **2** | **演示文稿** | [`deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx`](霸王茶姬可可系列大数据营销期中汇报.pptx)<br>*(交互网页版：[`output/bawang-cocoa-theme05/ppt/index.html`](../output/bawang-cocoa-theme05/ppt/index.html))*<br>*(演讲稿：[`deliverables/课堂展示演讲稿.md`](课堂展示演讲稿.md))* | 基于 `dashi-ppt` (`theme05` 色谱图表风) 构建的网页 PPT 与可编辑 PPTX 演示文档，配套课堂展示口播稿。 |
| **3** | **原始数据集** | [`01_raw/霸王茶姬可可系列_1000篇.csv`](../01_raw/霸王茶姬可可系列_1000篇.csv) | 10,032 行 × 21 列（UTF-8-SIG 编码），包含 1,140 篇去重笔记与 9,489 条实际评论；经两阶段清洗锁定 442 篇有效 UGC 笔记与 2,096 条观点评论。 |

## 二、支撑数据与脚本索引

- **数据采集与两阶段清洗**：[`01_raw/`](../01_raw/)、[`02_preclean/`](../02_preclean/)、[`03_jev_labeled/`](../03_jev_labeled/)
- **社会网络与预测建模**：[`04_gephi/`](../04_gephi/)、[`05_weka/`](../05_weka/)
- **多维商业可视化**：[`05_tableau/`](../05_tableau/)、[`supplement_2026-11-12/`](../supplement_2026-11-12/)
- **AI 内容生成与交互日志**：[`06_llm_marketing/AI对话交互记录.md`](../06_llm_marketing/AI对话交互记录.md)、[`06_llm_marketing/营销内容定稿方案.md`](../06_llm_marketing/营销内容定稿方案.md)、[`06_llm_marketing/llm_dialogue_log.json`](../06_llm_marketing/llm_dialogue_log.json)
