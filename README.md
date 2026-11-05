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
        └─> 03_jev_labeled (Jev 决策模型语义清洗与多维打标)
              ├─> 04_gephi (共现网络、单品×痛点二部图、用户互动网络)
              ├─> 05_weka (评论流失风险与笔记互动量预测建模)
              └─> 06_tableau (多维聚合表与可视化图表)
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
│   ├── jev_labeler.py                       # Jev API (typesafe/jev-1.13) 批量评估脚本
│   ├── notes_jev_clean_labeled.csv          # 清洗后有效用户笔记及标签 (442 篇)
│   ├── notes_rejected_by_jev.csv            # 模型识别剔除的软广/水文/他牌笔记 (337 篇)
│   ├── comments_jev_clean_labeled.csv       # 清洗后有效消费者观点评论及标签 (2,096 条)
│   ├── comments_rejected_by_jev.csv         # 模型识别剔除与级联剔除评论 (2,913 条)
│   ├── jev_notes_cache.jsonl                # 笔记级 API 响应缓存
│   ├── jev_comments_cache.jsonl             # 评论级 API 响应缓存
│   ├── jev_notes_summary.json               # 笔记打标统计
│   └── jev_comments_summary.json            # 评论打标与痛点统计
│
├── 04_gephi/                                # 第三阶段：社会网络分析 (Gephi 0.10.1)
│   ├── build_gephi_networks.py              # 网络构建与图像渲染脚本
│   ├── net1_pain_semantic_cooccurrence.gexf # 痛点与概念共现网络
│   ├── net1_cooccurrence_nodes.csv          # 网络 1 节点表
│   ├── net1_cooccurrence_edges.csv          # 网络 1 边表
│   ├── net2_product_pain_bipartite.gexf     # 单品 × 痛点加权二部网络
│   ├── net2_bipartite_nodes.csv             # 网络 2 节点表
│   ├── net2_bipartite_edges.csv             # 网络 2 边表
│   ├── net3_user_interaction_backbone.gexf  # 用户互动有向网络骨干子图
│   ├── net3_interaction_nodes.csv           # 网络 3 全量节点表
│   ├── net3_interaction_edges.csv           # 网络 3 全量边表
│   ├── fig1_gephi_cooccurrence_network.png  # 网络 1 渲染图
│   ├── fig2_gephi_product_pain_bipartite.png# 网络 2 渲染图
│   └── gephi_analysis_summary.json          # 网络拓扑与中心性指标
│
├── 05_weka/                                 # 第三阶段选做：预测分析 (Weka 3.8.6)
│   ├── build_weka_models.py                 # ARFF 生成与交叉验证评估脚本
│   ├── comments_churn_risk_prediction.arff  # 评论负面流失风险数据集 (N=2,023)
│   ├── notes_virality_prediction.arff       # 笔记高互动预测数据集 (N=403)
│   ├── fig3a_weka_pain_feature_importance.png # 九大痛点预测贡献度排行图
│   ├── fig3b_weka_classifiers_comparison.png  # 四大分类器 10 折交叉验证对比图
│   └── weka_modeling_summary.json           # 10 折交叉验证指标与决策树规则
│
└── 06_tableau/                              # 第四阶段：多维数据可视化 (Tableau)
    ├── build_tableau_datasets.py            # 聚合表导出与图表脚本
    ├── 霸王茶姬可可系列_Tableau数据源.xlsx    # 汇总数据源工作簿 (6 个 Sheet)
    ├── tableau_pain_quadrant.csv            # 痛点提及率与差评率矩阵表
    ├── tableau_product_pain_heatmap.csv     # 单品 × 痛点发生率交叉表
    ├── tableau_daily_trend.csv              # 每日声量与正负面比例时间序列
    ├── tableau_notes_driver_posttype.csv    # 笔记驱动因素与体裁互动表
    ├── tableau_province_geo.csv             # 各省评论量与主要痛点分布表
    ├── fig4a_tableau_pain_priority_quadrant.png # 痛点四象限矩阵图
    ├── fig4b_tableau_product_pain_heatmap.png   # 单品 × 痛点发生率热力图
    ├── fig5a_tableau_driver_distribution.png    # 消费驱动因素分布图
    ├── fig5b_tableau_daily_trend.png            # 每日声量与口碑趋势图
    ├── fig5c_tableau_posttype_virality.png      # 内容体裁高互动率对比图
    ├── fig5d_tableau_province_geo.png           # Top 12 省份区域分布图
    └── tableau_insights_summary.json        # 统计摘要
