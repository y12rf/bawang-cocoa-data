# -*- coding: utf-8 -*-
"""
第三阶段：Gephi 社会网络分析构建与学术级可视化脚本 (build_gephi_networks.py)
字体：Noto Serif SC (思源宋体)
输出目录：04_gephi/
"""
import itertools
import json
import math
import os
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import matplotlib
import matplotlib.font_manager as fm
import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Polygon
import networkx as nx
import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

def setup_noto_serif_sc():
    os.makedirs("tmp/fonts", exist_ok=True)
    reg_p, bold_p = "tmp/fonts/NotoSerifSC-Regular.ttf", "tmp/fonts/NotoSerifSC-Bold.ttf"
    if not (os.path.exists(reg_p) and os.path.exists(bold_p)):
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        vf = TTFont("C:/Windows/Fonts/NotoSerifSC-VF.ttf")
        for w, sname, fp in [(500, "Regular", reg_p), (700, "Bold", bold_p)]:
            inst = instantiateVariableFont(vf, {"wght": w})
            inst["OS/2"].usWeightClass = 400 if w == 500 else 700
            inst["OS/2"].fsSelection = (inst["OS/2"].fsSelection & ~0x21) | (0x20 if w == 700 else 0x40)
            inst["head"].macStyle = 1 if w == 700 else 0
            for rec in inst["name"].names:
                if rec.nameID in (1, 16):
                    rec.string = "Noto Serif SC Static".encode(rec.getEncoding())
                elif rec.nameID in (2, 17):
                    rec.string = sname.encode(rec.getEncoding())
            inst.save(fp)
    fm.fontManager.addfont(reg_p)
    fm.fontManager.addfont(bold_p)
    matplotlib.rcParams["font.family"] = "Noto Serif SC Static"
    matplotlib.rcParams["axes.unicode_minus"] = False

setup_noto_serif_sc()

OUT_DIR = "04_gephi"
os.makedirs(OUT_DIR, exist_ok=True)


PALETTE_HEX = {
    "Product": "#1B4965",      # 深海黛蓝：核心单品
    "PainPoint": "#B23A3A",    # 学术朱砂红：Jev 9大核心痛点
    "SellingPoint": "#2D6A4F", # 松石墨绿：正向卖点与IP周边
    "SpecFlavor": "#C87D28",   # 赭石琥珀：点单甜度/冰度/配料特征
    "Symptom": "#6C4B82",      # 暮山紫：具象负面体感/梗
    "Competitor": "#5C677D",   # 铁灰蓝：对标竞品
}

COMM_HULL_COLORS = [
    ("#B23A3A", "簇 I：甜腻/高热量/奶盖与竞品对比簇"),
    ("#C87D28", "簇 II：橙巧可可 × 39感冒灵苦涩怪味簇"),
    ("#2D6A4F", "簇 III：萌趣趣联名周边 × 门店断货核销簇"),
    ("#1B4965", "簇 IV：云漫可可 × 普洱茶底腹泻失眠簇"),
]


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def community_clustered_layout(G: nx.Graph, comms: list) -> dict:
    comm_centers = [
        (-0.42, -0.22),
        (0.50, 0.34),
        (0.48, -0.42),
        (-0.38, 0.46),
    ]
    pos = {}
    for cid, cset in enumerate(comms):
        subG = G.subgraph(cset)
        cx, cy = comm_centers[cid % len(comm_centers)]
        sub_pos = nx.kamada_kawai_layout(subG) if len(subG) > 2 else nx.spring_layout(subG, seed=42)
        coords = np.array([sub_pos[n] for n in subG.nodes()], dtype=float)
        coords -= coords.mean(axis=0)
        max_r = np.max(np.linalg.norm(coords, axis=1)) if len(coords) > 1 else 1.0
        radius = 0.34 if len(subG) >= 8 else 0.23
        if max_r > 0:
            coords = coords / max_r * radius
        for idx, n in enumerate(subG.nodes()):
            pos[n] = np.array([cx + coords[idx, 0], cy + coords[idx, 1]])

    nodes = list(G.nodes())
    coords = np.array([pos[n] for n in nodes], dtype=float)
    min_dist = 0.21
    for _ in range(160):
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                diff = coords[i] - coords[j]
                dist = np.linalg.norm(diff)
                if dist < min_dist:
                    if dist < 1e-5:
                        diff = np.random.uniform(-0.01, 0.01, size=2)
                        dist = np.linalg.norm(diff)
                    push = (min_dist - dist) * 0.55 * (diff / dist)
                    coords[i] += push
                    coords[j] -= push

    coords -= coords.mean(axis=0)
    max_abs = np.max(np.abs(coords))
    if max_abs > 0:
        coords = coords / max_abs * 0.82
    return {nodes[i]: (float(coords[i, 0]), float(coords[i, 1])) for i in range(len(nodes))}


