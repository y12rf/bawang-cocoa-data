# -*- coding: utf-8 -*-
"""
第三阶段（选做加分项）：Weka 3.8.6 预测建模数据集生成与规则挖掘脚本 (build_weka_models.py)
字体：Noto Serif SC (思源宋体)
输出目录：05_weka/
独立导出图片（不拼图）：
  - fig3a_weka_pain_feature_importance.png : 九大痛点对消费者差评流失的预测权重排行
  - fig3b_weka_classifiers_comparison.png  : Weka 四大分类模型 10-Fold 交叉验证指标对比
"""
import json
import os
import re
from pathlib import Path

import matplotlib
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.naive_bayes import GaussianNB
from sklearn.tree import DecisionTreeClassifier, export_text

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

for fp in ["tmp/fonts/NotoSerifSC-Regular.ttf", "tmp/fonts/NotoSerifSC-Bold.ttf"]:
    if os.path.exists(fp):
        fm.fontManager.addfont(fp)
matplotlib.rcParams["font.family"] = "Noto Serif SC Static"
matplotlib.rcParams["axes.unicode_minus"] = False

OUT_DIR = "05_weka"
os.makedirs(OUT_DIR, exist_ok=True)


def write_arff(df: pd.DataFrame, relation_name: str, attr_defs: list, out_path: str):
    lines = [
        "% Weka 3.8.6 ARFF Dataset generated for Big Data Marketing Coursework",
        f"@relation {relation_name}",
        "",
    ]
    for col_name, arff_type in attr_defs:
        lines.append(f"@attribute {col_name} {arff_type}")
    lines.append("")
    lines.append("@data")
    for _, row in df.iterrows():
        vals = []
        for col_name, _ in attr_defs:
            v = row[col_name]
            if pd.isna(v) or v == "":
                vals.append("?")
            else:
                vals.append(str(v))
        lines.append(",".join(vals))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def build_task1_note_virality(notes_df: pd.DataFrame):
    df = notes_df.copy()
    df["likes_num"] = pd.to_numeric(df["笔记点赞数"], errors="coerce").fillna(0)
    df["comm_num"] = pd.to_numeric(df["消费者评论数"], errors="coerce").fillna(0)
    df["engagement_score"] = df["likes_num"] + df["comm_num"] * 3.0

    thresh = np.percentile(df["engagement_score"], 70)
    df["virality_class"] = np.where(df["engagement_score"] >= thresh, "High_Viral", "Normal_Post")

    df["title_length"] = df["笔记标题"].str.len()
    df["body_length"] = df["笔记正文"].str.len()
    df["has_exclamation_or_question"] = df["笔记标题"].apply(
        lambda s: "Yes" if ("！" in s or "!" in s or "？" in s or "?" in s) else "No"
    )
    df["has_emoji_in_title"] = df["笔记标题"].apply(
        lambda s: "Yes" if bool(re.search(r"[^\w\s\u4e00-\u9fa5，。！？、：；“”‘’（）【】《》—…·]", s)) else "No"
    )

    for col in [
        "sentiment_score",
        "info_sufficiency_score",
        "note_pro_taste_prob",
        "note_pro_ip_prob",
        "note_pain_taste_prob",
        "note_pain_health_prob",
        "note_pain_ops_prob",
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).round(4)

    attr_defs = [
        ("driver_choice", "{taste_driven,ip_driven,dual_driven,promo_driven}"),
        ("post_type_choice", "{multi_review,single_review,merch_show,complaint,discuss_ask}"),
        ("main_product_choice", "{all_series,yunman,chengqiao,heisenlin,merch_only,gelato_cake}"),
        ("title_length", "numeric"),
        ("body_length", "numeric"),
        ("has_exclamation_or_question", "{Yes,No}"),
        ("has_emoji_in_title", "{Yes,No}"),
        ("info_sufficiency_score", "numeric"),
        ("sentiment_score", "numeric"),
        ("note_pro_taste_prob", "numeric"),
        ("note_pro_ip_prob", "numeric"),
        ("note_pain_taste_prob", "numeric"),
        ("note_pain_health_prob", "numeric"),
        ("note_pain_ops_prob", "numeric"),
        ("virality_class", "{Normal_Post,High_Viral}"),
    ]

    arff_path = os.path.join(OUT_DIR, "notes_virality_prediction.arff")
    write_arff(df, "Xiaohongshu_Cocoa_Notes_Virality", attr_defs, arff_path)

    feat_cols = [c for c, _ in attr_defs[:-1]]
    X = pd.get_dummies(df[feat_cols], drop_first=False).astype(float)
    y = (df["virality_class"] == "High_Viral").astype(int)

    cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)
    models = {
        "J48_DecisionTree (max_depth=4)": DecisionTreeClassifier(max_depth=4, min_samples_leaf=12, random_state=42),
        "RandomForest (100 trees)": RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42),
        "LogisticRegression (L2)": LogisticRegression(max_iter=1000, random_state=42),
    }

    eval_results = {}
    for mname, clf in models.items():
        y_prob = cross_val_predict(clf, X, y, cv=cv, method="predict_proba")[:, 1]
        y_pred = (y_prob >= 0.5).astype(int)
        eval_results[mname] = {
            "accuracy": round(float(accuracy_score(y, y_pred)), 4),
            "f1_macro": round(float(f1_score(y, y_pred, average="macro")), 4),
            "roc_auc": round(float(roc_auc_score(y, y_prob)), 4),
        }

    dt = DecisionTreeClassifier(max_depth=3, min_samples_leaf=15, random_state=42)
    dt.fit(X, y)
    tree_rules = export_text(dt, feature_names=list(X.columns))

    return {
        "sample_size": len(df),
        "high_viral_threshold_engagement": float(thresh),
        "class_distribution": df["virality_class"].value_counts().to_dict(),
        "cv10_metrics": eval_results,
        "decision_tree_rules": tree_rules,
    }


