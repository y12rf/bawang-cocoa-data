# -*- coding: utf-8 -*-
"""
生成高颜值咨询级定稿版 PPT 演示文档：deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx
- 移除 PowerPoint 默认形状阴影（扁平化现代商业风格）
- 采用“顶部核心结论条 + KPI 指标卡 + 结构化洞察卡 + 底部商业落点条”消除空白区域
- 严格对齐所有文本换行，消除孤立括号与标点换行
"""
import os
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

OUT_DIR = Path("deliverables")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PPT = OUT_DIR / "霸王茶姬可可系列大数据营销期中汇报.pptx"

# Brand & Consulting Palette
BG_CREAM = RGBColor(250, 247, 242)
CARD_WHITE = RGBColor(255, 255, 255)
CARD_SOFT = RGBColor(246, 239, 230)
COCOA_DARK = RGBColor(59, 35, 20)
COCOA_MID = RGBColor(102, 66, 41)
RED_ACCENT = RGBColor(178, 58, 46)
RED_LIGHT = RGBColor(253, 238, 236)
TEAL_ACCENT = RGBColor(45, 106, 106)
TEAL_LIGHT = RGBColor(234, 244, 244)
AMBER_ACCENT = RGBColor(196, 114, 28)
AMBER_LIGHT = RGBColor(254, 245, 232)
TEXT_DARK = RGBColor(38, 34, 32)
TEXT_MUTED = RGBColor(105, 98, 92)
BORDER_LIGHT = RGBColor(220, 210, 198)
HEADER_BAND = RGBColor(241, 232, 220)

FONT_MAIN = "Microsoft YaHei"


def no_shadow(shape):
    """移除 PowerPoint 默认形状外阴影，保持现代扁平化视觉。"""
    shape.shadow.inherit = False
    spPr = shape._element.spPr
    for child in list(spPr):
        if child.tag.endswith("effectLst"):
            spPr.remove(child)
    effectLst = spPr.makeelement(qn("a:effectLst"), {})
    spPr.append(effectLst)
    return shape


def set_slide_bg(slide, color=BG_CREAM):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, page_num: int, total_pages: int, tag: str, title: str, takeaway: str):
    bar = no_shadow(slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08)))
    bar.fill.solid()
    bar.fill.fore_color.rgb = COCOA_DARK
    bar.line.fill.background()

    pill = no_shadow(slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.45), Inches(0.20), Inches(2.15), Inches(0.34)))
    pill.adjustments[0] = 0.25
    pill.fill.solid()
    pill.fill.fore_color.rgb = HEADER_BAND
    pill.line.color.rgb = COCOA_MID
    pill.line.width = Pt(0.75)
    tf_p = pill.text_frame
    tf_p.word_wrap = False
    tf_p.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_p.margin_left = tf_p.margin_right = Inches(0.06)
    tf_p.margin_top = tf_p.margin_bottom = Inches(0.02)
    p = tf_p.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = tag
    r.font.name = FONT_MAIN
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = COCOA_DARK

    tb_pg = slide.shapes.add_textbox(Inches(11.75), Inches(0.20), Inches(1.13), Inches(0.34))
    p_pg = tb_pg.text_frame.paragraphs[0]
    p_pg.alignment = PP_ALIGN.RIGHT
    r_pg = p_pg.add_run()
    r_pg.text = f"{page_num:02d} / {total_pages:02d}"
    r_pg.font.name = FONT_MAIN
    r_pg.font.size = Pt(11)
    r_pg.font.bold = True
    r_pg.font.color.rgb = TEXT_MUTED

    tb_t = slide.shapes.add_textbox(Inches(2.75), Inches(0.16), Inches(9.0), Inches(0.42))
    tf_t = tb_t.text_frame
    tf_t.margin_top = tf_t.margin_bottom = Inches(0)
    pt = tf_t.paragraphs[0]
    rt = pt.add_run()
    rt.text = title
    rt.font.name = FONT_MAIN
    rt.font.size = Pt(20)
    rt.font.bold = True
    rt.font.color.rgb = COCOA_DARK

    banner = no_shadow(slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(0.66), Inches(12.43), Inches(0.48)))
    banner.fill.solid()
    banner.fill.fore_color.rgb = HEADER_BAND
    banner.line.color.rgb = BORDER_LIGHT
    banner.line.width = Pt(0.5)

    accent_l = no_shadow(slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(0.66), Inches(0.08), Inches(0.48)))
    accent_l.fill.solid()
    accent_l.fill.fore_color.rgb = RED_ACCENT
    accent_l.line.fill.background()

    tf_b = banner.text_frame
    tf_b.word_wrap = True
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_b.margin_left = Inches(0.22)
    tf_b.margin_top = tf_b.margin_bottom = Inches(0.02)
    pb = tf_b.paragraphs[0]
    rb = pb.add_run()
    rb.text = f"核心结论：{takeaway}"
    rb.font.name = FONT_MAIN
    rb.font.size = Pt(12.5)
    rb.font.bold = True
    rb.font.color.rgb = COCOA_DARK


def add_card(slide, left, top, width, height, title=None, bullets=None, accent_color=TEAL_ACCENT,
             font_size=11.5, bg_color=CARD_WHITE, border_color=BORDER_LIGHT, space_after=5, top_stripe=True):
    card = no_shadow(slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)))
    card.adjustments[0] = 0.02
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1)

    if top_stripe and accent_color:
        stripe = no_shadow(slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.02), Inches(top), Inches(width - 0.04), Inches(0.055)))
        stripe.fill.solid()
        stripe.fill.fore_color.rgb = accent_color
        stripe.line.fill.background()

    if title or bullets:
        tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.14), Inches(width - 0.36), Inches(height - 0.24))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
        first = True
        if title:
            p = tf.paragraphs[0]
            first = False
            p.space_after = Pt(space_after + 1)
            r = p.add_run()
            r.text = title
            r.font.name = FONT_MAIN
            r.font.size = Pt(font_size + 1.5)
            r.font.bold = True
            r.font.color.rgb = accent_color
        if bullets:
            for item in bullets:
                p = tf.paragraphs[0] if first else tf.add_paragraph()
                first = False
                p.space_after = Pt(space_after)
                p.line_spacing = 1.22
                if isinstance(item, tuple):
                    lead, body = item
                    r1 = p.add_run()
                    r1.text = f"▪ {lead}："
                    r1.font.name = FONT_MAIN
                    r1.font.size = Pt(font_size)
                    r1.font.bold = True
                    r1.font.color.rgb = TEXT_DARK
                    r2 = p.add_run()
                    r2.text = body
                    r2.font.name = FONT_MAIN
                    r2.font.size = Pt(font_size)
                    r2.font.color.rgb = TEXT_DARK
                else:
                    r = p.add_run()
                    r.text = f"▪ {item}"
                    r.font.name = FONT_MAIN
                    r.font.size = Pt(font_size)
                    r.font.color.rgb = TEXT_DARK
    return card


