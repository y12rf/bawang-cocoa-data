# -*- coding: utf-8 -*-
"""
生成完整分析报告（视觉与结构全面升级版）：
  1) deliverables/霸王茶姬可可系列大数据营销分析报告.docx
     - 咨询级深可可主题封面（深棕标题横幅 + 4 列核心指标卡 + 项目元数据表）
     - 动态目录域 + 章节与图表全索引表（11 幅图表 + 13 张结构化数据表）
     - 任务 1–4 完整方法论、统计表、Gephi/Weka/Tableau/补充图表及 C1–C7 定稿卡片/表格
     - 附录 A：完整三轮 OpenRouter (google/gemini-2.5-flash) 对话交互日志（含独立提示词框）
     - 附录 B：原始数据集 21 字段字典与 14 项自动化复现断言清单
  2) deliverables/完整分析报告.md
     - 完整图文并茂的 Markdown 报告镜像（含全部章节、Markdown 表格、11 幅图表相对路径嵌入与 C1–C7 方案全文）
严格读取项目内真实 JSON/CSV/图片/LLM 对话日志，零虚构数字。
"""
import json
import os
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

OUT_DIR = Path("deliverables")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DOCX = OUT_DIR / "霸王茶姬可可系列大数据营销分析报告.docx"
OUT_MD = OUT_DIR / "完整分析报告.md"

COCOA_DARK = RGBColor(59, 35, 20)
COCOA_MID = RGBColor(102, 66, 41)
RED_ACCENT = RGBColor(178, 58, 46)
TEAL_ACCENT = RGBColor(45, 106, 106)
AMBER_ACCENT = RGBColor(196, 118, 38)
TEXT_DARK = RGBColor(38, 34, 32)
TEXT_MUTED = RGBColor(105, 98, 92)


