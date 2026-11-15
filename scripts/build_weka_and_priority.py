# -*- coding: utf-8 -*-
"""
任务2选做（Weka 探索性预测分析）与任务3补充洞察图（痛点提及率 × 意愿落差行动矩阵）。
严格只读取 05_tableau/comments_analysis.csv，不修改 03/04/05 既有核心交付物。
"""
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, mannwhitneyu
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier, export_text

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

PAIN_LABELS = {
    "p_sweet_greasy_命中": "甜腻糊嘴",
    "p_bitter_weird_命中": "苦涩怪味",
    "p_bland_watery_命中": "寡淡无味",
    "p_insomnia_命中": "失眠心悸",
    "p_stomach_命中": "肠胃不适",
    "p_calorie_命中": "热量焦虑",
    "p_price_命中": "价格嫌贵",
    "p_merch_scarce_命中": "周边断货/规则坑",
    "p_service_bad_命中": "门店体验差",
}

PAIN_SHORT = {
    "p_sweet_greasy_命中": "甜腻糊嘴",
    "p_bitter_weird_命中": "苦涩怪味",
    "p_bland_watery_命中": "寡淡无味",
    "p_insomnia_命中": "失眠心悸",
    "p_stomach_命中": "肠胃不适",
    "p_calorie_命中": "热量焦虑",
    "p_price_命中": "价格嫌贵",
    "p_merch_scarce_命中": "周边规则",
    "p_service_bad_命中": "门店体验",
}


