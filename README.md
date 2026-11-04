# 霸王茶姬可可系列 × Monchhichi 小红书营销大数据分析项目

本项目为《大数据营销》期中作业研究项目，针对**霸王茶姬 2026 年秋冬新品「可可系列」（云漫可可、橙巧可可、可可黑森林）× Monchhichi（萌趣趣）IP 联名活动**，开展全流程的大数据营销分析与洞察挖掘。

---

## 核心营销问题

> **消费者是冲着「可可饮品本身」还是冲着「Monchhichi IP 周边」买单？**  
> 核心消费痛点（甜腻、失眠、苦涩、周边断货、门店服务）有哪些？品牌在下一阶段的产品迭代、渠道运营与内容投放上应如何优化？

---

## 项目架构与技术栈

```
数据采集 (DrissionPage)
       │
       ▼
两阶段数据清洗 (规则预清洗 preclean.py + Jev System One 决策模型语义精洗 jev_labeler.py)
       │
       ▼
多维业务打标 (Jev typed decisions: Choice / Score / Noul)
       │
 ┌─────┴──────────────────┬──────────────────┐
 │                        │                  │
 ▼                        ▼                  ▼
社会网络分析 (Gephi)    预测建模 (Weka)    多维可视化 (Tableau)
(痛点共现/二部网络)     (高互动爆款预测)   (象限图/热力图/仪表盘)
 └─────┬──────────────────┴──────────────────┘
       │
       ▼
AI 驱动营销内容生成 (LLM 针对性文案/脚本/危机公关话术)
```

---

## 仓库目录结构

```text
├── .gitignore                         # Git 忽略配置（保护密钥、会话与临时文件）
├── requirements.txt                   # 项目依赖环境
├── README.md                          # 项目完整说明文档
├── login.py                           # 基于 DrissionPage 的小红书扫码登录与会话导出工具
├── search_crawler.py                  # 小红书高并发/原子写入/防风控数据采集脚本
├── preclean.py                        # 规则预清洗与数据分流归档管道
├── jev_labeler.py                     # Jev System One 模型语义精洗与多维打标脚本
├── build_gephi_networks.py            # Gephi 社会网络构建与高分辨率渲染脚本
├── build_weka_models.py               # Weka 3.8.6 预测数据集生成与评估脚本
├── build_tableau_datasets.py          # Tableau 宽表与多维可视化看板生成脚本
├── 霸王茶姬可可系列_1000篇.csv         # 原始全量爬取数据集（10,032 行 / 1,140 篇独立笔记）
├── 霸王茶姬可可系列_1000篇.meta.json    # 原始抓取元数据（关键词、筛选条件、耗时统计）
│
├── 02_preclean/                       # 第一阶段规则预清洗归档数据集
│   ├── notes_consumer_precleaned.csv  # 真实消费者/KOC有效候选笔记 (779 篇)
│   ├── notes_official_accounts.csv    # 品牌官方蓝V及门店宣发帖 (72 篇，独立归档)
│   ├── notes_rejected_rules.csv       # 规则剔除笔记审计库 (289 篇，含具体归类原因)
│   ├── comments_consumer_precleaned.csv # 真实消费者有效评论 (5,009 条，已关联父评论语境)
│   ├── comments_author_replies.csv    # 有效笔记下的作者本人回复 (1,405 条，专供互动网络)
│   ├── comments_rejected_rules.csv    # 规则剔除评论审计库 (3,075 条，含具体剔除原因)
│   └── preclean_summary.json          # 规则预清洗精确漏斗统计指标
│
├── 03_jev_labeled/                    # 第二阶段 Jev 语义精洗与打标结果库
│   ├── notes_jev_clean_labeled.csv    # Jev 精洗通过的纯正消费者笔记及打标 (403 篇)
│   ├── notes_rejected_by_jev.csv      # Jev 识别剔除的软广/AI Slop/他牌帖 (376 篇)
│   ├── comments_jev_clean_labeled.csv # Jev 精洗通过的纯正消费者观点评论 (2,023 条)
│   ├── comments_rejected_by_jev.csv   # Jev 识别剔除及级联剥离评论 (2,986 条)
│   ├── jev_notes_summary.json         # 笔记级打标汇总与驱动力分布
│   └── jev_comments_summary.json      # 评论级打标汇总与痛点命中分布
│
├── 04_gephi/                          # 第三阶段 Gephi 社会网络分析与可视化工程文件
│   ├── net1_pain_semantic_cooccurrence.gexf # 痛点×产品×高频语义概念共现网络 (带样式坐标)
│   ├── net1_cooccurrence_nodes.csv    # 网络 1 节点表（含度数、中介中心性、PageRank、模块度社区）
│   ├── net1_cooccurrence_edges.csv    # 网络 1 边表（加权共现度）
│   ├── net2_product_pain_bipartite.gexf     # 三款单品 × 九大痛点加权二部网络
│   ├── net2_bipartite_nodes.csv       # 网络 2 节点表
│   ├── net2_bipartite_edges.csv       # 网络 2 边表（单品痛点发生率与概率和）
│   ├── net3_user_interaction_backbone.gexf  # 用户互动有向网络核心骨干图
│   ├── net3_interaction_nodes.csv     # 全量互动网络节点表（KOC 识别）
│   ├── net3_interaction_edges.csv     # 全量互动网络有向边表
│   ├── fig1_gephi_cooccurrence_network.png  # 出版级痛点共现网络图 (300 DPI)
│   ├── fig2_gephi_product_pain_bipartite.png# 出版级单品×痛点二部网络图 (300 DPI)
│   └── gephi_analysis_summary.json    # 社会网络拓扑指标与社区发现结果
│
├── 05_weka/                           # 第三阶段 Weka 3.8.6 预测分析数据集与模型
│   ├── comments_churn_risk_prediction.arff  # 消费者拔草流失风险预测数据集 (N=2,023)
│   ├── notes_virality_prediction.arff # 笔记爆款传播力预测数据集 (N=403)
│   ├── fig3_weka_churn_model_evaluation.png # 出版级特征贡献度与四大分类器评估图 (300 DPI)
│   └── weka_modeling_summary.json     # 10折交叉验证详细评估报告与决策树规则
│
└── 06_tableau/                        # 第四阶段 Tableau 宽表与多维可视化看板
    ├── 霸王茶姬可可系列_Tableau数据源.xlsx # 多 Sheet 整合数据源 (供 Tableau Public 直连)
    ├── tableau_pain_quadrant.csv      # 痛点四象限宽表（提及广度 vs 拔草烈度）
    ├── tableau_product_pain_heatmap.csv # 单品 × 痛点发生率长表
    ├── tableau_daily_trend.csv        # 每日声量与好评/差评率趋势表
    ├── tableau_notes_driver_posttype.csv # 消费驱动力与体裁互动表
    ├── tableau_province_geo.csv       # 各省声量、拔草率与突出痛点表
    ├── fig4_tableau_pain_quadrant_and_heatmap.png # 出版级四象限矩阵与热力图 (300 DPI)
    ├── fig5_tableau_multidim_dashboard.png # 出版级多维商业洞察看板 (300 DPI)
    └── tableau_insights_summary.json  # Tableau 核心指标速查摘要
```