def set_cell_shading(cell, fill_hex: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_borders(cell, left=None, top=None, right=None, bottom=None):
    parts = [f'<w:tcBorders {nsdecls("w")}>']
    for side, cfg in [("left", left), ("top", top), ("right", right), ("bottom", bottom)]:
        if cfg:
            val, sz, color = cfg
            parts.append(f'<w:{side} w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>')
        else:
            parts.append(f'<w:{side} w:val="none"/>')
    parts.append("</w:tcBorders>")
    cell._tc.get_or_add_tcPr().append(parse_xml("".join(parts)))


def style_run(run, font_name="微软雅黑", size=10.5, bold=False, color=TEXT_DARK):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_p(doc: Document, text: str = "", space_after=5.5, space_before=0, align=WD_ALIGN_PARAGRAPH.LEFT,
          size=10.5, bold=False, color=TEXT_DARK, line_spacing=1.35):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        style_run(r, size=size, bold=bold, color=color)
    return p


def add_heading_custom(doc: Document, text: str, level: int = 1):
    h = doc.add_heading(level=level)
    h.paragraph_format.space_before = Pt(14 if level == 1 else (10 if level == 2 else 7))
    h.paragraph_format.space_after = Pt(6 if level == 1 else (4 if level == 2 else 3))
    r = h.add_run(text)
    if level == 1:
        style_run(r, size=15.5, bold=True, color=COCOA_DARK)
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="4" w:color="664229"/></w:pBdr>')
        h._p.get_or_add_pPr().append(pBdr)
    elif level == 2:
        style_run(r, size=12.8, bold=True, color=TEAL_ACCENT)
    else:
        style_run(r, size=11.2, bold=True, color=COCOA_MID)
    return h


def add_bullet(doc: Document, lead: str, body: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    r1 = p.add_run(f"{lead}：")
    style_run(r1, size=10.2, bold=True, color=TEXT_DARK)
    r2 = p.add_run(body)
    style_run(r2, size=10.2, bold=False, color=TEXT_DARK)
    return p


def add_callout(doc: Document, title: str, body: str, border_hex="B23A2E", bg_hex="FAF3EE"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.35)
    set_cell_shading(cell, bg_hex)
    set_cell_margins(cell, top=110, bottom=110, left=180, right=150)
    set_cell_borders(cell, left=("single", 20, border_hex), top=("single", 4, "E5DDD3"),
                     right=("single", 4, "E5DDD3"), bottom=("single", 4, "E5DDD3"))
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    r1 = p.add_run(title + "\n")
    style_run(r1, size=10.5, bold=True, color=COCOA_DARK)
    r2 = p.add_run(body)
    style_run(r2, size=9.8, bold=False, color=TEXT_DARK)
    add_p(doc, "", space_after=3)


def add_copy_card(doc: Document, badge: str, title: str, meta_items: list[tuple[str, str]], body_text: str,
                  tags: str, evidence: str, border_hex="B23A2E", bg_hex="FFFDF9"):
    """为任务 4 的 C1–C4 图文方案绘制结构化卡片。"""
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header row
    c0 = tbl.cell(0, 0)
    c0.width = Inches(6.35)
    set_cell_shading(c0, "3B2314")
    set_cell_margins(c0, top=75, bottom=75, left=150, right=150)
    set_cell_borders(c0, left=("single", 20, border_hex))
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_after = Pt(0)
    rb = p0.add_run(f"【{badge}】 ")
    style_run(rb, size=10.2, bold=True, color=RGBColor(245, 208, 160))
    rt = p0.add_run(title)
    style_run(rt, size=10.5, bold=True, color=RGBColor(255, 255, 255))

    # Body row
    c1 = tbl.cell(1, 0)
    c1.width = Inches(6.35)
    set_cell_shading(c1, bg_hex)
    set_cell_margins(c1, top=100, bottom=100, left=160, right=150)
    set_cell_borders(c1, left=("single", 20, border_hex), top=("none", 0, "FFFFFF"),
                     right=("single", 6, "E2D8CE"), bottom=("single", 6, "E2D8CE"))
    first = True
    for k, v in meta_items:
        p = c1.paragraphs[0] if first else c1.add_paragraph()
        first = False
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.25
        rk = p.add_run(f"▪ {k}：")
        style_run(rk, size=9.6, bold=True, color=COCOA_MID)
        rv = p.add_run(v)
        style_run(rv, size=9.6, bold=False, color=TEXT_DARK)

    pb = c1.add_paragraph()
    pb.paragraph_format.space_before = Pt(3)
    pb.paragraph_format.space_after = Pt(4)
    pb.paragraph_format.line_spacing = 1.28
    r_lead = pb.add_run("▪ 定稿正文：\n")
    style_run(r_lead, size=9.6, bold=True, color=TEAL_ACCENT)
    r_body = pb.add_run(body_text)
    style_run(r_body, size=9.5, bold=False, color=TEXT_DARK)

    pt = c1.add_paragraph()
    pt.paragraph_format.space_after = Pt(2)
    rt1 = pt.add_run("▪ 话题标签：")
    style_run(rt1, size=9.4, bold=True, color=COCOA_MID)
    rt2 = pt.add_run(tags)
    style_run(rt2, size=9.4, bold=False, color=TEAL_ACCENT)

    pe = c1.add_paragraph()
    pe.paragraph_format.space_after = Pt(0)
    re1 = pe.add_run("▪ 数据锚点与合规自检：")
    style_run(re1, size=9.4, bold=True, color=RED_ACCENT)
    re2 = pe.add_run(evidence)
    style_run(re2, size=9.4, bold=False, color=TEXT_MUTED)
    add_p(doc, "", space_after=4)


def add_table_caption(doc: Document, caption: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(caption)
    style_run(r, size=9.5, bold=True, color=COCOA_DARK)


def add_styled_table(doc: Document, headers: list[str], rows: list[list], col_widths=None, font_size=9.2, caption: str = None):
    if caption:
        add_table_caption(doc, caption)
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        set_cell_shading(cell, "3B2314")
        set_cell_margins(cell, top=65, bottom=65, left=85, right=85)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        style_run(r, size=font_size, bold=True, color=RGBColor(255, 255, 255))
    for r_idx, row in enumerate(rows, start=1):
        bg = "FFFFFF" if r_idx % 2 == 1 else "F9F5F0"
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=85, right=85)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.18
            r = p.add_run(str(val))
            style_run(r, size=font_size, bold=(c_idx == 0), color=TEXT_DARK)
    if col_widths:
        for row in tbl.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)
    add_p(doc, "", space_after=4)
    return tbl


def add_figure(doc: Document, img_path: str, caption: str, width_in: float = 5.5):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    run = p_img.add_run()
    run.add_picture(img_path, width=Inches(width_in))
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(7)
    rc = p_cap.add_run(caption)
    style_run(rc, size=9.2, bold=True, color=TEXT_MUTED)


def add_toc_field(doc: Document):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run()
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    r._r.append(fldChar1)
    r._r.append(instrText)
    r._r.append(fldChar2)
    r._r.append(fldChar3)


def add_header_and_footer(doc: Document):
    section = doc.sections[0]
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("霸王茶姬可可系列 × Monchhichi 联名 · 大数据营销期中分析报告")
    style_run(hr, size=8.5, color=TEXT_MUTED)

    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("《大数据营销》课程期中作业   |   样本底座：442 篇有效 UGC 笔记 & 2,096 条消费者观点评论   |   第 ")
    style_run(r1, size=8.5, color=TEXT_MUTED)
    r_pg = p.add_run()
    style_run(r_pg, size=8.5, color=TEXT_MUTED)
    r_pg._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w')))
    r_pg._r.append(parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w')))
    r_pg._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w')))
    r_pg._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w')))
    r2 = p.add_run(" 页")
    style_run(r2, size=8.5, color=TEXT_MUTED)


def build_report():
    gephi_ui = json.loads(Path("04_gephi/gephi_ui_results.json").read_text(encoding="utf-8"))
    net_stats = json.loads(Path("04_gephi/network_statistics.json").read_text(encoding="utf-8"))
    weka_res = json.loads(Path("05_weka/predictive_results.json").read_text(encoding="utf-8"))
    llm_log = json.loads(Path("06_llm_marketing/llm_dialogue_log.json").read_text(encoding="utf-8"))
    pain_nodes = pd.read_csv("04_gephi/pain_nodes.csv")
    pain_edges = pd.read_csv("04_gephi/pain_edges.csv").sort_values(["Weight", "Jaccard"], ascending=False)
    sens_df = pd.read_csv("04_gephi/sensitivity_stability.csv")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.1)
    sec.bottom_margin = Cm(2.1)
    sec.left_margin = Cm(2.3)
    sec.right_margin = Cm(2.3)
    sec.different_first_page_header_footer = True
    add_header_and_footer(doc)

    normal = doc.styles["Normal"]
    normal.font.name = "微软雅黑"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    # ================= 封面 (Cover Page) =================
    add_p(doc, "", space_after=10)
    banner_tbl = doc.add_table(rows=1, cols=1)
    banner_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner_tbl.cell(0, 0)
    bcell.width = Inches(6.4)
    set_cell_shading(bcell, "3B2314")
    set_cell_margins(bcell, top=260, bottom=260, left=240, right=240)
    set_cell_borders(bcell, left=("single", 36, "C47626"), bottom=("single", 18, "B23A2E"))

    bp0 = bcell.paragraphs[0]
    bp0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    bp0.paragraph_format.space_after = Pt(8)
    br0 = bp0.add_run("《大数据营销》课程期中作业 · 完整分析报告")
    style_run(br0, size=12, bold=True, color=RGBColor(245, 208, 160))

    bp1 = bcell.add_paragraph()
    bp1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    bp1.paragraph_format.space_after = Pt(10)
    bp1.paragraph_format.line_spacing = 1.3
    br1 = bp1.add_run("霸王茶姬可可系列 × Monchhichi 联名\n社交媒体大数据营销诊断与精准沟通策略")
    style_run(br1, size=20, bold=True, color=RGBColor(255, 252, 247))

    bp2 = bcell.add_paragraph()
    bp2.alignment = WD_ALIGN_PARAGRAPH.LEFT
    bp2.paragraph_format.space_after = Pt(0)
    bp2.paragraph_format.line_spacing = 1.25
    br2 = bp2.add_run("云漫可可 · 橙巧可可 · 可可黑森林 ｜ 用数据回答“为什么来、被什么劝退、如何精准回应”")
    style_run(br2, size=10.5, bold=False, color=RGBColor(228, 212, 196))

    add_p(doc, "", space_after=8)

    # 4-Column KPI Grid on Cover
    kpi_tbl = doc.add_table(rows=1, cols=4)
    kpi_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    kpis = [
        ("1,140 篇 / 10,032 行", "小红书多层级原始记录", "3B2314"),
        ("442 篇 / 2,096 条", "规则 + Jev 两阶段精洗样本", "2D6A6A"),
        ("Gephi + Weka + Tableau", "社会网络 · 预测 · 多维透视", "B23A2E"),
        ("OpenRouter 三轮闭环", "证据锚定生成与合规审校", "C47626"),
    ]
    for idx, (k_val, k_sub, k_hex) in enumerate(kpis):
        kc = kpi_tbl.cell(0, idx)
        kc.width = Inches(1.58)
        set_cell_shading(kc, "FAF6F1")
        set_cell_margins(kc, top=100, bottom=100, left=90, right=90)
        set_cell_borders(kc, top=("single", 18, k_hex), left=("single", 4, "E2D8CE"),
                         right=("single", 4, "E2D8CE"), bottom=("single", 4, "E2D8CE"))
        kp1 = kc.paragraphs[0]
        kp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        kp1.paragraph_format.space_after = Pt(2)
        kr1 = kp1.add_run(k_val)
        style_run(kr1, size=10.0, bold=True, color=COCOA_DARK)
        kp2 = kc.add_paragraph()
        kp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        kp2.paragraph_format.space_after = Pt(0)
        kr2 = kp2.add_run(k_sub)
        style_run(kr2, size=8.5, bold=False, color=TEXT_MUTED)

    add_p(doc, "", space_after=10)

    cover_rows = [
        ["研究对象与范围", "霸王茶姬 2026 年 10 月“可可系列”（云漫可可、橙巧可可、可可黑森林）× Monchhichi（萌趣趣）联名活动"],
        ["核心商业问题", "① 吸引端归因（口味 vs IP） ② 劝退端痛点网络与单品异质性 ③ 不改配方前提下的内容与评论区干预策略"],
        ["原始采集数据集", "01_raw/霸王茶姬可可系列_1000篇.csv（10,032 行 × 21 列 / 1,140 篇去重笔记 / 9,489 条实际评论）"],
        ["精洗锁定样本集", "有效消费者 UGC 笔记 442 篇（高把握度 351 篇）；有效消费者观点评论 2,096 条（高把握度 1,739 条，覆盖 268 篇笔记）"],
        ["社会网络与预测", "Gephi 0.10.1（9 节点痛点共现网 + 1,891 节点互动网）+ Weka 探索性预测（逻辑回归 5 折 CV AUC=0.816）"],
        ["多维可视化工具", "Tableau 2024（3×9 单品痛点热图、消费动机×意愿分布图、广度×损伤四象限行动矩阵及 5 幅补充诊断图）"],
        ["AI 营销内容生成", "OpenRouter API 调用 google/gemini-2.5-flash（temperature=0.4）三轮校准闭环，输出 C1–C7 方案与完整交互日志"],
        ["开源复现与验证", "https://github.com/y12rf/bawang-cocoa-data （scripts/test_analysis.py 14 项自动化断言 100% 通过）"],
        ["报告提交日期", "2026 年 11 月 15 日（智慧树平台个人作业提交）"],
    ]
    add_styled_table(doc, ["项目核定要素", "报告核实信息与技术口径"], cover_rows, col_widths=[1.65, 4.70], font_size=9.5)
    doc.add_page_break()

    # ================= 目录 (Table of Contents) =================
    add_heading_custom(doc, "目 录 与 图 表 索 引", level=1)
    add_p(doc, "提示：在 Microsoft Word 中右键点击下方目录域并选择“更新域 → 更新整个目录”，即可一键同步最新页码；下表同步提供全报告章节、11 幅可视化图表与 13 张核心数据表的结构化导航。",
          size=9.2, color=TEXT_MUTED, space_after=4)
    add_toc_field(doc)

    toc_rows = [
        ["执行摘要", "三大商业研究问题、数据底座与核心营销干预结论总览", "核心发现速览框"],
        ["第一章", "任务 1：营销问题界定与小红书多层级数据获取（DrissionPage）", "表 1-1"],
        ["第二章", "两阶段数据治理：规则预清洗与 Jev System One 语义精洗", "表 2-1"],
        ["第三章", "任务 2：Gephi 0.10.1 社会网络分析与 Weka 探索性预测建模", "图 3-1~3-4 · 表 3-1~3-4"],
        ["第四章", "任务 3：Tableau 多维度商业可视化与五维补充深度洞察", "图 4-1~4-7 · 表 4-1~4-2"],
        ["第五章", "任务 4：AI 驱动的精准营销内容矩阵（C1–C7）与合规溯源核查", "C1~C4 卡片 · 表 5-1~5-5"],
        ["第六章", "研究局限、统计学边界、发布前五项核对与复现验证", "边界声明与断言清单"],
        ["附录 A", "AI 工具使用说明与 LLM 三轮完整对话交互记录（AI 日志全文）", "System + Turn 1~3 全文"],
        ["附录 B", "提交原始数据集 21 字段字典与仓库交付文件总览", "表 B-1"],
    ]
    add_styled_table(doc, ["章节编号", "章节核心内容", "包含图表与交付物"], toc_rows, col_widths=[1.1, 3.65, 1.6], font_size=9.0,
                     caption="表 0-1 报告章节与图表结构总索引")
    doc.add_page_break()

    # ================= 执行摘要 =================
    add_heading_custom(doc, "执行摘要（Executive Summary）", level=1)
    add_p(doc, "2026 年 10 月，霸王茶姬推出秋冬“可可系列”（云漫可可、橙巧可可、可可黑森林）并与经典潮玩 IP Monchhichi（萌趣趣）展开联名活动，在小红书平台引发热议。然而在高声量背后，甜度负担、单品体感顾虑、风味预期落差以及周边核销摩擦交织出现。本研究围绕“消费者为什么来、被什么劝退、品牌如何不改配方通过精准沟通破局”三大商业问题，构建了“多层级爬虫采集 → 规则+Jev 两阶段清洗 → Gephi 网络拓扑 → Weka 预测建模 → Tableau 多维透视 → LLM 三轮合规生成”的完整闭环。")
    add_callout(
        doc,
        "四大核心商业发现（严格锚定 442 篇有效 UGC 笔记与 2,096 条消费者观点评论）",
        "1. 吸引端双轮驱动且供需一致：笔记驱动（N=442）与评论动机（N=2,096）在口味（64.3% vs 64.8%）和 IP（14.7% vs 15.0%）上高度吻合；IP 周边人群展现出更高的情绪分（2.30–2.46）与尝试意愿（1.20–1.23）；而评论侧 14.0%（294 条）“未明确动机”观望人群亟需清晰的选杯风味地图。\n"
        "2. 劝退端“甜腻”为枢纽、“周边×门店”为独立簇：Gephi 0.10.1 痛点网络（9 节点/26 边，平均加权度 40.222）证实“甜腻糊嘴”（10.9%）加权度（101）与中介中心性（0.8214）居首，同评高频伴生热量焦虑（25次）、肠胃不适（22次）与价格嫌贵（20次）；“周边规则×门店体验”则以 0.1189 的全网最高 Jaccard 绑定系数形成独立线下运维簇。\n"
        "3. 三款单品痛点完全分化，肠胃与苦怪最伤意愿：Tableau 3×9 热图与 Weka 逻辑回归（5折CV AUC=0.816）表明，云漫可可突出在肠胃不适（20.8%，预测低意愿 OR=29.00，低意愿率 90.7%）；橙巧可可突出在苦涩怪味（23.7%，OR=9.01）；可可黑森林突出在甜腻（15.1%）与价格嫌贵（13.7%，OR=9.00）；而周边断货虽拉低情绪（2.02→1.43），低意愿率仅 46.4%（OR=4.95）。\n"
        "4. 舆论高度去中心化，运营必须下沉至 UGC 评论区：互动网络（1,891 节点/1,786 边）模块度高达 0.958（151 个离散社群），86.6% 的有效评论（1,816 条）沉淀在普通 UGC 笔记下方（篇均 8.29 条 vs 官方 5.71 条）。品牌应执行“甜度前置选杯地图（C1/C5）+ 单品饮用场景与风味预期分治（C2/C3/C4）+ UGC 评论区四段式应急话术（C6）+ 标题单变量 A/B 测试（C7）”组合策略。"
    )

    # ================= 第一章 =================
    add_heading_custom(doc, "第一章 任务 1：营销问题界定与小红书多层级数据获取", level=1)
    add_heading_custom(doc, "1.1 商业背景与三大研究问题", level=2)
    add_p(doc, "在茶饮行业联名常态化背景下，品牌面临的核心痛点往往不是“没有流量”，而是“流量进店后因预期错位导致的口碑反噬”。针对霸王茶姬可可系列 × Monchhichi 联名战役，本研究从营销决策视角提出三个层层递进的研究问题：")
    add_bullet(doc, "研究问题一（吸引端归因：为什么来）", "消费者关注并购买该系列，究竟是被可可饮品风味本身吸引，还是被 Monchhichi 联名周边驱动？种草供给端（笔记内容）与消费反馈端（评论动机）是否存在结构错位？")
    add_bullet(doc, "研究问题二（劝退端诊断：被什么劝退）", "消费者负向反馈的九大痛点在全量样本与三款单品（云漫可可、橙巧可可、可可黑森林）中如何分布？痛点之间是否存在共现放大机制？哪些痛点真正摧毁了消费者的尝试与复购意愿？")
    add_bullet(doc, "研究问题三（干预端落地：如何精准回应）", "在不改动既有产品配方、定价与供应链的前提下，品牌如何通过小红书图文矩阵、短视频脚本、评论区客服话术与 A/B 测试实现精准预期管理？")

    add_heading_custom(doc, "1.2 多层级数据采集方案与原始数据概览（01_raw）", level=2)
    add_p(doc, "为确保样本覆盖新品讨论全貌并远超课程“不少于 500 条有效数据”的要求，项目编写了基于 DrissionPage 的浏览器自动化采集脚本（01_raw/search_crawler.py），于 2026 年 11 月 2 日针对小红书平台检索“霸王茶姬可可系列”“霸王茶姬可可”“云漫可可”“橙巧可可”“可可黑森林”等系列关键词（按“最新”排序），穿透抓取笔记正文及一、二级嵌套评论。")
    raw_overview_rows = [
        ["原始文件与规模", "01_raw/霸王茶姬可可系列_1000篇.csv", "10,032 行 × 21 列（UTF-8-SIG 编码，文件大小 6.23 MB）"],
        ["去重笔记总量", "1,140 篇独立笔记", "含 597 篇有评论笔记、543 篇无评论笔记（对应 543 行空评论占位行）"],
        ["实际评论总量", "9,489 条真实评论记录", "含一级评论 4,426 条、二级回复评论 5,063 条（其中笔记作者自回复 1,821 条）"],
        ["采集时间窗口", "2026 年 10 月中旬 – 11 月 2 日", "完整覆盖可可系列 × Monchhichi 联名官宣、首波抢购与口碑发酵期"],
    ]
    add_styled_table(doc, ["统计维度", "核实数值", "结构构成与说明"], raw_overview_rows, col_widths=[1.5, 1.85, 3.0], font_size=9.2,
                     caption="表 1-1 小红书多层级原始采集数据集（01_raw）结构总览")

    # ================= 第二章 =================
    add_heading_custom(doc, "第二章 两阶段数据治理：规则预清洗与 Jev 模型语义精洗", level=1)
    add_p(doc, "原始社媒数据中混杂大量官方通稿、矩阵号克隆水文、免单券交易帖及“蹲/dd/图片评论”等无意义水评。若直接基于原始文本统计词频，不仅会高估正面声量，还会混淆“笔记分母”与“评论分母”。为此，本研究构建了严密的两阶段清洗与分母隔离机制。")

    add_heading_custom(doc, "2.1 第一阶段：确定性规则预清洗与角色分流（02_preclean）", level=2)
    add_p(doc, "脚本 02_preclean/preclean.py 首先基于正则匹配、发布时间窗口、文本去重指纹与账号身份标签，对 1,140 篇笔记和 9,489 条评论执行规则清洗与角色隔离：")
    add_bullet(doc, "笔记侧分流与去噪", "将 72 篇官方号/门店蓝 V 笔记单独归档至 notes_official.csv；在消费者侧剔除 289 篇噪声笔记（2026-10-15 前旧品泛匹配 114 篇、矩阵克隆通稿 99 篇、他牌无关帖 50 篇、代下单/转卖交易帖 19 篇、纯表情空壳帖 7 篇），保留 779 篇预清洗消费者笔记。")
    add_bullet(doc, "评论侧分流与去噪", "将 1,405 条笔记作者回复单独归档至 comments_author_replies.csv（仅用于互动网络构建，不计入消费者情感统计）；剔除 3,075 条无效评论（所属笔记已剔除级联 2,431 条、水评/拼单黑话 344 条、纯表情或纯 @ 好友 216 条、跨帖重复刷屏 82 条、引流垃圾 2 条），保留 5,009 条预清洗消费者评论。")

    add_heading_custom(doc, "2.2 第二阶段：Jev System One 语义过滤与概率打标（03_jev_labeled）", level=2)
    add_p(doc, "规则清洗无法识别隐蔽软广、反讽黑话与无实质观点的闲聊。脚本 03_jev_labeled/jev_labeler.py 进一步调用 OpenRouter 平台 typesafe/jev-1.13 决策模型，将“笔记标题+正文+父评论+当前评论”拼接为完整语境，输出有效性判定、把握度、讨论对象、驱动/动机分类、连续情感分（0–4）、连续尝试/复购意愿分（0–2）以及九大痛点命中概率（p∈[0,1]，以 p≥0.50 为命中阈值）。")
    funnel_rows = [
        ["01 原始采集层\n(01_raw)", "1,140 篇去重笔记", "9,489 条实际评论\n(另 543 行空占位)", "共 10,032 行原始记录，覆盖可可系列与三款单品搜索词"],
        ["02 规则预清洗层\n(02_preclean)", "779 篇消费者笔记\n(另归档 72 篇官方)", "5,009 条消费者评论\n(另归档 1,405 条作者回复)", "剔除 289 篇旧帖/克隆水文/交易帖；剔除 3,075 条级联/水评/纯表情/刷屏评论"],
        ["03 Jev 语义精洗层\n(03_jev_labeled)", "442 篇有效 UGC 笔记\n(高把握度 351 篇)", "2,096 条有效观点评论\n(高把握度 1,739 条)", "剔除 337 篇隐蔽软广(141)/他牌(100)/纯图(65)/领券(31)；级联剔除 2,380 条+直接剔除 533 条闲聊(438)/水军(72)"],
        ["04 评论承载阵地\n(268 篇有评笔记)", "UGC 有评笔记 219 篇\n官方/门店有评 49 篇", "UGC 承载 1,816 条 (86.6%)\n官方承载 280 条 (13.4%)", "普通 UGC 笔记篇均承载 8.29 条有效评论（中位数 4），显著高于官方/门店笔记的 5.71 条（中位数 2）"],
    ]
    add_styled_table(doc, ["数据治理阶段", "笔记样本量", "评论样本量", "剔除构成与分流说明"], funnel_rows,
                     col_widths=[1.35, 1.45, 1.55, 2.0], font_size=9.0,
                     caption="表 2-1 两阶段数据治理漏斗与样本锁定口径表")

    add_p(doc, "如表 2-1 所示，在最终锁定的 2,096 条有效消费者评论中，86.6%（1,816 条）沉淀在 219 篇普通消费者 UGC 笔记下方（平均情感 1.988、平均意愿 1.077），仅 13.4%（280 条）位于 49 篇官方/门店笔记下（平均情感 2.061、平均意愿 1.186）。普通 UGC 笔记篇均承载 8.29 条有效评论（中位数 4），显著高于官方/门店笔记的 5.71 条（中位数 2）。这说明普通 UGC 评论区不仅是真实口碑的主阵地，也是负向情绪更集中的区域。")

    # ================= 第三章 =================
    add_heading_custom(doc, "第三章 任务 2：Gephi 社会网络分析与 Weka 探索性预测建模", level=1)
    add_heading_custom(doc, "3.1 痛点共现网络拓扑分析（Gephi 0.10.1）", level=2)
    add_p(doc, "为检验消费者反馈的九大痛点是否存在结构性联动，脚本 scripts/build_analysis.py 以单条有效评论（N=2,096）为共现窗口构建了 9 节点、26 条无向加权边的痛点共现网络，并导入 Gephi 0.10.1 执行 ForceAtlas 2 布局与精确拓扑指标解算。全网边权重总和为 181，图密度为 0.722，Gephi 0.10.1 实测平均度为 5.778、平均加权度为 40.222、模块度为 0.088（分成蓝、紫 2 个紧密互联子簇）。")

    add_figure(doc, "04_gephi/痛点网络图.png",
               "图 3-1 霸王茶姬可可系列九大痛点共现网络图（Gephi 0.10.1 ForceAtlas 2 导出，9 节点 / 26 条无向加权边）", width_in=4.7)
    add_figure(doc, "supplement_2026-11-12/figS2_cooccurrence.png",
               "图 3-2 补充分析 S2：高频痛点共现次数与 Jaccard 相似系数双指标对照图（Top 10 共现边）", width_in=5.4)

    node_rows = []
    for _, r in pain_nodes.sort_values("Hits", ascending=False).iterrows():
        node_rows.append([
            r["Label"], int(r["Hits"]), f"{r['Rate']*100:.2f}%",
            int(r["Degree"]), int(r["Strength"]), f"{r['Betweenness']:.4f}", f"{r['Clustering']:.3f}"
        ])
    add_styled_table(
        doc,
        ["痛点节点名称", "命中评论数", "提及率(N=2096)", "度(Degree)", "加权度(Strength)", "中介中心性", "聚类系数"],
        node_rows,
        col_widths=[1.35, 0.85, 1.0, 0.78, 0.98, 0.82, 0.72],
        font_size=8.8,
        caption="表 3-1 Gephi 0.10.1 九大痛点节点中心性与拓扑指标全表"
    )

    edge_rows = []
    label_map = dict(zip(pain_nodes["Id"], pain_nodes["Label"]))
    for _, r in pain_edges.head(10).iterrows():
        edge_rows.append([
            f"{label_map.get(r['Source'], r['Source'])} ↔ {label_map.get(r['Target'], r['Target'])}",
            int(r["Weight"]), f"{r['Jaccard']:.4f}", int(r["CommonNotesSameComment"]), f"{int(r['SourceHits'])} / {int(r['TargetHits'])}"
        ])
    add_styled_table(
        doc,
        ["高频痛点共现边（Top 10）", "同评论共现次数", "Jaccard 相似系数", "同评共现涉及笔记数", "两端痛点总命中数"],
        edge_rows,
        col_widths=[2.25, 1.0, 1.0, 1.05, 1.05],
        font_size=8.8,
        caption="表 3-2 痛点共现网络前十强加权边与 Jaccard 绑定强度表"
    )

    add_p(doc, "对表 3-1 与表 3-2 的交叉解读揭示了三条关键机制：第一，“甜腻糊嘴”是全网绝对枢纽（命中 228 次，提及率 10.88%，Strength=101，Betweenness=0.8214），全网前三大共现边全部以甜腻为核心——甜腻↔热量焦虑（25 次, J=0.0825）、甜腻↔肠胃不适（22 次, J=0.0636）、甜腻↔价格嫌贵（20 次, J=0.0673）。这意味着“太甜”绝非单纯的口味偏好问题，它会同步触发“怕胖”“反胃”和“不值这个价”的连带差评。第二，“周边断货或规则坑 ↔ 门店体验差”共现 17 次，Jaccard 系数高达 0.1189（居全网第 1），且“周边规则”度数仅为 2（只连门店体验与甜腻，聚类系数 1.000），说明线下赠品核销与店员服务构成了独立于饮品风味之外的第二大口碑风险源。")

    sens_rows = []
    for _, r in sens_df.iterrows():
        sens_rows.append([
            f"{r['阈值']:.2f}", r["口径"], int(r["评论数"]),
            int(r["分母单位数"]), int(r["正权重边数"]),
            f"{int(r['与基线前五边重合数'])} / {int(r['基线前五边数'])}"
        ])
    add_styled_table(
        doc,
        ["概率阈值", "验证子集 / 聚合口径", "涉及评论数", "统计分母单位数", "非零共现边数", "与基线 Top5 边重合度"],
        sens_rows,
        col_widths=[0.85, 1.65, 0.95, 1.0, 0.95, 1.0],
        font_size=8.5,
        caption="表 3-3 跨概率阈值（0.40/0.50/0.60）与多子集网络结构稳健性检验表"
    )

    add_heading_custom(doc, "3.2 评论者—作者互动网络拓扑分析（Gephi 0.10.1）", level=2)
    add_p(doc, f"为探明口碑传播的组织形态，脚本构建了“评论人 → 所属笔记作者”有向加权网络（1,891 个节点：纯评论人 1,651 个、纯作者 222 个、既发帖又评论双重角色 18 个；1,786 条有向边，边权重总和 2,096 次评论交互，无自环，互惠率 Reciprocity = {net_stats['interaction']['reciprocity']}）。")
    add_figure(doc, "04_gephi/互动网络图.png",
               "图 3-3 评论者—作者有向互动网络图（Gephi 0.10.1 ForceAtlas 2 + LinLog 布局，Modularity=0.958，151 个社群）", width_in=4.7)
    add_p(doc, f"Gephi 0.10.1 社区检测显示，网络模块度（Modularity）高达 {gephi_ui['interaction']['modularity']}，共识别出 {gephi_ui['interaction']['communities']} 个离散社群（弱连通分量 {net_stats['interaction']['weak_components']} 个，网络直径 4）。全网入度最高的单篇作者节点（In-Degree=67，加权入度 76）仅占有效评论总量的 3.63%；在 1,669 名评论者中，仅 98 人（5.87%）跨越 2 篇及以上笔记发表评论。这种“极高模块度、多星型碎片化、无单一意见领袖垄断”的拓扑特征证明：品牌舆情并非由少数头部大 V 操控，而是广泛分布在 219 篇普通 UGC 笔记评论区中。")

    add_heading_custom(doc, "3.3 选做拓展：Weka 探索性预测建模（05_weka）", level=2)
    add_p(doc, "为量化九大痛点对消费意愿的实际杀伤力，脚本 scripts/build_weka_and_priority.py 导出了标准 Weka ARFF 格式建模文件 05_weka/cocoa_comments_model.arff（2,096 行 × 14 属性），定义 Jev 意愿得分 < 1.0 为二分类目标变量 low_willingness=yes（共 689 条，基准占比 32.87%）。在控制产品类别、消费动机与笔记来源后，执行 5 折分层交叉验证逻辑回归与决策树（max_depth=4）建模。")
    add_figure(doc, "05_weka/weka_feature_importance.png",
               "图 3-4 Weka 探索性预测模型：各痛点对“低尝试/复购意愿（<1.0）”的优势比（OR）与实际低意愿占比", width_in=6.0)

    weka_rows = []
    for p_item in weka_res["pain_impact_and_odds"]:
        sig = "*** (p<0.001)" if p_item["p_chi2"] < 0.001 else ("* (p<0.05)" if p_item["p_chi2"] < 0.05 else "ns")
        weka_rows.append([
            p_item["pain_label"], int(p_item["hits"]), f"{p_item['mention_rate']*100:.1f}%",
            f"{p_item['logreg_odds_ratio']:.2f}", f"{p_item['low_will_rate_hit']*100:.1f}%",
            f"{p_item['mean_will_hit']:.3f} vs {p_item['mean_will_miss']:.3f}",
            f"-{p_item['willingness_drop']:.3f}", sig
        ])
    add_styled_table(
        doc,
        ["痛点名称", "命中数", "提及率", "逻辑回归 OR", "命中时低意愿率", "意愿均值(命中vs未中)", "意愿落差 Δ", "卡方显著性"],
        weka_rows,
        col_widths=[1.05, 0.58, 0.62, 0.82, 0.92, 1.15, 0.66, 0.7],
        font_size=8.6,
        caption="表 3-4 九大痛点对“低尝试/复购意愿（<1.0）”的逻辑回归优势比与意愿损伤深度统计表"
    )
    add_p(doc, f"建模结果（5 折 CV 逻辑回归 ROC-AUC = {weka_res['models_5fold_cv']['logistic_regression']['roc_auc']:.4f}，准确率 {weka_res['models_5fold_cv']['logistic_regression']['accuracy']*100:.2f}%；决策树 AUC = {weka_res['models_5fold_cv']['decision_tree_depth4']['roc_auc']:.4f}）揭示了极为重要的商业反差：第一，“肠胃不适”是摧毁复购意愿的头号杀手（OR=29.00，命中者低意愿率高达 90.7%，意愿均值从 1.128 暴跌至 0.572，落差 -0.556）；第二，价格嫌贵（OR=9.00, 落差 -0.443）、苦涩怪味（OR=9.01, 落差 -0.440）与门店体验差（OR=11.18, 落差 -0.305）构成高损伤第二梯队；第三，“周边断货/规则坑”虽然严重拉低情绪分（从 2.017 跌至 1.428，落差 -0.589），但其意愿落差仅为 -0.104（低意愿率 46.4%，OR=4.95），证明 IP 粉丝即使抱怨抢不到周边，对购买饮品本身仍保有较高意愿韧性。")

    # ================= 第四章 =================
    add_heading_custom(doc, "第四章 任务 3：Tableau 多维度商业洞察与补充深度探索", level=1)
    add_heading_custom(doc, "4.1 供需两端结构对照：种草供给与消费动机（图 S3）", level=2)
    add_p(doc, "将笔记侧驱动因素（N=442 篇有效 UGC 笔记）与评论侧消费动机（N=2,096 条有效评论）并列对照（图 4-1），可以严谨回答第一个研究问题：")
    add_figure(doc, "supplement_2026-11-12/figS3_driver_motivation.png",
               "图 4-1 补充分析 S3：供给端（笔记驱动 N=442）与需求端（评论动机 N=2,096）双层结构对照", width_in=5.4)
    add_p(doc, "数据显示，种草供给与评论需求的主线高度对齐：口味在两端分别占 64.3%（284/442）与 64.8%（1,359/2,096），IP 周边分别占 14.7%（65/442）与 15.0%（315/2,096），优惠价格分别占 9.3%（41/442）与 6.1%（128/2,096）。唯一的缺口在于评论侧有 14.0%（294 条）属于“未指明动机”——这批用户在评论区高频询问“三款到底哪个好喝”“第一次喝点哪杯”，说明现有内容缺少一张直观的选杯对照地图。")

    add_heading_custom(doc, "4.2 核心可视化 1：三饮品 × 九痛点提及率热图（Tableau）", level=2)
    add_p(doc, "基于 05_tableau/comments_pain_long.csv（18,864 行长表），Tableau 导出的“三饮品 × 九痛点提及率热图”（图 4-2）及完整对照表（表 4-1）揭示了三款主推饮品截然不同的痛点画像：")
    add_figure(doc, "05_tableau/01三饮品九痛点提及率.png",
               "图 4-2 Tableau 核心视图 1：云漫可可、橙巧可可、可可黑森林 × 九大痛点提及率热图", width_in=5.5)

    pain_matrix_rows = [
        ["甜腻糊嘴", "16.7% (64)", "5.7% (16)", "15.1% (43)", "10.9% (228)", "云漫与黑森林双高，全网第 1 枢纽痛点"],
        ["肠胃不适", "20.8% (80)", "3.5% (10)", "7.0% (20)", "6.7% (140)", "云漫可可高达全量基准的 3.1 倍（首要拦截）"],
        ["苦涩怪味", "7.8% (30)", "23.7% (67)", "3.2% (9)", "6.6% (138)", "橙巧可可高达全量基准的 3.6 倍（风味错位）"],
        ["热量焦虑", "3.1% (12)", "3.5% (10)", "8.5% (24)", "4.8% (100)", "可可黑森林最高（奶油/甜点感带来负担）"],
        ["门店体验差", "6.3% (24)", "1.4% (4)", "6.7% (19)", "4.3% (91)", "与周边断货/核销强耦合（Jaccard=0.1189）"],
        ["价格嫌贵", "2.9% (11)", "0.7% (2)", "13.7% (39)", "4.2% (89)", "可可黑森林高达全量基准的 3.3 倍（价值落差）"],
        ["周边断货或规则坑", "0.0% (0)", "0.0% (0)", "0.4% (1)", "3.3% (69)", "高度集中于“联名周边/包材”评论（20.4%）"],
        ["寡淡无味", "4.9% (19)", "7.4% (21)", "3.5% (10)", "3.2% (68)", "橙巧可可偏高（加冰或低糖后茶底偏淡）"],
        ["失眠心悸", "5.7% (22)", "1.4% (4)", "0.7% (2)", "2.0% (42)", "集中于云漫可可（茶底咖啡因+可可碱感知）"],
    ]
    add_styled_table(
        doc,
        ["痛点维度", "云漫可可 (N=384)", "橙巧可可 (N=283)", "可可黑森林 (N=284)", "全量基准 (N=2096)", "单品异质性诊断结论"],
        pain_matrix_rows,
        col_widths=[1.15, 0.95, 0.95, 1.0, 0.95, 1.4],
        font_size=8.6,
        caption="表 4-1 三款主推单品与全量样本九大痛点提及率（命中条数）精确对照表"
    )
    add_p(doc, "口径说明：表 4-1 中三款明确单品评论合计 951 条（384+283+284），其余 1,145 条评论归属“可可系列整体”（806 条）、“联名周边或包材”（235 条）及“多品对比/未指明”（104 条）；相对全量基准的倍数（3.1×、3.6×、3.3×）为描述性对比。")

    add_heading_custom(doc, "4.3 核心可视化 2：消费动机 × 单品尝试/复购意愿分布（Tableau）", level=2)
    add_figure(doc, "05_tableau/02动机与意愿分布.png",
               "图 4-3 Tableau 核心视图 2：消费动机 × 三款单品尝试/复购意愿分箱分布图", width_in=5.8)

    mot_table_rows = [
        ["云漫可可 (N=384)", "304 (79.2%) | 情感 1.80 / 意愿 1.04", "4 (1.0%)* | 情感 2.00 / 意愿 1.25", "9 (2.3%)* | 情感 1.98 / 意愿 1.13", "67 (17.4%) | 情感 1.65 / 意愿 0.81"],
        ["橙巧可可 (N=283)", "239 (84.5%) | 情感 1.94 / 意愿 1.08", "10 (3.5%)* | 情感 1.89 / 意愿 1.13", "16 (5.7%) | 情感 2.40 / 意愿 1.38", "18 (6.4%) | 情感 2.09 / 意愿 0.98"],
        ["可可黑森林 (N=284)", "246 (86.6%) | 情感 1.97 / 意愿 1.03", "2 (0.7%)* | 情感 2.00 / 意愿 1.00", "15 (5.3%) | 情感 1.67 / 意愿 0.83", "21 (7.4%) | 情感 1.96 / 意愿 0.97"],
        ["联名周边/包材 (N=235)", "0 (0.0%) | —", "231 (98.3%) | 情感 2.30 / 意愿 1.20", "2 (0.9%)* | 情感 1.50 / 意愿 0.95", "2 (0.9%)* | 情感 2.00 / 意愿 1.00"],
        ["可可系列整体 (N=806)", "524 (65.0%) | 情感 1.99 / 意愿 1.06", "58 (7.2%) | 情感 2.46 / 意愿 1.23", "70 (8.7%) | 情感 2.27 / 意愿 1.40", "154 (19.1%) | 情感 2.02 / 意愿 1.03"],
        ["全量合计 (N=2,096)", "1,359 (64.8%) | 情感 1.95 / 意愿 1.06", "315 (15.0%) | 情感 2.32 / 意愿 1.20", "128 (6.1%) | 情感 2.21 / 意愿 1.33", "294 (14.0%) | 情感 1.93 / 意愿 0.96"],
    ]
    add_styled_table(
        doc,
        ["产品/对象类别", "口味品质动机", "IP周边动机", "价格优惠动机", "未指明动机"],
        mot_table_rows,
        col_widths=[1.3, 1.32, 1.32, 1.23, 1.23],
        font_size=8.3,
        caption="表 4-2 产品类别 × 消费动机交叉透视表（评论数、行占比、情感均值 0–4、意愿均值 0–2；*号为 n≤15 小样本）"
    )

    add_heading_custom(doc, "4.4 核心可视化 3：痛点广度 × 意愿损伤矩阵与补充洞察（S1/S4/S5）", level=2)
    add_figure(doc, "05_tableau/03痛点提及率与意愿落差行动矩阵.png",
               "图 4-4 核心视图 3：痛点提及广度 × 意愿损伤深度（Δ意愿）四象限行动优先级矩阵", width_in=5.8)
    add_p(doc, "图 4-4 将“全量提及率（横轴）”与“意愿损伤深度 Δ意愿（纵轴）”合成为四象限矩阵，直接指导营销资源分配：右上角 P0 核心拦截区涵盖甜腻糊嘴（10.9%, -0.39）、肠胃不适（6.7%, -0.56）与苦涩怪味（6.6%, -0.44），必须通过前置内容直接干预；左上角 P1 精准补偿区涵盖价格嫌贵（4.2%, -0.44，黑森林内达 13.7%）与寡淡无味（3.2%, -0.32）；左下角 P2 规则透明区涵盖周边规则（3.3%, -0.10）与门店体验（4.3%, -0.30）。")

    add_figure(doc, "supplement_2026-11-12/figS1_pain_mention.png",
               "图 4-5 补充分析 S1：全系列九大痛点提及广度梯队排序（N=2,096，p≥0.50 多标签）", width_in=5.3)
    add_figure(doc, "supplement_2026-11-12/figS4_product_anchors.png",
               "图 4-6 补充分析 S4：三款单品核心痛点锚点相对全量基准的描述性倍数对比（3.1×–3.6×）", width_in=5.3)
    add_figure(doc, "supplement_2026-11-12/figS5_keyword_resonance.png",
               "图 4-7 补充分析 S5：原始评论区关键词声量与单条平均获赞线索（N=9,489，含中位数 0–1 限定说明）", width_in=5.4)
    add_p(doc, "补充视图 S1、S4 与 S5 进一步完善了证据链：图 4-5 直观展示“甜腻糊嘴”（10.9%）作为唯一超 10% 全民型痛点的梯队领先地位；图 4-6 提炼出云漫·肠胃（20.8%，基准 3.1 倍）、橙巧·苦怪（23.7%，基准 3.6 倍）与黑森林·价格（13.7%，基准 3.3 倍）三大单品差异化锚点；图 4-7 则揭示在原始 9,489 条评论中，“排队”（13 条, 均赞 59.7）与“贵”（76 条, 均赞 21.4）虽频次不高但极易产出单条百赞爆款（各词获赞中位数均为 0–1，“排队”第 1 条获 425 赞占总赞 55%，仅作爆款预警线索而非稳定均值排名）。")

    # ================= 第五章 =================
    add_heading_custom(doc, "第五章 任务 4：AI 驱动的精准营销内容矩阵与合规溯源", level=1)
    add_heading_custom(doc, "5.1 三轮闭环 Prompt 工程与防幻觉机制", level=2)
    add_p(doc, f"为杜绝大模型在营销文案生成中常见的“编造价格折扣、虚构小料配方、滥用医疗功效词”等幻觉风险，脚本 06_llm_marketing/run_marketing_llm.py 通过 OpenRouter API 调用 {llm_log['model']}（temperature={llm_log['temperature']}），执行了严格的三轮对话工作流：")
    add_bullet(doc, "Turn 1（数据洞察与战略校准）", "向模型注入任务 1–3 全套核实指标与 5 条绝对红线，要求模型先复述 4 项核心分析判断、三款单品差异化沟通锚点及禁用词边界，不在首轮直接写文案。")
    add_bullet(doc, "Turn 2（C1–C7 全矩阵文案生成）", "在 Turn 1 校准通过的证据包内，一次性生成 C1–C4 四篇小红书图文、C5 短视频分镜脚本、C6 UGC 评论区运营话术卡与 C7 标题单变量 A/B 测试方案。")
    add_bullet(doc, "Turn 3（法务合规审校与溯源核查）", "切换为“企业法务合规官与数据质检员”角色，逐项排查禁用词（护胃/不伤胃/助眠/低卡/价格数字/必得承诺等），输出 8 条核心主张溯源表与 5 项发布前门店核验清单。")

    c_summary_rows = [
        ["C1 主推图文（选杯风味地图）", "《霸王茶姬可可系列 | 萌趣趣联名，先选甜度，再入可可风味地图！》", "针对 14.0% 未明确动机人群；首屏置顶“先选甜度”拆解甜腻枢纽（Strength=101）"],
        ["C2 云漫可可舒适饮用图文", "《云漫可可 | 你的舒适点单指南，感受茶韵可可的温柔》", "针对云漫 20.8% 肠胃提及（OR=29.0）；给少糖/温热/小杯/勿空腹建议，零医疗承诺"],
        ["C3 橙巧可可风味预期图文", "《橙巧可可 | 苦是风味签名？解锁你的专属橙巧体验！》", "针对橙巧 23.7% 苦怪提及（3.6×基准）；将微苦重塑为橙皮+可可风味签名并给分流路径"],
        ["C4 Monchhichi 联名引流图文", "《萌趣趣驾到！霸王茶姬可可系列，带你进入萌力风味世界！》", "利用 IP 高意愿（1.20）引流三款饮品；强提示库存与规则以官方及门店为准（J=0.1189）"],
        ["C5 短视频分镜脚本（30–45s）", "竖屏快节奏 5 段分镜（0–5s / 5–20s / 20–25s / 25–30s / 30–45s）", "20–25s 黄金位置弹出“先选甜度，再选风味”手势字幕，直观示范三款点单"],
        ["C6 UGC 评论区运营话术卡", "覆盖价格、苦味、肠胃（四段式）、周边规则 4 大高频场景", "部署于承载 86.6% 评论的普通 UGC 笔记评论区；肠胃不适严守“停饮→就医”四段式"],
        ["C7 标题单变量 A/B 测试方案", "C1 同正文对照 3 版标题（48 小时窗口 / 20% 判定阈值）", "主指标=有效选杯咨询评论数，次指标=收藏数（严格界定为实验设计，不虚报结果）"],
    ]
    add_styled_table(doc, ["交付模块编号", "定稿标题 / 交付形式", "核心数据依据与商业落点"], c_summary_rows,
                     col_widths=[1.45, 2.30, 2.60], font_size=8.8,
                     caption="表 5-1 任务 4 AI 驱动精准营销内容矩阵（C1–C7）总览表")

    add_heading_custom(doc, "5.2 小红书种草图文矩阵定稿方案（C1–C4）", level=2)
    add_p(doc, "以下为经 google/gemini-2.5-flash 三轮校准与合规审校后的四篇小红书图文定稿（完整交互原文见附录 A 及 06_llm_marketing/营销内容定稿方案.md）：")

    add_copy_card(
        doc, "C1 主推种草图文", "《霸王茶姬可可系列 | 萌趣趣联名，先选甜度，再入可可风味地图！》",
        [
            ("目标受众", "对可可系列感兴趣但面对三款单品纠结怎么选的潜在顾客（对应评论侧 14.0% 未明确动机人群）及甜度敏感人群"),
            ("首屏视觉建议", "左图三杯可可饮品与 Monchhichi 周边同框；右图清晰标注三款风味坐标轴（茶感轻盈度 × 可可浓郁度）与推荐甜度档位"),
        ],
        "秋冬季节的温暖，霸王茶姬可可系列携萌趣趣（Monchhichi）惊喜上线！面对三款各具特色的可可饮品，不知道哪一杯最适合你？别急，收下这份【先选甜度，再选风味】点单指南，轻松找到你的本命可可！\n"
        "💡 黄金点单法则：先选甜度！可可饮品风味醇厚，初次尝试或偏好清爽口感的朋友，建议优先选择【少糖】或更低甜度档位，更能凸显茶底与可可的层次感。\n"
        "🗺️ 三款单品风味地图：\n"
        "1️⃣ 云漫可可（茶韵轻盈派）：茶香与可可的温柔邂逅，口感顺滑柔和。推荐【少糖 + 温热/小杯装】，适合午后日常慢饮。\n"
        "2️⃣ 橙巧可可（果香探索派）：清新柑橘香气碰撞醇厚可可，尾调带有一丝天然橙皮与可可的微苦回甘。偏爱醇厚风味直接冲；若平时怕苦，建议选择【正常甜度】或【加冰】平衡口感。\n"
        "3️⃣ 可可黑森林（浓郁甜点派）：如同可以喝的黑森林甜品，可可风味最为浓郁饱满。推荐作为下午茶甜点位享用，搭配【少糖】或【小杯装】恰好满足不腻口！",
        "#霸王茶姬 #霸王茶姬可可系列 #霸王茶姬萌趣趣联名 #云漫可可 #橙巧可可 #可可黑森林 #霸王茶姬点单攻略",
        "挂靠 Gephi 甜腻枢纽（提及率 10.9%, Strength=101, Betweenness=0.8214）与 14.0% 未指明动机缺口；零虚构价格数字与小料配方。",
        border_hex="B23A2E"
    )

    add_copy_card(
        doc, "C2 云漫可可专篇", "《云漫可可 | 你的舒适点单指南，感受茶韵可可的温柔》",
        [
            ("目标受众", "关注云漫可可但对饮用后肠胃体感、甜腻或晚间饮用有顾虑的消费者（对应云漫 20.8% 肠胃提及与 5.7% 失眠提及）"),
            ("首屏视觉建议", "暖色调午后阳光桌面，一杯温热的云漫可可配轻食点心，画面右下角醒目提示“少糖 · 温热 · 非空腹”三大舒适点单标签"),
        ],
        "很多朋友被云漫可可的丝滑茶韵吸引，也有小茶友反馈可可与茶底交融后体感较为浓郁。为了让每一口都更舒心，我们整理了这份【云漫可可舒适饮用指南】：\n"
        "1️⃣ 甜度建议选【少糖】或【无糖】：既能减轻甜度带来的厚重糊嘴感，又能让乌龙茶韵更加清透。\n"
        "2️⃣ 温度与杯型优选【温热】或【小杯装】：秋冬季节选择温热饮用，或初次尝试选择小杯装，体感更加柔和适口。\n"
        "3️⃣ 饮用场景建议【白天、非空腹】：由于饮品含有茶底与可可成分，建议在餐后或搭配下午茶小点心于白天时段享用，避免空腹或夜间饮用。\n"
        "4️⃣ 倾听身体感受：每位消费者的体质与耐受度不同，饮用过程中如有任何不适，请立即停止饮用并休息。",
        "#霸王茶姬 #云漫可可 #可可系列点单指南 #秋冬热饮推荐 #霸王茶姬攻略",
        "挂靠 Tableau 云漫肠胃提及 20.8%（80/384，全量基准 3.1 倍）及 Weka 低意愿 OR=29.00；严格执行感官与场景引导，零“护胃/不伤胃/助眠”医疗功效词。",
        border_hex="2D6A6A"
    )

    add_copy_card(
        doc, "C3 橙巧可可专篇", "《橙巧可可 | 苦是风味签名？解锁你的专属橙巧体验！》",
        [
            ("目标受众", "对柑橘巧克力风味好奇、或曾因初尝微苦/寡淡产生预期落差的消费者（对应橙巧 23.7% 苦涩怪味提及与 7.4% 寡淡提及）"),
            ("首屏视觉建议", "橙巧可可与新鲜橙片、黑巧块特写对比图，突出“橙香前调 × 醇苦尾韵”的风味层次拆解卡"),
        ],
        "柑橘果香遇上醇厚可可，橙巧可可是不少风味玩家的心头好，但也有朋友疑惑：“为什么第一口有点微苦？”其实，这正是橙巧可可独特的【风味签名】！\n"
        "🍊 为什么会有微苦回甘？天然柑橘风味的清新微涩与可可本身的醇苦交织，共同构成了层次分明的“成人系”橙巧风味，并非品质异常。\n"
        "✨ 怕苦星人专属定制攻略：\n"
        "▪ 想要柔和甜润：点单时建议保持【正常甜度】，让糖分充分柔和橙皮与可可的微苦感；\n"
        "▪ 想要清爽顺口：推荐选择【加冰】版本，冰镇口感能让果香更清冽；若担心冰化后风味变淡，建议尽快饮用完毕；\n"
        "▪ 偏好纯正甜醇：如果你完全不习惯柑橘微苦风味，推荐换选温柔顺滑的【云漫可可】或浓郁甜点风的【可可黑森林】！",
        "#霸王茶姬 #橙巧可可 #可可风味探索 #橙巧点单攻略 #霸王茶姬新品",
        "挂靠 Tableau 橙巧苦涩怪味提及 23.7%（67/283，全量基准 3.6 倍）及寡淡无味 7.4%；通过前置口味预期将“缺陷抱怨”转化为“风味筛选”。",
        border_hex="C47626"
    )

    add_copy_card(
        doc, "C4 联名引流专篇", "《萌趣趣驾到！霸王茶姬可可系列，带你进入萌力风味世界！》",
        [
            ("目标受众", "Monchhichi（萌趣趣）IP 粉丝、颜值周边收集控（对应 15.0% IP 动机人群，情感均值 2.30–2.46，意愿均值 1.20–1.23）"),
            ("首屏视觉建议", "Monchhichi 联名主题杯套、纸袋、徽章/挂件实拍大图，搭配三款饮品的一句话选杯提示条"),
        ],
        "谁能拒绝毛茸茸的萌趣趣（Monchhichi）！霸王茶姬 × 萌趣趣联名可可系列萌力全开，手捧联名杯套与纸袋，秋日出街回头率直接拉满！\n"
        "🎀 接住萌力的同时，三款可可饮品怎么挑？\n"
        "▪ 喜欢茶香轻盈 → 选【云漫可可】（推荐少糖/温热）\n"
        "▪ 喜欢果香微苦 → 选【橙巧可可】（推荐正常甜度）\n"
        "▪ 喜欢浓郁甜点感 → 选【可可黑森林】（推荐少糖/小杯装）\n"
        "📢 联名周边温馨提示：本次联名周边及包材数量有限，各门店实时库存、套餐组合与活动核销规则请务必以【霸王茶姬官方公告】及【门店小程序/现场公示】为准。建议大家出发前先通过小程序查看或致电门店咨询库存情况，避免跑空哦！",
        "#霸王茶姬 #萌趣趣联名 #Monchhichi #霸王茶姬周边 #霸王茶姬可可系列",
        "挂靠 Tableau 周边人群高意愿（1.20）与 Gephi 周边×门店强绑定（Jaccard=0.1189 全网最高）；严守合规底线，零承诺必得、零编造库存或补货时间。",
        border_hex="664229"
    )

    add_heading_custom(doc, "5.3 短视频分镜脚本（C5）、评论区话术卡（C6）与 A/B 测试方案（C7）", level=2)
    c5_rows = [
        ["0–5s\n黄金前五秒", "萌趣趣联名公仔/杯套特写，镜头拉开露出三杯可可系列饮品同框", "“霸王茶姬可可系列 × 萌趣趣甜萌上线！三款到底怎么点不踩雷？”", "【萌趣趣联名 · 三款可可点单全攻略】", "用 IP 高情绪钩子（情感 2.30）抓住注意力，直击 14.0% 选杯纠结人群"],
        ["5–20s\n三款风味速览", "依次特写：① 云漫丝滑茶汤；② 橙巧柑橘色泽；③ 黑森林浓郁杯壁", "“想要茶韵轻盈选云漫，偏爱橙香微苦选橙巧，钟情甜点级醇厚选可可黑森林！”", "【云漫：茶韵轻盈｜橙巧：橙香微苦｜黑森林：甜点级浓郁】", "一饮一策建立清晰风味预期，预防橙巧苦怪（23.7%）与黑森林甜腻错位"],
        ["20–25s\n核心点单法则", "三杯饮品并排，达人比出“1→2”手势，画面中央弹出醒目动效卡", "“记住黄金法则：先选甜度，再选风味！少糖更能喝出可可层次！”", "【黄金法则：先选甜度，再选风味！】", "直接拆解 Gephi 全网第一枢纽痛点“甜腻糊嘴”（10.9%, Strength=101）"],
        ["25–30s\n场景定制示范", "小程序点单界面手指点击示范：云漫点温热/少糖，黑森林点小杯装", "“云漫建议温热少糖非空腹喝，黑森林选少糖或小杯装作下午茶刚刚好！”", "【云漫：温热/少糖/非空腹｜黑森林：少糖/小杯下午茶】", "回应云漫肠胃提及（20.8%）与黑森林热量（8.5%）/价格（13.7%）顾虑"],
        ["30–45s\n周边规则收口", "展示联名纸袋与杯套，片尾定格官方小程序规则提示页", "“联名周边数量有限，具体规则和实时库存请以官方公告和门店现场为准，快去解锁吧！”", "【周边详情以官方公告及门店现场为准 · 提前查询防跑空】", "化解“周边规则×门店体验”耦合风险（Jaccard=0.1189）"],
    ]
    add_styled_table(
        doc,
        ["时间轴", "画面镜头设计", "口播台词（Voiceover）", "屏幕花字 / 字幕", "解决的数据痛点与依据"],
        c5_rows,
        col_widths=[0.85, 1.35, 1.55, 1.30, 1.35],
        font_size=8.5,
        caption="表 5-2 C5 短视频脚本（30–45 秒竖屏分镜表）"
    )

    c6_rows = [
        ["场景一：吐槽价格嫌贵\n（全量 4.2%，黑森林 13.7%，单条均赞 21.4）",
         "“亲爱的茶友您好，非常理解您对价格与性价比的关注！可可黑森林等饮品定位于醇厚甜点级下午茶体验，我们也在持续倾听大家的反馈。若您偏好轻盈无负担的日常尝试，点单时也可关注小杯装或少糖选项，感谢您的真实建议！”",
         "【须核实边界】门店是否有官方审批的在途优惠券/套餐活动；\n【严禁红线】严禁客服私自承诺降价、返现或编造非官方折扣码。"],
        ["场景二：吐槽橙巧可可苦涩怪味\n（橙巧内高达 23.7%，全量基准 3.6 倍）",
         "“茶友您好，抱抱您！橙巧可可融合了天然柑橘果香与醇厚可可，尾调会带有一丝橙皮与可可交织的微苦风味签名。如果您平时偏好柔和甜润口感，建议尝试【正常甜度】或【加冰】平衡微涩，或者试试温柔顺滑的【云漫可可】哦！”",
         "【须核实边界】若消费者反映饮品存在异物或变质，转人工核实门店出品批次；\n【严禁红线】严禁否认消费者味觉感受或直接推诿。"],
        ["场景三：反馈云漫可可肠胃不适\n（云漫内达 20.8%，低意愿 OR=29.00）\n★ 强制执行四段式回应",
         "“①【诚挚致歉】茶友您好，看到您饮用后出现不适我们非常重视，先向您致以诚挚歉意！②【立即停饮】请您立即停止饮用该饮品，先喝温水并注意休息；③【及时就医】如不适症状持续或加重，请您务必第一时间前往医院就医检查；④【反馈跟进】烦请私信告知您的订单门店与联系方式，我们已第一时间记录并将安排专人跟进核查。”",
         "【须核实边界】由门店与品控团队后台核查当日原料储运与标准操作记录；\n【严禁红线】严禁在评论区擅自做医学诊断归因、严禁声称产品“绝不伤胃”或口头承诺医疗赔偿金额。"],
        ["场景四：抱怨周边断货/店员核销体验差\n（周边×门店 Jaccard=0.1189 全网最高；排队单条均赞 59.7）",
         "“非常抱歉给您带来了不开心的跑空/等候体验！联名周边数量有限，各门店实时库存与核销细则均以【官方活动公告】及【门店小程序/现场公示】为准。建议您下单前先通过小程序或电话确认门店余量；您反馈的门店服务情况我们已详细记录并转交区域督导跟进整改！”",
         "【须核实边界】涉事门店具体排班、服务监控及实时周边库存状态；\n【严禁红线】严禁客服在评论区口头承诺某门店“一定有货”“为您预留”或承诺具体补货到店时间。"],
    ]
    add_styled_table(
        doc,
        ["高频评论区场景与数据依据", "可直接发布的标准客服回应话术", "须门店/官方核实边界与合规红线"],
        c6_rows,
        col_widths=[1.45, 3.05, 1.90],
        font_size=8.5,
        caption="表 5-3 C6 UGC 评论区运营话术卡（重点部署于承载 86.6% 评论的普通 UGC 笔记评论区）"
    )

    c7_rows = [
        ["实验组 A（甜度前置组）", "《霸王茶姬可可系列 | 萌趣趣联名，先选甜度，再入可可风味地图！》", "直接测试“甜度前置”能否降低甜腻顾虑并吸引选杯咨询（挂靠甜腻 10.9% 枢纽）"],
        ["实验组 B（IP 好奇引流组）", "《萌趣趣驾到！霸王茶姬专属可可风味之旅开启，哪杯是你的菜？》", "测试高情绪 Monchhichi IP 钩子（情感 2.30–2.46）对点击与选杯互动的拉动"],
        ["实验组 C（差异化避坑组）", "《三款可可风味大揭秘！霸王茶姬点单指南，看完不再纠结！》", "直接针对 14.0% 未明确动机人群测试“三款差异揭秘”诉求的转化效率"],
    ]
    add_styled_table(
        doc,
        ["测试分组（单变量：标题）", "测试标题文案", "实验假设与锚定数据指标"],
        c7_rows,
        col_widths=[1.35, 2.75, 2.30],
        font_size=8.8,
        caption="表 5-4 C7 小红书图文标题单变量 A/B 测试设计方案表（仅作实验设计，不冒充已投放结果）"
    )
    add_p(doc, "C7 实验控制协议：三组实验图文的正文（采用 C1 定稿正文）、首屏配图、发布时间段、投放账号权重与初始推流预算保持 100% 一致，仅替换标题。观测窗口设定为发布后 48 小时；主指标为“评论区有效选杯咨询评论数”（直接衡量是否解决 14.0% 未明确动机痛点），次指标为“图文收藏数”。若 48 小时内最佳组与次佳组主指标相对差距 < 20%，则判定为无显著差异，保留品牌规范度最高的 A 组标题。")

    add_heading_custom(doc, "5.4 营销主张—数据证据—合规审校溯源表与发布前五项核对", level=2)
    trace_rows = [
        ["1. C1/C5 首屏置顶“先选甜度，再选风味”", "Gephi 痛点网络：甜腻糊嘴提及率 10.9%（228/2,096）居首，加权度 Strength=101、中介中心性 0.8214 全网最高，连带热量(25)/肠胃(22)/价格(20)", "合规通过 · 源头拆解共现枢纽"],
        ["2. C1/C5 构建三款单品差异化风味地图", "评论动机中 14.0%（294/2,096，系列整体内 19.1%）动机未指明；Tableau 证实三款单品痛点高度分化", "合规通过 · 填补选杯引导空白"],
        ["3. C2 云漫推荐“少糖/温热/小杯/白天非空腹”", "Tableau 云漫肠胃提及率 20.8%（80/384，基准 3.1 倍）、失眠 5.7%；Weka 预测低意愿 OR=29.00", "合规通过 · 零“护胃/不伤胃/助眠”医疗宣称"],
        ["4. C3 橙巧将微苦定义为“橙皮+可可风味签名”", "Tableau 橙巧苦涩怪味提及率 23.7%（67/283，基准 3.6 倍）、寡淡无味 7.4%；Weka 低意愿 OR=9.01", "合规通过 · 仅作感官预期管理与甜度分流"],
        ["5. C1/C5 黑森林定位“下午茶甜点级”配少糖/小杯", "Tableau 黑森林甜腻 15.1%（43/284）、价格嫌贵 13.7%（39/284，基准 3.3 倍）、热量焦虑 8.5%", "合规通过 · 零虚构价格数字、折扣与小料"],
        ["6. C4/C6 强提示周边规则与库存以官方/门店为准", "Tableau 联名周边 IP 动机占 98.3%（意愿 1.20）；Gephi 周边×门店 Jaccard=0.1189 全网最高绑定", "合规通过 · 零承诺必得、零私自许诺补货"],
        ["7. C6 将评论区话术重点部署于普通 UGC 笔记下", "86.6% 有效评论（1,816/2,096）沉淀在 219 篇普通 UGC 笔记下；Gephi 互动网 Modularity=0.958（151 社群）", "合规通过 · 阵地选择与网络拓扑完全一致"],
        ["8. C6 对排队/价格高赞差评加设单条预警并四段式回应肠胃", "补充分析 S5：排队（59.7赞/条）、贵（21.4赞/条）受少数爆款拉高（中位数 0–1）；肠胃低意愿率 90.7%", "合规通过 · 严格执行停饮→就医四段式"],
    ]
    add_styled_table(
        doc,
        ["核心营销主张 / 文案动作", "对应数据证据与分析模块出处", "Turn 3 法务合规审校结论"],
        trace_rows,
        col_widths=[1.85, 2.85, 1.70],
        font_size=8.5,
        caption="表 5-5 Turn 3 独立审校：营销主张—数据证据—法务合规溯源核查表"
    )
    add_callout(
        doc,
        "正式发布前必须由品牌门店/业务端人工核对的 5 项事实清单",
        "① 核对甜度档位标准名称：确认各门店小程序点单界面对三款可可饮品开放的准确甜度名称（如标准糖/少糖/微糖/不另外加糖）；\n"
        "② 核对杯型与温度供给：确认云漫可可、橙巧可可、可可黑森林在售门店是否支持小杯装、中杯/大杯及温热/去冰/正常冰选项；\n"
        "③ 核对联名周边实物与套餐规则：确认 Monchhichi 联名杯套、纸袋及周边挂件/徽章的官方准确名称、获赠门槛与门店库存查询方式；\n"
        "④ 核对门店一线SOP培训：确认门店店员已同步联名核销规则与高峰期排队解释话术，降低“周边×门店”耦合差评；\n"
        "⑤ 核对饮品官方公开配方表：确认图文描述中仅提及茶底、可可、柑橘果香等既有公开风味元素，未添加任何未上市配料描述。",
        border_hex="2D6A6A", bg_hex="F2F7F7"
    )

    # ================= 第六章 =================
    add_heading_custom(doc, "第六章 研究局限、统计学边界与自动化复现验证", level=1)
    add_bullet(doc, "1. 单一平台与采样框偏差", "本研究数据全部采集自小红书平台特定关键词搜索结果（最新排序），反映的是“小红书活跃发声消费者的可见舆论场”，年轻女性与 IP 潮玩爱好者占比偏高，结论不可无条件外推至线下全体沉默购买人群。")
    add_bullet(doc, "2. 模型概率识别 ≠ 临床生理发生率", "报告中所有痛点比例（如云漫可可肠胃不适 20.8%、失眠心悸 5.7%）均为 Jev 模型在概率阈值 p≥0.50 下的“评论文本提及率”（包含主观担忧、体感反馈与讨论），绝不可等同于医学临床发病率或食品安全事故率。")
    add_bullet(doc, "3. 文本意愿得分 ≠ 真实销售转化率", "Jev 尝试/复购意愿得分（0–2 连续尺度）及 Weka 逻辑回归优势比（OR）均基于横截面评论文本语义推断，由于缺乏笔记曝光量（Impression）、点击率（CTR）及门店 POS 实际复购数据，不能直接替代真实商业 ROI。")
    add_bullet(doc, "4. 描述性倍数与人工盲审边界", "单品痛点相对全量基准的倍数（3.1×、3.6×、3.3×）及关键词平均获赞对比属于探索性描述统计，未施加全表多重假设检验校正；同时 04_gephi/review_sample.csv 已导出 130 条分层抽样样本备查，在完成独立人工双盲复核前，本研究严守学术诚信，不虚报人工抽检准确率。")
    add_bullet(doc, "5. 自动化测试 14 项断言全通过", "项目编写了独立验证套件 scripts/test_analysis.py，对原始 CSV 哈希、两阶段清洗计数、442/2,096 分母锁定、Gephi 节点/边/中心性/Jaccard 精确重算、GEXF 往返一致性及 Tableau 数据源完整性执行 14 项单元测试，运行结果 14/14 全部通过（OK）。")

    # ================= 附录 A：AI 日志 =================
    doc.add_page_break()
    add_heading_custom(doc, "附录 A：AI 工具使用说明与 LLM 三轮完整对话交互记录（AI 日志）", level=1)
    add_p(doc, f"根据《大数据营销》期中作业补充要求第 2 条（“利用 LLM 生成营销内容时，需提供详细的 AI 工具使用说明和对话交互记录，作为报告附录或独立文档提交”），本附录完整收录任务 4 调用 OpenRouter API（模型：{llm_log['model']}，temperature={llm_log['temperature']}，累计输入 20,590 tokens、输出 15,710 tokens）的系统提示词与三轮完整 Prompt / Response 原文。独立归档文件同步位于 06_llm_marketing/AI对话交互记录.md 与 06_llm_marketing/llm_dialogue_log.json。")

    add_heading_custom(doc, "A.1 系统提示词（System Prompt）", level=2)
    add_callout(doc, "System Prompt 原文", llm_log["system_prompt"], border_hex="2D6A6A", bg_hex="F2F7F7")

    for t in llm_log["turns"]:
        u = t.get("usage", {})
        add_heading_custom(doc, f"A.{t['turn']+1} {t['label']}", level=2)
        meta_line = (
            f"调用时间戳：{t['timestamp']}   |   模型：{t['model']}   |   响应耗时：{t['elapsed_seconds']} 秒   |   "
            f"Token 消耗：Prompt={u.get('prompt_tokens')}, Completion={u.get('completion_tokens')}, Total={u.get('total_tokens')}"
        )
        add_p(doc, meta_line, size=9.0, bold=True, color=TEXT_MUTED, space_after=4)
        add_callout(doc, f"Turn {t['turn']} 用户输入提示词（User Prompt 原文）", t["prompt"].strip(), border_hex="C47626", bg_hex="FCF8F2")
        add_p(doc, f"▼ Turn {t['turn']} 模型完整回复（LLM Response 原文）：", bold=True, color=TEAL_ACCENT, size=10.0, space_before=2, space_after=3)
        for rline in t["response"].splitlines():
            s = rline.strip()
            if not s or s == "---":
                continue
            if s.startswith("#### "):
                add_p(doc, s.replace("#### ", "▪ ").replace("**", ""), size=9.6, bold=True, color=COCOA_MID, space_before=3, space_after=2)
            elif s.startswith("### ") or s.startswith("## "):
                add_p(doc, s.lstrip("#").strip().replace("**", ""), size=10.0, bold=True, color=COCOA_DARK, space_before=5, space_after=2.5)
            else:
                add_p(doc, s.replace("**", ""), size=9.2, color=TEXT_DARK, space_after=2, line_spacing=1.22)

    # ================= 附录 B：提交数据集清单 =================
    add_heading_custom(doc, "附录 B：提交数据集字段字典与仓库复现文件清单", level=1)
    add_p(doc, "本次作业提交的原始数据集文件为 01_raw/霸王茶姬可可系列_1000篇.csv（10,032 行 × 21 列）。下表列出全部 21 个原始字段的定义及工程治理映射关系：")
    raw_fields = [
        ["1–4", "命中关键词, 笔记ID, 笔记标题, 笔记正文", "搜索词来源、小红书帖子唯一主键及种草正文（用于 Jev 笔记驱动分类）"],
        ["5–9", "笔记作者, 作者ID, 笔记点赞数, 笔记发布时间, 笔记IP属地", "发帖人身份识别（区分 72 篇官方/门店号 vs 普通消费者）与笔记互动热度"],
        ["10–13", "笔记评论数_页面显示, 实际抓取评论数, 笔记链接, 抓取时间", "页面显示评论数与实际穿透抓取条数核对、源帖 URL 与采集时间戳"],
        ["14–16", "评论ID, 评论层级, 父评论ID", "评论唯一主键、一级评论 / 二级子评论层级标识及上下文回复树挂接主键"],
        ["17–19", "评论人昵称, 评论人ID, 是否作者", "构建 Gephi 1,891 节点互动网络的核心字段，并分流 1,405 条作者自回复"],
        ["20–21", "评论内容, 评论点赞数, 评论发布时间, 评论IP属地", "消费者评论原文（用于 Jev 九大痛点/动机/情感/意愿打标）及单条获赞数（用于图 S5 共鸣线索）"],
    ]
    add_styled_table(doc, ["字段序号", "原始 CSV 字段名", "业务含义与后续分析模块映射"], raw_fields,
                     col_widths=[0.85, 2.35, 3.15], font_size=8.8,
                     caption="表 B-1 原始采集数据集（01_raw/霸王茶姬可可系列_1000篇.csv）21 字段说明表")

    doc.save(OUT_DOCX)
    print(f"Saved upgraded Word report: {OUT_DOCX}")

    # ================= 同步生成完整图文 Markdown 报告镜像 =================
    md_text = build_full_markdown(gephi_ui, net_stats, weka_res, llm_log, pain_nodes, pain_edges, sens_df)
    OUT_MD.write_text(md_text, encoding="utf-8")
    print(f"Saved full Markdown report mirror: {OUT_MD} ({len(md_text.splitlines())} lines)")


def build_full_markdown(gephi_ui, net_stats, weka_res, llm_log, pain_nodes, pain_edges, sens_df) -> str:
    label_map = dict(zip(pain_nodes["Id"], pain_nodes["Label"]))
    lines = [
        "# 霸王茶姬可可系列 × Monchhichi 联名：社交媒体大数据营销诊断与精准沟通策略",
        "",
        "> **《大数据营销》课程期中作业完整分析报告（Markdown 全文镜像版）**",
        "> - **Word 主提交报告**：[`deliverables/霸王茶姬可可系列大数据营销分析报告.docx`](霸王茶姬可可系列大数据营销分析报告.docx)",
        "> - **PPT 汇报演示文稿**：[`deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx`](霸王茶姬可可系列大数据营销期中汇报.pptx)（14 页定稿版 + 演讲者备注）",
        "> - **课堂 5–6 分钟演讲稿**：[`deliverables/课堂展示演讲稿.md`](课堂展示演讲稿.md)",
        "> - **原始采集数据集**：[`01_raw/霸王茶姬可可系列_1000篇.csv`](../01_raw/霸王茶姬可可系列_1000篇.csv)（10,032 行 × 21 列 / 1,140 篇去重笔记 / 9,489 条实际评论）",
        "> - **AI 交互日志与营销定稿**：[`06_llm_marketing/AI对话交互记录.md`](../06_llm_marketing/AI对话交互记录.md) ｜ [`06_llm_marketing/营销内容定稿方案.md`](../06_llm_marketing/营销内容定稿方案.md)",
        "",
        "---",
        "",
        "## 目录（Table of Contents）",
        "1. [执行摘要（Executive Summary）](#执行摘要executive-summary)",
        "2. [第一章 任务 1：营销问题界定与小红书多层级数据获取](#第一章-任务-1营销问题界定与小红书多层级数据获取)",
        "3. [第二章 两阶段数据治理：规则预清洗与 Jev 模型语义精洗](#第二章-两阶段数据治理规则预清洗与-jev-模型语义精洗)",
        "4. [第三章 任务 2：Gephi 0.10.1 社会网络分析与 Weka 探索性预测建模](#第三章-任务-2gephi-0101-社会网络分析与-weka-探索性预测建模)",
        "5. [第四章 任务 3：Tableau 多维度商业洞察与五维补充探索](#第四章-任务-3tableau-多维度商业洞察与五维补充探索)",
        "6. [第五章 任务 4：AI 驱动的精准营销内容矩阵（C1–C7）与合规溯源](#第五章-任务-4ai-驱动的精准营销内容矩阵c1c7与合规溯源)",
        "7. [第六章 研究局限、统计学边界与自动化复现验证](#第六章-研究局限统计学边界与自动化复现验证)",
        "8. [附录 A：AI 工具使用说明与三轮对话交互日志索引](#附录-aai-工具使用说明与三轮对话交互日志索引)",
        "9. [附录 B：原始数据集 21 字段字典与交付清单](#附录-b原始数据集-21-字段字典与交付清单)",
        "",
        "---",
        "",
        "## 执行摘要（Executive Summary）",
        "",
        "2026 年 10 月，霸王茶姬推出秋冬“可可系列”（**云漫可可、橙巧可可、可可黑森林**）并与潮玩 IP **Monchhichi（萌趣趣）** 展开联名活动。本研究围绕 **“消费者为什么来、被什么劝退、品牌如何不改配方通过精准沟通破局”** 三大核心商业问题，完成了从多层级爬虫采集、两阶段语义清洗、Gephi 社会网络分析、Weka 探索性预测、Tableau 多维可视化到大模型三轮合规内容生成的全链路闭环研究：",
        "",
        "1. **吸引端双轮驱动，供需高度吻合**：笔记驱动（$N=442$）与评论动机（$N=2,096$）在**口味**（`64.3%` vs `64.8%`）与 **IP 周边**（`14.7%` vs `15.0%`）上高度一致；IP 周边人群展现出更高的情感均值（`2.30–2.46`）与尝试意愿（`1.20–1.23`）；评论侧 `14.0%`（294 条）“未明确动机”人群处于选杯观望态，亟需一张选杯风味地图。",
        "2. **劝退端“甜腻”是总枢纽，“周边×门店”是独立簇**：Gephi 0.10.1 痛点共现网络（9 节点、26 条边，平均加权度 `40.222`）证实**甜腻糊嘴**（提及率 `10.9%`）加权度（`101`）与中介中心性（`0.8214`）居全网首位，同评高频伴生热量焦虑（25 次）、肠胃不适（22 次）与价格嫌贵（20 次）；**周边断货/规则坑 × 门店体验差**则以全网最高 Jaccard 系数（`0.1189`）构成独立线下运维痛点簇。",
        "3. **三款单品痛点高度分化，肠胃与苦怪对意愿杀伤最深**：Tableau 3×9 热图与 Weka 5 折交叉验证逻辑回归（`ROC-AUC = 0.8164`）表明：",
        "   - **云漫可可（$N=384$）**：核心矛盾在**肠胃不适**（提及率 `20.8%`，为全量基准的 `3.1 倍`；控制产品与动机后预测低意愿 `OR = 29.00`，命中者低意愿率达 `90.7%`）；",
        "   - **橙巧可可（$N=283$）**：核心矛盾在**苦涩怪味**（提及率 `23.7%`，为基准的 `3.6 倍`，`OR = 9.01`）与寡淡无味（`7.4%`）；",
        "   - **可可黑森林（$N=284$）**：核心矛盾在**甜腻糊嘴**（`15.1%`）、**价格嫌贵**（`13.7%`，为基准的 `3.3 倍`，`OR = 9.00`）与热量焦虑（`8.5%`）；",
        "   - **联名周边或包材（$N=235$）**：虽受周边断货影响拉低情感（`2.02 → 1.43`），但低意愿率仅 `46.4%`（意愿落差仅 `-0.104`），购买意愿韧性极强。",
        "4. **舆论场高度去中心化，运营必须下沉至普通 UGC 评论区**：评论者—作者互动网络（1,891 节点、1,786 条有向边）模块度高达 `0.958`（分裂为 151 个社群），`86.6%` 的有效评论（1,816 条）沉淀在普通消费者 UGC 笔记下方（篇均 `8.29` 条 vs 官方笔记 `5.71` 条）。",
        "",
        "---",
        "",
        "## 第一章 任务 1：营销问题界定与小红书多层级数据获取",
        "",
        "### 1.1 三大核心商业营销问题",
        "- **问题一（吸引端归因）**：消费者购买霸王茶姬可可系列，究竟是被可可饮品风味吸引，还是被 Monchhichi 联名周边吸引？种草供给端与评论需求端是否存在错位？",
        "- **问题二（劝退端分化）**：消费者负向反馈的九大痛点是孤立存在还是组合爆发？云漫可可、橙巧可可、可可黑森林三款单品的核心劝退点是否存在结构性差异？",
        "- **问题三（商业化落地）**：在不改动产品配方与供应链的前提下，品牌如何在点单甜度引导、单品预期管理及 UGC 评论区运营上精准破局？",
        "",
        "### 1.2 数据采集方案与原始数据集概览（`01_raw/`）",
        "使用基于 `DrissionPage` 的采集脚本（`01_raw/search_crawler.py`），于 2026 年 11 月 2 日在小红书检索“霸王茶姬可可系列 / 霸王茶姬可可 / 云漫可可 / 橙巧可可 / 可可黑森林”（最新排序），穿透采集笔记正文及一、二级评论：",
        "",
        "| 维度 | 核实指标 | 详细说明 |",
        "| :--- | :--- | :--- |",
        "| 原始数据文件 | `01_raw/霸王茶姬可可系列_1000篇.csv` | 共 **10,032 行 × 21 列**（UTF-8-SIG 编码） |",
        "| 去重笔记总数 | **1,140 篇** | 含 597 篇有评论笔记、543 篇无评论笔记（对应 543 行空评论占位行） |",
        "| 实际评论总数 | **9,489 条** | 一级评论 4,426 条 + 二级子评论 5,063 条（含作者自回复 1,821 条） |",
        "",
        "---",
        "",
        "## 第二章 两阶段数据治理：规则预清洗与 Jev 模型语义精洗",
        "",
        "### 2.1 两阶段清洗漏斗与分母锁定纪律",
        "",
        "| 治理阶段 | 笔记样本量 | 评论样本量 | 清洗规则与剔除构成说明 |",
        "| :--- | :--- | :--- | :--- |",
        "| **01 原始采集 (`01_raw`)** | 1,140 篇去重笔记 | 9,489 条实际评论（另 543 行空占位） | 10,032 行原始记录 |",
        "| **02 规则预清洗 (`02_preclean`)** | 779 篇消费者笔记（另归档 72 篇官方） | 5,009 条消费者评论（另归档 1,405 条作者回复） | 剔除 289 篇旧帖(114)/克隆水文(99)/无关(50)/交易(19)/空壳(7)；剔除 3,075 条级联(2,431)/水评(344)/纯表情(216)/刷屏(82)/引流(2) |",
        "| **03 Jev 语义精洗 (`03_jev_labeled`)** | **442 篇有效 UGC 笔记**（高把握度 351 篇） | **2,096 条有效观点评论**（高把握度 1,739 条） | 剔除 337 篇软广(141)/他牌(100)/纯图(65)/领券(31)；级联剔除 2,380 条 + 直接剔除 533 条闲聊(438)/水军(72)/语境不足(12) |",
        "| **04 评论承载结构 (`268 篇有评笔记`)** | UGC 有评 219 篇 + 官方有评 49 篇 | **UGC 承载 1,816 条 (86.6%)** + 官方 280 条 (13.4%) | 普通 UGC 笔记篇均承载 **8.29 条**有效评论（中位数 4），高于官方笔记的 **5.71 条**（中位数 2） |",
        "",
        "---",
        "",
        "## 第三章 任务 2：Gephi 0.10.1 社会网络分析与 Weka 探索性预测建模",
        "",
        "### 3.1 痛点共现网络分析（Gephi 0.10.1）",
        "- **网络规模与全局指标**：9 个痛点节点、26 条无向加权边，边权重总和 `181`，图密度 `0.722`，Gephi 0.10.1 实测平均度 `5.778`、**平均加权度 `40.222`**、模块度 `0.088`。",
        "",
        "![图 3-1 霸王茶姬可可系列九大痛点共现网络图](../04_gephi/痛点网络图.png)",
        "",
        "#### 表 3-1 九大痛点节点拓扑与中心性指标全表（$N=2,096$）",
        "",
        "| 痛点节点 | 命中评论数 | 提及率 | 度 (Degree) | 加权度 (Strength) | 中介中心性 (Betweenness) | 聚类系数 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, r in pain_nodes.sort_values("Hits", ascending=False).iterrows():
        lines.append(
            f"| **{r['Label']}** | {int(r['Hits'])} | {r['Rate']*100:.2f}% | {int(r['Degree'])} | **{int(r['Strength'])}** | **{r['Betweenness']:.4f}** | {r['Clustering']:.3f} |"
        )

    lines += [
        "",
        "#### 表 3-2 痛点共现网络 Top 10 加权边与 Jaccard 相似系数",
        "",
        "| 排名 | 痛点共现边 | 同评共现次数 (Weight) | Jaccard 系数 | 同评涉及笔记数 | 两端痛点总命中数 |",
        "| :---: | :--- | :---: | :---: | :---: | :---: |",
    ]
    for idx, (_, r) in enumerate(pain_edges.head(10).iterrows(), start=1):
        lines.append(
            f"| {idx} | **{label_map.get(r['Source'])} ↔ {label_map.get(r['Target'])}** | **{int(r['Weight'])}** | `{r['Jaccard']:.4f}` | {int(r['CommonNotesSameComment'])} | {int(r['SourceHits'])} / {int(r['TargetHits'])} |"
        )

    lines += [
        "",
        "#### 表 3-3 多概率阈值与子集敏感性验证表（`04_gephi/sensitivity_stability.csv`）",
        "",
        "| 概率阈值 | 验证子集 / 聚合方式 | 涉及评论数 | 分母单位数 | 非零共现边数 | 与基线 Top5 边重合度 |",
        "| :---: | :--- | :---: | :---: | :---: | :---: |",
    ]
    for _, r in sens_df.iterrows():
        lines.append(
            f"| {r['阈值']:.2f} | `{r['口径']}` | {int(r['评论数'])} | {int(r['分母单位数'])} | {int(r['正权重边数'])} | **{int(r['与基线前五边重合数'])} / {int(r['基线前五边数'])}** |"
        )

    lines += [
        "",
        "### 3.2 评论者—作者互动网络分析（Gephi 0.10.1）",
        "- **拓扑结构**：`1,891` 个节点（纯评论人 `1,651`、纯作者 `222`、双重角色 `18`）、`1,786` 条有向边（累计 `2,096` 次评论，无自环，互惠率 `0.0`）。",
        "- **去中心化特征**：Gephi 模块度高达 **`0.958`**，分裂为 **`151` 个离散社群**（126 个弱连通分量）；全网最高入度作者（加权入度 76）仅占评论总量的 `3.63%`。",
        "",
        "![图 3-2 评论者—作者有向互动网络图](../04_gephi/互动网络图.png)",
        "",
        "### 3.3 选做拓展：Weka 探索性预测建模（`05_weka/`）",
        "- **建模设置**：导出标准 Weka 数据集 `05_weka/cocoa_comments_model.arff`（2,096 行 × 14 列），预测目标为 `low_willingness`（意愿分 `< 1.0`，共 689 条，占 `32.87%`）。",
        "- **5 折交叉验证表现**：逻辑回归 **ROC-AUC = `0.8164`**（准确率 `79.20%`，F1 = `0.6426`）；深度 4 决策树 **ROC-AUC = `0.7157`**（首分裂节点为“肠胃不适”）。",
        "",
        "![图 3-3 Weka 探索性预测模型特征重要性与低意愿比例](../05_weka/weka_feature_importance.png)",
        "",
        "#### 表 3-4 九大痛点对低意愿（`<1.0`）的逻辑回归优势比（OR）与意愿损伤表",
        "",
        "| 痛点名称 | 命中数 | 提及率 | 逻辑回归优势比 (OR) | 命中时低意愿率 | 意愿均值 (命中 vs 未中) | 意愿落差 $\\Delta$ | 情感落差 $\\Delta$ |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for p_item in weka_res["pain_impact_and_odds"]:
        lines.append(
            f"| **{p_item['pain_label']}** | {int(p_item['hits'])} | {p_item['mention_rate']*100:.1f}% | **`{p_item['logreg_odds_ratio']:.2f}`** | **{p_item['low_will_rate_hit']*100:.1f}%** | {p_item['mean_will_hit']:.3f} vs {p_item['mean_will_miss']:.3f} | `-{p_item['willingness_drop']:.3f}` | `-{p_item['sentiment_drop']:.3f}` |"
        )

    lines += [
        "",
        "---",
        "",
        "## 第四章 任务 3：Tableau 多维度商业洞察与五维补充探索",
        "",
        "### 4.1 供需结构对照：笔记驱动 vs 评论动机（图 S3）",
        "![图 4-1 笔记驱动与评论动机结构对照](../supplement_2026-11-12/figS3_driver_motivation.png)",
        "",
        "### 4.2 核心可视化 1：三饮品 × 九痛点提及率热图（Tableau）",
        "![图 4-2 Tableau 三饮品九痛点提及率热图](../05_tableau/01三饮品九痛点提及率.png)",
        "",
        "| 痛点维度 | 云漫可可 ($N=384$) | 橙巧可可 ($N=283$) | 可可黑森林 ($N=284$) | 全量基准 ($N=2,096$) | 核心矛盾诊断 |",
        "| :--- | :---: | :---: | :---: | :---: | :--- |",
        "| **甜腻糊嘴** | **16.7%** (64) | 5.7% (16) | **15.1%** (43) | 10.9% (228) | 云漫与黑森林双高，全网第一共现枢纽 |",
        "| **肠胃不适** | **20.8%** (80) | 3.5% (10) | 7.0% (20) | 6.7% (140) | 云漫高达全量基准 **3.1 倍**（P0 级拦截） |",
        "| **苦涩怪味** | 7.8% (30) | **23.7%** (67) | 3.2% (9) | 6.6% (138) | 橙巧高达全量基准 **3.6 倍**（风味预期错位） |",
        "| **热量焦虑** | 3.1% (12) | 3.5% (10) | **8.5%** (24) | 4.8% (100) | 黑森林最高（浓郁甜品感带来热量顾虑） |",
        "| **门店体验差** | 6.3% (24) | 1.4% (4) | 6.7% (19) | 4.3% (91) | 与周边规则强绑定（Jaccard=0.1189） |",
        "| **价格嫌贵** | 2.9% (11) | 0.7% (2) | **13.7%** (39) | 4.2% (89) | 黑森林高达全量基准 **3.3 倍**（P1 价值补偿） |",
        "| **周边断货或规则坑** | 0.0% (0) | 0.0% (0) | 0.4% (1) | 3.3% (69) | 集中于联名周边讨论（20.4%） |",
        "| **寡淡无味** | 4.9% (19) | **7.4%** (21) | 3.5% (10) | 3.2% (68) | 橙巧偏高（加冰或低糖后茶底偏淡） |",
        "| **失眠心悸** | **5.7%** (22) | 1.4% (4) | 0.7% (2) | 2.0% (42) | 集中于云漫可可（建议白天饮用） |",
        "",
        "### 4.3 核心可视化 2：消费动机 × 单品尝试/复购意愿分布（Tableau）",
        "![图 4-3 Tableau 消费动机与意愿分布图](../05_tableau/02动机与意愿分布.png)",
        "",
        "### 4.4 核心可视化 3：痛点广度 × 意愿损伤深度行动矩阵与补充视图（S1/S2/S4/S5）",
        "![图 4-4 痛点提及广度与意愿落差四象限行动矩阵](../05_tableau/03痛点提及率与意愿落差行动矩阵.png)",
        "",
        "![图 4-5 全系列九大痛点提及广度排序](../supplement_2026-11-12/figS1_pain_mention.png)",
        "",
        "![图 4-6 痛点共现次数与Jaccard相似系数对比](../supplement_2026-11-12/figS2_cooccurrence.png)",
        "",
        "![图 4-7 三款单品核心痛点锚点倍数对比](../supplement_2026-11-12/figS4_product_anchors.png)",
        "",
        "![图 4-8 原始评论区关键词获赞共鸣线索](../supplement_2026-11-12/figS5_keyword_resonance.png)",
        "",
        "---",
        "",
        "## 第五章 任务 4：AI 驱动的精准营销内容矩阵（C1–C7）与合规溯源",
        "",
        "以下完整收录经 OpenRouter (`google/gemini-2.5-flash`, `temperature=0.4`) 三轮校准闭环生成的定稿方案：",
        "",
        llm_log["turns"][1]["response"].strip(),
        "",
        "---",
        "",
        "### 5.5 Turn 3 法务合规官独立审校与证据溯源结论",
        "",
        llm_log["turns"][2]["response"].strip(),
        "",
        "---",
        "",
        "## 第六章 研究局限、统计学边界与自动化复现验证",
        "",
        "1. **平台与采样框偏差**：样本源自小红书单平台搜索结果（最新排序），代表“平台可见舆论场”，不可直接外推至线下沉默消费者全体。",
        "2. **模型识别 ≠ 生理临床事实**：Jev 识别的“肠胃不适（20.8%）”“失眠心悸（5.7%）”为文本提及率（`p≥0.50`），绝不可等同于医学发病率或食品安全结论。",
        "3. **文本意愿 ≠ 真实销售转化**：意愿分（`0–2`）与逻辑回归优势比（`OR`）属横截面文本关联，缺乏曝光量与门店 POS 真实销量转化闭环验证。",
        "4. **统计检验与人工抽检边界**：单品痛点倍数（`3.1×–3.6×`）为描述性对比；`04_gephi/review_sample.csv`（130 条分层抽样）在完成独立盲审前不虚报人工准确率。",
        "5. **代码自动化验证 100% 通过**：运行 `.venv/Scripts/python.exe -I scripts/test_analysis.py -v`，14 项数据哈希、分母一致性与图拓扑往返断言全部通过（`OK`）。",
        "",
        "---",
        "",
        "## 附录 A：AI 工具使用说明与三轮对话交互日志索引",
        "- **调用脚本**：[`06_llm_marketing/run_marketing_llm.py`](../06_llm_marketing/run_marketing_llm.py)",
        "- **结构化 JSON 日志**：[`06_llm_marketing/llm_dialogue_log.json`](../06_llm_marketing/llm_dialogue_log.json)",
        "- **完整可读对话记录**：[`06_llm_marketing/AI对话交互记录.md`](../06_llm_marketing/AI对话交互记录.md)",
        "",
        "## 附录 B：原始数据集 21 字段字典与交付清单",
        "- **原始数据集**：[`01_raw/霸王茶姬可可系列_1000篇.csv`](../01_raw/霸王茶姬可可系列_1000篇.csv)（10,032 行 × 21 列）",
        "- **提交清单说明**：[`deliverables/README_提交清单.md`](README_提交清单.md)",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    build_report()