def export_weka_arff(df: pd.DataFrame, out_path: Path) -> None:
    """导出标准 Weka ARFF 文件（目标：low_willingness = yes 当 意愿 < 1.0）。"""
    pain_cols = list(PAIN_LABELS.keys())
    products = sorted(df["产品代码"].unique().tolist())
    motivations = sorted(df["动机代码"].unique().tolist())
    sources = ["official", "consumer"]

    lines = [
        "% Bawang Chagee Cocoa Series - Consumer Comments Exploratory Dataset",
        "% Target: low_willingness (yes if repurchase/try score < 1.0, else no)",
        "@relation cocoa_comments_willingness",
        "",
        f"@attribute product_code {{{','.join(products)}}}",
        f"@attribute motivation_code {{{','.join(motivations)}}}",
        f"@attribute source_type {{{','.join(sources)}}}",
        "@attribute high_conf {0,1}",
    ]
    for col in pain_cols:
        short = col.replace("_命中", "")
        lines.append(f"@attribute {short} {{0,1}}")
    lines.append("@attribute low_willingness {no,yes}")
    lines.append("")
    lines.append("@data")

    for _, row in df.iterrows():
        src = "official" if row["来源"] == "官方或门店笔记" else "consumer"
        hc = "1" if bool(row["高把握度样本"]) else "0"
        pvals = [str(int(row[c])) for c in pain_cols]
        target = "yes" if float(row["意愿"]) < 1.0 else "no"
        vals = [str(row["产品代码"]), str(row["动机代码"]), src, hc] + pvals + [target]
        lines.append(",".join(vals))

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_predictive_exploration(df: pd.DataFrame) -> dict:
    """运行 5 折交叉验证逻辑回归与决策树，并计算 9 类痛点对低意愿的统计检验。"""
    pain_cols = list(PAIN_LABELS.keys())
    df = df.copy()
    df["low_willingness"] = (df["意愿"] < 1.0).astype(int)
    df["source_code"] = (df["来源"] == "官方或门店笔记").astype(int)

    feature_cols = pain_cols + ["产品代码", "动机代码", "source_code"]
    X = df[feature_cols]
    y = df["low_willingness"].values

    pre = ColumnTransformer(
        transformers=[
            ("pain", "passthrough", pain_cols + ["source_code"]),
            ("cat", OneHotEncoder(drop="first", sparse_output=False), ["产品代码", "动机代码"]),
        ]
    )

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    lr_pipe = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000, C=1.0))])
    lr_probs = cross_val_predict(lr_pipe, X, y, cv=skf, method="predict_proba")[:, 1]
    lr_preds = (lr_probs >= 0.5).astype(int)

    dt_pipe = Pipeline([("pre", pre), ("clf", DecisionTreeClassifier(max_depth=4, min_samples_leaf=20, random_state=42))])
    dt_probs = cross_val_predict(dt_pipe, X, y, cv=skf, method="predict_proba")[:, 1]
    dt_preds = (dt_probs >= 0.5).astype(int)

    # Fit on full sample for interpretable coefficients and tree rules
    lr_pipe.fit(X, y)
    dt_pipe.fit(X, y)

    cat_names = lr_pipe.named_steps["pre"].named_transformers_["cat"].get_feature_names_out(["产品代码", "动机代码"]).tolist()
    all_feat_names = pain_cols + ["source_code"] + cat_names
    coefs = lr_pipe.named_steps["clf"].coef_[0]

    pain_stats = []
    for col in pain_cols:
        hit_mask = df[col] == 1
        n_hit = int(hit_mask.sum())
        n_miss = int((~hit_mask).sum())
        mean_w_hit = float(df.loc[hit_mask, "意愿"].mean())
        mean_w_miss = float(df.loc[~hit_mask, "意愿"].mean())
        mean_s_hit = float(df.loc[hit_mask, "情感"].mean())
        mean_s_miss = float(df.loc[~hit_mask, "情感"].mean())
        low_rate_hit = float(df.loc[hit_mask, "low_willingness"].mean())
        low_rate_miss = float(df.loc[~hit_mask, "low_willingness"].mean())

        ct = pd.crosstab(df[col], df["low_willingness"])
        chi2, p_chi, _, _ = chi2_contingency(ct)
        _, p_mw = mannwhitneyu(df.loc[hit_mask, "意愿"], df.loc[~hit_mask, "意愿"], alternative="two-sided")

        idx = all_feat_names.index(col)
        coef_val = float(coefs[idx])
        pain_stats.append({
            "pain_col": col,
            "pain_label": PAIN_LABELS[col],
            "short_label": PAIN_SHORT[col],
            "hits": n_hit,
            "mention_rate": n_hit / len(df),
            "mean_will_hit": mean_w_hit,
            "mean_will_miss": mean_w_miss,
            "willingness_drop": mean_w_miss - mean_w_hit,
            "mean_sent_hit": mean_s_hit,
            "mean_sent_miss": mean_s_miss,
            "sentiment_drop": mean_s_miss - mean_s_hit,
            "low_will_rate_hit": low_rate_hit,
            "low_will_rate_miss": low_rate_miss,
            "chi2_low_will": float(chi2),
            "p_chi2": float(p_chi),
            "p_mannwhitney_will": float(p_mw),
            "logreg_coef": coef_val,
            "logreg_odds_ratio": float(np.exp(coef_val)),
        })

    pain_stats.sort(key=lambda x: x["logreg_odds_ratio"], reverse=True)
    tree_rules = export_text(dt_pipe.named_steps["clf"], feature_names=all_feat_names)

    results = {
        "sample_size": int(len(df)),
        "target_definition": "low_willingness = 1 if 意愿 < 1.0 else 0",
        "positive_count": int(y.sum()),
        "positive_rate": float(y.mean()),
        "models_5fold_cv": {
            "logistic_regression": {
                "roc_auc": float(roc_auc_score(y, lr_probs)),
                "accuracy": float(accuracy_score(y, lr_preds)),
                "f1": float(f1_score(y, lr_preds)),
            },
            "decision_tree_depth4": {
                "roc_auc": float(roc_auc_score(y, dt_probs)),
                "accuracy": float(accuracy_score(y, dt_preds)),
                "f1": float(f1_score(y, dt_preds)),
            },
        },
        "pain_impact_and_odds": pain_stats,
        "decision_tree_rules": tree_rules,
        "caveat": "Exploratory sample-level association model (Jev-scored comments N=2,096); reflects text-level predictors of low willingness score (<1.0), NOT causal effects or population purchase conversion.",
    }
    return results