```

## 数据清洗统计

### 1. 笔记样本筛选 (1,140 篇 $\rightarrow$ 442 篇)
- 原始去重笔记：1,140 篇
- 规则预清洗剔除：289 篇（上市前非相关旧帖 114 篇、跨账号重复模板文案 99 篇、非可可系列笔记 50 篇、代下单与出券交易帖 19 篇、无文字且无相关评论帖 7 篇）
- 单独归档品牌官方与门店账号笔记：72 篇
- Jev 模型语义过滤剔除：337 篇（营销软广与模板水文 141 篇、其他品牌可可饮品帖 100 篇、纯图片缺乏判断信息帖 65 篇、隐蔽优惠券与周边交易帖 31 篇）
- 最终保留普通用户有效笔记：442 篇

### 2. 评论样本筛选 (9,489 条 $\rightarrow$ 2,096 条)
- 原始有效评论行：9,489 条（不含 543 行无评论占位记录）
- 规则预清洗剔除：3,075 条（被剔除笔记的附属评论 2,431 条、无实质内容短评与拼单用语 344 条、纯表情或纯 `@` 评论 216 条、同用户重复刷屏 82 条、外部链接广告 2 条）
- 单独归档笔记作者回复：1,405 条（用于构建用户互动网络，不计入消费者口碑统计）
- Jev 模型语义过滤与级联剔除：2,913 条（软广及他牌笔记级联剔除 2,380 条、日常闲聊无评价语义 438 条、评论区拼单交易 72 条、上下文信息不足 12 条、仅讨论其他品牌 11 条）
- 最终保留消费者有效观点评论：2,096 条

## 主要统计结果

1. **消费驱动因素**：在 442 篇有效用户笔记中，口味驱动占 64.3%（284 篇），IP 周边驱动占 14.7%（65 篇），口味与 IP 双重驱动占 10.0%（44 篇），优惠活动驱动占 9.3%（41 篇），其他日常动机占 1.8%（8 篇）。
2. **痛点提及率（N=2,096 条有效评论，Jev Noul 概率 $\ge 0.50$）**：
   - 甜腻糊嘴：10.9%（228 条）
   - 肠胃不适（腹泻/反胃）：6.7%（140 条）
   - 苦涩怪味（如类似感冒灵/中药味）：6.6%（138 条）
   - 热量焦虑：4.8%（100 条）
   - 门店服务与核销问题：4.3%（91 条）
   - 价格偏贵：4.2%（89 条）
   - 周边断货：3.3%（69 条）
   - 味道寡淡：3.2%（68 条）
   - 咖啡因导致失眠心悸：2.0%（42 条）
3. **单品痛点分布差异**：
   - 云漫可可（N=397）：肠胃腹泻发生率较高（19.9%），其次为甜腻（15.4%）与失眠心悸（5.5%）。
   - 橙巧可可（N=296）：苦涩怪味发生率最高（21.6%），其次为味道寡淡（7.8%）。
   - 可可黑森林（N=283）：主要集中于甜腻（16.3%）、价格偏贵（14.5%）和热量顾虑（8.1%）。
   - 联名周边相关（N=197）：主要问题为周边断货（27.9%）与门店赠品发放/核销纠纷（11.7%）。

## 运行方式

在项目根目录下使用 `.venv` 虚拟环境运行各阶段脚本：

```bash
# 1. 规则预清洗
.venv/Scripts/python.exe 02_preclean/preclean.py

# 2. Jev 模型语义过滤与打标 (需先将 .env.example 复制为 .env 并填入 API_KEY)
.venv/Scripts/python.exe 03_jev_labeled/jev_labeler.py --stage both --workers 20

# 3. 生成 Gephi 网络文件与渲染图
.venv/Scripts/python.exe 04_gephi/build_gephi_networks.py

# 4. 生成 Weka ARFF 数据集与模型评估
.venv/Scripts/python.exe 05_weka/build_weka_models.py

# 5. 生成 Tableau 数据源与图表
.venv/Scripts/python.exe 06_tableau/build_tableau_datasets.py
```
