# 霸王茶姬可可系列 × Monchhichi 联名小红书数据分析

《大数据营销》课程期中作业仓库。研究对象为霸王茶姬 2026 年 10 月推出的“可可系列”（云漫可可、橙巧可可、可可黑森林）与 Monchhichi（萌趣趣）联名活动。

## 研究问题

1. 消费者购买该系列的核心驱动力是饮品口味本身，还是 Monchhichi 联名周边？
2. 消费者反馈的主要痛点有哪些？三款单品的痛点分布是否存在差异？
3. 基于数据结论，品牌在配方改良、门店执行和内容投放上应如何调整？

## 处理流程

```text
01_raw (数据采集: DrissionPage)
  └─> 02_preclean (规则预清洗: 去重、时间窗与非目标品类剔除)
        └─> 03_jev_labeled (Jev 决策模型语义清洗与 28 项打标)
              ├─> 04_gephi (痛点共现网络与用户互动网络)
              ├─> 05_tableau (多维分析数据源、Tableau 工作簿与行动矩阵)
              └─> 05_weka (ARFF 建模数据与探索性逻辑回归预测)
                    └─> 06_llm_marketing (受证据约束的三轮营销内容生成与合规审校)
                          └─> deliverables (分析报告、34 页汇报 PPT 与演讲稿)
```

## 目录结构

```text
├── .gitignore
├── .env.example                             # 环境变量配置示例
├── requirements.txt
├── README.md
│
├── 01_raw/                                  # 爬虫脚本与原始数据
│   ├── login.py                             # 小红书扫码登录与 Cookie 导出
│   ├── search_crawler.py                    # 关键词搜索与评论层级采集脚本
│   ├── 霸王茶姬可可系列_1000篇.csv            # 原始数据集 (10,032 行 / 1,140 篇笔记)
│   └── 霸王茶姬可可系列_1000篇.meta.json       # 采集参数与运行统计记录
│
├── 02_preclean/                             # 第一阶段：规则预清洗
│   ├── preclean.py                          # 规则清洗与分表脚本
│   ├── notes_consumer_precleaned.csv        # 预筛后的用户笔记 (779 篇)
│   ├── notes_official_accounts.csv          # 官方蓝V与门店账号笔记 (72 篇)
│   ├── notes_rejected_rules.csv             # 规则剔除笔记及原因记录 (289 篇)
│   ├── comments_consumer_precleaned.csv     # 预筛后的消费者评论 (5,009 条)
│   ├── comments_author_replies.csv          # 笔记作者回复记录 (1,405 条)
│   ├── comments_rejected_rules.csv          # 规则剔除评论及原因记录 (3,075 条)
│   └── preclean_summary.json                # 规则清洗统计
│
├── 03_jev_labeled/                          # 第二阶段：Jev 语义过滤与打标
│   ├── jev_labeler.py                       # Jev API 批量评估打标脚本
│   ├── notes_jev_clean_labeled.csv          # 清洗后有效用户笔记及标签 (442 篇)
│   ├── notes_rejected_by_jev.csv            # 剔除的软广/水文/他牌笔记 (337 篇)
│   ├── comments_jev_clean_labeled.csv       # 清洗后有效消费者观点评论及标签 (2,096 条)
│   ├── comments_rejected_by_jev.csv         # 剔除与级联剔除评论 (2,913 条)
│   ├── jev_notes_cache.jsonl                # 笔记级 API 响应缓存
│   ├── jev_comments_cache.jsonl             # 评论级 API 响应缓存
│   ├── jev_notes_summary.json               # 笔记打标统计
│   └── jev_comments_summary.json            # 评论打标与痛点统计
│
├── 04_gephi/                                # 任务2：社会网络分析产物
│   ├── pain_nodes.csv / pain_edges.csv      # 9大痛点共现节点表与无向加权边表
│   ├── pain_network.gexf                    # 痛点共现网络图文件 (9 节点 / 26 条边)
│   ├── interaction_nodes.csv / _edges.csv   # 评论人->作者互动网络表 (1,891 节点 / 1,786 条边)
│   ├── interaction_network.gexf             # 互动网络图文件
│   ├── pain_network.gephi                   # Gephi 原生工程文件
│   ├── 痛点网络图.png / 互动网络图.png       # Gephi 导出的高清网络图
│   ├── network_statistics.json              # 网络指标统计 (加权度、密度、中心性等)
│   └── sensitivity_stability.csv            # 阈值 (0.4/0.5/0.6) 与高把握度子集敏感性分析表
│
├── 05_tableau/                              # 任务3：Tableau 可视化数据源与工作簿
│   ├── cocoa_comments_dashboard.twbx        # Tableau 打包工作簿 (含热图与分布图两张工作表)
│   ├── 01三饮品九痛点提及率.png             # 单品×痛点提及率热图截图
│   ├── 02动机与意愿分布.png                 # 动机×单品尝试/复购意愿分布图截图
│   ├── comments_pain_long.csv               # 痛点分析长表 (2,096 评论 × 9 痛点 = 18,864 行)
│   ├── comments_analysis.csv                # 评论级分析主表 (2,096 行，含连续意愿与情感)
│   ├── notes_analysis.csv                   # 笔记级分析主表 (442 行)
│   ├── product_pain_summary.csv             # 单品痛点聚合汇总表
│   ├── motivation_product_summary.csv       # 动机与单品意愿聚合表
│   ├── data_dictionary.csv                  # 字段数据字典
│   ├── 03痛点提及率与意愿落差行动矩阵.png   # 痛点广度 × 意愿损伤深度行动优先级矩阵
│   └── data_sources.twbx                    # 仅含提取的基础数据源包
│
├── 05_weka/                                 # 任务2选做：Weka ARFF 与探索性预测分析
│   ├── cocoa_comments_model.arff            # 标准 Weka 建模数据集
│   ├── predictive_results.json              # 5折交叉验证逻辑回归与决策树结果
│   └── weka_feature_importance.png          # 痛点预测优势比与低意愿占比对照图
│
├── 06_llm_marketing/                        # 任务4：AI 驱动营销内容与 LLM 交互日志
│   ├── run_marketing_llm.py                 # OpenRouter 三轮校准生成与审校脚本
│   ├── llm_dialogue_log.json                # 原始 API 多轮对话结构化日志
│   ├── AI对话交互记录.md                    # AI 工具使用说明与三轮完整对话记录
│   └── 营销内容定稿方案.md                  # C1–C7 最终营销交付件与主张溯源表
│
├── deliverables/                            # 课程最终提交三件套与演讲稿
│   ├── 霸王茶姬可可系列大数据营销分析报告.docx # 完整分析报告（含封面、目录、图表、AI日志）
│   ├── 霸王茶姬可可系列大数据营销期中汇报.pptx # 34 页定稿演示文档（含清洗流程图、上下文设计、28项标签字典）
│   ├── 课堂展示演讲稿.md                    # 5–6 分钟课堂限时展示口播稿
│   ├── 完整分析报告.md                      # 报告全文镜像
│   └── README_提交清单.md                   # 智慧树三件套提交指引
│
└── scripts/                                 # 核心分析与构建脚本
    ├── analysis_common.py                   # 基础分析库 (实体映射、Jaccard计算、图构网等工具函数)
    ├── build_analysis.py                    # 数据分析与网络构建主脚本 (生成 04 与 05 数据)
    ├── build_tableau_workbook.py            # Tableau 工作簿自动组装脚本
    ├── build_weka_and_priority.py           # Weka ARFF 导出、预测建模与矩阵绘图脚本
    └── test_analysis.py                     # 自动化验证与一致性测试脚本 (14项断言)
```