def export_styled_gexf(G: nx.Graph, pos: dict, out_path: str, directed: bool = False):
    root = ET.Element(
        "gexf",
        {
            "xmlns": "http://www.gexf.net/1.3",
            "xmlns:viz": "http://www.gexf.net/1.3/viz",
            "version": "1.3",
        },
    )
    meta = ET.SubElement(root, "meta", {"lastmodifieddate": "2026-11-04"})
    ET.SubElement(meta, "creator").text = "BigDataMarketing_Jev_Gephi_Pipeline"
    graph_el = ET.SubElement(
        root,
        "graph",
        {"defaultedgetype": "directed" if directed else "undirected", "mode": "static"},
    )

    attrs_n = ET.SubElement(graph_el, "attributes", {"class": "node"})
    node_attr_keys = [
        ("category", "string"),
        ("community", "integer"),
        ("weighted_degree", "float"),
        ("betweenness", "float"),
        ("pagerank", "float"),
        ("mentions", "integer"),
    ]
    for idx, (k, t) in enumerate(node_attr_keys):
        ET.SubElement(attrs_n, "attribute", {"id": str(idx), "title": k, "type": t})

    nodes_el = ET.SubElement(graph_el, "nodes")
    for n, data in G.nodes(data=True):
        n_el = ET.SubElement(nodes_el, "node", {"id": str(n), "label": str(data.get("label", n))})
        attvalues = ET.SubElement(n_el, "attvalues")
        for idx, (k, _) in enumerate(node_attr_keys):
            if k in data:
                ET.SubElement(attvalues, "attvalue", {"for": str(idx), "value": str(data[k])})
        sz = float(data.get("viz_size", 20.0))
        ET.SubElement(n_el, "viz:size", {"value": f"{sz:.2f}"})
        r, g, b = hex_to_rgb(data.get("color", "#1B4965"))
        ET.SubElement(n_el, "viz:color", {"r": str(r), "g": str(g), "b": str(b), "a": "0.92"})
        x, y = pos.get(n, (0.0, 0.0))
        ET.SubElement(
            n_el,
            "viz:position",
            {"x": f"{float(x) * 650:.2f}", "y": f"{float(y) * 650:.2f}", "z": "0.0"},
        )

    edges_el = ET.SubElement(graph_el, "edges")
    for eid, (u, v, edata) in enumerate(G.edges(data=True)):
        w = float(edata.get("weight", 1.0))
        ET.SubElement(
            edges_el,
            "edge",
            {
                "id": str(eid),
                "source": str(u),
                "target": str(v),
                "weight": f"{w:.4f}",
            },
        )

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(out_path, encoding="utf-8", xml_declaration=True)


def draw_curved_edge(ax, p1, p2, color, lw, alpha, rad=0.18, zorder=1):
    patch = FancyArrowPatch(
        posA=p1,
        posB=p2,
        arrowstyle="-",
        connectionstyle=f"arc3,rad={rad}",
        color=color,
        linewidth=lw,
        alpha=alpha,
        zorder=zorder,
        capstyle="round",
    )
    ax.add_patch(patch)