def plot_weka_importance(results: dict, out_png: Path) -> None:
    """绘制探索性预测模型结果双栏图：左=逻辑回归优势比(OR)，右=低意愿样本比例对比。"""
    items = sorted(results["pain_impact_and_odds"], key=lambda x: x["logreg_odds_ratio"])
    labels = [x["short_label"] for x in items]
    ors = [x["logreg_odds_ratio"] for x in items]
    low_rates = [x["low_will_rate_hit"] * 100 for x in items]
    base_rate = results["positive_rate"] * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.6), dpi=220, sharey=True)
    fig.patch.set_facecolor("white")

    colors_or = ["#B23A2E" if v >= 3.0 else ("#D97724" if v >= 1.8 else "#4B6B88") for v in ors]
    bars1 = ax1.barh(labels, ors, color=colors_or, height=0.62, edgecolor="none")
    ax1.axvline(1.0, color="#666666", linestyle="--", linewidth=1.1, label="基准线 OR=1.0（无额外风险）")
    ax1.set_xlabel("逻辑回归优势比 Odds Ratio（控制产品与动机后）", fontsize=10.5)
    ax1.set_title("A. 各痛点预测“低尝试/复购意愿 (<1.0)”的优势比", fontsize=11.5, fontweight="bold", pad=10)
    ax1.set_xlim(0, max(ors) * 1.24)
    ax1.grid(axis="x", linestyle=":", alpha=0.45)
    ax1.legend(loc="lower right", fontsize=9, frameon=True)
    for bar, item in zip(bars1, items):
        sig = "***" if item["p_chi2"] < 0.001 else ("**" if item["p_chi2"] < 0.01 else ("*" if item["p_chi2"] < 0.05 else ""))
        ax1.text(bar.get_width() + 0.14, bar.get_y() + bar.get_height() / 2,
                 f"OR={item['logreg_odds_ratio']:.2f}{sig}", va="center", fontsize=9.2, color="#222222")

    colors_rate = ["#B23A2E" if r >= 60 else ("#D97724" if r >= 45 else "#4B6B88") for r in low_rates]
    bars2 = ax2.barh(labels, low_rates, color=colors_rate, height=0.62, edgecolor="none")
    ax2.axvline(base_rate, color="#333333", linestyle="--", linewidth=1.1, label=f"全量低意愿基准 {base_rate:.1f}%")
    ax2.set_xlabel("命中该痛点评论中“意愿 < 1.0”的占比（%）", fontsize=10.5)
    ax2.set_title("B. 痛点命中样本的实际低意愿比例对比", fontsize=11.5, fontweight="bold", pad=10)
    ax2.set_xlim(0, 120)
    ax2.grid(axis="x", linestyle=":", alpha=0.45)
    ax2.legend(loc="lower right", fontsize=8.8, frameon=True)
    for bar, item in zip(bars2, items):
        ax2.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height() / 2,
                 f"{item['low_will_rate_hit']*100:.1f}% (n={item['hits']})", va="center", fontsize=9.0, color="#222222")

    lr_auc = results["models_5fold_cv"]["logistic_regression"]["roc_auc"]
    dt_auc = results["models_5fold_cv"]["decision_tree_depth4"]["roc_auc"]
    fig.suptitle(
        f"探索性预测建模（N=2,096）：逻辑回归 5折CV AUC={lr_auc:.3f} | 决策树 AUC={dt_auc:.3f}",
        fontsize=13, fontweight="bold", y=0.98
    )
    fig.text(
        0.5, 0.01,
        "注：基于 comments_analysis.csv（同步导出 05_weka/cocoa_comments_model.arff）；*** p<0.001, * p<0.05（卡方检验）；仅反映样本内关联预测，不可外推因果。",
        ha="center", fontsize=8.8, color="#555555"
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(out_png, dpi=220)
    plt.close(fig)


def plot_action_matrix(results: dict, out_png: Path) -> None:
    """绘制任务3第三张商业洞察图：痛点提及广度（提及率%）× 意愿损伤深度（平均意愿降幅）。"""
    items = results["pain_impact_and_odds"]
    xs = [x["mention_rate"] * 100 for x in items]
    ys = [x["willingness_drop"] for x in items]
    sizes = [max(90, x["hits"] * 4.5) for x in items]

    fig, ax = plt.subplots(figsize=(10.2, 6.4), dpi=220)
    fig.patch.set_facecolor("white")

    x_mid = 5.0
    y_mid = 0.35

    ax.axvspan(x_mid, 12.2, ymin=y_mid / 0.63, ymax=1.0, color="#FDECEC", alpha=0.45, zorder=0)
    ax.axvspan(0, x_mid, ymin=y_mid / 0.63, ymax=1.0, color="#FFF4E5", alpha=0.45, zorder=0)
    ax.axvline(x_mid, color="#777777", linestyle="--", linewidth=1.0, zorder=1)
    ax.axhline(y_mid, color="#777777", linestyle="--", linewidth=1.0, zorder=1)

    palette = []
    for x, y in zip(xs, ys):
        if x >= x_mid and y >= y_mid:
            palette.append("#B23A2E")
        elif x < x_mid and y >= y_mid:
            palette.append("#D97724")
        else:
            palette.append("#3E6B89")

    ax.scatter(xs, ys, s=sizes, c=palette, alpha=0.84, edgecolors="#222222", linewidths=1.0, zorder=3)

    offsets = {
        "甜腻糊嘴": (-1.35, 0.065),
        "肠胃不适": (0.35, -0.015),
        "苦涩怪味": (0.38, -0.015),
        "价格嫌贵": (-1.35, 0.025),
        "寡淡无味": (-0.65, 0.045),
        "门店体验": (0.35, -0.025),
        "失眠心悸": (-1.15, -0.055),
        "热量焦虑": (0.35, -0.020),
        "周边规则": (0.35, 0.015),
    }
    for item, x, y in zip(items, xs, ys):
        dx, dy = offsets.get(item["short_label"], (0.2, 0.01))
        ax.annotate(
            f"{item['short_label']}\n({x:.1f}%, -{y:.2f})",
            xy=(x, y),
            xytext=(x + dx, y + dy),
            fontsize=9.2,
            fontweight="bold" if y >= y_mid else "normal",
            color="#1F1F1F",
            arrowprops=dict(arrowstyle="-", color="#888888", lw=0.7, shrinkA=2, shrinkB=4),
            zorder=4,
        )

    ax.text(11.9, 0.59, "【高广度 × 高损伤】P0 核心拦截区\n甜腻为总枢纽；云漫防肠胃、橙巧管苦味预期",
            ha="right", va="top", fontsize=9.2, color="#8E2219",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#B23A2E", alpha=0.88))
    ax.text(0.35, 0.59, "【低广度 × 高损伤】P1 精准补偿区\n价格嫌贵（黑森林13.7%）需强化价值感表达",
            ha="left", va="top", fontsize=9.2, color="#9A4E0C",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#D97724", alpha=0.88))
    ax.text(0.35, 0.04, "【低损伤/专项区】P2 规则透明与预期提示\n周边规则（失落情绪高但未直接劝退意愿）需公告置顶",
            ha="left", va="bottom", fontsize=9.0, color="#264C66",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#3E6B89", alpha=0.88))

    ax.set_xlim(0, 12.2)
    ax.set_ylim(0.0, 0.63)
    ax.set_xlabel("全量样本痛点提及率（%，N=2,096，p≥0.50）", fontsize=10.8)
    ax.set_ylabel("意愿损伤幅度 Δ意愿（未命中均值 − 命中均值，0–2 尺度）", fontsize=10.8)
    ax.set_title("图 03 痛点提及广度 × 意愿损伤深度行动优先级矩阵", fontsize=13, fontweight="bold", pad=12)
    ax.grid(True, linestyle=":", alpha=0.45)

    fig.text(
        0.5, 0.012,
        "注：气泡大小对应命中评论数（42–228条）；意愿为 Jev 连续分（0–2），仅衡量文本表达尝试/复购意愿差异，非真实销售转化。",
        ha="center", fontsize=8.8, color="#555555"
    )
    plt.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(out_png, dpi=220)
    plt.close(fig)


def main() -> None:
    df = pd.read_csv("05_tableau/comments_analysis.csv")
    os.makedirs("05_weka", exist_ok=True)
    export_weka_arff(df, Path("05_weka/cocoa_comments_model.arff"))
    results = run_predictive_exploration(df)
    Path("05_weka/predictive_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    plot_weka_importance(results, Path("05_weka/weka_feature_importance.png"))
    plot_action_matrix(results, Path("05_tableau/03痛点提及率与意愿落差行动矩阵.png"))
    print("Done! Logistic AUC:", round(results["models_5fold_cv"]["logistic_regression"]["roc_auc"], 4),
          "Tree AUC:", round(results["models_5fold_cv"]["decision_tree_depth4"]["roc_auc"], 4))


if __name__ == "__main__":
    main()