## 数据清洗统计

### 1. 笔记样本筛选 (1,140 篇 $\rightarrow$ 442 篇)
- 原始去重笔记：1,140 篇
- 规则预清洗剔除：289 篇（上市前非相关旧帖 114 篇、跨账号重复模板文案 99 篇、非可可系列笔记 50 篇、代下单与出券交易帖 19 篇、无文字且无相关评论帖 7 篇）
- 单独归档品牌官方与门店账号笔记：72 篇
- Jev 模型语义过滤剔除：337 篇（营销软广与模板水文 141 篇、其他品牌可可饮品帖 100 篇、纯图片缺乏判断信息帖 65 篇、隐蔽优惠券与周边交易帖 31 篇）
- 最终保留普通用户有效笔记：442 篇（高把握度样本 351 篇）

### 2. 评论样本筛选 (9,489 条 $\rightarrow$ 2,096 条)
- 原始有效评论行：9,489 条（不含 543 行无评论占位记录）
- 规则预清洗剔除：3,075 条（被剔除笔记的附属评论 2,431 条、无实质内容短评与拼单用语 344 条、纯表情或纯 `@` 评论 216 条、同用户重复刷屏 82 条、外部链接广告 2 条）
- 单独归档笔记作者回复：1,405 条（用于构建用户互动网络，不计入消费者口碑统计）
- Jev 模型语义过滤与级联剔除：2,913 条（软广及他牌笔记级联剔除 2,380 条、日常闲聊无评价语义 438 条、评论区拼单交易 72 条、上下文信息不足 12 条、仅讨论其他品牌 11 条）
- 最终保留消费者有效观点评论：2,096 条（高把握度样本 1,739 条）

## 主要统计结果


1. **消费驱动因素**：在 442 篇有效用户笔记中，口味驱动占 64.3%（284 篇），IP 周边驱动占 14.7%（65 篇），口味与 IP 双重驱动占 10.0%（44 篇），优惠活动驱动占 9.3%（41 篇），其他日常动机占 1.8%（8 篇）。
2. **痛点提及率（N=2,096 条有效评论，Jev Noul 概率 $\ge 0.50$）**：
   - 甜腻糊嘴：10.9%（228 条）
   - 肠胃不适（腹泻/反胃）：6.7%（140 条）
   - 苦涩怪味（如类似感冒灵/中药味）：6.6%（138 条）
   - 热量焦虑：4.8%（100 条）
   - 门店服务与核销问题：4.3%（91 条）
   - 价格偏贵：4.2%（89 条）
   - 周边获取/规则问题（含缺货、赠品发放、盲盒重复及套餐规则）：3.3%（69 条）
   - 味道寡淡：3.2%（68 条）
   - 失眠心悸等顾虑/体验提及：2.0%（42 条）；不能据此推断咖啡因的因果作用
