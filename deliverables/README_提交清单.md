# 《大数据营销》期中作业交付物清单与复现指南（2026-11-15）

对照《大数据营销》课程期中作业要求（**1. 完整的分析报告；2. PPT 演示文档；3. 原始数据集**），本目录（`deliverables/`）及仓库各模块已完整打包全部定稿产物，并通过 14 项自动化完整性断言校验。

---

## 一、智慧树平台个人提交三件套（核心交付物）

| 提交序号 | 作业要求提交项 | 对应文件路径 | 规格与内容亮点 |
| :---: | :--- | :--- | :--- |
| **1** | **完整的分析报告**<br>*(含封面、目录、全流程分析、可视化图表、AI 日志)* | [`deliverables/霸王茶姬可可系列大数据营销分析报告.docx`](霸王茶姬可可系列大数据营销分析报告.docx)<br>*(镜像版：[`deliverables/完整分析报告.md`](完整分析报告.md))* | **Word 定稿版**：含深可可主题封面、动态 TOC 目录与图表总索引、任务 1–4 全过程、嵌入 **11 幅高清图表**与 **13 张结构化数据表**、C1–C7 营销方案卡片，以及**附录 A 完整三轮 OpenRouter LLM 对话交互记录**与**附录 B 数据集字典**。 |
| **2** | **PPT 演示文档**<br>*(课堂汇报展示)* | [`deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx`](霸王茶姬可可系列大数据营销期中汇报.pptx)<br>*(口播稿：[`deliverables/课堂展示演讲稿.md`](课堂展示演讲稿.md))* | **14 页 16:9 宽屏咨询级 PPTX**：无默认阴影扁平化设计，包含核心结论横幅、KPI 指标卡、Gephi/Weka/Tableau/补充图表、C1–C7 方案矩阵、AI 溯源表及每页完整演讲者备注（Speaker Notes）。 |
| **3** | **原始数据集**<br>*(不少于 500 条有效数据)* | [`01_raw/霸王茶姬可可系列_1000篇.csv`](../01_raw/霸王茶姬可可系列_1000篇.csv) | **10,032 行 × 21 列**（UTF-8-SIG 编码）：含 **1,140 篇去重笔记**与 **9,489 条实际评论**；经两阶段清洗后锁定 **442 篇有效 UGC 笔记**与 **2,096 条消费者观点评论**（远超 500 条要求）。 |

---

## 二、分任务支撑产物与代码索引

- **任务 1 · 数据采集与两阶段治理**：
  - 采集脚本与原始数据：[`01_raw/search_crawler.py`](../01_raw/search_crawler.py)、[`01_raw/霸王茶姬可可系列_1000篇.csv`](../01_raw/霸王茶姬可可系列_1000篇.csv)
  - 阶段一规则预清洗：[`02_preclean/preclean.py`](../02_preclean/preclean.py)、[`02_preclean/preclean_report.json`](../02_preclean/preclean_report.json)
  - 阶段二 Jev 语义精洗与打标：[`03_jev_labeled/jev_labeler.py`](../03_jev_labeled/jev_labeler.py)、[`03_jev_labeled/notes_labeled.csv`](../03_jev_labeled/notes_labeled.csv)、[`03_jev_labeled/comments_labeled.csv`](../03_jev_labeled/comments_labeled.csv)
- **任务 2 · Gephi 0.10.1 社会网络分析与 Weka 探索性预测**：
  - Gephi 网络工程与导出图：[`04_gephi/痛点网络.gephi`](../04_gephi/痛点网络.gephi)、[`04_gephi/痛点网络图.png`](../04_gephi/痛点网络图.png)、[`04_gephi/互动网络图.png`](../04_gephi/互动网络图.png)、[`04_gephi/gephi_ui_results.json`](../04_gephi/gephi_ui_results.json)、[`04_gephi/sensitivity_stability.csv`](../04_gephi/sensitivity_stability.csv)
  - Weka 探索性预测模型：[`05_weka/cocoa_comments_model.arff`](../05_weka/cocoa_comments_model.arff)、[`05_weka/predictive_results.json`](../05_weka/predictive_results.json)、[`05_weka/weka_feature_importance.png`](../05_weka/weka_feature_importance.png)
- **任务 3 · Tableau 多维商业可视化与补充探索**：
  - Tableau 打包工作簿与核心视图：[`05_tableau/tableau.twbx`](../05_tableau/tableau.twbx)、[`05_tableau/01三饮品九痛点提及率.png`](../05_tableau/01三饮品九痛点提及率.png)、[`05_tableau/02动机与意愿分布.png`](../05_tableau/02动机与意愿分布.png)、[`05_tableau/03痛点提及率与意愿落差行动矩阵.png`](../05_tableau/03痛点提及率与意愿落差行动矩阵.png)
  - 补充五维诊断图：[`supplement_2026-11-12/figS1_pain_mention.png`](../supplement_2026-11-12/figS1_pain_mention.png) ~ [`figS5_keyword_resonance.png`](../supplement_2026-11-12/figS5_keyword_resonance.png)
- **任务 4 · AI 驱动精准营销内容生成与完整交互日志**：
  - OpenRouter 三轮对话脚本：[`06_llm_marketing/run_marketing_llm.py`](../06_llm_marketing/run_marketing_llm.py)
  - 完整对话日志与定稿方案：[`06_llm_marketing/AI对话交互记录.md`](../06_llm_marketing/AI对话交互记录.md)、[`06_llm_marketing/营销内容定稿方案.md`](../06_llm_marketing/营销内容定稿方案.md)、[`06_llm_marketing/llm_dialogue_log.json`](../06_llm_marketing/llm_dialogue_log.json)

---

## 三、一键复现与自动化测试命令

```powershell
# 1. 运行 14 项数据完整性与图算法一致性单元测试
.\.venv\Scripts\python.exe -I scripts/test_analysis.py -v

# 2. 重新生成 Weka 预测模型与行动优先级矩阵图
.\.venv\Scripts\python.exe -I scripts/build_weka_and_priority.py

# 3. 重新编译 Word 完整报告 (.docx)、Markdown 全文镜像 (.md) 与 14 页汇报 PPT (.pptx)
.\.venv\Scripts\python.exe -I scripts/build_report.py
.\.venv\Scripts\python.exe -I scripts/build_final_ppt.py
```
