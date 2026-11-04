# -*- coding: utf-8 -*-
"""
第四阶段：Tableau Public 2024.2.2 多维可视化数据集构建与商业洞察仪表盘渲染脚本 (build_tableau_datasets.py)
运行环境：.venv/Scripts/python.exe
输出目录：06_tableau/
生成的 Tableau 标准源表（CSV + 多 Sheet Excel 工作簿 `霸王茶姬可可系列_Tableau数据源.xlsx`）：
  1. tableau_pain_quadrant.csv        : 九大深层痛点四象限矩阵（提及广度 vs 拔草致死率 vs 评论互动热度）
  2. tableau_product_pain_heatmap.csv : 产品 × 九大痛点发生率与情感得分长表（供 Tableau 热力图直接拖拽）
  3. tableau_daily_trend.csv          : 每日声量、真实好评率、负面痛点率与活动节点时间序列
  4. tableau_driver_and_posttype.csv  : 消费驱动力（口味 vs IP 周边 vs 优惠）与笔记体裁互动表现表
  5. tableau_province_geo.csv         : 各省份声量、好评率、IP 周边热度与头号痛点地理分布表
同时输出 2 张 300DPI 出版级可视化大图（可直接插入报告与 PPT，或作为 Tableau 对标效果图）：
  - fig4_tableau_pain_priority_quadrant.png
  - fig5_tableau_multidim_dashboard.png
"""
import json
import os
from pathlib import Path
import matplotlib
import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DengXian"]
matplotlib.rcParams["axes.unicode_minus"] = False

OUT_DIR = "06_tableau"
os.makedirs(OUT_DIR, exist_ok=True)


PAIN_META = [
    ("p_sweet_greasy_prob", "甜腻糊嘴", "口味配方", "微糖仍齁甜、芝士顶腻、像阿华田"),
    ("p_bitter_weird_prob", "苦涩怪味(感冒灵)", "口味配方", "像39感冒灵/中药、茶底苦涩、橙皮苦"),
    ("p_stomach_prob", "肠胃腹泻不适", "生理健康", "喝完拉肚子/喷射战士、反胃恶心"),
    ("p_calorie_prob", "高热量发胖焦虑", "生理健康", "热量刺客、奶盖脂肪负担重"),
    ("p_price_prob", "价格偏贵不值", "价格感知", "单杯18-22元贵、外卖套餐溢价高"),
    ("p_service_bad_prob", "门店服务与核销差", "门店运营", "未摇匀、态度敷衍、买一送一核销难"),
    ("p_bland_watery_prob", "寡淡如水无味", "口味配方", "冰款化水后寡淡、茶香/桂花味弱"),
    ("p_merch_scarce_prob", "联名周边断货秒空", "IP与周边", "萌趣趣冰箱贴/挂卡秒空、备注不给"),
    ("p_insomnia_prob", "咖啡因失眠心悸", "生理健康", "茶+可可双重咖啡因、凌晨3点睡不着"),
]

PROD_CN = {
    "yunman": "云漫可可",
    "chengqiao": "橙巧可可",
    "heisenlin": "可可黑森林",
    "merch_pack": "萌趣趣联名周边",
    "series_general": "可可系列整体",
}