3. **单品痛点分布差异**：
   - **云漫可可（N=384）**：该单品样本中肠胃不适的模型识别提及率最高（20.8%，80 条），其次为甜腻糊嘴（16.7%，64 条）与苦涩怪味（7.8%，30 条）。这不是消费者腹泻发生率。
   - **橙巧可可（N=283）**：该单品样本中苦涩怪味的模型识别提及率最高（23.7%，67 条），其次为味道寡淡（7.4%，21 条）与甜腻（5.7%，16 条）。
   - **可可黑森林（N=284）**：主要集中于甜腻糊嘴（15.1%，43 条）、价格偏贵不值（13.7%，39 条）、热量发胖焦虑（8.5%，24 条）与肠胃不适（7.0%，20 条）。
   - **联名周边相关（N=235）**：主要问题为周边断货秒空（25.5%，60 条）与门店赠品发放/核销纠纷（9.8%，23 条）。

## 运行方式

### 1. 环境准备与依赖安装

```bash
# 1. 创建虚拟环境
uv v

# 2. 激活虚拟环境
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

# 3. 安装全部依赖
uv pip install -r requirements.txt

# 4. 配置环境变量 (将 .env.example 复制为 .env 并填入 OpenRouter API_KEY)
cp .env.example .env
```

### 2. 执行数据预清洗与智能打标

```bash
# 阶段一：规则预清洗 
python 02_preclean/preclean.py

# 阶段二：Jev 决策模型语义过滤与打标 (支持 --stage notes / comments / both)
python 03_jev_labeled/jev_labeler.py --stage both --workers 20
```

### 3. 执行任务 2–4 分析构建与营销内容生成

```bash
# 运行数据分析与网络构建，输出 04_gephi 和 05_tableau 所需的图文件与数据表
python -I scripts/build_analysis.py

# 导出 Weka ARFF、5 折交叉验证逻辑回归预测结果与行动优先级矩阵图 (05_weka 与 05_tableau)
python -I scripts/build_weka_and_priority.py

# 组装 Tableau 工作簿 (包含痛点热图与意愿分布两张工作表)
python -I scripts/build_tableau_workbook.py --native-package 05_tableau/data_sources.twbx

# 基于前三阶段核实数据调用大模型生成 C1–C7 营销内容与三轮合规日志 (需配置 .env)
python -I 06_llm_marketing/run_marketing_llm.py

# 运行自动化一致性验证测试 (包含 14 项完整性与算法断言)
python -I scripts/test_analysis.py -v
```

## 成果与交付文件指引

1. **智慧树平台提交三件套**：
   - 完整分析报告：`deliverables/霸王茶姬可可系列大数据营销分析报告.docx`（含封面、目录、全部分析过程、图表、AI 日志与数据集说明）
   - PPT 演示文档：`deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx`（34 页宽屏定稿版，含两阶段清洗流程图、上下文拼接设计与 28 项标签字典，本地课堂展示附 `deliverables/课堂展示演讲稿.md`）
   - 原始数据集：`01_raw/霸王茶姬可可系列_1000篇.csv`（10,032 行 / 21 字段）
2. **任务 2（社会网络分析与探索预测）**：
   - 痛点共现网络图：`04_gephi/痛点网络图.png`（9 节点 / 26 条加权边）
   - 用户互动网络图：`04_gephi/互动网络图.png`（1,891 节点 / 1,786 条有向边）
   - Gephi 工程源文件：`04_gephi/pain_network.gephi`
   - 网络关系指标与敏感性统计：`04_gephi/network_statistics.json`、`04_gephi/sensitivity_stability.csv`
   - 选做探索性预测：`05_weka/cocoa_comments_model.arff`、`05_weka/weka_feature_importance.png`
3. **任务 3（Tableau 多维可视化）**：
   - Tableau 打包工作簿：`05_tableau/cocoa_comments_dashboard.twbx`
   - 核心图表截图：`05_tableau/01三饮品九痛点提及率.png`、`05_tableau/02动机与意愿分布.png`、`05_tableau/03痛点提及率与意愿落差行动矩阵.png`
   - 宽表与长表数据：`05_tableau/comments_analysis.csv`、`05_tableau/comments_pain_long.csv`
4. **任务 4（AI 驱动营销内容与对话日志）**：
   - 三轮完整对话日志：`06_llm_marketing/AI对话交互记录.md`、`06_llm_marketing/llm_dialogue_log.json`
   - 营销内容定稿方案：`06_llm_marketing/营销内容定稿方案.md`