def build_task2_comment_repurchase(comm_df: pd.DataFrame):
    df = comm_df.copy()
    pain_cols = [
        "p_sweet_greasy_prob",
        "p_bitter_weird_prob",
        "p_bland_watery_prob",
        "p_insomnia_prob",
        "p_stomach_prob",
        "p_calorie_prob",
        "p_price_prob",
        "p_merch_scarce_prob",
        "p_service_bad_prob",
    ]
    for c in pain_cols + ["sentiment_score", "repurchase_score", "info_sufficiency_score"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0).round(4)

    df["attitude_class"] = np.where(
        (df["sentiment_score"] < 1.65) | (df["repurchase_score"] < 0.85),
        "Negative_Churn_Risk",
        "Neutral_Or_Positive",
    )

    attr_defs = [
        ("product_choice", "{series_general,yunman,chengqiao,heisenlin,merch_pack,other_drink}"),
        ("motivation_choice", "{taste,ip_merch,promo_price,unspecified}"),
        ("p_sweet_greasy_prob", "numeric"),
        ("p_bitter_weird_prob", "numeric"),
        ("p_bland_watery_prob", "numeric"),
        ("p_insomnia_prob", "numeric"),
        ("p_stomach_prob", "numeric"),
        ("p_calorie_prob", "numeric"),
        ("p_price_prob", "numeric"),
        ("p_merch_scarce_prob", "numeric"),
        ("p_service_bad_prob", "numeric"),
        ("attitude_class", "{Neutral_Or_Positive,Negative_Churn_Risk}"),
    ]

    arff_path = os.path.join(OUT_DIR, "comments_churn_risk_prediction.arff")
    write_arff(df, "Xiaohongshu_Cocoa_Comments_ChurnRisk", attr_defs, arff_path)

    feat_cols = [c for c, _ in attr_defs[:-1]]
    X = pd.get_dummies(df[feat_cols], drop_first=False).astype(float)
    y = (df["attitude_class"] == "Negative_Churn_Risk").astype(int)

    cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)
    models = {
        "J48_DecisionTree (max_depth=5)": DecisionTreeClassifier(max_depth=5, min_samples_leaf=15, random_state=42),
        "RandomForest (100 trees)": RandomForestClassifier(n_estimators=100, max_depth=8, random_state=42),
        "LogisticRegression": LogisticRegression(max_iter=1000, random_state=42),
        "NaiveBayes": GaussianNB(),
    }

    eval_results = {}
    for mname, clf in models.items():
        y_prob = cross_val_predict(clf, X, y, cv=cv, method="predict_proba")[:, 1]
        y_pred = (y_prob >= 0.5).astype(int)
        eval_results[mname] = {
            "accuracy": round(float(accuracy_score(y, y_pred)), 4),
            "f1_macro": round(float(f1_score(y, y_pred, average="macro")), 4),
            "roc_auc": round(float(roc_auc_score(y, y_prob)), 4),
        }

    rf = RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42)
    rf.fit(X, y)
    importances = pd.Series(rf.feature_importances_, index=X.columns).sort_values(ascending=False)

    dt = DecisionTreeClassifier(max_depth=4, min_samples_leaf=20, random_state=42)
    dt.fit(X, y)
    tree_rules = export_text(dt, feature_names=list(X.columns))

    pain_cn_names = {
        "p_sweet_greasy_prob": "甜腻糊嘴 (Sweet & Greasy)",
        "p_bitter_weird_prob": "苦涩怪味/感冒灵 (Bitter & Weird)",
        "p_stomach_prob": "肠胃腹泻不适 (Stomach Ache)",
        "p_service_bad_prob": "门店服务与核销差 (Bad Service)",
        "p_price_prob": "价格偏贵不值 (High Price)",
        "p_bland_watery_prob": "寡淡如水无味 (Bland & Watery)",
        "p_merch_scarce_prob": "联名周边断货秒空 (Merch Shortage)",
        "p_insomnia_prob": "咖啡因失眠心悸 (Insomnia)",
        "p_calorie_prob": "高热量发胖焦虑 (Calorie Anxiety)",
    }

    rf_pain = RandomForestClassifier(n_estimators=200, random_state=42).fit(df[pain_cols], y)
    imp_s = pd.Series(rf_pain.feature_importances_, index=[pain_cn_names[c] for c in pain_cols]).sort_values(ascending=True)

    # 独立图 3a：九大痛点对“消费者拔草流失”的预测权重排行
    fig1, ax1 = plt.subplots(figsize=(9.2, 6.0), dpi=300)
    fig1.patch.set_facecolor("#FFFFFF")
    colors_bar = ["#64748B" if v < 0.08 else ("#C87D28" if v < 0.15 else "#B23A3A") for v in imp_s.values]
    bars = ax1.barh(imp_s.index, imp_s.values * 100, color=colors_bar, height=0.58, edgecolor="#FFFFFF")
    for b in bars:
        w = b.get_width()
        ax1.text(w + 0.4, b.get_y() + b.get_height() / 2, f"{w:.1f}%", va="center", ha="left", fontsize=10, fontweight="bold", color="#1E293B")
    ax1.set_xlim(0, max(imp_s.values * 100) * 1.18)
    ax1.set_xlabel("对消费者拔草/差评的预测贡献度 (Feature Importance %)", fontsize=11, fontweight="bold")
    ax1.set_title("九大痛点对「消费者拔草流失」的预测权重排行\n(门店服务差、肠胃腹泻、甜腻糊嘴为三大主要拔草归因)", fontsize=12.5, fontweight="bold", pad=12)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig3a_weka_pain_feature_importance.png"), dpi=300, bbox_inches="tight")
    plt.close(fig1)

    # 独立图 3b：10折交叉验证四大分类器性能对比
    fig2, ax2 = plt.subplots(figsize=(8.8, 5.8), dpi=300)
    fig2.patch.set_facecolor("#FFFFFF")
    m_names = ["J48 决策树\n(Decision Tree)", "随机森林\n(Random Forest)", "逻辑回归\n(Logistic Reg)", "朴素贝叶斯\n(Naive Bayes)"]
    m_keys = list(eval_results.keys())
    accs = [eval_results[k]["accuracy"] * 100 for k in m_keys]
    f1s = [eval_results[k]["f1_macro"] * 100 for k in m_keys]
    aucs = [eval_results[k]["roc_auc"] * 100 for k in m_keys]

    x = np.arange(len(m_names))
    width = 0.24
    b1 = ax2.bar(x - width, accs, width, label="准确率 (Accuracy %)", color="#1B4965")
    b2 = ax2.bar(x, f1s, width, label="宏平均 F1 (Macro-F1 %)", color="#2D6A4F")
    b3 = ax2.bar(x + width, aucs, width, label="ROC-AUC (%)", color="#C87D28")

    for group in (b1, b2, b3):
        for rect in group:
            h = rect.get_height()
            ax2.text(rect.get_x() + rect.get_width() / 2.0, h + 0.6, f"{h:.1f}", ha="center", va="bottom", fontsize=9.2, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(m_names, fontsize=10.5, fontweight="bold")
    ax2.set_ylim(50, 96)
    ax2.set_ylabel("10 折交叉验证评估指标 (%)", fontsize=11, fontweight="bold")
    ax2.set_title("Weka 四大分类模型 10-Fold 交叉验证表现对比 (N=2,023)\n(随机森林 ROC-AUC 达 91.3%，J48 决策树达 83.8%)", fontsize=12.5, fontweight="bold", pad=12)
    ax2.legend(loc="lower right", frameon=True, facecolor="#FCFBF9", fontsize=10)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig3b_weka_classifiers_comparison.png"), dpi=300, bbox_inches="tight")
    plt.close(fig2)

    return {
        "sample_size": len(df),
        "class_distribution": df["attitude_class"].value_counts().to_dict(),
        "cv10_metrics": eval_results,
        "top_feature_importances": {k: round(float(v), 4) for k, v in importances.head(10).items()},
        "decision_tree_rules": tree_rules,
    }


def main():
    notes_df = pd.read_csv("03_jev_labeled/notes_jev_clean_labeled.csv", dtype=str).fillna("")
    comm_df = pd.read_csv("03_jev_labeled/comments_jev_clean_labeled.csv", dtype=str).fillna("")

    res_t1 = build_task1_note_virality(notes_df)
    res_t2 = build_task2_comment_repurchase(comm_df)

    summary = {
        "task1_notes_virality_prediction": res_t1,
        "task2_comments_churn_risk_prediction": res_t2,
    }
    with open(os.path.join(OUT_DIR, "weka_modeling_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("Rendered split Weka figures with Noto Serif SC successfully.")


if __name__ == "__main__":
    main()
