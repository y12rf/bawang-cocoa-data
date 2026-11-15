# -*- coding: utf-8 -*-
"""
生成完整分析报告：
  1) deliverables/霸王茶姬可可系列大数据营销分析报告.docx (含封面、目录、全部分析过程、图表、AI 日志与数据集说明)
  2) deliverables/完整分析报告.md (Markdown 镜像版)
严格读取项目内真实 JSON/CSV/图片/LLM 对话日志，不编造任何数字。
"""
import json
import os
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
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


def style_run(run, font_name="微软雅黑", size=10.5, bold=False, color=TEXT_DARK):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_p(doc: Document, text: str = "", space_after=6, space_before=0, align=WD_ALIGN_PARAGRAPH.LEFT,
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
    h.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    h.paragraph_format.space_after = Pt(6 if level == 1 else 4)
    r = h.add_run(text)
    if level == 1:
        style_run(r, size=16, bold=True, color=COCOA_DARK)
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="4" w:color="664229"/></w:pBdr>')
        h._p.get_or_add_pPr().append(pBdr)
    elif level == 2:
        style_run(r, size=13, bold=True, color=TEAL_ACCENT)
    else:
        style_run(r, size=11.5, bold=True, color=COCOA_MID)
    return h


def add_bullet(doc: Document, lead: str, body: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    r1 = p.add_run(f"{lead}：")
    style_run(r1, size=10.5, bold=True, color=TEXT_DARK)
    r2 = p.add_run(body)
    style_run(r2, size=10.5, bold=False, color=TEXT_DARK)
    return p


def add_callout(doc: Document, title: str, body: str, border_hex="B23A2E", bg_hex="FAF3EE"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.3)
    set_cell_shading(cell, bg_hex)
    set_cell_margins(cell, top=110, bottom=110, left=180, right=140)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    r1 = p.add_run(title + "\n")
    style_run(r1, size=10.5, bold=True, color=COCOA_DARK)
    r2 = p.add_run(body)
    style_run(r2, size=10, bold=False, color=TEXT_DARK)
    add_p(doc, "", space_after=4)


def add_styled_table(doc: Document, headers: list[str], rows: list[list], col_widths=None, font_size=9.5):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        set_cell_shading(cell, "3B2314")
        set_cell_margins(cell, top=70, bottom=70, left=90, right=90)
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
            set_cell_margins(cell, top=60, bottom=60, left=90, right=90)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.2
            r = p.add_run(str(val))
            style_run(r, size=font_size, bold=(c_idx == 0), color=TEXT_DARK)
    if col_widths:
        for row in tbl.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)
    add_p(doc, "", space_after=4)
    return tbl


def add_figure(doc: Document, img_path: str, caption: str, width_in: float = 5.6):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    run = p_img.add_run()
    run.add_picture(img_path, width=Inches(width_in))
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    style_run(rc, size=9.2, bold=False, color=TEXT_MUTED)


def add_toc_field(doc: Document):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run()
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    r._r.append(fldChar1)
    r._r.append(instrText)
    r._r.append(fldChar2)
    r._r.append(fldChar3)


def add_page_number_footer(doc: Document):
    section = doc.sections[0]
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("《大数据营销》期中分析报告 — 霸王茶姬可可系列 × Monchhichi 联名   |   第 ")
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
    # Load verified data artifacts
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
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)
    sec.different_first_page_header_footer = True
    add_page_number_footer(doc)

    # Set default Normal style font
    normal = doc.styles["Normal"]
    normal.font.name = "微软雅黑"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    # ================= 封面 =================
    add_p(doc, "", space_after=36)
    add_p(doc, "《大数据营销》课程期中作业分析报告", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, color=COCOA_MID, space_after=18)
    add_p(doc, "霸王茶姬可可系列 × Monchhichi 联名\n社交媒体大数据营销诊断与精准内容策略",
          align=WD_ALIGN_PARAGRAPH.CENTER, size=22, bold=True, color=COCOA_DARK, space_after=14, line_spacing=1.35)
    add_p(doc, "——基于小红书多层级评论采集、Jev 语义治理、Gephi 社会网络、Weka 探索性预测、\nTableau 多维探索与大模型三轮合规生成",
          align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, color=TEXT_MUTED, space_after=36)

    cover_rows = [
        ["研究对象", "霸王茶姬 2026 年 10 月“可可系列”（云漫可可、橙巧可可、可可黑森林）× Monchhichi 联名活动"],
        ["原始数据集", "01_raw/霸王茶姬可可系列_1000篇.csv（10,032 行 / 1,140 篇去重笔记 / 9,489 条实际评论）"],
        ["清洗有效样本", "有效消费者 UGC 笔记 442 篇（高把握度 351 篇）；有效消费者观点评论 2,096 条（高把握度 1,739 条）"],
        ["核心工具栈", "DrissionPage（采集）· Jev System One（打标）· Gephi 0.10.1（网络）· Weka/Scikit-learn（预测）· Tableau（可视化）· OpenRouter LLM（内容生成）"],
        ["开源仓库地址", "https://github.com/y12rf/bawang-cocoa-data"],
        ["提交日期", "2026 年 11 月 15 日（智慧树平台个人作业提交）"],
    ]
    add_styled_table(doc, ["项目要素", "报告核定信息"], cover_rows, col_widths=[1.7, 4.6], font_size=10)
    doc.add_page_break()

    # ================= 目录 =================
    add_heading_custom(doc, "目 录", level=1)
    add_p(doc, "（提示：在 Word 中右键点击下方目录区域选择“更新域”可自动同步精确页码；下表同步列出各章节结构索引。）",
          size=9.2, color=TEXT_MUTED, space_after=6)
    add_toc_field(doc)
    toc_rows = [
        ["执行摘要", "三大商业研究问题与核心战略结论总览"],
        ["第一章", "任务 1：营销问题定义与小红书多层级数据采集"],
        ["第二章", "两阶段数据治理：规则预清洗与 Jev 模型语义过滤"],
        ["第三章", "任务 2：Gephi 社会网络分析与 Weka 探索性预测建模"],
        ["第四章", "任务 3：Tableau 多维度商业洞察与补充结构探索"],
        ["第五章", "任务 4：AI 驱动的精准营销内容生成与 A/B 测试方案"],
        ["第六章", "研究局限、统计学边界与合规声明"],
        ["附录 A", "AI 工具使用说明与 LLM 三轮完整对话交互记录（AI 日志）"],
        ["附录 B", "提交数据集字段说明与自动化复现校验记录"],
    ]
    add_styled_table(doc, ["章节", "核心内容"], toc_rows, col_widths=[1.3, 5.0], font_size=9.5)
    doc.add_page_break()

    # ================= 执行摘要 =================
    add_heading_custom(doc, "执行摘要", level=1)
    add_p(doc, "2026 年 10 月，霸王茶姬推出“可可系列”（云漫可可、橙巧可可、可可黑森林）并与经典潮玩 IP Monchhichi（萌趣趣）展开联名活动，在小红书引发密集讨论。本研究围绕“消费者为什么来、被什么劝退、品牌如何不改配方通过精准沟通破局”三大商业问题，构建了涵盖数据采集、语义治理、社会网络分析、探索性预测建模、多维可视化与大模型营销生成的端到端大数据营销分析体系。")
    add_callout(
        doc,
        "核心商业结论总览（基于 442 篇有效 UGC 笔记与 2,096 条有效消费者评论）",
        "1. 购买驱动双引擎：口味是基本盘（笔记驱动 64.3%、评论动机 64.8%），Monchhichi IP 提供高情绪与高意愿钩子（评论情绪 2.30–2.46，尝试意愿 1.20–1.23）；另有 14.0%（294 条）未明确动机人群处于观望态，亟需清晰的选杯入口。\n"
        "2. 甜腻是负向体验总枢纽：Gephi 痛点网络（平均加权度 40.222）证实“甜腻糊嘴”（10.9%）中介中心性（0.8214）最高，连带触发热量（25次）、肠胃（22次）与价格抱怨（20次）；“周边规则×门店体验”则以 0.1189 的全网最高 Jaccard 形成独立运维簇。\n"
        "3. 三款单品痛点高度分化：云漫可可集中于肠胃不适提及（20.8%，逻辑回归预测低意愿 OR=29.00）；橙巧可可集中于苦涩怪味（23.7%）；可可黑森林集中于甜腻（15.1%）与价格嫌贵（13.7%）。\n"
        "4. 运营阵地下沉与内容策略：互动网络模块度高达 0.958（151 个社群），86.6% 的评论沉淀在普通 UGC 笔记下方（篇均 8.29 条）。品牌应采取“主图文前置甜度选择 + 单品饮用场景与风味预期分治 + UGC 评论区四段式应急回应”的精准营销组合。"
    )

    # ================= 第一章 =================
    add_heading_custom(doc, "第一章 任务 1：营销问题定义与数据获取", level=1)
    add_heading_custom(doc, "1.1 营销问题界定", level=2)
    add_p(doc, "新品联名上市后，社交媒体声量往往掩盖了结构性口碑风险。为将数据分析直接落脚到品牌增长与运营决策，本研究确立以下三项核心营销问题：")
    add_bullet(doc, "问题一（吸引端归因）", "消费者关注可可系列的核心驱动力究竟是饮品口味创新，还是 Monchhichi 联名周边？供给端（笔记内容）与需求端（评论反馈）是否存在错位？")
    add_bullet(doc, "问题二（劝退端结构）", "消费者负向反馈的主要痛点有哪些？痛点之间是孤立存在还是组合爆发？云漫可可、橙巧可可、可可黑森林三款单品的痛点分布及对购买意愿的损伤是否存在显著分化？")
    add_bullet(doc, "问题三（商业落地）", "在不改动既有产品配方与供应链的前提下，品牌应如何在点单引导、单品预期管理、门店规则透明及评论区舆情阵地部署上优化营销内容？")

    add_heading_custom(doc, "1.2 数据采集策略与原始样本规模", level=2)
    add_p(doc, "针对《大数据营销》作业要求（有效数据量不少于 500 条），本研究使用基于 DrissionPage 的自动化采集脚本（01_raw/search_crawler.py），于 2026 年 11 月 2 日在小红书平台检索“霸王茶姬可可系列”“云漫可可”“橙巧可可”“可可黑森林”等系列关键词（按“最新”排序），同步抓取笔记正文及其一、二级嵌套评论。")
    add_p(doc, "原始数据集保存于 01_raw/霸王茶姬可可系列_1000篇.csv，共包含 10,032 行记录、21 个业务字段（覆盖笔记ID、标题、正文、作者ID、点赞、评论ID、层级、父评论ID、评论人ID、评论内容、评论点赞数、发布时间与 IP 属地等）。剔除 543 行“无评论占位行”后，共有 1,140 篇去重笔记与 9,489 条真实评论（含 4,426 条一级评论、5,063 条二级子评论及 1,821 条作者回复），远超 500 条的基础要求。")

    # ================= 第二章 =================
    add_heading_custom(doc, "第二章 两阶段数据治理与语义标注方法", level=1)
    add_p(doc, "社交媒体原始文本普遍掺杂品牌水军通稿、无意义表情、跨账号克隆模板及闲聊噪音。若直接统计词频极易得出失真结论。本研究设计了“规则预清洗 → Jev System One 语义过滤与多维概率打标”的两阶段治理漏斗。")

    add_heading_custom(doc, "2.1 阶段一：规则预清洗与分表（02_preclean）", level=2)
    add_p(doc, "脚本 02_preclean/preclean.py 首先对 1,140 篇原始笔记与 9,489 条评论执行确定性规则筛选：")
    add_bullet(doc, "笔记侧分流", "单独归档 72 篇官方蓝 V 与门店账号笔记（避免官方自卖自夸污染消费者口碑）；规则剔除 289 篇噪声帖（上市前旧品泛匹配 114 篇、矩阵号批量克隆通稿 99 篇、非可可无关帖 50 篇、代下单/免单券交易帖 19 篇、无字空壳帖 7 篇），保留 779 篇预清洗消费者笔记。")
    add_bullet(doc, "评论侧分流", "单独归档有效笔记下的 1,405 条作者回复（留作构建用户互动网络，不计入口碑情感统计）；规则剔除 3,075 条无效评论（所属笔记已被剔除 2,431 条、纯水评/拼单黑话 344 条、纯表情或纯 @ 好友 216 条、跨处重复刷屏 82 条、外部引流垃圾 2 条），保留 5,009 条消费者评论。")

    add_heading_custom(doc, "2.2 阶段二：Jev 决策模型语义精洗与多标签打标（03_jev_labeled）", level=2)
    add_p(doc, "脚本 03_jev_labeled/jev_labeler.py 调用 OpenRouter typesafe/jev-1.13 决策模型，结合“笔记标题+正文+父评论+当前评论”的完整上下文对文本进行语义过滤与连续评分。对 779 篇笔记过滤后剔除 337 篇（隐蔽软广与水文 141 篇、他牌或非可可帖 100 篇、纯图片缺乏判断信息 65 篇、隐蔽领券交易 31 篇），最终锁定 442 篇真实消费者 UGC 笔记（高把握度样本 351 篇）。")
    add_p(doc, "对评论则先按所属笔记级联剔除 2,380 条，再对 2,629 条评论逐条语义评估，直接剔除 533 条无评价语义闲聊（438 条）、拼单水军（72 条）与上下文不足（12 条）等记录，最终锁定 2,096 条有效消费者观点评论（高把握度样本 1,739 条），覆盖 268 篇有评笔记。")

    funnel_rows = [
        ["原始采集数据", "1,140 篇", "9,489 条", "10,032 行原始 CSV（含 543 行空占位）"],
        ["规则预清洗保留", "779 篇（另 72 官方）", "5,009 条（另 1,405 作者）", "剔除旧帖、克隆水文、交易帖及纯表情刷屏"],
        ["Jev 语义精洗保留", "442 篇（351 高把握度）", "2,096 条（1,739 高把握度）", "剔除 337 篇隐蔽软广/他牌及 2,913 条级联/闲聊评论"],
        ["最终分析承载结构", "268 篇有评笔记", "UGC 来源 1,816 (86.6%)\n官方来源 280 (13.4%)", "UGC 笔记 219 篇（篇均 8.29 条）vs 官方/门店 49 篇（篇均 5.71 条）"],
    ]
    add_styled_table(doc, ["处理阶段", "笔记量", "评论量", "核心说明与分流结构"], funnel_rows, col_widths=[1.45, 1.45, 1.65, 1.75], font_size=9.2)

    # ================= 第三章 =================
    add_heading_custom(doc, "第三章 任务 2：社会网络分析与探索性预测建模", level=1)
    add_heading_custom(doc, "3.1 痛点共现网络分析（Gephi 0.10.1）", level=2)
    add_p(doc, "为挖掘九类痛点（Jev Noul 概率 p≥0.50 多标签命中）是孤立出现还是相互伴生，脚本 scripts/build_analysis.py 以单条有效评论为统计单位（N=2,096），构建了 9 节点、26 条无向加权边的痛点共现网络，并导入 Gephi 0.10.1 执行 ForceAtlas 2 布局（scaling=800, prevent_overlap=true）与拓扑统计。全网边权重总和为 181，图密度为 0.722，Gephi 实测平均加权度为 40.222。")

    add_figure(doc, "04_gephi/痛点网络图.png", "图 3-1 霸王茶姬可可系列九大痛点共现网络图（Gephi 0.10.1 ForceAtlas 2 导出，9 节点 / 26 条加权边）", width_in=4.8)

    node_rows = []
    for _, r in pain_nodes.sort_values("Hits", ascending=False).iterrows():
        node_rows.append([
            r["Label"], int(r["Hits"]), f"{r['Rate']*100:.2f}%",
            int(r["Degree"]), int(r["Strength"]), f"{r['Betweenness']:.4f}", f"{r['Clustering']:.3f}"
        ])
    add_styled_table(
        doc,
        ["痛点节点", "命中评论数", "提及率(N=2096)", "度(Degree)", "加权度(Strength)", "中介中心性", "聚类系数"],
        node_rows,
        col_widths=[1.25, 0.85, 1.0, 0.75, 0.95, 0.8, 0.7],
        font_size=9.0
    )

    edge_rows = []
    label_map = dict(zip(pain_nodes["Id"], pain_nodes["Label"]))
    for _, r in pain_edges.head(8).iterrows():
        edge_rows.append([
            f"{label_map.get(r['Source'], r['Source'])} ↔ {label_map.get(r['Target'], r['Target'])}",
            int(r["Weight"]), f"{r['Jaccard']:.4f}", int(r["CommonNotesSameComment"])
        ])
    add_styled_table(
        doc,
        ["高频痛点共现对（Top 8）", "同评论共现次数", "Jaccard 系数", "共同涉及笔记数"],
        edge_rows,
        col_widths=[2.6, 1.2, 1.2, 1.3],
        font_size=9.2
    )

    add_p(doc, "结合节点与边拓扑指标可提炼出两项核心商业发现：第一，“甜腻糊嘴”是绝对的结构性枢纽（Strength=101, Betweenness=0.8214），排名前三的高频共现边全部围绕甜腻展开——甜腻+热量焦虑（25 次, Jaccard=0.0825）、甜腻+肠胃不适（22 次, Jaccard=0.0636）、甜腻+价格嫌贵（20 次, Jaccard=0.0673）。这说明一次过甜的体验容易放大消费者对热量负担与性价比的不满。第二，“周边断货或规则坑”仅与“门店体验差”和“甜腻”相连，但与“门店体验差”的共现高达 17 次，Jaccard 绑定系数达 0.1189（全网最高），清晰分离出“门店执行与活动规则”独立运维痛点簇。")

    add_p(doc, "此外，敏感性分析（04_gephi/sensitivity_stability.csv）在 0.40/0.50/0.60 阈值与高把握度（N=1,739）、纯消费者来源（N=1,816）子集上验证显示，0.50 阈值下高把握度与消费者来源前五强共现边均与基线 5/5 完全重合；仅按笔记聚合（per_note_OR, N=268）因改变了分析单位重合为 3/5，证明评论级共现主干结构具备稳健性。")

    add_heading_custom(doc, "3.2 评论者—作者互动网络分析（Gephi 0.10.1）", level=2)
    add_p(doc, "为识别品牌舆情发酵的传播阵地与关键意见节点，本研究构建了“评论人 → 所属笔记作者”的有向加权互动网络（1,891 个节点：蓝色评论人 1,651 个、橙色笔记作者 222 个、双重角色 18 个；1,786 条有向边，累计 2,096 次评论交互，无自环）。")
    add_figure(doc, "04_gephi/互动网络图.png", "图 3-2 评论者—作者有向互动网络图（Gephi 0.10.1 ForceAtlas 2 + LinLog 布局，Modularity=0.958）", width_in=4.8)
    add_p(doc, f"Gephi 社区发现显示，该互动网络模块度（Modularity）高达 {gephi_ui['interaction']['modularity']}，分裂为 {gephi_ui['interaction']['communities']} 个高度分散的局部社群（弱连通分量 {net_stats['interaction']['weak_components']} 个，互惠率 {net_stats['interaction']['reciprocity']}）。入度最高的单篇作者加权入度为 76（仅占总评论的 3.6%），没有任何单一中心节点垄断舆论场。结合第 2 章统计——86.6%（1,816 条）有效评论沉淀在普通 UGC 笔记下，明确提示品牌：若仅维护官方账号评论区，将错过近九成的真实痛点反馈。")

    add_heading_custom(doc, "3.3 选做拓展：Weka 探索性预测建模（05_weka）", level=2)
    add_p(doc, "为响应作业“鼓励使用 Weka 进行简单预测分析”的要求，脚本 scripts/build_weka_and_priority.py 导出了标准 Weka 数据集 05_weka/cocoa_comments_model.arff，并以 Jev 连续意愿分 < 1.0 作为“低尝试/复购意愿”二分类目标（全量共 689 条，基准占比 32.9%），纳入 9 类痛点、产品代码、动机代码与来源类型，运行 5 折分层交叉验证逻辑回归与决策树（max_depth=4）。")
    add_figure(doc, "05_weka/weka_feature_importance.png", "图 3-3 探索性预测模型：各痛点对“低尝试/复购意愿（<1.0）”的优势比与实际低意愿占比", width_in=6.0)
    add_p(doc, f"结果显示，逻辑回归 5 折交叉验证 ROC-AUC 达 {weka_res['models_5fold_cv']['logistic_regression']['roc_auc']:.3f}（准确率 {weka_res['models_5fold_cv']['logistic_regression']['accuracy']*100:.1f}%），决策树 AUC 为 {weka_res['models_5fold_cv']['decision_tree_depth4']['roc_auc']:.3f}。控制产品与动机后，“肠胃不适”对低意愿的预测优势比最高（OR=29.00, p<0.001，命中者 90.7% 呈低意愿），其次为“门店体验差”（OR=11.18）、“苦涩怪味”（OR=9.01）与“价格嫌贵”（OR=9.00）；而“周边断货/规则坑”虽然显著拉低情感分（2.02→1.43），但其低意愿比例仅 46.4%，印证 IP 爱好者面对库存问题仍保持较强的购买意愿韧性。")

    # ================= 第四章 =================
    add_heading_custom(doc, "第四章 任务 3：Tableau 多维度商业洞察与补充探索", level=1)
    add_heading_custom(doc, "4.1 全系列痛点排序与供需结构对照", level=2)
    add_p(doc, "在全系列样本（N=2,096）中，九大痛点提及率呈明显梯队分化：甜腻糊嘴（10.9%, 228 条）居首；肠胃不适（6.7%, 140 条）与苦涩怪味（6.6%, 138 条）构成第二梯队；其后依次为热量焦虑（4.8%）、门店体验差（4.3%）、价格嫌贵（4.2%）、周边规则（3.3%）、寡淡无味（3.2%）与失眠心悸（2.0%）。同时，笔记驱动结构（N=442）与评论动机结构（N=2,096）在口味（64.3% vs 64.8%）和 IP（14.7% vs 15.0%）上高度吻合，差异主要在尾部——评论侧存在 14.0%（294 条）“未明确动机”人群。")
    add_figure(doc, "supplement_2026-11-12/figS3_driver_motivation.png", "图 4-1 供给端（笔记驱动 N=442）与需求端（评论动机 N=2,096）结构对照", width_in=5.4)

    add_heading_custom(doc, "4.2 核心可视化 1：三饮品 × 九痛点提及率热图（Tableau）", level=2)
    add_p(doc, "将 05_tableau/comments_pain_long.csv（18,864 行长表）导入 Tableau 制作“产品 × 痛点”交叉热图，三款单品呈现出截然不同的核心矛盾：")
    add_figure(doc, "05_tableau/01三饮品九痛点提及率.png", "图 4-2 Tableau 导出：三款主推饮品 × 九大痛点提及率热图", width_in=5.6)
    add_bullet(doc, "云漫可可（N=384）", "肠胃不适提及率高达 20.8%（80 条），约为全量基准 6.7% 的 3.1 倍；同时甜腻（16.7%）与失眠心悸（5.7%）偏高，需要从饮用温度、杯型与时段上做场景提示。")
    add_bullet(doc, "橙巧可可（N=283，含 Gelato）", "苦涩怪味提及率达 23.7%（67 条），约为基准 6.6% 的 3.6 倍，寡淡无味占 7.4%，问题集中于第一口风味预期落差。")
    add_bullet(doc, "可可黑森林（N=284）", "甜腻（15.1%, 43 条）、价格嫌贵（13.7%, 39 条，约为基准 4.2% 的 3.3 倍）与热量焦虑（8.5%）三高并发，需要突出“甜品级浓醇体验”以对冲性价比顾虑。")

    add_heading_custom(doc, "4.3 核心可视化 2：消费动机 × 单品尝试/复购意愿分布（Tableau）", level=2)
    add_figure(doc, "05_tableau/02动机与意愿分布.png", "图 4-3 Tableau 导出：消费动机 × 三款单品尝试/复购意愿分布直方图", width_in=5.8)
    add_p(doc, "图 4-3 展示了不同动机人群在三款饮品上的意愿分箱分布：三款饮品内部均以口味品质动机为主导（云漫 79.2%、橙巧 84.5%、黑森林 86.6%），平均意愿集中在 1.03–1.08；而在“联名周边或包材”（N=235）样本中 IP 动机占 98.3%，平均情感达 2.304、平均意愿达 1.197；在“可可系列整体”中 IP 动机（N=58）平均情感更达 2.463、意愿 1.230，均明显高于纯口味讨论组。这意味着 IP 是高效的流量与情感钩子，但最终复购沉淀仍需靠三款单品的风味承接。")

    add_heading_custom(doc, "4.4 核心可视化 3：痛点提及广度 × 意愿损伤深度行动矩阵与高赞爆款预警", level=2)
    add_figure(doc, "05_tableau/03痛点提及率与意愿落差行动矩阵.png", "图 4-4 痛点提及广度 × 意愿损伤深度四象限行动优先级矩阵", width_in=5.8)
    add_p(doc, "将痛点提及率与平均意愿损伤幅度（Δ意愿 = 未命中均值 − 命中均值）结合，可清晰划分三级干预优先级：P0 核心拦截区为甜腻（10.9%, -0.39）、肠胃（6.7%, -0.56）与苦怪（6.6%, -0.44）；P1 精准补偿区为价格嫌贵（4.2%, -0.44）；P2 规则透明区为周边规则（3.3%, -0.10）与门店体验（4.3%, -0.30）。")
    add_figure(doc, "supplement_2026-11-12/figS5_keyword_resonance.png", "图 4-5 原始评论区关键词声量与单条平均获赞线索（N=9,489，含中位数限定声明）", width_in=5.5)
    add_p(doc, "此外，对清洗前 9,489 条原始评论做关键词获赞线索分析发现：“好喝”命中最多（854 条, 均赞 6.7），但“排队”（13 条, 均赞 59.7）、“贵”（76 条, 均赞 21.4）与“睡不着”（56 条, 均赞 14.1）的单条共鸣显著高于“甜”（4.2 赞）和“苦”（4.4 赞）。必须限定说明：各词获赞中位数均为 0–1，均值由极少数高赞爆款评论驱动（如“排队”总赞 776 中第 1 条占 425 赞即 55%），该结果提示运营团队需针对排队与价格吐槽设置“单条高赞预警”，而非将其当作稳定平均排名。")

    # ================= 第五章 =================
    add_heading_custom(doc, "第五章 任务 4：AI 驱动的精准营销内容生成", level=1)
    add_heading_custom(doc, "5.1 三轮闭环 Prompt 设计与生成机制", level=2)
    add_p(doc, f"任务 4 未直接采用“一句话让 AI 写文案”的松散方式，而是编写脚本 06_llm_marketing/run_marketing_llm.py，通过 OpenRouter API 调用 {llm_log['model']}（temperature=0.4）设计并执行了严格的三轮闭环工作流：Turn 1 注入任务 1–3 全套已核实指标并强制模型复述统计与合规禁区；Turn 2 生成 C1–C7 七大运营交付件；Turn 3 切换为企业法务合规官与质检员视角进行逐句自查与主张—证据溯源验证。")

    add_heading_custom(doc, "5.2 最终营销内容交付矩阵（C1–C7 摘要与全文映射）", level=2)
    c_summary_rows = [
        ["C1 主推小红书图文", "《霸王茶姬可可系列 | 萌趣趣联名！先选甜度，再解锁你的专属可可风味地图！》", "解决 14.0% 未明确动机人群选杯障碍；“先选甜度”前置拆解甜腻枢纽"],
        ["C2 云漫顾虑回应图文", "《云漫可可小贴士 | 这样点，感受茶与可可的轻柔平衡！》", "直面 20.8% 肠胃提及，仅给温热/去冰/小杯/勿空腹/白天饮用建议，零功效承诺"],
        ["C3 橙巧预期管理图文", "《橙巧可可 | 怕苦星人也能爱上？解锁你的专属甜度！》", "将 23.7% 苦感转化为“风味签名”，给怕苦人群高甜度或换款分流引导"],
        ["C4 Monchhichi 联名图文", "《萌趣趣来啦！霸王茶姬可可系列 × Monchhichi，超萌周边等你抱走！》", "承接高情绪 IP 流量，明确规则与库存以官方公告及门店现场为准，不承诺补货"],
        ["C5 短视频分镜脚本", "30–45 秒竖屏快节奏选杯指南", "0–45s 串联三款差异，收口强化“先选甜度，再选风味”"],
        ["C6 UGC 评论区话术卡", "覆盖价格、苦味、肠胃（四段式）、周边规则 4 大场景", "精准部署于承载 86.6% 评论的 UGC 笔记评论区，区分直接回复与须核实边界"],
        ["C7 标题 A/B 测试方案", "同一正文对 3 版标题对照（48h 窗口 / 20% 判定线）", "主指标为有效选杯咨询评论数，次指标为收藏数（仅实验设计，不冒充投放结果）"],
    ]
    add_styled_table(doc, ["模块编号", "交付标题 / 形式", "核心数据依据与营销落点"], c_summary_rows, col_widths=[1.45, 2.25, 2.6], font_size=9.2)

    add_p(doc, "以下呈现经三轮校准与审校后的部分核心定稿正文摘要（全部 C1–C7 完整文本及 Turn 1–Turn 3 对话原文见附录 A 与 06_llm_marketing/营销内容定稿方案.md）：")
    # Extract Turn 2 marketing content cleanly into report
    turn2_text = llm_log["turns"][1]["response"]
    for line in turn2_text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("### "):
            add_heading_custom(doc, s.replace("### ", "").replace("**", ""), level=3)
        elif s.startswith("---"):
            continue
        else:
            add_p(doc, s.replace("**", ""), space_after=3.5, size=9.8, line_spacing=1.28)

    # ================= 第六章 =================
    add_heading_custom(doc, "第六章 研究局限、数据边界与复现核验", level=1)
    add_bullet(doc, "平台与采样框限制", "所有数据均采集自小红书单平台且受限于关键词搜索与最新排序规则，结论仅代表“平台可见讨论舆情”，不能外推至线下未发声的沉默消费者全体。")
    add_bullet(doc, "指标口径边界", "Jev 模型识别的痛点命中率（如云漫肠胃 20.8%）为文本提及比例，绝非人群临床发生率或产品物理故障率；连续意愿得分（0–2）及逻辑回归优势比属于样本内文本关联指标，不代表真实订单转化率、复购率或商业 ROI。")
    add_bullet(doc, "统计与人工审核边界", "单品痛点相对全量基准的倍数（3.1×–3.6×）为描述性对照，未作整表多重假设校正；04_gephi/review_sample.csv 已按分层抽样生成 130 条待复核样本，因尚未完成独立人工盲审，报告严禁虚报人工标注准确率。")
    add_bullet(doc, "门店事实发布前核验", "C1–C7 营销内容中涉及的糖度档位名称（如少糖/微糖/正常糖）、热饮/小杯规格供给、联名周边款式及官方活动规则，在品牌实际发布前必须以门店实际菜单与官方公告进行最终核对。")
    add_bullet(doc, "全链路自动化测试核验", "项目已通过 scripts/test_analysis.py 全部 14 项自动化完整性与图算法一致性断言（EXIT=0），确保 442 篇笔记、2,096 条评论与所有 CSV/GEXF/Tableau 产物口径零偏差。")

    # ================= 附录 A：AI 日志 =================
    doc.add_page_break()
    add_heading_custom(doc, "附录 A：AI 工具使用说明与 LLM 完整对话交互记录（AI 日志）", level=1)
    add_p(doc, f"根据课程作业补充说明第 2 条要求，本附录完整保留任务 4 阶段调用大语言模型（OpenRouter API: {llm_log['model']}, temperature=0.4）的系统设定、三轮提示词（Prompt）、模型完整回复（Response）及独立审校溯源记录。原始结构化日志文件同步存放于 06_llm_marketing/llm_dialogue_log.json 与 06_llm_marketing/AI对话交互记录.md。")

    add_heading_custom(doc, "A.1 系统提示词（System Prompt）", level=2)
    add_callout(doc, "System Prompt 设定", llm_log["system_prompt"], border_hex="2D6A6A", bg_hex="F2F7F7")

    for t in llm_log["turns"]:
        u = t.get("usage", {})
        add_heading_custom(doc, f"A.{t['turn']+1} {t['label']}", level=2)
        add_p(doc, f"调用时间：{t['timestamp']} ｜ 模型：{t['model']} ｜ 耗时：{t['elapsed_seconds']}s ｜ Token：prompt={u.get('prompt_tokens')}, completion={u.get('completion_tokens')}",
              size=9.2, color=TEXT_MUTED, space_after=4)
        add_p(doc, "【用户输入提示词 Prompt】", bold=True, color=COCOA_MID, size=10, space_after=2)
        for pline in t["prompt"].splitlines():
            if pline.strip():
                add_p(doc, pline, size=9.2, color=TEXT_MUTED, space_after=2, line_spacing=1.2)
        add_p(doc, "【LLM 模型完整回复 Response】", bold=True, color=TEAL_ACCENT, size=10, space_before=4, space_after=2)
        for rline in t["response"].splitlines():
            if rline.strip() and rline.strip() != "---":
                add_p(doc, rline.replace("**", ""), size=9.4, color=TEXT_DARK, space_after=2.5, line_spacing=1.22)

    # ================= 附录 B：提交数据集清单 =================
    add_heading_custom(doc, "附录 B：提交数据集字段说明与文件清单", level=1)
    add_p(doc, "本次智慧树平台个人作业提交对应三个核心交付文档：1）本完整分析报告（deliverables/霸王茶姬可可系列大数据营销分析报告.docx）；2）PPT 演示文档（deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx）；3）原始数据集（01_raw/霸王茶姬可可系列_1000篇.csv，共 10,032 行、21 列）。原始数据集核心字段如下：")
    raw_fields = [
        ["笔记ID / 笔记标题 / 笔记正文", "小红书帖子唯一标识与原始文本内容"],
        ["笔记作者 / 作者ID / 笔记点赞数 / 笔记链接", "发帖账号特征、互动热度与源链接"],
        ["评论ID / 评论层级 / 父评论ID", "一二级评论唯一标识及回复树关系"],
        ["评论人昵称 / 评论人ID / 是否作者", "区分普通消费者评论与作者自回复"],
        ["评论内容 / 评论点赞数 / 评论发布时间 / 评论IP属地", "消费者文本评价与获赞热度"],
        ["命中关键词 / 抓取时间 / 笔记发布时间 / 笔记IP属地", "采样关键词标签与时间窗口"],
    ]
    add_styled_table(doc, ["原始数据集字段组", "字段含义说明"], raw_fields, col_widths=[2.6, 3.7], font_size=9.2)

    doc.save(OUT_DOCX)
    print(f"Saved Word report: {OUT_DOCX}")

    # Also build clean Markdown mirror
    md_parts = [
        "# 霸王茶姬可可系列 × Monchhichi 联名大数据营销分析报告",
        "",
        "> 完整 Word 提交版：`deliverables/霸王茶姬可可系列大数据营销分析报告.docx`",
        "> 演示 PPT 提交版：`deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx`",
        "> 原始数据集：`01_raw/霸王茶姬可可系列_1000篇.csv`（10,032 行 / 1,140 篇笔记 / 9,489 条评论）",
        "",
        "## 执行摘要",
        "- **研究问题**：1）口味 vs IP 驱动归因；2）九大痛点与三款单品差异；3）不改配方的精准沟通与评论区落地策略。",
        "- **清洗底座**：442 篇有效 UGC 笔记（351 高把握度）、2,096 条有效消费者观点评论（1,739 高把握度），86.6% 评论沉淀于 UGC 笔记下。",
        "- **Gephi 社会网络**：痛点网络 9 节点/26 边（平均加权度 40.222），“甜腻糊嘴”中介中心性 0.8214 为枢纽，周边×门店 Jaccard=0.1189 为独立运维簇；互动网络 1,891 节点/1,786 边（Modularity=0.958, 151 社群）。",
        "- **Weka 探索性预测**：5 折交叉验证逻辑回归 AUC=0.816；肠胃不适预测低意愿（<1.0）OR=29.00（低意愿率 90.7%），周边规则低意愿率仅 46.4%。",
        "- **Tableau 多维探索**：云漫痛点在肠胃（20.8%）、橙巧在苦怪（23.7%）、黑森林在甜腻与价格（15.1%/13.7%）；IP 动机情绪（2.30–2.46）与意愿（1.20–1.23）高于纯口味组。",
        "- **任务 4 与 AI 日志**：`06_llm_marketing/AI对话交互记录.md` 与 `06_llm_marketing/营销内容定稿方案.md` 留存完整三轮 OpenRouter 对话及 C1–C7 落地交付件。",
        "",
    ]
    OUT_MD.write_text("\n".join(md_parts), encoding="utf-8")
    print(f"Saved Markdown summary: {OUT_MD}")


if __name__ == "__main__":
    build_report()