---

## 全流程数据清洗漏斗 (Data Cleaning Funnel)

本项目执行**两阶段级联清洗**（确定性规则预洗 + Jev 语义精洗）：

### 1. 笔记级清洗漏斗（1,140 篇 $\rightarrow$ 403 篇纯正消费者 UGC）
- **原始去重笔记**：1,140 篇
- **规则预洗剔除**：-289 篇
  - 剔除无字空壳帖：7 篇
  - 剔除上市前旧品泛匹配帖（抹茶、折桂令等）：114 篇
  - 剔除上市后他牌/非可可无关帖：50 篇
  - 剔除代下单/免单券交易引流帖：19 篇
  - 剔除矩阵号克隆通稿 & AI Slop：99 篇
- **独立归档官方/门店宣发帖**：72 篇（存入 `notes_official_accounts.csv`）
- **Jev 语义精洗进一步拦截**：-376 篇
  - 隐蔽软广与探店通稿 / AI Slop：191 篇
  - 他牌可可帖（古茗可可芭蕾、瑞幸黑巧美式、奈雪等）：94 篇
  - 纯图片无文字且 0 评论帖：60 篇
  - 隐蔽领券与二手周边交易帖：31 篇
- **保留纯正消费者 UGC 测评/种草笔记**：**403 篇**

### 2. 评论级清洗漏斗（9,489 条 $\rightarrow$ 2,023 条高质量消费者观点）
- **原始实际评论数**：9,489 条（已剔除 543 条无评论占位）
- **规则预洗剔除**：-3,075 条
  - 剔除外部链接/口令垃圾：2 条
  - 剔除纯表情包 / 纯艾特好友无文字：216 条
  - 剔除同用户跨处复制刷屏：82 条
  - 剔除纯拼单黑话与无语义水评：344 条
  - 剥离规则无效笔记附属评论：2,431 条
- **独立保存博主自回复评论**：1,405 条（保留专供 Gephi 互动分析）
- **Jev 语义精洗与级联剔除**：-2,986 条
  - 级联剥离软广/他牌笔记附属评论：2,487 条
  - 剔除无实质评价语义闲聊：407 条
  - 剔除评论区交易拼单或水军刷评：69 条
  - 剔除信息不足无法判断样本：12 条
  - 剔除仅讨论他牌单品：11 条
- **保留高价值真实消费者观点评论**：**2,023 条**

---

## 核心商业洞察与量化发现

1. **核心驱动力**：
   - 消费者发帖动机中，**71.2% 由饮品口味驱动**，**19.8% 由 IP 周边或双重驱动**（12.4% 纯 IP + 7.4% 双重），8.9% 由买一送一等优惠驱动。
   - 口味+IP 双重驱动群体满意度最高（情感均分 `3.04 / 4.00`），纯口味驱动居中（`2.42`），而优惠驱动群体满意度最低（`1.97`）。
2. **口碑剪刀差与周期演化**：
   - 10月27日预热期好评率达 40.2%；**10月28日全国正式上市当日声量达峰（658 条），但差评率（34.8%）首次反超好评率（28.9%）**，随后差评率持续走高。
3. **单品致命痛点差异**：
   - **云漫可可**：肠胃不适/腹泻发生率高达 **19.9%**，甜腻糊嘴 15.4%，失眠心悸 5.5% 为全系列最高。
   - **橙巧可可**：苦涩怪味（像 39 感冒灵/中药）发生率高达 **21.6%**。
   - **可可黑森林**：甜腻糊嘴 16.3%，单价偏贵嫌弃率 14.5%，高热量发胖焦虑 8.1%。
   - **萌趣趣联名周边**：断货秒空率高达 **27.9%**，伴随 11.7% 的门店服务与赠品核销投诉。

---

## 运行脚本

```bash
# 1. 运行规则预清洗
python preclean.py

# 2. 运行 Jev 智能语义精洗与多维业务打标
python jev_labeler.py --stage both --workers 20

# 3. 生成 Gephi 网络分析文件与可视化图表
python build_gephi_networks.py

# 4. 生成 Weka 3.8.6 预测分析数据集与模型评估
python build_weka_models.py

# 5. 生成 Tableau 数据源与多维可视化看板
python build_tableau_datasets.py
```