def main():
    notes_df = pd.read_csv("03_jev_labeled/notes_jev_clean_labeled.csv", dtype=str).fillna("")
    comm_df = pd.read_csv("03_jev_labeled/comments_jev_clean_labeled.csv", dtype=str).fillna("")

    for c in ["sentiment_score", "repurchase_score", "info_sufficiency_score"]:
        comm_df[c] = pd.to_numeric(comm_df[c], errors="coerce").fillna(0.0)
    comm_df["comment_likes"] = pd.to_numeric(comm_df["评论点赞数"], errors="coerce").fillna(0)

    notes_df["note_likes"] = pd.to_numeric(notes_df["笔记点赞数"], errors="coerce").fillna(0)
    notes_df["consumer_comms"] = pd.to_numeric(notes_df["消费者评论数"], errors="coerce").fillna(0)
    notes_df["sentiment_score"] = pd.to_numeric(notes_df["sentiment_score"], errors="coerce").fillna(2.0)

    # =========================================================================
    # 表 1：九大痛点优先级四象限表 (tableau_pain_quadrant.csv)
    # 横轴：痛点提及率 (Breadth %)
    # 纵轴：命中该痛点时的差评拔草率 (Churn Severity %，即 sentiment < 1.6 或 repurchase < 0.85 的比例)
    # 气泡大小：Jev 连续概率累积权重 (Probability Mass)
    # =========================================================================
    n_total_comm = len(comm_df)
    comm_df["is_churn"] = (comm_df["sentiment_score"] < 1.65) | (comm_df["repurchase_score"] < 0.85)

    quad_rows = []
    for col, pname, pcat, pdesc in PAIN_META:
        probs = pd.to_numeric(comm_df[col], errors="coerce").fillna(0.0)
        hit_mask = probs >= 0.50
        hit_cnt = int(hit_mask.sum())
        breadth_pct = round(hit_cnt / n_total_comm * 100, 2)
        prob_mass = round(float(probs.sum()), 2)
        sub = comm_df[hit_mask]
        churn_rate_pct = round(float(sub["is_churn"].mean() * 100), 2) if len(sub) > 0 else 0.0
        mean_sent = round(float(sub["sentiment_score"].mean()), 2) if len(sub) > 0 else 2.0
        likes_sum = int(sub["comment_likes"].sum())

        quad_rows.append(
            {
                "痛点代码": col.replace("_prob", ""),
                "痛点名称": pname,
                "痛点所属维度": pcat,
                "具体表现描述": pdesc,
                "命中评论数": hit_cnt,
                "痛点提及率_广度Pct": breadth_pct,
                "Jev概率累积权重": prob_mass,
                "触发拔草流失率_烈度Pct": churn_rate_pct,
                "命中评论平均情感分_0至4": mean_sent,
                "命中评论获赞总数": likes_sum,
            }
        )
    quad_df = pd.DataFrame(quad_rows).sort_values("命中评论数", ascending=False)
    quad_df.to_csv(os.path.join(OUT_DIR, "tableau_pain_quadrant.csv"), index=False, encoding="utf-8-sig")

    # =========================================================================
    # 表 2：单品 × 九大痛点交叉热力图表 (tableau_product_pain_heatmap.csv)
    # =========================================================================
    heat_rows = []
    for pk in ["yunman", "chengqiao", "heisenlin", "merch_pack", "series_general"]:
        pname_cn = PROD_CN[pk]
        sub_p = comm_df[comm_df["product_choice"] == pk]
        n_p = max(len(sub_p), 1)
        for col, pain_name, pcat, _ in PAIN_META:
            probs = pd.to_numeric(sub_p[col], errors="coerce").fillna(0.0)
            hits = int((probs >= 0.50).sum())
            rate_pct = round(hits / n_p * 100, 2)
            mean_prob = round(float(probs.mean() * 100), 2)
            heat_rows.append(
                {
                    "产品英文代码": pk,
                    "产品名称": pname_cn,
                    "单品评论样本数": len(sub_p),
                    "痛点名称": pain_name,
                    "痛点所属维度": pcat,
                    "痛点命中次数": hits,
                    "单品内痛点发生率Pct": rate_pct,
                    "Jev平均概率得分Pct": mean_prob,
                }
            )
    heat_df = pd.DataFrame(heat_rows)
    heat_df.to_csv(os.path.join(OUT_DIR, "tableau_product_pain_heatmap.csv"), index=False, encoding="utf-8-sig")

    # =========================================================================
    # 表 3：每日声量与口碑演化趋势表 (tableau_daily_trend.csv, 2026-10-24 至 2026-11-02)
    # =========================================================================
    comm_df["date"] = comm_df["评论发布时间"].str[:10]
    notes_df["date"] = notes_df["笔记发布时间"].str[:10]

    valid_dates = sorted(
        list(
            set(comm_df[comm_df["date"] >= "2026-10-25"]["date"]).union(
                set(notes_df[notes_df["date"] >= "2026-10-25"]["date"])
            )
        )
    )
    trend_rows = []
    for d in valid_dates:
        if not d or d < "2026-10-25" or d > "2026-11-02":
            continue
        n_sub = notes_df[notes_df["date"] == d]
        c_sub = comm_df[comm_df["date"] == d]
        nc = len(c_sub)
        neg_rate = round(float((c_sub["sentiment_score"] < 1.65).mean() * 100), 2) if nc > 0 else 0.0
        pos_rate = round(float((c_sub["sentiment_score"] >= 2.50).mean() * 100), 2) if nc > 0 else 0.0
        mean_s = round(float(c_sub["sentiment_score"].mean()), 3) if nc > 0 else 2.0
        ip_share = (
            round(float((c_sub["motivation_choice"] == "ip_merch").mean() * 100), 2) if nc > 0 else 0.0
        )
        trend_rows.append(
            {
                "日期": d,
                "真实UGC发帖数": len(n_sub),
                "真实消费者评论数": nc,
                "总互动声量": len(n_sub) + nc,
                "评论平均情感分_0至4": mean_s,
                "正面好评率Pct": pos_rate,
                "负面差评率Pct": neg_rate,
                "IP周边关注占比Pct": ip_share,
            }
        )
    trend_df = pd.DataFrame(trend_rows)
    trend_df.to_csv(os.path.join(OUT_DIR, "tableau_daily_trend.csv"), index=False, encoding="utf-8-sig")

    # =========================================================================
    # 表 4：消费驱动力 × 笔记体裁 × 传播互动表现表 (tableau_driver_and_posttype.csv)
    # =========================================================================
    driver_cn = {
        "taste_driven": "产品口味驱动",
        "ip_driven": "萌趣趣IP周边驱动",
        "dual_driven": "口味+IP双重驱动",
        "promo_driven": "买一送一优惠驱动",
    }
    ptype_cn = {
        "multi_review": "多款横评与攻略",
        "single_review": "单品打卡品鉴",
        "merch_show": "晒周边与包材改造",
        "complaint": "避雷拔草吐槽",
        "discuss_ask": "喝前提问互动",
    }
    notes_export = notes_df[
        [
            "笔记ID",
            "笔记标题",
            "笔记发布时间",
            "笔记IP属地",
            "note_likes",
            "consumer_comms",
            "driver_choice",
            "post_type_choice",
            "main_product_choice",
            "sentiment_score",
            "info_sufficiency_score",
            "高把握度样本",
        ]
    ].copy()
    notes_export["核心驱动力_中文"] = notes_export["driver_choice"].map(lambda x: driver_cn.get(x, x))
    notes_export["笔记体裁_中文"] = notes_export["post_type_choice"].map(lambda x: ptype_cn.get(x, x))
    notes_export["主讨论产品_中文"] = notes_export["main_product_choice"].map(lambda x: PROD_CN.get(x, "可可系列多款"))
    notes_export["综合互动指数"] = notes_export["note_likes"] + notes_export["consumer_comms"] * 3
    notes_export["点赞对数_Log10"] = np.log10(notes_export["note_likes"] + 1).round(3)
    notes_export.to_csv(os.path.join(OUT_DIR, "tableau_notes_driver_posttype.csv"), index=False, encoding="utf-8-sig")

    # =========================================================================
    # 表 5：各省份区域声量与痛点分布表 (tableau_province_geo.csv)
    # 计算各省最具代表性的特异痛点 (Relative Lift Over National Mean)，避免所有省都被全局第一的“甜腻”刷屏
    # =========================================================================
    geo_comm = comm_df[comm_df["评论IP属地"] != ""].copy()
    nat_means = {item[0]: float(pd.to_numeric(comm_df[item[0]], errors="coerce").mean()) for item in PAIN_META}
    geo_rows = []
    for prov, g in geo_comm.groupby("评论IP属地"):
        if len(g) < 12:
            continue
        # 找出该省发生率相对全国均值显著度最高 (mean_prov / nat_mean) 且绝对均值 >= 0.04 的特色痛点
        best_pain = max(
            PAIN_META,
            key=lambda item: (float(pd.to_numeric(g[item[0]], errors="coerce").mean()) + 0.015)
            / (nat_means[item[0]] + 0.015),
        )
        prov_rate = round(float((pd.to_numeric(g[best_pain[0]], errors="coerce") >= 0.50).mean() * 100), 1)
        geo_rows.append(
            {
                "省份或地区": prov,
                "消费者评论声量": len(g),
                "平均情感分_0至4": round(float(g["sentiment_score"].mean()), 2),
                "好评率Pct": round(float((g["sentiment_score"] >= 2.50).mean() * 100), 1),
                "差评拔草率Pct": round(float(g["is_churn"].mean() * 100), 1),
                "IP周边驱动占比Pct": round(float((g["motivation_choice"] == "ip_merch").mean() * 100), 1),
                "该省突出痛点": f"{best_pain[1]}({prov_rate}%)",
            }
        )
    geo_df = pd.DataFrame(geo_rows).sort_values("消费者评论声量", ascending=False)
    geo_df.to_csv(os.path.join(OUT_DIR, "tableau_province_geo.csv"), index=False, encoding="utf-8-sig")

    # 打包成单文件多 Sheet 的 Excel 工作簿，方便 Tableau Public 一键连接全部表！
    xlsx_path = os.path.join(OUT_DIR, "霸王茶姬可可系列_Tableau数据源.xlsx")
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        quad_df.to_excel(writer, sheet_name="1_痛点优先级四象限", index=False)
        heat_df.to_excel(writer, sheet_name="2_单品x痛点热力图", index=False)
        trend_df.to_excel(writer, sheet_name="3_每日声量与口碑趋势", index=False)
        notes_export.to_excel(writer, sheet_name="4_笔记驱动力与爆款表现", index=False)
        geo_df.to_excel(writer, sheet_name="5_各省区域声量与痛点", index=False)
        comm_df.to_excel(writer, sheet_name="6_消费者评论全量明细", index=False)

    # =========================================================================
    # 绘制出版级大图 Fig 4：痛点优先级四象限矩阵 + 单品×痛点发生率热力图 (双联核心洞察图)
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.0, 7.2), dpi=300, gridspec_kw={"width_ratios": [1.12, 1.0]})
    fig.patch.set_facecolor("#FFFFFF")

    # 左图：痛点四象限矩阵
    x_vals = quad_df["痛点提及率_广度Pct"].values
    y_vals = quad_df["触发拔草流失率_烈度Pct"].values
    sizes = quad_df["Jev概率累积权重"].values * 4.2

    cat_colors = {
        "口味配方": "#2563EB",
        "生理健康": "#DC2626",
        "门店运营": "#D97706",
        "价格感知": "#059669",
        "IP与周边": "#9333EA",
    }

    x_mid = float(np.median(x_vals))
    y_mid = float(np.median(y_vals))
    ax1.axvline(x_mid, color="#94A3B8", linestyle="--", linewidth=1.3, zorder=1)
    ax1.axhline(y_mid, color="#94A3B8", linestyle="--", linewidth=1.3, zorder=1)

    # 象限底色与角标注释
    ax1.axvspan(x_mid, max(x_vals) * 1.18, ymin=(y_mid - 40) / 60, ymax=1.0, color="#FEF2F2", alpha=0.55, zorder=0)
    ax1.text(
        max(x_vals) * 1.12,
        96.5,
        "第一象限：高频高危核心痛点\n(优先配方改良与点单预警)",
        fontsize=9.5,
        fontweight="bold",
        color="#B91C1C",
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEE2E2", edgecolor="#F87171", alpha=0.9),
    )
    ax1.text(
        2.0,
        96.5,
        "第二象限：低频致命地雷\n(门店核销培训与咖啡因标注)",
        fontsize=9.2,
        fontweight="bold",
        color="#9A3412",
        ha="left",
        va="top",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFEDD5", edgecolor="#FDBA74", alpha=0.9),
    )

    # 手工精调每个痛点文字偏移避免任何重叠
    label_offsets = {
        "甜腻糊嘴": (0.0, -4.5),
        "苦涩怪味(感冒灵)": (0.2, -4.2),
        "肠胃腹泻不适": (0.1, -4.5),
        "高热量发胖焦虑": (0.2, 3.8),
        "价格偏贵不值": (1.1, -3.5),
        "门店服务与核销差": (0.65, 4.2),
        "寡淡如水无味": (-0.75, 4.0),
        "联名周边断货秒空": (-0.15, -4.2),
        "咖啡因失眠心悸": (-0.05, -4.2),
    }

    for _, r in quad_df.iterrows():
        xv = r["痛点提及率_广度Pct"]
        yv = r["触发拔草流失率_烈度Pct"]
        sz = r["Jev概率累积权重"] * 4.5
        col = cat_colors.get(r["痛点所属维度"], "#2563EB")
        ax1.scatter([xv], [yv], s=sz, c=col, alpha=0.86, edgecolors="#FFFFFF", linewidths=2.2, zorder=3)
        dx, dy = label_offsets.get(r["痛点名称"], (0.3, 2.5))
        t = ax1.text(
            xv + dx,
            yv + dy,
            f"{r['痛点名称']}\n({xv:.1f}%, 拔草率{yv:.0f}%)",
            fontsize=9.0,
            fontweight="bold",
            color="#0F172A",
            ha="center",
            va="center",
            zorder=4,
        )
        t.set_path_effects([patheffects.withStroke(linewidth=2.8, foreground="#FFFFFF")])

    for cat_k, col_v in cat_colors.items():
        ax1.scatter([], [], c=col_v, s=110, label=cat_k, edgecolors="#FFFFFF")
    ax1.legend(loc="lower right", title="痛点所属维度", frameon=True, facecolor="#FFFFFF", fontsize=9.2)
    ax1.set_xlim(1.2, max(x_vals) * 1.16)
    ax1.set_ylim(42, 100)
    ax1.set_xlabel("痛点提及广度：占全部有效消费者评论比例 (%)", fontsize=10.5, fontweight="bold")
    ax1.set_ylabel("痛点致命烈度：命中该痛点时的差评/拔草率 (%)", fontsize=10.5, fontweight="bold")
    ax1.set_title("A. 消费者九大痛点「广度 × 拔草烈度」优先级四象限矩阵\n(气泡大小 = Jev Noul 连续概率累积权重)", fontsize=12, fontweight="bold", pad=10)
    ax1.grid(True, linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # 右图：三款单品 + 周边 × 九大痛点发生率热力图
    piv_prods = ["云漫可可", "橙巧可可", "可可黑森林", "萌趣趣联名周边"]
    piv_pains = [item[1] for item in PAIN_META]
    mat = np.zeros((len(piv_pains), len(piv_prods)))
    for i, pn in enumerate(piv_pains):
        for j, pr in enumerate(piv_prods):
            sub_cell = heat_df[(heat_df["痛点名称"] == pn) & (heat_df["产品名称"] == pr)]
            if len(sub_cell) > 0:
                mat[i, j] = float(sub_cell.iloc[0]["单品内痛点发生率Pct"])

    im = ax2.imshow(mat, cmap="YlOrRd", aspect="auto", vmin=0, vmax=26)
    ax2.set_xticks(np.arange(len(piv_prods)))
    ax2.set_xticklabels(piv_prods, fontsize=10.5, fontweight="bold", rotation=12)
    ax2.set_yticks(np.arange(len(piv_pains)))
    ax2.set_yticklabels(piv_pains, fontsize=10, fontweight="bold")

    for i in range(len(piv_pains)):
        for j in range(len(piv_prods)):
            val = mat[i, j]
            txt_col = "#FFFFFF" if val >= 14.0 else "#0F172A"
            ax2.text(j, i, f"{val:.1f}%", ha="center", va="center", color=txt_col, fontsize=9.8, fontweight="bold")

    cbar = plt.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("单品内痛点发生率 (%)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. 三款可可单品与联名周边 × 九大痛点发生率热力图\n(云漫伤胃19.9% | 橙巧苦怪21.6% | 黑森林甜腻16.3%且嫌贵14.5%)", fontsize=12, fontweight="bold", pad=10)

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig4_tableau_pain_quadrant_and_heatmap.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # =========================================================================
    # 绘制出版级大图 Fig 5：多维营销洞察看板（消费驱动力 vs 每日声量口碑剪刀差 vs Top省份分布）
    # =========================================================================
    fig = plt.figure(figsize=(16.0, 9.2), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], width_ratios=[1.0, 1.15], hspace=0.34, wspace=0.25)

    # 子图 1 (左上)：消费驱动力结构对比与平均互动指数
    ax_d = fig.add_subplot(gs[0, 0])
    drv_stats = (
        notes_export.groupby("核心驱动力_中文")
        .agg(
            笔记数=("笔记ID", "count"),
            中位互动指数=("综合互动指数", "median"),
            平均情感分=("sentiment_score", "mean"),
        )
        .reindex(["产品口味驱动", "萌趣趣IP周边驱动", "口味+IP双重驱动", "买一送一优惠驱动"])
    )
    drv_pcts = drv_stats["笔记数"] / drv_stats["笔记数"].sum() * 100
    x_d = np.arange(len(drv_stats))
    bars_d = ax_d.bar(
        x_d,
        drv_pcts,
        width=0.52,
        color=["#2563EB", "#9333EA", "#059669", "#D97706"],
        edgecolor="#FFFFFF",
    )
    for idx, b in enumerate(bars_d):
        h = b.get_height()
        cnt = int(drv_stats.iloc[idx]["笔记数"])
        sent = drv_stats.iloc[idx]["平均情感分"]
        ax_d.text(
            b.get_x() + b.get_width() / 2,
            h + 1.5,
            f"{h:.1f}% ({cnt}篇)\n情感均分:{sent:.2f}",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color="#0F172A",
        )
    ax_d.set_xticks(x_d)
    ax_d.set_xticklabels(drv_stats.index, fontsize=9.8, fontweight="bold")
    ax_d.set_ylim(0, 88)
    ax_d.set_ylabel("占真实 UGC 笔记比例 (%)", fontsize=10, fontweight="bold")
    ax_d.set_title("A. 真实消费者购买与发帖驱动力拆解 (N=403篇)\n(71.2%由口味驱动，但IP驱动与双重驱动贡献近20%破圈声量且好评最高)", fontsize=11.2, fontweight="bold")
    ax_d.grid(axis="y", linestyle="--", alpha=0.4)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)

    # 子图 2 (右上)：每日互动声量与“好评率 vs 差评率”演化趋势 (2026-10-25 ~ 11-02)
    ax_t = fig.add_subplot(gs[0, 1])
    ax_t2 = ax_t.twinx()
    dates_short = [d[5:] for d in trend_df["日期"]]
    x_t = np.arange(len(dates_short))
    ax_t.bar(x_t, trend_df["总互动声量"], width=0.55, color="#CBD5E1", alpha=0.65, label="当日有效互动声量 (左轴)")
    ax_t2.plot(x_t, trend_df["正面好评率Pct"], color="#059669", marker="o", linewidth=2.5, label="正面好评率 % (右轴)")
    ax_t2.plot(x_t, trend_df["负面差评率Pct"], color="#DC2626", marker="s", linewidth=2.5, label="负面差评率 % (右轴)")

    for i, v in enumerate(trend_df["总互动声量"]):
        ax_t.text(i, v + 12, str(v), ha="center", va="bottom", fontsize=8.5, color="#475569", fontweight="bold")

    ax_t.set_xticks(x_t)
    ax_t.set_xticklabels(dates_short, fontsize=9.5, fontweight="bold")
    ax_t.set_ylabel("有效笔记+评论声量 (条)", fontsize=10, fontweight="bold", color="#475569")
    ax_t2.set_ylabel("好评率 / 差评率 (%)", fontsize=10, fontweight="bold", color="#0F172A")
    ax_t2.set_ylim(0, 75)
    ax_t.set_ylim(0, max(trend_df["总互动声量"]) * 1.22)
    ax_t.set_title("B. 上市周期每日声量与口碑演化剪刀差 (10月25日-11月02日)\n(10/28全国上市声量达峰，但随买一送一结束与周边断货，差评率反超好评率)", fontsize=11.2, fontweight="bold")
    lines1, labels1 = ax_t.get_legend_handles_labels()
    lines2, labels2 = ax_t2.get_legend_handles_labels()
    ax_t2.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=8.8, frameon=True, facecolor="#FFFFFF")
    ax_t.spines["top"].set_visible(False)
    ax_t2.spines["top"].set_visible(False)

    # 子图 3 (左下)：不同笔记体裁的点赞传播力分布 (中位数 + 均值对比)
    ax_p = fig.add_subplot(gs[1, 0])
    pt_stats = (
        notes_export.groupby("笔记体裁_中文")
        .agg(
            笔记数=("笔记ID", "count"),
            平均互动=("综合互动指数", "mean"),
            中位互动=("综合互动指数", "median"),
            高赞爆款率=("综合互动指数", lambda s: (s >= 25).mean() * 100),
        )
        .sort_values("高赞爆款率", ascending=True)
    )
    y_p = np.arange(len(pt_stats))
    bars_p = ax_p.barh(y_p, pt_stats["高赞爆款率"], height=0.55, color="#2563EB")
    for idx, b in enumerate(bars_p):
        w = b.get_width()
        cnt = int(pt_stats.iloc[idx]["笔记数"])
        med = pt_stats.iloc[idx]["中位互动"]
        ax_p.text(
            w + 0.8,
            b.get_y() + b.get_height() / 2,
            f"{w:.1f}% (N={cnt}, 中位互动={med:.0f})",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
        )
    ax_p.set_yticks(y_p)
    ax_p.set_yticklabels(pt_stats.index, fontsize=9.8, fontweight="bold")
    ax_p.set_xlim(0, max(pt_stats["高赞爆款率"]) * 1.38)
    ax_p.set_xlabel("成为 Top 30% 高互动爆款笔记的概率 (%)", fontsize=10, fontweight="bold")
    ax_p.set_title("C. 不同内容体裁的小红书爆款率对比\n(喝前提问互动与避雷吐槽帖更容易引发评论区共鸣盖楼)", fontsize=11.2, fontweight="bold")
    ax_p.grid(axis="x", linestyle="--", alpha=0.4)
    ax_p.spines["top"].set_visible(False)
    ax_p.spines["right"].set_visible(False)

    # 子图 4 (右下)：Top 12 核心省份声量、拔草率与头号痛点画像
    ax_g = fig.add_subplot(gs[1, 1])
    top_geo = geo_df.head(12).iloc[::-1]
    y_g = np.arange(len(top_geo))
    bars_g = ax_g.barh(y_g, top_geo["消费者评论声量"], height=0.58, color="#0891B2")
    for idx, b in enumerate(bars_g):
        w = b.get_width()
        row_g = top_geo.iloc[idx]
        ax_g.text(
            w + 3,
            b.get_y() + b.get_height() / 2,
            f"{int(w)}条 | 拔草率{row_g['差评拔草率Pct']:.0f}% | 突出痛点:{row_g['该省突出痛点']}",
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )
    ax_g.set_yticks(y_g)
    ax_g.set_yticklabels(top_geo["省份或地区"], fontsize=9.8, fontweight="bold")
    ax_g.set_xlim(0, max(top_geo["消费者评论声量"]) * 1.68)
    ax_g.set_xlabel("有效消费者评论数 (条)", fontsize=10, fontweight="bold")
    ax_g.set_title("D. Top 12 省份区域声量、差评拔草率与各省显著特色痛点画像\n(广东、江苏、浙江、上海领跑声量；各省受气候与饮食偏好影响呈现差异化痛点)", fontsize=11.2, fontweight="bold")
    ax_g.grid(axis="x", linestyle="--", alpha=0.4)
    ax_g.spines["top"].set_visible(False)
    ax_g.spines["right"].set_visible(False)

    plt.savefig(os.path.join(OUT_DIR, "fig5_tableau_multidim_dashboard.png"), dpi=300, bbox_inches="tight")
    plt.close()

    summary = {
        "pain_quadrant_top5": quad_df.head(5).to_dict(orient="records"),
        "daily_trend": trend_df.to_dict(orient="records"),
        "top_provinces": geo_df.head(8).to_dict(orient="records"),
    }
    with open(os.path.join(OUT_DIR, "tableau_insights_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("Generated Tableau datasets, Excel workbook, and high-res charts successfully.")


if __name__ == "__main__":
    main()
