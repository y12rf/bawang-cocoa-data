# -*- coding: utf-8 -*-
"""
生成定稿版 PPT 演示文档：deliverables/霸王茶姬可可系列大数据营销期中汇报.pptx
"""
import os
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

OUT_DIR = Path("deliverables")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PPT = OUT_DIR / "霸王茶姬可可系列大数据营销期中汇报.pptx"

# Palette: Warm Cream + Cocoa Brown + Terracotta Red + Teal Accent
BG_CREAM = RGBColor(250, 247, 242)
CARD_WHITE = RGBColor(255, 255, 255)
COCOA_DARK = RGBColor(59, 35, 20)
COCOA_MID = RGBColor(102, 66, 41)
RED_ACCENT = RGBColor(178, 58, 46)
TEAL_ACCENT = RGBColor(45, 106, 106)
AMBER_ACCENT = RGBColor(201, 119, 36)
TEXT_DARK = RGBColor(38, 34, 32)
TEXT_MUTED = RGBColor(105, 98, 92)
BORDER_LIGHT = RGBColor(222, 214, 204)
HEADER_BAND = RGBColor(242, 234, 223)

FONT_MAIN = "Microsoft YaHei"


def set_slide_bg(slide, color=BG_CREAM):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, page_num: int, total_pages: int, tag: str, title: str, takeaway: str):
    # Top thin accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = COCOA_DARK
    bar.line.fill.background()

    # Tag pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.45), Inches(0.22), Inches(2.2), Inches(0.32))
    pill.fill.solid()
    pill.fill.fore_color.rgb = HEADER_BAND
    pill.line.color.rgb = BORDER_LIGHT
    tf_p = pill.text_frame
    tf_p.word_wrap = False
    tf_p.margin_left = tf_p.margin_right = Inches(0.08)
    tf_p.margin_top = tf_p.margin_bottom = Inches(0.02)
    p = tf_p.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = tag
    r.font.name = FONT_MAIN
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = COCOA_MID

    # Page number
    tb_pg = slide.shapes.add_textbox(Inches(11.8), Inches(0.22), Inches(1.1), Inches(0.32))
    p_pg = tb_pg.text_frame.paragraphs[0]
    p_pg.alignment = PP_ALIGN.RIGHT
    r_pg = p_pg.add_run()
    r_pg.text = f"{page_num} / {total_pages}"
    r_pg.font.name = FONT_MAIN
    r_pg.font.size = Pt(11)
    r_pg.font.color.rgb = TEXT_MUTED

    # Title
    tb_t = slide.shapes.add_textbox(Inches(2.8), Inches(0.18), Inches(9.0), Inches(0.42))
    tf_t = tb_t.text_frame
    tf_t.margin_top = tf_t.margin_bottom = Inches(0)
    pt = tf_t.paragraphs[0]
    rt = pt.add_run()
    rt.text = title
    rt.font.name = FONT_MAIN
    rt.font.size = Pt(21)
    rt.font.bold = True
    rt.font.color.rgb = COCOA_DARK

    # Action title / takeaway banner
    banner = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(0.68), Inches(12.43), Inches(0.52))
    banner.fill.solid()
    banner.fill.fore_color.rgb = HEADER_BAND
    banner.line.fill.background()

    accent_l = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(0.68), Inches(0.07), Inches(0.52))
    accent_l.fill.solid()
    accent_l.fill.fore_color.rgb = RED_ACCENT
    accent_l.line.fill.background()

    tf_b = banner.text_frame
    tf_b.word_wrap = True
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_b.margin_left = Inches(0.2)
    pb = tf_b.paragraphs[0]
    rb = pb.add_run()
    rb.text = f"核心结论：{takeaway}"
    rb.font.name = FONT_MAIN
    rb.font.size = Pt(13)
    rb.font.bold = True
    rb.font.color.rgb = COCOA_DARK


def add_card(slide, left, top, width, height, title=None, bullets=None, accent_color=TEAL_ACCENT, font_size=12.5):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.02
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_WHITE
    card.line.color.rgb = BORDER_LIGHT
    card.line.width = Pt(1)

    if title or bullets:
        tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.14), Inches(width - 0.36), Inches(height - 0.28))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
        first = True
        if title:
            p = tf.paragraphs[0]
            first = False
            p.space_after = Pt(6)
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
                p.space_after = Pt(5)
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


def add_picture_fit(slide, img_path: str, left: float, top: float, max_w: float, max_h: float):
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    # Add white backing frame
    frame = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(max_w), Inches(max_h))
    frame.adjustments[0] = 0.015
    frame.fill.solid()
    frame.fill.fore_color.rgb = CARD_WHITE
    frame.line.color.rgb = BORDER_LIGHT
    frame.line.width = Pt(1)
    slide.shapes.add_picture(img_path, Inches(x + 0.05), Inches(y + 0.05), width=Inches(w - 0.1), height=Inches(h - 0.1))


def add_table(slide, left, top, width, height, headers, rows, col_widths=None, font_size=11):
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
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT_MAIN
            r.font.size = Pt(font_size)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = TEXT_DARK
    return tbl_shape


def add_notes(slide, text: str):
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text