def build_network_1(comm_df: pd.DataFrame):
    pain_map = {
        "p_sweet_greasy_prob": ("痛点:甜腻糊嘴", "PainPoint"),
        "p_bitter_weird_prob": ("痛点:苦涩怪味", "PainPoint"),
        "p_stomach_prob": ("痛点:肠胃腹泻", "PainPoint"),
        "p_calorie_prob": ("痛点:热量焦虑", "PainPoint"),
        "p_price_prob": ("痛点:价格嫌贵", "PainPoint"),
        "p_service_bad_prob": ("痛点:门店体验差", "PainPoint"),
        "p_bland_watery_prob": ("痛点:寡淡如水", "PainPoint"),
        "p_merch_scarce_prob": ("痛点:周边断货", "PainPoint"),
        "p_insomnia_prob": ("痛点:失眠心悸", "PainPoint"),
    }

    prod_map = {
        "yunman": ("云漫可可", "Product"),
        "chengqiao": ("橙巧可可", "Product"),
        "heisenlin": ("可可黑森林", "Product"),
    }

    concept_patterns = [
        ("微糖/不加糖", "SpecFlavor", re.compile(r"微糖|不另外加糖|无糖|三分糖|少糖")),
        ("去冰/少冰", "SpecFlavor", re.compile(r"去冰|少冰|正常冰|冰的|冰款")),
        ("热饮/温热", "SpecFlavor", re.compile(r"热饮|热的|温的|热可可")),
        ("芝士云顶/奶盖", "SpecFlavor", re.compile(r"奶盖|云顶|芝士|奶油顶|咸酪")),
        ("普洱/茶底味", "SpecFlavor", re.compile(r"普洱|茶底|茶味|茶香|锡兰红茶|乌龙")),
        ("橙香/橙皮丁", "SpecFlavor", re.compile(r"橙子|橙香|橙皮|果肉|柑橘")),
        ("桂花茶冻/小料", "SpecFlavor", re.compile(r"桂花|茶冻|脆波波|小料|爆珠")),
        ("39感冒灵/中药味", "Symptom", re.compile(r"感冒灵|999|39|中药|止咳糖浆|急支糖浆|药味")),
        ("阿华田/高乐高感", "Competitor", re.compile(r"阿华田|高乐高|美禄|巧克力奶|旺仔")),
        ("喜茶/奈雪对比", "Competitor", re.compile(r"喜茶|奈雪|古茗|茶百道|瑞幸|苦巧")),
        ("萌趣趣冰箱贴", "SellingPoint", re.compile(r"冰箱贴|磁吸|盲盒")),
        ("联名挂卡/贴纸", "SellingPoint", re.compile(r"挂卡|小卡|贴纸|徽章|零钱包|周边|包材")),
        ("买一送一/用券", "SpecFlavor", re.compile(r"买一送一|买1送1|免单|半价|优惠券|团购")),
        ("好喝醇厚/回购", "SellingPoint", re.compile(r"好喝|醇厚|浓郁|丝滑|顺滑|惊艳|回购|好顶")),
    ]

    node_mentions = Counter()
    node_category = {}
    edge_weights = Counter()

    for _, r in comm_df.iterrows():
        active_items = {}
        p_choice = r["product_choice"]
        if p_choice in prod_map:
            name, cat = prod_map[p_choice]
            active_items[name] = max(float(r.get("product_conf", 0.8)), 0.6)
            node_category[name] = cat

        for col, (pname, cat) in pain_map.items():
            prob = float(r.get(col, 0.0))
            if prob >= 0.45:
                active_items[pname] = prob
                node_category[pname] = cat

        txt = str(r["clean_comment_text"]) + " " + str(r["父评论内容"])
        for cname, cat, pat in concept_patterns:
            if pat.search(txt):
                active_items[cname] = 0.85
                node_category[cname] = cat

        for item in active_items:
            node_mentions[item] += 1

        items_sorted = sorted(active_items.keys())
        for u, v in itertools.combinations(items_sorted, 2):
            w = math.sqrt(active_items[u] * active_items[v])
            edge_weights[(u, v)] += w

    G = nx.Graph()
    for n, cnt in node_mentions.items():
        if cnt >= 8:
            G.add_node(n, label=n, category=node_category[n], mentions=int(cnt))

    for (u, v), w in edge_weights.items():
        if u in G and v in G and w >= 3.5:
            G.add_edge(u, v, weight=round(float(w), 3))

    comms = list(nx.community.greedy_modularity_communities(G, weight="weight"))
    mod_score = nx.community.modularity(G, comms, weight="weight")
    node_to_comm = {}
    for cid, cset in enumerate(comms):
        for n in cset:
            node_to_comm[n] = cid

    w_deg = dict(G.degree(weight="weight"))
    bet_cent = nx.betweenness_centrality(G, weight=lambda u, v, d: 1.0 / max(d["weight"], 0.1))
    pr_cent = nx.pagerank(G, weight="weight")

    max_wdeg = max(w_deg.values()) if w_deg else 1.0
    for n in G.nodes():
        cid = node_to_comm.get(n, 0)
        cat = G.nodes[n]["category"]
        G.nodes[n]["community"] = int(cid)
        G.nodes[n]["weighted_degree"] = round(float(w_deg[n]), 2)
        G.nodes[n]["betweenness"] = round(float(bet_cent[n]), 4)
        G.nodes[n]["pagerank"] = round(float(pr_cent[n]), 4)
        G.nodes[n]["viz_size"] = round(18.0 + 36.0 * math.sqrt(w_deg[n] / max_wdeg), 2)
        G.nodes[n]["color"] = PALETTE_HEX.get(cat, "#1B4965")

    nodes_rows = [
        {
            "Id": n,
            "Label": n,
            "Category": d["category"],
            "Community_Modularity": d["community"],
            "Mentions": d["mentions"],
            "Weighted_Degree": d["weighted_degree"],
            "Betweenness_Centrality": d["betweenness"],
            "PageRank": d["pagerank"],
            "Color": d["color"],
        }
        for n, d in G.nodes(data=True)
    ]
    edges_rows = [
        {"Source": u, "Target": v, "Type": "Undirected", "Weight": d["weight"]}
        for u, v, d in G.edges(data=True)
    ]

    pd.DataFrame(nodes_rows).sort_values("Weighted_Degree", ascending=False).to_csv(
        os.path.join(OUT_DIR, "net1_cooccurrence_nodes.csv"), index=False, encoding="utf-8-sig"
    )
    pd.DataFrame(edges_rows).sort_values("Weight", ascending=False).to_csv(
        os.path.join(OUT_DIR, "net1_cooccurrence_edges.csv"), index=False, encoding="utf-8-sig"
    )

    pos = community_clustered_layout(G, comms)
    export_styled_gexf(G, pos, os.path.join(OUT_DIR, "net1_pain_semantic_cooccurrence.gexf"), directed=False)

    fig, ax = plt.subplots(figsize=(14.5, 11.2), dpi=300)
    fig.patch.set_facecolor("#FCFBF9")
    ax.set_facecolor("#FCFBF9")

    for cid, cset in enumerate(comms):
        pts = np.array([pos[n] for n in cset], dtype=float)
        hull_col, hull_label = COMM_HULL_COLORS[cid % len(COMM_HULL_COLORS)]
        if len(pts) >= 3:
            center = pts.mean(axis=0)
            expanded = []
            for p in pts:
                for angle in np.linspace(0, 2 * np.pi, 12, endpoint=False):
                    expanded.append(p + np.array([math.cos(angle), math.sin(angle)]) * 0.115)
            expanded = np.array(expanded)
            hull = ConvexHull(expanded)
            poly = Polygon(
                expanded[hull.vertices],
                closed=True,
                facecolor=hull_col,
                edgecolor="none",
                alpha=0.065,
                zorder=0,
            )
            ax.add_patch(poly)
            poly_border = Polygon(
                expanded[hull.vertices],
                closed=True,
                facecolor="none",
                edgecolor=hull_col,
                alpha=0.35,
                linewidth=1.3,
                linestyle="--",
                zorder=0,
            )
            ax.add_patch(poly_border)
            if cid in (0, 2):
                hy = np.min(expanded[hull.vertices, 1]) - 0.042
            else:
                hy = np.max(expanded[hull.vertices, 1]) + 0.042
            ax.text(
                center[0],
                hy,
                hull_label,
                fontsize=10.2,
                fontweight="bold",
                color=hull_col,
                ha="center",
                va="center",
                zorder=2,
            )

    edges_sorted = sorted(G.edges(data=True), key=lambda x: x[2]["weight"])
    max_ew = max(d["weight"] for _, _, d in edges_sorted) if edges_sorted else 1.0
    for u, v, d in edges_sorted:
        w_ratio = d["weight"] / max_ew
        if w_ratio < 0.09:
            continue
        p1 = pos[u]
        p2 = pos[v]
        same_comm = G.nodes[u]["community"] == G.nodes[v]["community"]
        is_pain_edge = G.nodes[u]["category"] == "PainPoint" or G.nodes[v]["category"] == "PainPoint"
        if is_pain_edge and w_ratio > 0.25:
            ecolor = "#B23A3A"
            alpha = min(0.22 + 0.62 * (w_ratio ** 0.8), 0.82)
        elif same_comm:
            ecolor = "#64748B"
            alpha = min(0.16 + 0.50 * (w_ratio ** 0.8), 0.68)
        else:
            ecolor = "#94A3B8"
            alpha = min(0.10 + 0.38 * (w_ratio ** 0.8), 0.48)
        lw = 0.7 + 5.6 * (w_ratio ** 0.88)
        rad = 0.16 if (hash(u + v) % 2 == 0) else -0.16
        draw_curved_edge(ax, p1, p2, color=ecolor, lw=lw, alpha=alpha, rad=rad, zorder=1)

    for n, d in G.nodes(data=True):
        x, y = pos[n]
        sz = (d["viz_size"] ** 1.80) * 1.12
        ax.scatter([x], [y], s=sz * 1.32, c=d["color"], alpha=0.18, edgecolors="none", zorder=3)
        ax.scatter(
            [x],
            [y],
            s=sz,
            c=d["color"],
            edgecolors="#FCFBF9",
            linewidths=2.2,
            alpha=0.96,
            zorder=4,
        )
        fsize = 9.8 + 3.8 * (d["viz_size"] - 18.0) / 36.0
        txt_el = ax.text(
            x,
            y,
            n,
            fontsize=fsize,
            fontweight="bold",
            color="#1E293B",
            ha="center",
            va="center",
            zorder=5,
        )
        txt_el.set_path_effects([patheffects.withStroke(linewidth=3.4, foreground="#FCFBF9")])

    legend_labels = [
        ("核心单品 (Product)", PALETTE_HEX["Product"]),
        ("Jev 识别核心痛点 (Pain Point)", PALETTE_HEX["PainPoint"]),
        ("具象负面症状/梗 (Symptom)", PALETTE_HEX["Symptom"]),
        ("点单规格与风味要素 (Spec & Flavor)", PALETTE_HEX["SpecFlavor"]),
        ("正向卖点与IP周边 (Selling Point)", PALETTE_HEX["SellingPoint"]),
        ("竞品参照物 (Competitor)", PALETTE_HEX["Competitor"]),
    ]
    for lbl, col in legend_labels:
        ax.scatter([], [], c=col, s=140, label=lbl, edgecolors="#FCFBF9", linewidths=1.5)

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.01),
        ncol=3,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#CBD5E1",
        fontsize=10.2,
        title="节点类别图例（节点大小 = 加权度中心性；弧线粗细 = 共现概率强度；虚线框 = Modularity 社区聚类）",
        title_fontsize=10.5,
    )

    ax.set_xlim(-1.08, 1.08)
    ax.set_ylim(-1.05, 1.05)
    ax.set_title(
        f"霸王茶姬可可系列：消费者痛点与高频语义共现网络\n"
        f"基于 Jev 决策模型概率加权与模块度社区发现 (N={G.number_of_nodes()}, E={G.number_of_edges()}, Modularity Q={mod_score:.3f})",
        fontsize=14.5,
        fontweight="bold",
        color="#0F172A",
        pad=14,
    )
    ax.axis("off")
    plt.savefig(os.path.join(OUT_DIR, "fig1_gephi_cooccurrence_network.png"), dpi=300, bbox_inches="tight")
    plt.close()

    return {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "modularity_Q": round(float(mod_score), 4),
        "communities_count": len(comms),
        "communities": [sorted(list(c)) for c in comms],
        "top_weighted_degree": sorted(w_deg.items(), key=lambda x: x[1], reverse=True)[:10],
        "top_betweenness": sorted(bet_cent.items(), key=lambda x: x[1], reverse=True)[:8],
        "top_edges": [
            {"u": u, "v": v, "weight": d["weight"]}
            for u, v, d in sorted(G.edges(data=True), key=lambda x: x[2]["weight"], reverse=True)[:12]
        ],
    }