def add_kpi_strip(slide, left: float, top: float, width: float, height: float, kpis: list[tuple]):
    """在指定区域绘制并排 KPI 指标卡：[(big_num, label, color), ...]"""
    n = len(kpis)
    gap = 0.14
    card_w = (width - gap * (n - 1)) / n
    for i, (num_txt, sub_txt, col) in enumerate(kpis):
        x = left + i * (card_w + gap)
        box = no_shadow(slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(top), Inches(card_w), Inches(height)))
        box.adjustments[0] = 0.05
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_WHITE
        box.line.color.rgb = BORDER_LIGHT
        box.line.width = Pt(1)

        bar = no_shadow(slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(top), Inches(0.06), Inches(height)))
        bar.fill.solid()
        bar.fill.fore_color.rgb = col
        bar.line.fill.background()

        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(0.14)
        tf.margin_right = Inches(0.08)
        tf.margin_top = tf.margin_bottom = Inches(0.04)

        p1 = tf.paragraphs[0]
        p1.alignment = PP_ALIGN.LEFT
        p1.space_after = Pt(2)
        r1 = p1.add_run()
        r1.text = num_txt
        r1.font.name = FONT_MAIN
        r1.font.size = Pt(15)
        r1.font.bold = True
        r1.font.color.rgb = col

        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.LEFT
        r2 = p2.add_run()
        r2.text = sub_txt
        r2.font.name = FONT_MAIN
        r2.font.size = Pt(9.8)
        r2.font.color.rgb = TEXT_MUTED


def add_bottom_takeaway(slide, left: float, top: float, width: float, height: float, title: str, text: str, color=RED_ACCENT, bg=CARD_SOFT):
    """底部高亮行动建议条。"""
    box = no_shadow(slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = bg
    box.line.color.rgb = color
    box.line.width = Pt(1)

    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.16)
    tf.margin_top = tf.margin_bottom = Inches(0.06)
    p = tf.paragraphs[0]
    p.line_spacing = 1.2
    r1 = p.add_run()
    r1.text = f"▶ {title}："
    r1.font.name = FONT_MAIN
    r1.font.size = Pt(11.2)
    r1.font.bold = True
    r1.font.color.rgb = color
    r2 = p.add_run()
    r2.text = text
    r2.font.name = FONT_MAIN
    r2.font.size = Pt(11.0)
    r2.font.color.rgb = TEXT_DARK