def build_ppt():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    TOTAL = 14

    # ---------------- Slide 1: Cover ----------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, COCOA_DARK)
    deco = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    deco.fill.solid()
    deco.fill.fore_color.rgb = AMBER_ACCENT
    deco.line.fill.background()

    tb_course = s1.shapes.add_textbox(Inches(0.95), Inches(1.15), Inches(11.0), Inches(0.45))
    p = tb_course.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "《大数据营销》课程期中作业汇报"
    r.font.name = FONT_MAIN
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = RGBColor(235, 195, 145)

    tb_title = s1.shapes.add_textbox(Inches(0.95), Inches(1.85), Inches(11.4), Inches(1.65))
    tf = tb_title.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "霸王茶姬可可系列 × Monchhichi 联名\n社交媒体大数据营销诊断与精准沟通策略"
    r1.font.name = FONT_MAIN
    r1.font.size = Pt(34)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(255, 252, 247)

    tb_sub = s1.shapes.add_textbox(Inches(0.95), Inches(3.85), Inches(11.4), Inches(0.6))
    p2 = tb_sub.text_frame.paragraphs[0]
    r2 = p2.add_run()
    r2.text = "云漫可可 · 橙巧可可 · 可可黑森林 ｜ 消费者“为什么来、被什么劝退、如何回应”"
    r2.font.name = FONT_MAIN
    r2.font.size = Pt(16)
    r2.font.color.rgb = RGBColor(222, 206, 190)

    # 4 metric pills at bottom
    metrics = [
        ("1,140 篇 / 10,032 行", "小红书原始采集数据集"),
        ("442 篇 / 2,096 条", "两阶段清洗后有效 UGC 样本"),
        ("Gephi + Weka + Tableau", "社会网络 · 预测建模 · 多维透视"),
        ("OpenRouter LLM 三轮日志", "证据锚定内容生成与合规审校"),
    ]
    for idx, (val, desc) in enumerate(metrics):
        x = 0.95 + idx * 2.95
        box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.85), Inches(2.75), Inches(1.15))
        box.adjustments[0] = 0.08
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(78, 48, 29)
        box.line.color.rgb = RGBColor(145, 102, 68)
        tf_m = box.text_frame
        tf_m.word_wrap = True
        tf_m.vertical_anchor = MSO_ANCHOR.MIDDLE
        pm1 = tf_m.paragraphs[0]
        pm1.alignment = PP_ALIGN.CENTER
        rm1 = pm1.add_run()
        rm1.text = val
        rm1.font.name = FONT_MAIN
        rm1.font.size = Pt(13.5)
        rm1.font.bold = True
        rm1.font.color.rgb = RGBColor(255, 214, 165)
        pm2 = tf_m.add_paragraph()
        pm2.alignment = PP_ALIGN.CENTER
        rm2 = pm2.add_run()
        rm2.text = desc
        rm2.font.name = FONT_MAIN
        rm2.font.size = Pt(11)
        rm2.font.color.rgb = RGBColor(232, 222, 212)

    tb_foot = s1.shapes.add_textbox(Inches(0.95), Inches(6.55), Inches(11.4), Inches(0.4))
    pf = tb_foot.text_frame.paragraphs[0]
    rf = pf.add_run()
    rf.text = "提交日期：2026 年 11 月 15 日 ｜ 仓库：github.com/y12rf/bawang-cocoa-data"
    rf.font.name = FONT_MAIN
    rf.font.size = Pt(12)
    rf.font.color.rgb = RGBColor(198, 184, 170)
    add_notes(s1, "各位老师、同学好！今天我汇报《大数据营销》期中作业：基于小红书 1,140 篇笔记、1 万余条原始数据的霸王茶姬可可系列 × Monchhichi 联名营销诊断与精准内容方案。")

    # ---------------- Slide 2: Research Questions & Framework ----------------
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, 2, TOTAL, "问题与框架", "核心营销问题与全链路技术路径",
               "消费者被口味和联名吸引，却被甜腻、单品顾虑和规则问题劝退——品牌需靠精准沟通而非改配方破局")
    add_card(s2, 0.45, 1.38, 6.05, 2.92, "一、聚焦三大商业营销问题", [
        ("驱动归因", "消费者购买该系列究竟冲着可可口味本身，还是 Monchhichi 联名周边？"),
        ("痛点异质性", "负向反馈的核心痛点是什么？云漫、橙巧、黑森林三款单品的劝退点是否分化？"),
        ("转化与落地", "在不改动产品配方的前提下，如何通过内容定位、饮用场景引导与评论区运营化解负评？"),
    ], accent_color=RED_ACCENT, font_size=12.0)
    add_card(s2, 6.75, 1.38, 6.13, 2.92, "二、任务 1–4 闭环研究设计", [
        ("任务 1 数据获取", "DrissionPage 采集小红书系列关键词（1,140 篇 / 10,032 行），规则+Jev 两阶段清洗。"),
        ("任务 2 网络与预测", "Gephi 0.10.1 构建痛点共现网（9节点/26边）与用户互动网（1,891节点），并做 Weka 预测探索。"),
        ("任务 3 多维可视化", "Tableau 制作 3×9 痛点热图、动机×意愿分布图及广度×损伤行动优先级矩阵。"),
        ("任务 4 AI 内容生成", "OpenRouter LLM 三轮校准生成 C1–C7 营销方案与独立合规溯源日志。"),
    ], accent_color=TEAL_ACCENT, font_size=11.3)

    # Bottom process bar
    steps = [
        ("01 采集与治理", "10,032 行 → 442 笔记 / 2,096 评论"),
        ("02 Gephi 社会网络", "甜腻枢纽 (Betweenness=0.82) + 86.6% UGC 阵地"),
        ("03 Weka 探索预测", "逻辑回归 AUC=0.816；肠胃 OR=29.0"),
        ("04 Tableau 多维透视", "三款单品锚点分化 + 行动优先级矩阵"),
        ("05 LLM 精准内容", "C1–C7 落地文案 + 三轮合规审校日志"),
    ]
    for i, (st, sd) in enumerate(steps):
        x = 0.45 + i * 2.52
        box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.52), Inches(2.35), Inches(2.38))
        box.adjustments[0] = 0.04
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_WHITE
        box.line.color.rgb = COCOA_MID if i in (1, 3) else BORDER_LIGHT
        box.line.width = Pt(1.5 if i in (1, 3) else 1)
        tf_s = box.text_frame
        tf_s.word_wrap = True
        tf_s.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf_s.margin_left = tf_s.margin_right = Inches(0.14)
        ps1 = tf_s.paragraphs[0]
        ps1.alignment = PP_ALIGN.CENTER
        ps1.space_after = Pt(8)
        rs1 = ps1.add_run()
        rs1.text = st
        rs1.font.name = FONT_MAIN
        rs1.font.size = Pt(13)
        rs1.font.bold = True
        rs1.font.color.rgb = COCOA_DARK
        ps2 = tf_s.add_paragraph()
        ps2.alignment = PP_ALIGN.CENTER
        rs2 = ps2.add_run()
        rs2.text = sd
        rs2.font.name = FONT_MAIN
        rs2.font.size = Pt(11.5)
        rs2.font.color.rgb = TEXT_MUTED
    add_notes(s2, "研究从三个商业问题出发：为什么买、被什么劝退、怎么在不改配方的前提下靠运营沟通化解。整个流程严格打通了数据治理、Gephi、Weka 预测、Tableau 和 LLM 内容生成。")

    # ---------------- Slide 3: Task 1 Data Funnel & Discipline ----------------
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, 3, TOTAL, "任务 1 · 数据治理", "样本获取与两阶段清洗漏斗（严守分母纪律）",
               "剔除 337 篇软广/他牌笔记与 2,913 条无效/级联评论后，锁定 442 篇 UGC 笔记与 2,096 条观点评论")
    add_table(
        s3, 0.45, 1.4, 7.3, 5.45,
        ["数据阶段", "笔记样本（篇）", "评论样本（条）", "核心处理规则与剔除构成"],
        [
            ["原始抓取", "1,140（去重）", "9,489（不含543空占位）", "小红书系列关键词 + 最新排序，共 10,032 行记录"],
            ["阶段一：规则预清洗", "779 保留\n（另归档72官方）", "5,009 保留\n（另归档1,405作者回复）", "剔除289篇旧帖/克隆通稿/交易贴；剔除3,075条无实质水评/表情/刷屏"],
            ["阶段二：Jev 语义精洗", "442 有效 UGC\n（351 高把握度）", "2,096 有效观点\n（1,739 高把握度）", "剔除337篇软广/他牌/纯图；级联剔除2,380条及直接剔除533条闲聊"],
            ["有效样本分布", "覆盖 268 篇有评笔记", "UGC 来源 1,816 (86.6%)\n官方来源 280 (13.4%)", "UGC 笔记 219 篇（篇均 8.29 条）vs 官方/门店 49 篇（篇均 5.71 条）"],
        ],
        col_widths=[1.6, 1.45, 1.75, 2.5], font_size=11.5
    )
    add_card(s3, 7.98, 1.4, 4.9, 5.45, "严格的数据口径纪律", [
        ("双层分母严禁混用", "笔记驱动占比分母为 442 篇；评论痛点与动机分母为 2,096 条；单品注释分母以各单品实有评论数为准。"),
        ("模型识别 ≠ 生理发生率", "九类痛点采用 Jev Noul 概率 p≥0.50 多标签判定，代表“样本内文本提及率”，绝不可外推为人群腹泻率或临床发生率。"),
        ("评论条数 ≠ 消费者人数", "评论嵌套在 268 篇笔记之下，且已对 0.40/0.50/0.60 阈值与高把握度子集（1,739 条）完成敏感性核验。"),
        ("86.6% 沉淀于 UGC 阵地", "真正的高浓度消费者讨论与吐槽集中在普通 UGC 笔记下方，而非品牌官方号正文之下。"),
    ], accent_color=RED_ACCENT, font_size=12.0)
    add_notes(s3, "任务1共采集10,032行、1,140篇笔记，经过规则清洗与Jev模型两层过滤，最终锁定442篇有效笔记和2,096条消费者评论。特别注意：86.6%的评论沉淀在普通UGC笔记下，这是后续运营主阵地的核心依据。")

    # ---------------- Slide 4: Task 2 Gephi Pain Network ----------------
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, 4, TOTAL, "任务 2 · Gephi 网络", "痛点共现网络分析：甜腻是跨体验枢纽，周边×门店形成运维簇",
               "Gephi 0.10.1 验证：甜腻糊嘴加权度（101）与中介中心性（0.821）居全网首位，负向体验呈组合爆发")
    add_picture_fit(s4, "04_gephi/痛点网络图.png", 0.45, 1.38, 5.65, 5.65)
    add_card(s4, 6.3, 1.38, 6.58, 5.65, "Gephi 0.10.1 网络拓扑与商业洞察", [
        ("网络全局指标", "9 节点、26 条无向加权边（总权重 181）、图密度 0.722、平均加权度 40.222（ForceAtlas 2 布局）。"),
        ("第一大枢纽：甜腻糊嘴", "提及 228 次（10.9%），Strength=101、Betweenness=0.8214 全网最高；一条“太甜”的评论常连带触发热量（25次, J=0.083）、肠胃（22次, J=0.064）与价格抱怨（20次, J=0.067）。"),
        ("运维独立耦合簇", "“周边断货/规则坑 × 门店体验差”共现 17 次，Jaccard 系数达 0.1189（全网绑定度最高），反映活动执行与店员发放规则易引发连带差评。"),
        ("跨阈值敏感性稳健", "在 0.5 阈值下，高把握度子集（N=1,739）与纯消费者来源（N=1,816）前五强共现边重合度均为 5/5；按笔记聚合（per_note_OR, N=268）重合 3/5。"),
        ("商业落点", "内容端必须把“先选甜度”前置拆解甜腻枢纽；周边运营须同步规范门店核销话术。"),
    ], accent_color=TEAL_ACCENT, font_size=11.8)
    add_notes(s4, "任务2核心图是Gephi导出的痛点共现网络。9个痛点、26条加权边，平均加权度40.222。甜腻糊嘴的中介中心性高达0.8214，同时连着热量、肠胃和价格抱怨；而周边规则与门店体验的Jaccard高达0.1189，说明门店执行是另一条独立痛点簇。")

    # ---------------- Slide 5: Task 2 Gephi Interaction Network ----------------
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, 5, TOTAL, "任务 2 · 互动网络", "评论者—作者互动网络：高度去中心化的 UGC 碎片结构",
               "1,891 节点、1,786 条有向边呈 151 个离散社群（Modularity=0.958），舆情干预必须下沉至原生 UGC 评论区")
    add_picture_fit(s5, "04_gephi/互动网络图.png", 0.45, 1.38, 5.65, 5.65)
    add_card(s5, 6.3, 1.38, 6.58, 5.65, "用户互动网络结构解析与阵地选择", [
        ("角色与边结构", "共 1,891 节点（蓝色评论人 1,651、橙色笔记作者 222、双重角色 18）与 1,786 条有向评论边（累计 2,096 次评论行为，无自环）。"),
        ("高模块度碎片化拓扑", "Gephi 模块度 Modularity = 0.958，识别出 151 个高度分散的局部讨论社群（126 个弱连通分量），互惠率 reciprocity = 0.0。"),
        ("无单一中心垄断", "最高入度笔记作者（InDegree=67, 加权入度 76）仅占全量评论 3.6%，没有单一头部达人控制整个联名舆论场。"),
        ("UGC 承载优势", "86.6% 的评论（1,816/2,096）发生在普通 UGC 笔记下，篇均评论 8.29 条，明显高于官方/门店笔记的 5.71 条。"),
        ("营销启示", "只守官方号评论区会漏掉近九成真实反馈；品牌必须建立覆盖中腰部与素人 UGC 笔记评论区的巡检与回应机制。"),
    ], accent_color=COCOA_MID, font_size=12.0)
    add_notes(s5, "第二张Gephi图是1,891个节点、1,786条边的评论者到作者互动网络。模块度高达0.958、拆成151个分散社群，说明讨论完全不是一两个头部账号带动的，86.6%的评论在分散UGC笔记下面，决定了我们的回应话术必须部署在UGC评论区。")

    # ---------------- Slide 6: Task 2 Bonus Weka Predictive Exploration ----------------
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, 6, TOTAL, "任务 2 选做 · Weka 预测", "探索性预测建模：哪些痛点真正摧毁尝试/复购意愿？",
               "逻辑回归 5 折交叉验证 AUC=0.816：肠胃不适（OR=29.0）低意愿率高达 90.7%，而周边断货（46.4%）并未打消购买欲")
    add_picture_fit(s6, "05_weka/weka_feature_importance.png", 0.45, 1.38, 8.15, 5.65)
    add_card(s6, 8.8, 1.38, 4.08, 5.65, "预测洞察与 Weka 交付", [
        ("模型与导出", "已导出标准 Weka ARFF（05_weka/cocoa_comments_model.arff），目标为低尝试/复购意愿（意愿<1.0，全量基准 32.9%）；逻辑回归 AUC=0.816，决策树 AUC=0.716。"),
        ("第一意愿杀手：肠胃不适", "控制产品与动机后 OR=29.00（p<0.001），命中者 90.7% 呈低意愿，均值从 1.13 跌至 0.57。"),
        ("口味与价格次之", "门店体验差（OR=11.18）、苦涩怪味（OR=9.01, 低意愿 68.8%）、价格嫌贵（OR=9.00, 低意愿 77.5%）。"),
        ("周边痛点的反差", "周边规则命中者情感明显变差（2.02→1.43），但低意愿率仅 46.4%（OR=4.95），IP 刚需支撑意愿韧性。"),
    ], accent_color=RED_ACCENT, font_size=11.5)
    add_notes(s6, "在选做预测分析中，我们导出了标准Weka ARFF文件并运行5折交叉验证，逻辑回归AUC达到0.816。最关键的发现是：肠胃不适使低意愿率飙升到90.7%（OR=29.0），而周边断货虽然招骂，低意愿率仅46.4%，说明IP粉丝的购买韧性依然很强。")

    # ---------------- Slide 7: Task 3 Tableau Chart 1 (3x9 Heatmap) ----------------
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, 7, TOTAL, "任务 3 · Tableau 图 1", "三饮品 × 九痛点提及率热图：三款单品核心矛盾完全分化",
               "云漫痛点在肠胃（20.8%）、橙巧痛点在苦怪（23.7%）、黑森林痛点在甜腻与价格（15.1%/13.7%），不可用一套话术通吃")
    add_picture_fit(s7, "05_tableau/01三饮品九痛点提及率.png", 0.45, 1.38, 7.65, 5.65)
    add_card(s7, 8.3, 1.38, 4.58, 5.65, "单品差异化锚点（vs 全量基准）", [
        ("云漫可可（N=384）", "肠胃不适提及率 20.8%（80条），约为全量基准 6.7% 的 3.1 倍；甜腻 16.7%、失眠心悸 5.7% 亦高于均值。策略：给温热/小杯/勿空腹饮用场景建议。"),
        ("橙巧可可（N=283，含Gelato）", "苦涩怪味提及率 23.7%（67条），约为基准 6.6% 的 3.6 倍；寡淡无味 7.4%。策略：把苦感写成风味签名做前置预期管理。"),
        ("可可黑森林（N=284）", "甜腻 15.1%（43条）与价格嫌贵 13.7%（39条，约为基准 4.2% 的 3.3 倍）双高，热量焦虑 8.5%。策略：甜品位价值感沟通。"),
        ("口径提示", "三款合计 951 条，余 1,145 条属系列综合/周边等类别；倍数为描述性对照，未作显著性检验。"),
    ], accent_color=TEAL_ACCENT, font_size=11.6)
    add_notes(s7, "这是Tableau导出的核心3×9痛点热图。一眼可见三款单品的痛点结构完全错开：云漫是20.8%的肠胃不适，橙巧是23.7%的苦涩怪味，黑森林则是15.1%甜腻叠加13.7%嫌贵。这直接决定了任务4必须一饮一策。")

    # ---------------- Slide 8: Task 3 Tableau Chart 2 (Motivation x Willingness) ----------------
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, 8, TOTAL, "任务 3 · Tableau 图 2", "消费动机 × 单品尝试/复购意愿分布：口味是底盘，IP 推高情绪与意愿",
               "三款饮品评论 79%–87% 为口味动机；而 IP 周边人群展现更高的情绪分（2.30–2.46）与尝试意愿（1.20–1.23）")
    add_picture_fit(s8, "05_tableau/02动机与意愿分布.png", 0.45, 1.38, 8.2, 5.65)
    add_card(s8, 8.85, 1.38, 4.03, 5.65, "动机与意愿分布核心发现", [
        ("单品由口味主导", "云漫（79.2%）、橙巧（84.5%）、黑森林（86.6%）均以口味品质讨论为主，平均意愿集中于 1.03–1.08（0–2 尺度）。"),
        ("IP 动机高情绪高意愿", "联名周边/包材评论（N=235）中 98.3% 为 IP 动机，均值情感 2.30、意愿 1.20；系列整体 IP 组（N=58）情感达 2.46、意愿 1.23。"),
        ("系列“未指明”入口缺口", "“可可系列整体”中有 19.1%（154/806）及全量 14.0%（294/2,096）属未指明动机，处于观望纠结态。"),
        ("商业动作", "用“IP 钩子”引流，用“风味地图”承接 14% 观望人群并分流至合适单品。"),
    ], accent_color=AMBER_ACCENT, font_size=11.5)
    add_notes(s8, "第二张Tableau图展示动机与意愿分布。单品讨论中近八成以上围绕口味，而联名周边人群情绪和意愿明显偏高；同时系列整体中有19.1%的评论动机未指明，说明很多人不知道三款怎么选，急需一张选杯风味地图。")

    # ---------------- Slide 9: Task 3 Chart 3 (Action Priority Matrix) ----------------
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, 9, TOTAL, "任务 3 拓展 · 行动矩阵", "痛点提及广度 × 意愿损伤深度矩阵：锁定 P0/P1/P2 三级干预",
               "肠胃不适（-0.56）、价格嫌贵（-0.44）、苦涩怪味（-0.44）单位损伤最深；甜腻（10.9%）广度居首且伴生多重抱怨")
    add_picture_fit(s9, "05_tableau/03痛点提及率与意愿落差行动矩阵.png", 0.45, 1.38, 8.15, 5.65)
    add_card(s9, 8.8, 1.38, 4.08, 5.65, "三级运营优先级矩阵", [
        ("P0 核心拦截区（右上）", "甜腻（10.9%, -0.39）+ 肠胃（6.7%, -0.56）+ 苦怪（6.6%, -0.44）。动作：主推图文首屏提示降甜度；云漫推饮用场景；橙巧置顶风味预期。"),
        ("P1 精准补偿区（左上）", "价格嫌贵（4.2%, -0.44，集中于黑森林）。动作：不虚构促销，强化“甜品级浓醇体验”价值表达。"),
        ("P2 规则透明区（左下）", "周边规则（3.3%, -0.10）与门店体验（4.3%, -0.30）。动作：评论区置顶官方库存查询与核销规则，防止线下跑空怨气外溢。"),
    ], accent_color=RED_ACCENT, font_size=11.8)
    add_notes(s9, "我们将提及率与意愿落差结合，构建了第3张行动优先级矩阵图：右上角P0区是甜腻、肠胃和苦怪，必须立刻通过内容拦截；左上角价格嫌贵针对黑森林做价值补偿；左下角周边规则虽然情绪差，但意愿损伤最小，做好规则置顶即可。")

    # ---------------- Slide 10: Supplement S3 & S5 ----------------
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, 10, TOTAL, "深度补充洞察", "供需结构对照（S3）与声量≠共鸣的爆款预警（S5）",
               "主线内容供需高度匹配（口味约65%、IP约15%）；但“排队/贵/睡不着”低频吐槽易出现单条高赞爆款，须逐条盯防")
    add_picture_fit(s10, "supplement_2026-11-12/figS3_driver_motivation.png", 0.45, 1.38, 6.1, 3.85)
    add_picture_fit(s10, "supplement_2026-11-12/figS5_keyword_resonance.png", 6.78, 1.38, 6.1, 3.85)
    add_card(s10, 0.45, 5.38, 6.1, 1.62, "结构对照：主线一致，补齐 14% 入口", [
        "笔记驱动（N=442）与评论动机（N=2,096）在口味（64.3% vs 64.8%）、IP（14.7% vs 15.0%）高度吻合；无需推翻主线，重点补齐 14.0% 未明确动机的决策入口。",
    ], accent_color=TEAL_ACCENT, font_size=11.2)
    add_card(s10, 6.78, 5.38, 6.1, 1.62, "声量 ≠ 共鸣（原始 9,489 条线索，含中位数限定）", [
        "“排队”（均赞 59.7）、“贵”（21.4）远高于“甜/苦”（4.2/4.4），但各词获赞中位数均为 0–1（“排队”第1条占总赞 55%）；低频运维话题须设单条高赞预警。",
    ], accent_color=AMBER_ACCENT, font_size=11.2)
    add_notes(s10, "补充分析两张图揭示了两个易被忽略的盲区：左图显示笔记与评论在口味、IP上高度对齐，只需填补14%未明确入口；右图在原始9,489条评论中发现，排队、贵等词虽然总提及少，但极易产生高赞爆款差评，监测优先级不能只看频次。")

    # ---------------- Slide 11: Task 4 Marketing Content C1-C4 ----------------
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11)
    add_header(s11, 11, TOTAL, "任务 4 · 内容矩阵", "AI 驱动精准营销图文矩阵（C1–C4）：一饮一策、证据锚定",
               "基于真实洞察生成四篇差异化小红书图文：甜度前置拆枢纽、场景建议解顾虑、风味预期消苦感、IP 钩子引口味")
    cards_c = [
        ("C1 主推·风味地图《三杯可可怎么选？先看你怕不怕甜》", RED_ACCENT, [
            ("目标人群", "14.0% 未明确动机及首次点单纠结人群。"),
            ("核心策略", "首屏前置“先选低甜度”拆解甜腻枢纽；用“茶感云漫 / 签名苦橙巧 / 浓郁甜品黑森林”完成差异化分流。"),
            ("数据依据", "甜腻提及 10.9% 居首（Strength=101）+ 三单品锚点。"),
        ]),
        ("C2 云漫可可《想喝云漫可可，又有点犹豫？先看饮用建议》", TEAL_ACCENT, [
            ("目标人群", "关注云漫肠胃反馈或失眠顾虑的观望者。"),
            ("核心策略", "坦承部分用户不适反馈，提供“勿空腹、先选热饮/小杯、安排在白天”三项场景建议，附不适停饮提示。"),
            ("合规红线", "云漫肠胃提及 20.8%（OR=29.0）；零“护胃/助眠”承诺。"),
        ]),
        ("C3 橙巧可可《第一口有点苦？先别急着给橙巧判“怪”》", AMBER_ACCENT, [
            ("目标人群", "被第一口苦感劝退或对风味预期不明的买家。"),
            ("核心策略", "将“苦+橙香”重塑为产品签名而非做坏，引导黑巧党直接冲，怕苦人群升一档甜度或改选另两款。"),
            ("数据依据", "橙巧苦涩怪味提及 23.7%（3.6×全量基准）。"),
        ]),
        ("C4 联名钩子《为萌趣趣联名而来？顺手把这三杯也安排明白》", COCOA_MID, [
            ("目标人群", "高情绪价值（情感 2.30–2.46）的 IP 联名受众。"),
            ("核心策略", "以 Monchhichi 做钩子引流，顺手完成三杯风味配对；周边款式/数量/规则统一引导以官方公告和门店现场为准。"),
            ("数据依据", "IP 动机 315 条（15.0%）+ 周边规则提及 25.5%。"),
        ]),
    ]
    positions = [(0.45, 1.38), (6.78, 1.38), (0.45, 4.28), (6.78, 4.28)]
    for (ctitle, ccol, cbul), (cx, cy) in zip(cards_c, positions):
        add_card(s11, cx, cy, 6.1, 2.72, ctitle, cbul, accent_color=ccol, font_size=11.5)
    add_notes(s11, "基于任务2和3的真实洞察，我们通过LLM生成了C1到C4四篇小红书图文。重点是全部内容一一对应数据证据，且严格遵守合规底线：不写价格数字、不编小料配方、不做任何护胃或低卡功效承诺。")

    # ---------------- Slide 12: Task 4 Video, Comment Playbook, A/B Test ----------------
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12)
    add_header(s12, 12, TOTAL, "任务 4 · 运营闭环", "短视频脚本（C5）、UGC 评论区话术（C6）与 A/B 测试（C7）",
               "86.6% 评论沉淀在 UGC 笔记下——以 45 秒选杯视频 + 四段式客服回应 + 标题 A/B 测试形成可执行闭环")
    add_card(s12, 0.45, 1.38, 3.85, 5.65, "C5 短视频分镜（30–45秒）", [
        ("0–5s 三杯同框", "“三杯可可到底选哪杯？”制造选杯冲突。"),
        ("5–15s 云漫特写", "“爱茶感选云漫——首杯热饮、小杯、别空腹。”"),
        ("15–25s 橙巧特写", "“怕苦注意：第一口苦是它的签名，不是做坏了。”"),
        ("25–35s 黑森林特写", "“想喝浓郁选黑森林，把它当今天的甜品位。”"),
        ("35–45s 收口落点", "“先选甜度，再选风味，评论区晒出你的第一杯。”"),
    ], accent_color=TEAL_ACCENT, font_size=11.5)
    add_card(s12, 4.5, 1.38, 4.45, 5.65, "C6 UGC 评论区运营话术卡", [
        ("核心阵地", "部署至高互动 UGC 笔记评论区（承载 86.6% 评论），并对“排队/贵”高赞评论设单条预警。"),
        ("肠胃不适（四段式）", "致歉 + 建议先停饮观察 + 持续不适及时就医 + 记录反馈；严禁医疗归因或赔偿承诺。"),
        ("价格嫌贵（黑森林）", "不辩解、不承诺未知折扣，引导确认风味匹配度；优惠活动须核实官方口径。"),
        ("橙巧苦味", "承认风味偏苦特点，建议下次提高甜度档或改试另两款。"),
        ("周边规则/缺货", "置顶官方查询入口，严禁在评论区口头承诺补货或预留。"),
    ], accent_color=RED_ACCENT, font_size=11.2)
    add_card(s12, 9.15, 1.38, 3.73, 5.65, "C7 标题单变量 A/B 测试方案", [
        ("实验范围（仅方案）", "针对 C1 同一正文与图组，同账号相近时段只替换标题对照。"),
        ("三组标题设计", "A 信息型《三杯可可怎么选？先看你怕不怕甜》；B 避坑型《怕甜、怕苦、怕踩雷？》；C 好奇型《为什么有人说橙巧像“签名款”？》"),
        ("观测指标", "主指标=有效选杯咨询评论数（人工计数）；次指标=收藏数；不用“转化率/销量”冒充。"),
        ("判定规则", "每组至少运行 48 小时；主指标差异 <20% 视为无显著胜者。"),
    ], accent_color=AMBER_ACCENT, font_size=11.3)
    add_notes(s12, "除图文外，任务4还输出了45秒选杯短视频脚本、针对86.6% UGC阵地的评论区四段式应急话术卡，以及严格控制变量的标题A/B测试设计方案——明确标注A/B测试仅为设计方案，不冒充已投放结果。")

    # ---------------- Slide 13: AI Log & Verification ----------------
    s13 = prs.slides.add_slide(blank)
    set_slide_bg(s13)
    add_header(s13, 13, TOTAL, "AI 日志 · 溯源", "LLM 工具使用说明、三轮对话工作流与主张溯源核查",
               "通过 OpenRouter（google/gemini-2.5-flash）完成三轮校准闭环，全部交互原文与溯源表留档于 06_llm_marketing/")
    add_card(s13, 0.45, 1.38, 5.55, 2.82, "AI 工具协作架构（任务 4 核心日志）", [
        ("模型与接口", "OpenRouter API（google/gemini-2.5-flash, T=0.4），运行脚本自动留存完整 JSON 与 Markdown 日志。"),
        ("Turn 1 校准", "注入任务 1–3 全套核实数字，先令模型复述 4 项战略判断与统计禁区。"),
        ("Turn 2 生成", "严格在锁定的证据包内生成 C1–C7 全部文案与运营方案。"),
        ("Turn 3 审校", "模型切换为合规官视角自查禁用词与夸张表述，人工做最终门店信息核对。"),
    ], accent_color=TEAL_ACCENT, font_size=10.8)
    add_card(s13, 0.45, 4.35, 5.55, 2.65, "人工纠偏与质量控制记录", [
        ("纠偏早期外包草稿", "剔除无依据“声量增长趋势”、修正“水军2,913条”窄口径、区分共现次数与 Gephi 中心性、严禁未检验写“显著”。"),
        ("自动化全量断言", "scripts/test_analysis.py 14 项完整性与算法一致率测试全部通过（EXIT=0）。"),
        ("发布前人工必核", "门店实际甜度档名称、热饮/小杯规格供给、联名活动官方起止日期。"),
    ], accent_color=COCOA_MID, font_size=10.8)
    add_table(
        s13, 6.2, 1.38, 6.68, 5.62,
        ["核心文案主张", "对应数据证据（来源）", "合规判定"],
        [
            ["“先选低甜度拆解多重顾虑”", "甜腻 10.9% 居首，Gephi Betweenness=0.821 枢纽", "通过"],
            ["“云漫评论中部分人提肠胃不适”", "云漫肠胃 20.8% (80/384)，OR=29.0（限样本）", "通过（不称发病率）"],
            ["“橙巧第一口苦感最明显”", "橙巧苦怪 23.7% (67/283)，三款锚点最高", "通过（风味签名）"],
            ["“黑森林适合当浓郁甜品位”", "价格嫌贵 13.7%、热量 8.5%、甜腻 15.1%", "通过（不写定价）"],
            ["“去 UGC 评论区回应 86.6% 讨论”", "UGC 承载 1,816/2,096 条，Modularity=0.958", "通过"],
            ["任何护胃/助眠/低卡/补货/售价数字", "证据包无支撑且属合规红线", "全篇零出现 · 通过"],
        ],
        col_widths=[2.35, 2.75, 1.58], font_size=11.0
    )
    add_notes(s13, "这是AI工具日志与事实溯源核查页。我们通过OpenRouter API进行了完整三轮交互：校准、生成、独立合规审校，所有原始Prompt与回复均已存档，并核对了每条主张的证据出处与合规红线。")

    # ---------------- Slide 14: Limitations & Conclusion ----------------
    s14 = prs.slides.add_slide(blank)
    set_slide_bg(s14)
    add_header(s14, 14, TOTAL, "局限与总结", "研究边界声明与大数据营销核心结论",
               "恪守数据客观边界（提及率 ≠ 发病率，意愿分 ≠ 销量）；用精准预期管理与 UGC 评论区运营打通口碑最后一公里")
    add_card(s14, 0.45, 1.4, 6.0, 5.55, "一、必须正视的研究局限与数据边界", [
        ("平台与采样框限制", "仅基于小红书单平台、特定关键词与最新排序采集，反映“平台可见讨论舆情”，不可等同于线下全体消费人群。"),
        ("模型识别 ≠ 生理/临床事实", "Jev 模型识别的“肠胃不适”“失眠心悸”为文本顾虑或体验提及（p≥0.50），绝不可外推为医学因果或产品安全事件。"),
        ("意向分 ≠ 实际购买转化", "意愿得分（0–2）与逻辑回归优势比属于横截面样本关联指标，缺乏品牌真实曝光量、门店 POS 销量与复购留存数据。"),
        ("统计与抽检边界", "单品锚点倍数为描述性对照；130 条分层抽样（review_sample.csv）已生成待独立人工盲审，本报告未虚报人工准确率。"),
    ], accent_color=RED_ACCENT, font_size=12.0)
    add_card(s14, 6.75, 1.4, 6.13, 5.55, "二、核心商业价值与落地结论总结", [
        ("问题 1 结论（为什么来）", "口味（64.3%/64.8%）是基本盘，IP 联名（14.7%/15.0%）提供高情绪与高意愿钩子；14.0% 未明确人群需要清晰的风味选杯入口。"),
        ("问题 2 结论（被什么劝退）", "“甜腻”是连结热量、肠胃与价格的共现枢纽；分单品看，云漫痛点在肠胃（20.8%）、橙巧在苦怪（23.7%）、黑森林在价格（13.7%）。"),
        ("问题 3 结论（如何破局）", "无需推翻配方——主图文前置甜度选择、单品做差异化场景与预期管理、运营重心下沉至占 86.6% 评论的 UGC 笔记评论区，并用 A/B 测试持续验证。"),
        ("交付物齐全", "完整分析报告（.docx）+ 演示 PPT（.pptx）+ 原始数据集（10,032 行 CSV）+ 全流程可复现代码已备妥。"),
    ], accent_color=TEAL_ACCENT, font_size=12.0)
    add_notes(s14, "最后主动汇报研究边界：样本仅限小红书可见讨论、模型提及率不等于发病率、缺乏真实销量转化数据。在此边界内，我们给出了“甜度前置+一饮一策+UGC评论区下沉+A/B验证”的可落地营销闭环。谢谢各位老师同学！")

    prs.save(OUT_PPT)
    print(f"Saved final PPT: {OUT_PPT} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_ppt()