def build_network_2(comm_df: pd.DataFrame):
    products = {
        "yunman": "云漫可可",
        "chengqiao": "橙巧可可",
        "heisenlin": "可可黑森林",
        "merch_pack": "萌趣趣联名周边",
    }
    pains = {
        "p_sweet_greasy_prob": "痛点:甜腻糊嘴",
        "p_bitter_weird_prob": "痛点:苦涩怪味(感冒灵)",
        "p_stomach_prob": "痛点:肠胃不适(腹泻)",
        "p_calorie_prob": "痛点:热量焦虑",
        "p_price_prob": "痛点:价格嫌贵",
        "p_service_bad_prob": "痛点:门店服务差",
        "p_bland_watery_prob": "痛点:寡淡如水",
        "p_merch_scarce_prob": "痛点:周边断货秒空",
        "p_insomnia_prob": "痛点:咖啡因失眠心悸",
    }

    B = nx.Graph()
    prod_counts = comm_df["product_choice"].value_counts().to_dict()

    for pk, pname in products.items():
        cnt = int(prod_counts.get(pk, 0))
        B.add_node(
            pname,
            label=pname,
            category="Product",
            community=0,
            mentions=cnt,
            viz_size=42.0,
            color="#1B4965",
        )

    for col, pain_name in pains.items():
        hits = int((comm_df[col].astype(float) >= 0.50).sum())
        B.add_node(
            pain_name,
            label=pain_name,
            category="PainPoint",
            community=1,
            mentions=hits,
            viz_size=24.0 + hits * 0.10,
            color="#B23A3A",
        )

    bipartite_rows = []
    for pk, pname in products.items():
        sub = comm_df[comm_df["product_choice"] == pk]
        n_sub = max(len(sub), 1)
        for col, pain_name in pains.items():
            probs = sub[col].astype(float)
            prob_sum = float(probs.sum())
            hit_cnt = int((probs >= 0.50).sum())
            hit_rate = round(hit_cnt / n_sub * 100, 2)
            if prob_sum >= 1.5:
                B.add_edge(
                    pname,
                    pain_name,
                    weight=round(prob_sum, 3),
                    hit_count=hit_cnt,
                    hit_rate_pct=hit_rate,
                )
                bipartite_rows.append(
                    {
                        "Source": pname,
                        "Target": pain_name,
                        "Type": "Undirected",
                        "Weight_ProbSum": round(prob_sum, 3),
                        "Hit_Count_Ge050": hit_cnt,
                        "Product_Sample_Size": n_sub,
                        "Pain_Rate_Within_Product_Pct": hit_rate,
                    }
                )

    w_deg = dict(B.degree(weight="weight"))
    for n in B.nodes():
        B.nodes[n]["weighted_degree"] = round(float(w_deg.get(n, 0.0)), 2)
        B.nodes[n]["betweenness"] = 0.0
        B.nodes[n]["pagerank"] = 0.0

    pos = {}
    prod_list = list(products.values())
    pain_list = sorted(list(pains.values()), key=lambda x: w_deg.get(x, 0), reverse=True)

    for i, p in enumerate(prod_list):
        y = 0.72 - i * (1.44 / max(len(prod_list) - 1, 1))
        pos[p] = (-0.60, y)
    for j, pn in enumerate(pain_list):
        y = 0.88 - j * (1.76 / max(len(pain_list) - 1, 1))
        pos[pn] = (0.46, y)

    export_styled_gexf(B, pos, os.path.join(OUT_DIR, "net2_product_pain_bipartite.gexf"), directed=False)

    nodes_b_df = pd.DataFrame(
        [
            {
                "Id": n,
                "Label": n,
                "Category": d["category"],
                "Mentions": d["mentions"],
                "Weighted_Degree": d["weighted_degree"],
                "Color": d["color"],
            }
            for n, d in B.nodes(data=True)
        ]
    )
    edges_b_df = pd.DataFrame(bipartite_rows).sort_values("Weight_ProbSum", ascending=False)
    nodes_b_df.to_csv(os.path.join(OUT_DIR, "net2_bipartite_nodes.csv"), index=False, encoding="utf-8-sig")
    edges_b_df.to_csv(os.path.join(OUT_DIR, "net2_bipartite_edges.csv"), index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(14.2, 9.6), dpi=300)
    fig.patch.set_facecolor("#FCFBF9")
    ax.set_facecolor("#FCFBF9")

    prod_colors = {
        "云漫可可": "#1B4965",
        "橙巧可可": "#C86D28",
        "可可黑森林": "#2D6A4F",
        "萌趣趣联名周边": "#6C4B82",
    }
    prod_t_offset = {
        "云漫可可": 0.28,
        "橙巧可可": 0.44,
        "可可黑森林": 0.62,
        "萌趣趣联名周边": 0.42,
    }

    max_w = max(r["Weight_ProbSum"] for r in bipartite_rows) if bipartite_rows else 1.0
    t_lin = np.linspace(0.0, 1.0, 80)

    for r in sorted(bipartite_rows, key=lambda x: x["Weight_ProbSum"]):
        u, v, w, rate = r["Source"], r["Target"], r["Weight_ProbSum"], r["Pain_Rate_Within_Product_Pct"]
        if w < 3.0:
            continue
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        ratio = w / max_w
        col = prod_colors.get(u, "#64748B")

        xs = x1 + (x2 - x1) * t_lin
        s_t = 3 * (t_lin ** 2) - 2 * (t_lin ** 3)
        ys = y1 + (y2 - y1) * s_t

        ax.plot(
            xs,
            ys,
            color=col,
            alpha=0.14 + 0.66 * (ratio ** 0.78),
            linewidth=0.9 + 8.2 * ratio,
            zorder=1,
            solid_capstyle="round",
        )
        if rate >= 7.5:
            tp = prod_t_offset.get(u, 0.45)
            mx = x1 + (x2 - x1) * tp
            my = y1 + (y2 - y1) * (3 * tp ** 2 - 2 * tp ** 3)
            ax.text(
                mx,
                my,
                f"{rate:.1f}%",
                fontsize=8.8,
                fontweight="bold",
                color=col,
                ha="center",
                va="center",
                zorder=3,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#FCFBF9", edgecolor=col, linewidth=1.0, alpha=0.94),
            )

    for p in prod_list:
        x, y = pos[p]
        cnt = B.nodes[p]["mentions"]
        col = prod_colors.get(p, "#1B4965")
        ax.scatter([x], [y], s=1850, c=col, alpha=0.18, edgecolors="none", zorder=3)
        ax.scatter([x], [y], s=1350, c=col, edgecolors="#FCFBF9", linewidths=2.5, zorder=4)
        ax.text(
            x - 0.08,
            y,
            f"{p}\n(N={cnt}条)",
            fontsize=11.8,
            fontweight="bold",
            color="#0F172A",
            ha="right",
            va="center",
            zorder=5,
        )

    for pn in pain_list:
        x, y = pos[pn]
        hits = B.nodes[pn]["mentions"]
        wdeg = B.nodes[pn]["weighted_degree"]
        sz = 340 + wdeg * 8.0
        ax.scatter([x], [y], s=sz * 1.3, c="#B23A3A", alpha=0.16, edgecolors="none", zorder=3)
        ax.scatter([x], [y], s=sz, c="#B23A3A", edgecolors="#FCFBF9", linewidths=2.2, zorder=4)
        ax.text(
            x + 0.07,
            y,
            f"{pn}  [全盘命中 {hits} 次 | 单品概率和 {wdeg:.1f}]",
            fontsize=10.6,
            fontweight="bold",
            color="#0F172A",
            ha="left",
            va="center",
            zorder=5,
        )

    ax.set_xlim(-1.10, 1.36)
    ax.set_ylim(-1.05, 1.05)
    ax.set_title(
        "霸王茶姬可可系列：单品 × 九大深层痛点加权二部网络 (Bipartite Network)\n"
        "左侧为单品/周边节点，右侧为 Jev Noul 痛点节点（曲线粗细 = 痛点概率累积权重；标签数字 = 单品内痛点发生率）",
        fontsize=13.5,
        fontweight="bold",
        color="#0F172A",
        pad=14,
    )
    ax.axis("off")
    plt.savefig(os.path.join(OUT_DIR, "fig2_gephi_product_pain_bipartite.png"), dpi=300, bbox_inches="tight")
    plt.close()

    return edges_b_df.head(15).to_dict(orient="records")