def add_picture_fit(slide, img_path: str, left: float, top: float, max_w: float, max_h: float, pad: float = 0.08):
    with Image.open(img_path) as im:
        iw, ih = im.size
    avail_w = max_w - 2 * pad
    avail_h = max_h - 2 * pad
    ratio = min(avail_w / iw, avail_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    frame = no_shadow(slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(max_w), Inches(max_h)))
    frame.adjustments[0] = 0.015
    frame.fill.solid()
    frame.fill.fore_color.rgb = CARD_WHITE
    frame.line.color.rgb = BORDER_LIGHT
    frame.line.width = Pt(1)
    slide.shapes.add_picture(img_path, Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_table(slide, left, top, width, height, headers, rows, col_widths=None, font_size=10.5):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = tbl_shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Inches(cw)
    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = COCOA_DARK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h
        r.font.name = FONT_MAIN
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx, row in enumerate(rows, start=1):
        bg_c = CARD_WHITE if r_idx % 2 == 1 else RGBColor(248, 244, 238)
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 1.15
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT_MAIN
            r.font.size = Pt(font_size)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = TEXT_DARK
    return tbl_shape


def add_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def build_ppt():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    TOTAL = 14

    # ---------------- Slide 1: Cover ----------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, COCOA_DARK)
    deco = no_shadow(s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.26), Inches(7.5)))
    deco.fill.solid()
    deco.fill.fore_color.rgb = AMBER_ACCENT
    deco.line.fill.background()

    deco2 = no_shadow(s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.26), Inches(0), Inches(0.06), Inches(7.5)))
    deco2.fill.solid()
    deco2.fill.fore_color.rgb = RED_ACCENT
    deco2.line.fill.background()

    badge = no_shadow(s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.95), Inches(1.05), Inches(3.6), Inches(0.44)))
    badge.adjustments[0] = 0.25
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(82, 50, 30)
    badge.line.color.rgb = RGBColor(215, 165, 110)
    tf_bg = badge.text_frame
    tf_bg.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf_bg.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "《大数据营销》课程期中作业汇报"
    r.font.name = FONT_MAIN
    r.font.size = Pt(13.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(245, 210, 165)

    tb_title = s1.shapes.add_textbox(Inches(0.95), Inches(1.75), Inches(11.4), Inches(1.75))
    tf = tb_title.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.line_spacing = 1.22
    r1 = p1.add_run()
    r1.text = "霸王茶姬可可系列 × Monchhichi 联名\n社交媒体大数据营销诊断与精准沟通策略"
    r1.font.name = FONT_MAIN
    r1.font.size = Pt(34)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(255, 252, 247)

    tb_sub = s1.shapes.add_textbox(Inches(0.95), Inches(3.75), Inches(11.4), Inches(0.55))
    p2 = tb_sub.text_frame.paragraphs[0]
    r2 = p2.add_run()
    r2.text = "云漫可可 · 橙巧可可 · 可可黑森林 ｜ 用数据回答“为什么来、被什么劝退、如何精准回应”"
    r2.font.name = FONT_MAIN
    r2.font.size = Pt(15.5)
    r2.font.color.rgb = RGBColor(228, 212, 196)

    metrics = [
        ("1,140 篇 / 10,032 行", "小红书多层级原始数据集"),
        ("442 篇 / 2,096 条", "规则 + Jev 两阶段精洗样本"),
        ("Gephi + Weka + Tableau", "社会网络 · 预测建模 · 多维透视"),
        ("OpenRouter 三轮闭环", "证据锚定内容生成与合规审校"),
    ]
    for idx, (val, desc) in enumerate(metrics):
        x = 0.95 + idx * 2.95
        box = no_shadow(s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.72), Inches(2.75), Inches(1.25)))
        box.adjustments[0] = 0.06
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(78, 48, 29)
        box.line.color.rgb = RGBColor(155, 112, 76)
        box.line.width = Pt(1)
        tf_m = box.text_frame
        tf_m.word_wrap = True
        tf_m.vertical_anchor = MSO_ANCHOR.MIDDLE
        pm1 = tf_m.paragraphs[0]
        pm1.alignment = PP_ALIGN.CENTER
        pm1.space_after = Pt(4)
        rm1 = pm1.add_run()
        rm1.text = val
        rm1.font.name = FONT_MAIN
        rm1.font.size = Pt(14)
        rm1.font.bold = True
        rm1.font.color.rgb = RGBColor(255, 214, 165)
        pm2 = tf_m.add_paragraph()
        pm2.alignment = PP_ALIGN.CENTER
        rm2 = pm2.add_run()
        rm2.text = desc
        rm2.font.name = FONT_MAIN
        rm2.font.size = Pt(11)
        rm2.font.color.rgb = RGBColor(232, 222, 212)

    tb_foot = s1.shapes.add_textbox(Inches(0.95), Inches(6.48), Inches(11.4), Inches(0.4))
    pf = tb_foot.text_frame.paragraphs[0]
    rf = pf.add_run()
    rf.text = "提交日期：2026 年 11 月 15 日 ｜ 开源复现仓库：github.com/y12rf/bawang-cocoa-data"
    rf.font.name = FONT_MAIN
    rf.font.size = Pt(11.5)
    rf.font.color.rgb = RGBColor(198, 184, 170)
    add_notes(s1, "各位老师、同学好！今天我汇报《大数据营销》期中作业：基于小红书 1,140 篇笔记、1 万余条原始数据的霸王茶姬可可系列 × Monchhichi 联名营销诊断与精准内容方案。")

    # ---------------- Slide 2: Research Questions & Framework ----------------
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, 2, TOTAL, "问题与框架", "核心营销问题与全链路技术路径",
               "消费者被口味和联名吸引，却被甜腻、单品顾虑和规则问题劝退——品牌需靠精准沟通而非改配方破局")
    add_card(s2, 0.45, 1.32, 6.08, 3.05, "一、聚焦三大商业营销问题", [
        ("吸引端归因", "消费者购买该系列究竟冲着可可饮品口味（笔记驱动 64.3%），还是冲着 Monchhichi 联名周边（14.7%）？供需两端是否存在错位？"),
        ("劝退端分化", "消费者反馈的九大痛点是孤立出现还是组合伴生？云漫可可、橙巧可可、可可黑森林三款单品的核心劝退点是否存在结构性差异？"),
        ("商业化落地", "在不改动产品配方与供应链的前提下，品牌如何在点单引导、单品预期管理与 UGC 评论区运营上精准破局？"),
    ], accent_color=RED_ACCENT, font_size=11.5, space_after=6)
    add_card(s2, 6.75, 1.32, 6.13, 3.05, "二、任务 1–4 闭环研究设计", [
        ("任务 1 数据获取", "DrissionPage 抓取小红书系列关键词（1,140 篇笔记 / 10,032 行），经规则预清洗与 Jev 模型精洗锁定真实样本。"),
        ("任务 2 网络与预测", "Gephi 0.10.1 构建痛点共现网（9节点/26边）与互动网（1,891节点），结合 Weka/逻辑回归量化意愿杀伤力。"),
        ("任务 3 多维可视化", "Tableau 构建 3×9 单品痛点热图、动机×意愿分布图及广度×损伤四象限行动矩阵。"),
        ("任务 4 AI 内容生成", "OpenRouter 调用大模型完成“校准—生成—合规审校”三轮闭环，输出 C1–C7 方案与交互日志。"),
    ], accent_color=TEAL_ACCENT, font_size=11.2, space_after=5)

    steps = [
        ("STEP 01 · 数据采集与治理", "10,032 行原始记录\n→ 442 篇有效 UGC 笔记\n→ 2,096 条消费者观点评论", COCOA_DARK),
        ("STEP 02 · Gephi 社会网络", "甜腻枢纽 (Betweenness=0.821)\n周边×门店独立簇 (J=0.119)\n互动网 Modularity=0.958", TEAL_ACCENT),
        ("STEP 03 · Weka 探索预测", "导出标准 ARFF 建模集\n逻辑回归 5折CV AUC=0.816\n肠胃不适低意愿 OR=29.0", RED_ACCENT),
        ("STEP 04 · Tableau 多维透视", "云漫肠胃 20.8% · 橙巧苦 23.7%\n黑森林甜腻 15.1% · 嫌贵 13.7%\n锁定 P0/P1/P2 干预矩阵", AMBER_ACCENT),
        ("STEP 05 · LLM 精准营销", "C1–C4 图文 + C5 短视频\nC6 四段式客服话术 + C7 A/B\n全程留存三轮对话与溯源表", COCOA_MID),
    ]
    for i, (st, sd, scol) in enumerate(steps):
        x = 0.45 + i * 2.52
        box = no_shadow(s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.56), Inches(2.35), Inches(2.50)))
        box.adjustments[0] = 0.04
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_WHITE
        box.line.color.rgb = BORDER_LIGHT
        box.line.width = Pt(1)
        top_b = no_shadow(s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(4.56), Inches(2.35), Inches(0.38)))
        top_b.fill.solid()
        top_b.fill.fore_color.rgb = scol
        top_b.line.fill.background()
        ptop = top_b.text_frame.paragraphs[0]
        ptop.alignment = PP_ALIGN.CENTER
        rtop = ptop.add_run()
        rtop.text = st
        rtop.font.name = FONT_MAIN
        rtop.font.size = Pt(10.5)
        rtop.font.bold = True
        rtop.font.color.rgb = RGBColor(255, 255, 255)

        tb_b = s2.shapes.add_textbox(Inches(x + 0.1), Inches(5.04), Inches(2.15), Inches(1.9))
        tf_s = tb_b.text_frame
        tf_s.word_wrap = True
        tf_s.vertical_anchor = MSO_ANCHOR.MIDDLE
        ps2 = tf_s.paragraphs[0]
        ps2.alignment = PP_ALIGN.CENTER
        ps2.line_spacing = 1.35
        rs2 = ps2.add_run()
        rs2.text = sd
        rs2.font.name = FONT_MAIN
        rs2.font.size = Pt(10.8)
        rs2.font.color.rgb = TEXT_DARK
    add_notes(s2, "研究从三个商业问题出发：为什么买、被什么劝退、怎么在不改配方的前提下靠运营沟通化解。整个流程严格打通了数据治理、Gephi、Weka 预测、Tableau 和 LLM 内容生成。")

    # ---------------- Slide 3: Task 1 Data Funnel & Discipline ----------------
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, 3, TOTAL, "任务 1 · 数据治理", "样本获取与两阶段清洗漏斗（严守分母纪律）",
               "剔除 337 篇软广/他牌笔记与 2,913 条无效/级联评论后，锁定 442 篇 UGC 笔记与 2,096 条观点评论")
    add_table(
        s3, 0.45, 1.32, 7.35, 5.72,
        ["数据治理阶段", "笔记样本规模", "评论样本规模", "清洗规则与剔除构成说明"],
        [
            ["01 原始抓取\n(DrissionPage)", "1,140 篇去重笔记", "9,489 条实际评论\n(另含 543 行空占位)", "检索“霸王茶姬可可系列 / 云漫 / 橙巧 / 黑森林”最新排序，共 10,032 行原始记录"],
            ["02 规则预清洗\n(02_preclean)", "779 篇消费者笔记\n(另归档 72 篇官方)", "5,009 条消费者评论\n(另归档 1,405 条作者回复)", "剔除 289 篇旧帖/矩阵克隆通稿/交易帖；剔除 3,075 条附属/水评/表情/刷屏评论"],
            ["03 Jev 语义精洗\n(03_jev_labeled)", "442 篇有效 UGC\n(高把握度 351 篇)", "2,096 条有效观点\n(高把握度 1,739 条)", "剔除 337 篇隐蔽软广/他牌/纯图帖；级联剔除 2,380 条及直接剔除 533 条无意义闲聊"],
            ["04 承载阵地结构\n(268 篇有评笔记)", "UGC 有评 219 篇\n官方有评 49 篇", "UGC 承载 1,816 条 (86.6%)\n官方承载 280 条 (13.4%)", "普通 UGC 笔记篇均承载 8.29 条有效评论，显著高于官方/门店笔记的 5.71 条"],
        ],
        col_widths=[1.45, 1.55, 1.85, 2.50], font_size=10.5
    )
    add_kpi_strip(s3, 8.0, 1.32, 4.88, 1.05, [
        ("442 篇", "有效 UGC 笔记样本", COCOA_DARK),
        ("2,096 条", "有效消费者观点评论", TEAL_ACCENT),
        ("86.6%", "UGC 评论区承载占比", RED_ACCENT),
    ])
    add_card(s3, 8.0, 2.52, 4.88, 3.32, "严格的数据口径与边界纪律", [
        ("双层分母严禁混用", "笔记驱动占比分母为 442 篇；评论痛点与动机分母为 2,096 条；单品内提及率以各单品实有评论数为分母。"),
        ("模型识别 ≠ 生理发生率", "九类痛点为 Jev Noul 概率 p≥0.50 多标签命中，仅代表“样本内文本提及率”，绝不可外推为人群临床腹泻率。"),
        ("多阈值敏感性验证", "已对 0.40/0.50/0.60 阈值及高把握度子集（N=1,739）完成稳定性核验，核心结论高度稳健。"),
    ], accent_color=RED_ACCENT, font_size=11.0, space_after=5)
    add_bottom_takeaway(s3, 8.0, 5.98, 4.88, 1.06, "阵地启示",
                        "86.6% 的真实观点沉淀在普通 UGC 笔记下方，舆情监控与评论区回应必须跳出官方号自留地。")
    add_notes(s3, "任务1共采集10,032行、1,140篇笔记，经过规则清洗与Jev模型两层过滤，最终锁定442篇有效笔记和2,096条消费者评论。特别注意：86.6%的评论沉淀在普通UGC笔记下，这是后续运营主阵地的核心依据。")

    # ---------------- Slide 4: Task 2 Gephi Pain Network ----------------
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, 4, TOTAL, "任务 2 · Gephi 网络", "痛点共现网络分析：甜腻是跨体验枢纽，周边×门店形成运维簇",
               "Gephi 0.10.1 验证：甜腻糊嘴加权度（101）与中介中心性（0.821）居全网首位，负向体验呈组合爆发")
    add_picture_fit(s4, "04_gephi/痛点网络图.png", 0.45, 1.32, 5.65, 5.72)
    add_kpi_strip(s4, 6.3, 1.32, 6.58, 1.05, [
        ("9 节点 / 26 边", "图密度 0.722 · 均加权度 40.2", COCOA_DARK),
        ("0.8214", "甜腻糊嘴中介中心性 (第1)", RED_ACCENT),
        ("J = 0.1189", "周边×门店最高绑定系数", TEAL_ACCENT),
    ])
    add_card(s4, 6.3, 2.52, 6.58, 3.32, "Gephi 0.10.1 拓扑结构与共现机制解析", [
        ("核心枢纽：甜腻糊嘴", "提及 228 次（10.9%），加权度 Strength=101、中介中心性 Betweenness=0.8214 全网最高；Top3 共现边全部围绕甜腻展开——甜腻+热量（25次, J=0.083）、甜腻+肠胃（22次, J=0.064）、甜腻+价格（20次, J=0.067）。"),
        ("独立耦合簇：周边×门店", "“周边断货/规则坑 × 门店体验差”共现 17 次，Jaccard 达 0.1189（全网最高），揭示线下赠品发放与店员核销执行易引发连带差评。"),
        ("跨阈值敏感性稳健", "在 p≥0.50 阈值下，高把握度子集（N=1,739）与纯消费者评论子集（N=1,816）前五强共现边重合度均为 5/5；按笔记聚合（N=268）重合 3/5。"),
    ], accent_color=TEAL_ACCENT, font_size=11.0, space_after=5)
    add_bottom_takeaway(s4, 6.3, 5.98, 6.58, 1.06, "商业落点",
                        "“太甜”会同时放大热量负担与价格抱怨——主推图文把“先选甜度”前置，即可一次拆解三类连带负评。")
    add_notes(s4, "任务2核心图是Gephi导出的痛点共现网络。9个痛点、26条加权边，平均加权度40.222。甜腻糊嘴的中介中心性高达0.8214，同时连着热量、肠胃和价格抱怨；而周边规则与门店体验的Jaccard高达0.1189，说明门店执行是另一条独立痛点簇。")

    # ---------------- Slide 5: Task 2 Gephi Interaction Network ----------------
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, 5, TOTAL, "任务 2 · 互动网络", "评论者—作者互动网络：高度去中心化的 UGC 碎片结构",
               "1,891 节点、1,786 条有向边呈 151 个离散社群（Modularity=0.958），舆情干预必须下沉至原生 UGC 评论区")
    add_picture_fit(s5, "04_gephi/互动网络图.png", 0.45, 1.32, 5.65, 5.72)
    add_kpi_strip(s5, 6.3, 1.32, 6.58, 1.05, [
        ("1,891 节点", "1,651 评论人 / 240 含作者", COCOA_DARK),
        ("0.958 模块度", "151 离散社群 · 126 连通分量", TEAL_ACCENT),
        ("8.29 vs 5.71", "UGC vs 官方篇均有效评论", AMBER_ACCENT),
    ])
    add_card(s5, 6.3, 2.52, 6.58, 3.32, "用户互动网络拓扑特征与传播机制", [
        ("有向交互结构", "构建“评论人 → 所属笔记作者”有向加权图（1,786 条有向边、权重总和 2,096 次评论，无自环，互惠率 Reciprocity = 0.0）。"),
        ("极高模块度与碎片化", "Gephi ForceAtlas 2（LinLog 模式）识别出 151 个社群，Modularity 高达 0.958，呈现典型的多星型分散讨论结构。"),
        ("无单一意见领袖垄断", "全网最高入度作者（InDegree=67，加权入度 76）仅占有效评论总量的 3.6%，不存在单一头部大号掌控口碑走向。"),
    ], accent_color=COCOA_MID, font_size=11.0, space_after=5)
    add_bottom_takeaway(s5, 6.3, 5.98, 6.58, 1.06, "运营部署",
                        "口碑发酵分散在 219 篇普通 UGC 笔记下（占评论 86.6%），客服响应与问答置顶必须下沉到高互动素人帖评论区。",
                        color=TEAL_ACCENT, bg=TEAL_LIGHT)
    add_notes(s5, "第二张Gephi图是1,891个节点、1,786条边的评论者到作者互动网络。模块度高达0.958、拆成151个分散社群，说明讨论完全不是一两个头部账号带动的，86.6%的评论在分散UGC笔记下面，决定了我们的回应话术必须部署在UGC评论区。")

    # ---------------- Slide 6: Task 2 Bonus Weka Predictive Exploration ----------------
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, 6, TOTAL, "任务 2 选做 · Weka 预测", "探索性预测建模：哪些痛点真正摧毁尝试/复购意愿？",
               "逻辑回归 5 折交叉验证 AUC=0.816：肠胃不适（OR=29.0）低意愿率高达 90.7%，而周边断货（46.4%）并未打消购买欲")
    add_picture_fit(s6, "05_weka/weka_feature_importance.png", 0.45, 1.32, 8.15, 4.35)
    add_kpi_strip(s6, 0.45, 5.82, 8.15, 1.22, [
        ("AUC = 0.816", "5折交叉验证逻辑回归 (准确率 79.2%)", RED_ACCENT),
        ("AUC = 0.716", "深度4决策树 (首分裂节点: 肠胃不适)", TEAL_ACCENT),
        ("2,096 行 × 14 列", "标准 Weka 文件: cocoa_comments_model.arff", COCOA_DARK),
    ])
    add_card(s6, 8.8, 1.32, 4.08, 4.35, "痛点对低意愿 (<1.0) 的预测力", [
        ("第一杀手：肠胃不适", "控制产品与动机后 OR=29.00 (p<0.001)，命中样本低意愿率达 90.7%，均值从 1.13 跌至 0.57。"),
        ("第二梯队：体验、苦怪、价格", "门店体验差 (OR=11.18, 低意愿 75.8%)、苦涩怪味 (OR=9.01, 68.8%)、价格嫌贵 (OR=9.00, 77.5%)。"),
        ("周边断货的情绪-意愿背离", "周边规则问题拉低情感分 (2.02→1.43)，但低意愿率仅 46.4% (OR=4.95)，粉丝购买意愿具强韧性。"),
    ], accent_color=RED_ACCENT, font_size=10.8, space_after=5)
    add_bottom_takeaway(s6, 8.8, 5.82, 4.08, 1.22, "模型边界",
                        "仅反映横截面文本关联预测，不代表因果效应或线下真实复购转化率。")
    add_notes(s6, "在选做预测分析中，我们导出了标准Weka ARFF文件并运行5折交叉验证，逻辑回归AUC达到0.816。最关键的发现是：肠胃不适使低意愿率飙升到90.7%（OR=29.0），而周边断货虽然招骂，低意愿率仅46.4%，说明IP粉丝的购买韧性依然很强。")

    # ---------------- Slide 7: Task 3 Tableau Chart 1 (3x9 Heatmap) ----------------
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, 7, TOTAL, "任务 3 · Tableau 图 1", "三饮品 × 九痛点提及率热图：三款单品核心矛盾完全分化",
               "云漫痛点在肠胃（20.8%）、橙巧痛点在苦怪（23.7%）、黑森林痛点在甜腻与价格（15.1%/13.7%），不可用一套话术通吃")
    add_picture_fit(s7, "05_tableau/01三饮品九痛点提及率.png", 0.45, 1.32, 7.65, 4.30)
    add_kpi_strip(s7, 0.45, 5.76, 7.65, 1.28, [
        ("云漫可可 (N=384)", "肠胃不适 20.8% (全量基准 3.1 倍)\n甜腻糊嘴 16.7% · 失眠心悸 5.7%", RED_ACCENT),
        ("橙巧可可 (N=283)", "苦涩怪味 23.7% (全量基准 3.6 倍)\n寡淡无味 7.4% · 甜腻糊嘴 5.7%", AMBER_ACCENT),
        ("可可黑森林 (N=284)", "甜腻糊嘴 15.1% · 价格嫌贵 13.7%\n(价格为基准 3.3 倍) · 热量 8.5%", TEAL_ACCENT),
    ])
    add_card(s7, 8.3, 1.32, 4.58, 4.30, "单品异质性诊断与一饮一策", [
        ("云漫可可：体感顾虑突出", "肠胃提及率 20.8%（80/384）居首；沟通重点放在“温热/小杯/非空腹/白天饮用”场景引导，严禁医疗功效宣称。"),
        ("橙巧可可：风味预期错位", "苦涩怪味占 23.7%（67/283）；需将柑橘皮微涩与黑巧醇苦前置定义为“风味签名”，引导怕苦人群调甜度或换款。"),
        ("可可黑森林：价值与负担感", "甜腻 15.1% 与嫌贵 13.7% 并存，需塑造“下午茶甜品位”定位并推荐少糖或小杯装。"),
    ], accent_color=TEAL_ACCENT, font_size=10.8, space_after=5)
    add_bottom_takeaway(s7, 8.3, 5.76, 4.58, 1.28, "统计口径说明",
                        "三款单品评论共 951 条，其余 1,145 条属系列综合/周边等类别；倍数为描述性对照，未作显著性检验。",
                        color=COCOA_MID, bg=CARD_SOFT)
    add_notes(s7, "这是Tableau导出的核心3×9痛点热图。一眼可见三款单品的痛点结构完全错开：云漫是20.8%的肠胃不适，橙巧是23.7%的苦涩怪味，黑森林则是15.1%甜腻叠加13.7%嫌贵。这直接决定了任务4必须一饮一策。")

    # ---------------- Slide 8: Task 3 Tableau Chart 2 (Motivation x Willingness) ----------------
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, 8, TOTAL, "任务 3 · Tableau 图 2", "消费动机 × 单品尝试/复购意愿分布：口味是底盘，IP 推高情绪与意愿",
               "三款饮品评论 79%–87% 为口味动机；而 IP 周边人群展现更高的情绪分（2.30–2.46）与尝试意愿（1.20–1.23）")
    add_picture_fit(s8, "05_tableau/02动机与意愿分布.png", 0.45, 1.32, 8.15, 3.65)
    add_table(
        s8, 0.45, 5.10, 8.15, 1.94,
        ["产品类别 (评论分母)", "口味品质占比 (均值意愿)", "IP周边占比 (均值意愿/情感)", "未指明动机占比", "核心人群特征"],
        [
            ["云漫可可 (N=384)", "79.2% (意愿 1.04)", "1.0% (n=4, 小样本)", "17.4% (67条)", "口味主导，观望者意愿偏低 (0.81)"],
            ["橙巧可可 (N=283)", "84.5% (意愿 1.08)", "3.5% (n=10, 小样本)", "6.4% (18条)", "风味探索集中，两极分化明显"],
            ["可可黑森林 (N=284)", "86.6% (意愿 1.03)", "0.7% (n=2, 小样本)", "7.4% (21条)", "价格敏感组意愿最低 (0.83)"],
            ["联名周边/包材 (N=235)", "0.0% (—)", "98.3% (意愿 1.20 / 情感 2.30)", "0.9% (2条)", "高情绪高意愿，受库存规则影响"],
            ["可可系列整体 (N=806)", "65.0% (意愿 1.06)", "7.2% (意愿 1.23 / 情感 2.46)", "19.1% (154条)", "近两成未指明动机，亟需选杯入口"],
        ],
        col_widths=[1.75, 1.65, 1.85, 1.15, 1.75], font_size=9.3
    )
    add_card(s8, 8.8, 1.32, 4.08, 4.35, "动机×意愿交叉透视洞察", [
        ("口味是单品讨论基本盘", "三款饮品内部 79.2%–86.6% 的评论聚焦口味品质，平均意愿处于 1.03–1.08 区间（0–2 连续尺度）。"),
        ("IP 联名具备高情感溢价", "联名周边评论（N=235）中 98.3% 为 IP 驱动，情感均值 2.30、意愿 1.20；系列整体 IP 组情感达 2.46、意愿 1.23，显著高于纯口味组。"),
        ("14.0% 未指明动机缺口", "全量 294 条（系列整体中占 19.1%）未指明动机，多为跟风打卡或站在菜单前纠结选哪杯的潜在顾客。"),
        ("单品内小样本审慎解读", "单品内显式提及 IP 或优惠的样本均 n≤15，仅作结构参考，核心对比看“联名周边”与“系列整体”大样本组。"),
    ], accent_color=AMBER_ACCENT, font_size=10.5, space_after=4)
    add_bottom_takeaway(s8, 8.8, 5.82, 4.08, 1.22, "转化链路设计",
                        "以“萌趣趣 IP”引流，用 C1“风味地图”承接 14% 纠结人群完成选杯转化。",
                        color=AMBER_ACCENT, bg=AMBER_LIGHT)
    add_notes(s8, "第二张Tableau图和下方汇总表展示动机与意愿分布。单品讨论中八成左右围绕口味，而联名周边人群情绪和意愿明显偏高；同时系列整体中有19.1%的评论动机未指明，说明很多人不知道三款怎么选，急需一张选杯风味地图。")

    # ---------------- Slide 9: Task 3 Chart 3 (Action Priority Matrix) ----------------
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, 9, TOTAL, "任务 3 拓展 · 行动矩阵", "痛点提及广度 × 意愿损伤深度矩阵：锁定 P0/P1/P2 三级干预",
               "肠胃不适（-0.56）、价格嫌贵（-0.44）、苦涩怪味（-0.44）单位损伤最深；甜腻（10.9%）广度居首且伴生多重抱怨")
    add_picture_fit(s9, "05_tableau/03痛点提及率与意愿落差行动矩阵.png", 0.45, 1.32, 8.05, 5.72)
    add_card(s9, 8.7, 1.32, 4.18, 1.82, "P0 核心拦截区（高频 × 高损伤）", [
        ("涵盖痛点", "甜腻糊嘴 (10.9%, 落差 -0.39)、肠胃不适 (6.7%, -0.56)、苦涩怪味 (6.6%, -0.44)。"),
        ("干预策略", "主推图文首屏前置“先选甜度”；云漫专篇给温热/小杯/勿空腹建议；橙巧专篇建立“微苦风味签名”预期。"),
    ], accent_color=RED_ACCENT, bg_color=RED_LIGHT, font_size=10.5, space_after=3)
    add_card(s9, 8.7, 3.27, 4.18, 1.82, "P1 精准价值补偿区（低频 × 高损伤）", [
        ("涵盖痛点", "价格嫌贵 (4.2%, -0.44；黑森林达 13.7%) 与寡淡无味 (3.2%, -0.32)。"),
        ("干预策略", "不编造折扣促销，将可可黑森林定位为“下午茶甜品位”，建议搭配小杯装或少糖提升醇厚价值感。"),
    ], accent_color=AMBER_ACCENT, bg_color=AMBER_LIGHT, font_size=10.5, space_after=3)
    add_card(s9, 8.7, 5.22, 4.18, 1.82, "P2 规则透明与监测区（专项运维）", [
        ("涵盖痛点", "周边规则 (3.3%, 落差 -0.10)、门店体验 (4.3%, -0.30)、热量焦虑 (4.8%, -0.23)。"),
        ("干预策略", "评论区置顶官方库存与活动规则入口，引导提前咨询门店防跑空；对门店服务差评即时记录跟进。"),
    ], accent_color=TEAL_ACCENT, bg_color=TEAL_LIGHT, font_size=10.5, space_after=3)
    add_notes(s9, "我们将提及率与意愿落差结合，构建了第3张行动优先级矩阵图：右上角P0区是甜腻、肠胃和苦怪，必须立刻通过内容拦截；左上角价格嫌贵针对黑森林做价值补偿；左下角周边规则虽然情绪差，但意愿损伤最小，做好规则置顶即可。")

    # ---------------- Slide 10: Supplement S3 & S5 ----------------
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, 10, TOTAL, "深度补充洞察", "供需结构对照（S3）与声量≠共鸣的爆款预警（S5）",
               "主线内容供需高度匹配（口味约65%、IP约15%）；但“排队/贵/睡不着”低频吐槽易出现单条高赞爆款，须逐条盯防")
    add_picture_fit(s10, "supplement_2026-11-12/figS3_driver_motivation.png", 0.45, 1.32, 6.1, 3.85)
    add_picture_fit(s10, "supplement_2026-11-12/figS5_keyword_resonance.png", 6.78, 1.32, 6.1, 3.85)
    add_card(s10, 0.45, 5.30, 6.1, 1.74, "洞察 S-C：种草供给与评论需求高度对齐", [
        ("主线一致", "笔记驱动（N=442）与评论动机（N=2,096）在口味（64.3% vs 64.8%）和 IP（14.7% vs 15.0%）高度吻合，现有内容主线无需推翻。"),
        ("关键补位", "评论侧 14.0%“未明确动机”对应笔记侧 11.8%“双重/其他”，需通过 C1 风味地图提供清晰选杯入口。"),
    ], accent_color=TEAL_ACCENT, font_size=10.5, space_after=3)
    add_card(s10, 6.78, 5.30, 6.1, 1.74, "洞察 S-E：声量 ≠ 共鸣（原始 9,489 条评论，含中位数限定）", [
        ("爆款反差", "“好喝”声量最高（854条, 均赞 6.7），但单条平均获赞最高的是“排队”（13条, 59.7赞/条）、“贵”（76条, 21.4赞/条）。"),
        ("严格限定", "各词获赞中位数均为 0–1（“排队”第 1 条占总赞 55%），均值受少数爆款主导——运维与价格吐槽需设“单条高赞预警”。"),
    ], accent_color=AMBER_ACCENT, font_size=10.5, space_after=3)
    add_notes(s10, "补充分析两张图揭示了两个易被忽略的盲区：左图显示笔记与评论在口味、IP上高度对齐，只需填补14%未明确入口；右图在原始9,489条评论中发现，排队、贵等词虽然总提及少，但极易产生高赞爆款差评，监测优先级不能只看频次。")

    # ---------------- Slide 11: Task 4 Marketing Content C1-C4 ----------------
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11)
    add_header(s11, 11, TOTAL, "任务 4 · 内容矩阵", "AI 驱动精准营销图文矩阵（C1–C4）：一饮一策、证据锚定",
               "基于真实洞察生成四篇差异化小红书图文：甜度前置拆枢纽、场景建议解顾虑、风味预期消苦感、IP 钩子引口味")
    cards_c = [
        ("C1 主推图文 · 选杯风味地图（针对 14.0% 纠结人群）", RED_ACCENT, [
            ("定稿标题", "《霸王茶姬可可系列 | 萌趣趣联名，先选甜度，再入可可风味地图！》"),
            ("正文精要", "首屏置顶【先选甜度，再选风味】：① 云漫可可（茶韵轻盈，建议少糖入门）；② 橙巧可可（柑橘果香，建议正常甜度或加冰平衡微涩）；③ 可可黑森林（甜点级浓郁，建议少糖或小杯装作为下午茶）。"),
            ("证据与合规", "挂靠甜腻枢纽 (10.9%, Strength=101) + 三单品锚点；零虚构配方与价格。"),
        ]),
        ("C2 云漫专篇 · 舒适饮用指南（针对 20.8% 肠胃提及）", TEAL_ACCENT, [
            ("定稿标题", "《云漫可可 | 你的舒适点单指南，感受茶韵可可的温柔》"),
            ("正文精要", "坦诚回应部分消费者饮用感受，提供 4 条客观建议：① 选少糖或无糖凸显茶韵；② 初尝可选温热或小杯装；③ 建议白天、非空腹状态饮用；④ 倾听身体感受，如有不适立即停饮。"),
            ("证据与合规", "挂靠云漫肠胃提及 20.8% (OR=29.0)；严禁“护胃/不伤胃/助眠”医疗承诺。"),
        ]),
        ("C3 橙巧专篇 · 风味预期管理（针对 23.7% 苦怪提及）", AMBER_ACCENT, [
            ("定稿标题", "《橙巧可可 | 苦是风味签名？解锁你的专属橙巧体验！》"),
            ("正文精要", "将初尝的一丝微苦重塑为“橙皮天然香气+可可醇厚”的独特风味签名而非品质缺陷；给怕苦星人提供“选正常甜度/加冰提升清爽度/换选云漫或黑森林”三条分流路径。"),
            ("证据与合规", "挂靠橙巧苦怪 23.7% (3.6×基准) + 寡淡 7.4%；仅作感官预期引导。"),
        ]),
        ("C4 联名专篇 · IP 钩子与规则透明（针对 15.0% IP 动机）", COCOA_MID, [
            ("定稿标题", "《萌趣趣驾到！霸王茶姬可可系列，带你进入萌力风味世界！》"),
            ("正文精要", "以 Monchhichi 联名杯套、纸袋、贴纸高治愈感做流量钩子，顺手衔接三款饮品风味特点；文末强提醒“周边数量有限，领取规则与实时库存请以官方公告及门店现场为准，提前咨询防跑空”。"),
            ("证据与合规", "挂靠 IP 高意愿 (1.20) + 周边×门店 J=0.119；严禁承诺补货或必得。"),
        ]),
    ]
    positions = [(0.45, 1.32), (6.78, 1.32), (0.45, 4.28), (6.78, 4.28)]
    for (ctitle, ccol, cbul), (cx, cy) in zip(cards_c, positions):
        add_card(s11, cx, cy, 6.1, 2.76, ctitle, cbul, accent_color=ccol, font_size=10.6, space_after=4)
    add_notes(s11, "基于任务2和3的真实洞察，我们通过LLM生成了C1到C4四篇小红书图文。重点是全部内容一一对应数据证据，且严格遵守合规底线：不写价格数字、不编小料配方、不做任何护胃或低卡功效承诺。")

    # ---------------- Slide 12: Task 4 Video, Comment Playbook, A/B Test ----------------
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12)
    add_header(s12, 12, TOTAL, "任务 4 · 运营闭环", "短视频脚本（C5）、UGC 评论区话术（C6）与 A/B 测试（C7）",
               "86.6% 评论沉淀在 UGC 笔记下——以 45 秒选杯视频 + 四段式客服回应 + 标题 A/B 测试形成可执行闭环")
    add_card(s12, 0.45, 1.32, 3.85, 4.55, "C5 短视频分镜脚本（30–45秒）", [
        ("0–5s 甜萌同框", "萌趣趣公仔与三杯新品同框特写：“霸王茶姬可可系列，与你甜萌相遇！”"),
        ("5–20s 三款速览", "依次特写云漫（茶韵回甘）、橙巧（橙香碰撞）、黑森林（浓郁甜点感）杯中色泽。"),
        ("20–25s 黄金法则", "三杯并排弹出字幕【先选甜度，再选风味！】手势引导点单秘诀。"),
        ("25–30s 点单示范", "画面示范：云漫选少糖、橙巧选正常甜度、黑森林选小杯装。"),
        ("30–45s 周边提醒", "展示杯套纸袋并口播：“数量有限，详情以官方公告及门店现场为准！”"),
    ], accent_color=TEAL_ACCENT, font_size=10.5, space_after=4)
    add_card(s12, 4.48, 1.32, 4.45, 4.55, "C6 UGC 评论区运营话术卡（主阵地）", [
        ("部署阵地 (86.6%)", "重点巡检高互动普通 UGC 笔记评论区，对“排队/贵”高赞差评设单条预警。"),
        ("肠胃不适 (四段式)", "① 致歉 → ② 建议立即停饮并休息 → ③ 持续不适务必及时就医 → ④ 记录反馈内部优化；严禁诊断归因或承诺赔偿。"),
        ("价格嫌贵 (4.2%)", "共情理解价格关注，说明原料工艺标准；严禁承诺降价或编造非官方优惠。"),
        ("橙巧微苦 (23.7%)", "解释“橙皮+可可”风味签名，建议下次尝试正常甜度或加冰平衡口感。"),
        ("周边断货/门店 (J=0.119)", "致歉并引导查看官方公告或提前电询门店；严禁口头承诺库存或补货时间。"),
    ], accent_color=RED_ACCENT, font_size=10.4, space_after=4)
    add_card(s12, 9.11, 1.32, 3.77, 4.55, "C7 标题单变量 A/B 测试方案", [
        ("实验定位", "针对 C1 图文验证不同标题对 14.0% 纠结人群的吸引力（仅作实验设计，不虚报结果）。"),
        ("控制变量", "正文、配图、发布时段、账号与预算完全一致，仅替换标题。"),
        ("A/B/C 对照组", "A组（甜度前置）：《…先选甜度，再入可可风味地图！》\nB组（IP好奇）：《萌趣趣驾到！…专属可可风味之旅开启！》\nC组（差异指南）：《三款风味大揭秘！萌趣趣点单指南，不再纠结！》"),
        ("指标与判定", "主指标=评论区有效选杯咨询数；次指标=收藏数；观测 48 小时，主指标差距 <20% 判为无显著差异。"),
    ], accent_color=AMBER_ACCENT, font_size=10.3, space_after=4)
    add_kpi_strip(s12, 0.45, 6.00, 12.43, 1.05, [
        ("C5 视频核心动作", "20–25秒强提示“先选甜度，再选风味”拆解甜腻枢纽", TEAL_ACCENT),
        ("C6 客服合规红线", "肠胃不适严守“停饮→就医”四段式，零医疗与库存承诺", RED_ACCENT),
        ("C7 实验判定准则", "同正文/配图/预算单变量测试 48 小时，拒绝伪造转化率", AMBER_ACCENT),
    ])
    add_notes(s12, "除图文外，任务4还输出了45秒选杯短视频脚本、针对86.6% UGC阵地的评论区四段式应急话术卡，以及严格控制变量的标题A/B测试设计方案——明确标注A/B测试仅为设计方案，不冒充已投放结果。")

    # ---------------- Slide 13: AI Log & Verification ----------------
    s13 = prs.slides.add_slide(blank)
    set_slide_bg(s13)
    add_header(s13, 13, TOTAL, "AI 日志 · 溯源", "LLM 工具使用说明、三轮对话工作流与主张溯源核查",
               "通过 OpenRouter（google/gemini-2.5-flash）完成三轮校准闭环，全部交互原文与溯源表留档于 06_llm_marketing/")
    add_card(s13, 0.45, 1.32, 5.55, 2.82, "AI 工具协作架构（06_llm_marketing/）", [
        ("模型与参数", "通过 OpenRouter API 调用 google/gemini-2.5-flash (temperature=0.4)，累计输入 20,590 tokens、输出 15,710 tokens。"),
        ("Turn 1 战略校准", "注入任务 1–3 全套核实指标，先令模型复述 4 项核心判断与合规红线，预防幻觉。"),
        ("Turn 2 方案生成", "在锁定证据包约束下生成 C1–C7 七大模块完整文案与自检说明。"),
        ("Turn 3 独立审校", "切换为法务合规官视角逐句审查禁用词，输出 8 条主张溯源清单与 5 项门店核验表。"),
    ], accent_color=TEAL_ACCENT, font_size=10.5, space_after=4)
    add_card(s13, 0.45, 4.30, 5.55, 2.74, "人工质控与自动化验证闭环", [
        ("人工纠偏记录", "纠偏早期草稿 6 处问题：删无依据趋势、修正水军窄口径、区分共现与中心性、禁用未检验“显著”及功效词。"),
        ("代码断言全通过", "scripts/test_analysis.py 14 项数据哈希、分母一致性与图拓扑往返测试 100% 通过 (OK)。"),
        ("发布前门店五核", "人工核对：① 甜度档位名称 ② 小杯装供给 ③ 周边款式规格 ④ 门店培训 ⑤ 可调饮品配方。"),
    ], accent_color=COCOA_MID, font_size=10.5, space_after=4)
    add_table(
        s13, 6.2, 1.32, 6.68, 5.72,
        ["核心营销主张 / 文案表达", "对应数据证据与分析模块", "法务合规审校结果"],
        [
            ["C1/C5：先选甜度，再选风味", "甜腻 10.9% 居首，Strength=101、Betweenness=0.821 枢纽 (Gephi)", "合规 · 拆解共现核心"],
            ["C2 云漫：少糖/温热/小杯/勿空腹", "云漫肠胃提及 20.8% (80/384)，低意愿 OR=29.0 (Tableau+Weka)", "合规 · 零医疗功效承诺"],
            ["C3 橙巧：微苦是独特风味签名", "橙巧苦涩怪味提及 23.7% (67/283，3.6×全量基准) (Tableau)", "合规 · 正向预期管理"],
            ["C1/C5 黑森林：少糖或小杯甜点级", "甜腻 15.1%、嫌贵 13.7% (3.3×基准)、热量 8.5% (Tableau)", "合规 · 不虚构价格配方"],
            ["C4/C6：周边规则以官方及门店为准", "IP 意愿 1.20；周边×门店 J=0.1189 全网最高绑定 (Gephi+Tableau)", "合规 · 不承诺库存补货"],
            ["C6 部署于普通 UGC 笔记评论区", "86.6% 评论 (1,816/2,096) 沉淀在 UGC 笔记，Modularity=0.958", "合规 · 精准匹配阵地"],
        ],
        col_widths=[2.35, 2.75, 1.58], font_size=10.0
    )
    add_notes(s13, "这是AI工具日志与事实溯源核查页。我们通过OpenRouter API进行了完整三轮交互：校准、生成、独立合规审校，所有原始Prompt与回复均已存档，并核对了每条主张的证据出处与合规红线。")

    # ---------------- Slide 14: Limitations & Conclusion ----------------
    s14 = prs.slides.add_slide(blank)
    set_slide_bg(s14)
    add_header(s14, 14, TOTAL, "局限与总结", "研究边界声明与大数据营销核心结论",
               "恪守数据客观边界（提及率 ≠ 发病率，意愿分 ≠ 销量）；用精准预期管理与 UGC 评论区运营打通口碑最后一公里")
    add_card(s14, 0.45, 1.32, 6.05, 4.35, "一、必须正视的研究局限与数据边界", [
        ("平台与采样框限制", "样本仅源自小红书单平台、特定关键词与最新排序，代表“平台可见舆论场”，不可直接外推至线下沉默消费者全体。"),
        ("模型识别 ≠ 生理/临床事实", "Jev 识别的“肠胃不适”“失眠心悸”为文本顾虑或主观反馈提及率（p≥0.50），绝不可等同于医学发病率或食品安全结论。"),
        ("文本意愿 ≠ 实际购买转化", "意愿得分（0–2）与逻辑回归优势比（OR）属横截面文本关联，缺乏曝光量、门店 POS 销量与真实复购率闭环验证。"),
        ("统计检验与人工抽检边界", "单品痛点倍数为描述性对比；130 条分层抽样（review_sample.csv）已导出备查，未完成独立盲审前不虚报人工准确率。"),
    ], accent_color=RED_ACCENT, font_size=11.0, space_after=5)
    add_card(s14, 6.72, 1.32, 6.16, 4.35, "二、三大研究问题核心商业结论闭环", [
        ("问题 1（为什么来）", "口味（64.3%/64.8%）是核心基本盘，Monchhichi IP（约15%）提供高情绪（2.30–2.46）与高意愿钩子；14.0% 未指明人群亟需选杯导航。"),
        ("问题 2（被什么劝退）", "“甜腻”是连结热量、肠胃与价格的共现总枢纽；三款单品痛点高度分化——云漫在肠胃（20.8%）、橙巧在苦怪（23.7%）、黑森林在甜腻与价格（15.1%/13.7%）。"),
        ("问题 3（如何破局）", "无需改动配方——用“先选甜度”拆解甜腻枢纽，按单品定制饮用场景与风味预期，将客服回应下沉至占 86.6% 评论的 UGC 阵地，并用 A/B 测试迭代。"),
    ], accent_color=TEAL_ACCENT, font_size=11.0, space_after=5)
    add_kpi_strip(s14, 0.45, 5.82, 12.43, 1.22, [
        ("交付文档 1 · 完整分析报告", "霸王茶姬可可系列大数据营销分析报告.docx\n(含封面、目录、全流程图表与完整 AI 交互日志)", COCOA_DARK),
        ("交付文档 2 · 汇报演示文稿", "霸王茶姬可可系列大数据营销期中汇报.pptx\n(14 页定稿版 + 演讲备注 + 课堂展示口播稿)", TEAL_ACCENT),
        ("交付文档 3 · 原始数据集", "01_raw/霸王茶姬可可系列_1000篇.csv\n(10,032 行 × 21 列原始记录 + 14 项自动化测试通过)", RED_ACCENT),
    ])
    add_notes(s14, "最后主动汇报研究边界：样本仅限小红书可见讨论、模型提及率不等于发病率、缺乏真实销量转化数据。在此边界内，我们给出了“甜度前置+一饮一策+UGC评论区下沉+A/B验证”的可落地营销闭环。谢谢各位老师同学！")

    prs.save(OUT_PPT)
    print(f"Saved upgraded final PPT: {OUT_PPT} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_ppt()