def build_network_3(comm_df: pd.DataFrame, author_df: pd.DataFrame, notes_df: pd.DataFrame):
    valid_nids = set(notes_df["笔记ID"])
    all_c = pd.concat(
        [
            comm_df[["笔记ID", "笔记作者", "作者ID", "评论ID", "评论层级", "父评论ID", "评论人昵称", "评论人ID", "是否作者"]],
            author_df[author_df["笔记ID"].isin(valid_nids)][
                ["笔记ID", "笔记作者", "作者ID", "评论ID", "评论层级", "父评论ID", "评论人昵称", "评论人ID", "是否作者"]
            ],
        ],
        ignore_index=True,
    )

    cid_to_user = {}
    uid_to_name = {}
    user_role = {}

    for _, r in notes_df.iterrows():
        aid = r["作者ID"] or r["笔记作者"]
        if aid:
            uid_to_name[aid] = r["笔记作者"] or aid[:8]
            user_role[aid] = "NoteAuthor_KOC"

    for _, r in all_c.iterrows():
        uid = r["评论人ID"] or r["评论人昵称"]
        uname = r["评论人昵称"] or (uid[:8] if uid else "匿名")
        if uid:
            uid_to_name[uid] = uname
            if uid not in user_role:
                user_role[uid] = "Consumer"
        if r["评论ID"] and uid:
            cid_to_user[r["评论ID"]] = uid

    DG = nx.DiGraph()
    edge_counter = Counter()

    for _, r in all_c.iterrows():
        src = r["评论人ID"] or r["评论人昵称"]
        if not src:
            continue
        if r["评论层级"] == "子评论" and r["父评论ID"] in cid_to_user:
            dst = cid_to_user[r["父评论ID"]]
        else:
            dst = r["作者ID"] or r["笔记作者"]
        if dst and src != dst:
            edge_counter[(src, dst)] += 1

    for (u, v), w in edge_counter.items():
        DG.add_edge(u, v, weight=int(w))

    pr = nx.pagerank(DG, weight="weight")
    in_deg = dict(DG.in_degree(weight="weight"))
    out_deg = dict(DG.out_degree(weight="weight"))
    tot_deg = {n: in_deg.get(n, 0) + out_deg.get(n, 0) for n in DG.nodes()}

    for n in DG.nodes():
        role = user_role.get(n, "Consumer")
        DG.nodes[n]["label"] = uid_to_name.get(n, n[:8])
        DG.nodes[n]["category"] = role
        DG.nodes[n]["community"] = 0 if role == "NoteAuthor_KOC" else 1
        DG.nodes[n]["weighted_degree"] = float(tot_deg[n])
        DG.nodes[n]["betweenness"] = float(in_deg.get(n, 0))
        DG.nodes[n]["pagerank"] = round(float(pr.get(n, 0.0)), 6)
        DG.nodes[n]["mentions"] = int(in_deg.get(n, 0))
        DG.nodes[n]["viz_size"] = round(10.0 + min(tot_deg[n] * 1.2, 45.0), 2)
        DG.nodes[n]["color"] = "#1B4965" if role == "NoteAuthor_KOC" else "#2D6A4F"

    nodes_u_rows = [
        {
            "Id": n,
            "Label": DG.nodes[n]["label"],
            "Role": DG.nodes[n]["category"],
            "In_Degree_Weighted": in_deg.get(n, 0),
            "Out_Degree_Weighted": out_deg.get(n, 0),
            "Total_Degree_Weighted": tot_deg.get(n, 0),
            "PageRank": DG.nodes[n]["pagerank"],
        }
        for n in DG.nodes()
    ]
    edges_u_rows = [
        {"Source": u, "Target": v, "Type": "Directed", "Weight": d["weight"]}
        for u, v, d in DG.edges(data=True)
    ]
    pd.DataFrame(nodes_u_rows).sort_values("PageRank", ascending=False).to_csv(
        os.path.join(OUT_DIR, "net3_interaction_nodes.csv"), index=False, encoding="utf-8-sig"
    )
    pd.DataFrame(edges_u_rows).sort_values("Weight", ascending=False).to_csv(
        os.path.join(OUT_DIR, "net3_interaction_edges.csv"), index=False, encoding="utf-8-sig"
    )

    top_nodes = sorted(DG.nodes(), key=lambda x: tot_deg[x], reverse=True)[:120]
    sub_DG = DG.subgraph(top_nodes).copy()
    pos_u = nx.spring_layout(sub_DG.to_undirected(), k=0.85, iterations=200, seed=42)
    export_styled_gexf(sub_DG, pos_u, os.path.join(OUT_DIR, "net3_user_interaction_backbone.gexf"), directed=True)

    return {
        "total_users": DG.number_of_nodes(),
        "total_directed_edges": DG.number_of_edges(),
        "top_koc_by_pagerank": pd.DataFrame(nodes_u_rows)
        .sort_values("PageRank", ascending=False)
        .head(8)
        .to_dict(orient="records"),
    }


def main():
    comm_df = pd.read_csv("03_jev_labeled/comments_jev_clean_labeled.csv", dtype=str).fillna("")
    notes_df = pd.read_csv("03_jev_labeled/notes_jev_clean_labeled.csv", dtype=str).fillna("")
    author_df = pd.read_csv("02_preclean/comments_author_replies.csv", dtype=str).fillna("")

    res1 = build_network_1(comm_df)
    res2 = build_network_2(comm_df)
    res3 = build_network_3(comm_df, author_df, notes_df)

    summary = {
        "network_1_pain_semantic_cooccurrence": res1,
        "network_2_product_pain_bipartite_top_edges": res2,
        "network_3_user_interaction": res3,
    }
    with open(os.path.join(OUT_DIR, "gephi_analysis_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("Rendered Gephi networks with Noto Serif SC successfully.")


if __name__ == "__main__":
    main()
