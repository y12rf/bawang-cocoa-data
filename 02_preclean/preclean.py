# -*- coding: utf-8 -*-
"""
第一阶段：确定性规则预清洗与数据分类归档脚本 (preclean.py)
输入：霸王茶姬可可系列_1000篇.csv (10,032 行)
输出目录：02_preclean/
  - notes_consumer_precleaned.csv   : 通过规则预清洗的真实用户/博主笔记 (779 篇)
  - notes_official_accounts.csv     : 霸王茶姬官方蓝V及地方门店号宣发帖 (72 篇，单独归档，不混入UGC口碑，但其评论区保留)
  - notes_rejected_rules.csv        : 规则预清洗剔除的噪音/矩阵克隆/引流笔记 (289 篇，含 R1~R5 具体原因)
  - comments_consumer_precleaned.csv: 通过规则预清洗的真实消费者有效评论 (5,009 条，含父评论语境)
  - comments_author_replies.csv     : 有效笔记下的作者本人回复 (1,405 条，直接按 是否作者=='是' 拆分，供Gephi互动网络使用)
  - comments_rejected_rules.csv     : 规则预清洗剔除的评论 (3,075 条，含 C1~C5 具体原因)
  - preclean_summary.json           : 精确漏斗统计数据
"""
import json
import os
import re
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

RAW_CSV = "01_raw/霸王茶姬可可系列_1000篇.csv"
OUT_DIR = "02_preclean"
os.makedirs(OUT_DIR, exist_ok=True)


def normalize_entities(text: str) -> str:
    """统一品牌、IP、产品同义词与错别字（用于 clean_text 分析列，不改动原始列）"""
    if not text:
        return ""
    s = text
    # 剥离小红书表情代码，如 [笑哭R]、[完啦R]、[回招呼]
    s = re.sub(r"\[[^\[\]]{1,12}\]", " ", s)
    # 剥离 @用户名
    s = re.sub(r"@[\w\u4e00-\u9fa5\-_]+", " ", s)
    # 品牌归一
    s = re.sub(r"霸王茶几|霸王茶姫|茶几|茶姫|bwcj|BWCJ", "霸王茶姬", s)
    # IP 归一：蒙奇奇 / Monchhichi / 萌奇奇 -> 萌趣趣
    s = re.sub(r"蒙奇奇|萌奇奇|monchhichi", "萌趣趣", s, flags=re.I)
    # 压缩多余空白
    s = re.sub(r"\s+", " ", s).strip()
    return s


def make_template_fp(row) -> str:
    """提取去标点后的前30字指纹，用于识别跨账号一字不差的矩阵通稿/AI slop"""
    raw = (row["笔记标题"] + row["笔记正文"]).strip()
    no_tags = re.sub(r"#[^\s#]+", "", raw)
    s = re.sub(r"[\W_]+", "", no_tags)
    return s[:30]


def main():
    df = pd.read_csv(RAW_CSV, dtype=str, encoding="utf-8-sig").fillna("")
    raw_total_rows = len(df)

    # 1. 笔记元数据向下填充（仅在内存中用于关联，导出笔记表时每篇 1 行）
    note_meta_cols = [
        "笔记标题",
        "笔记正文",
        "笔记作者",
        "作者ID",
        "笔记点赞数",
        "笔记链接",
        "命中关键词",
        "抓取时间",
        "笔记发布时间",
        "笔记IP属地",
    ]
    for col in note_meta_cols:
        df[col] = df.groupby("笔记ID")[col].transform("first")

    # 拆分独立笔记表 (1,140 篇) 与实际评论表 (9,489 条，去除 543 行"无评论"占位行)
    notes = df.drop_duplicates("笔记ID", keep="first")[["笔记ID"] + note_meta_cols].copy()
    comments_all = df[df["评论层级"].isin(["一级评论", "子评论"])].copy()

    # 统计每篇笔记下的总评论数、消费者评论数、作者回复数
    comm_counts = (
        comments_all.groupby("笔记ID")
        .agg(
            评论总数=("评论ID", "count"),
            消费者评论数=("是否作者", lambda s: (s == "否").sum()),
            作者回复数=("是否作者", lambda s: (s == "是").sum()),
        )
        .reset_index()
    )
    notes = notes.merge(comm_counts, on="笔记ID", how="left").fillna(
        {"评论总数": 0, "消费者评论数": 0, "作者回复数": 0}
    )
    for c in ["评论总数", "消费者评论数", "作者回复数"]:
        notes[c] = notes[c].astype(int)

    # 聚合每篇笔记下的所有评论文本
    comm_text_map = (
        comments_all.groupby("笔记ID")["评论内容"].apply(lambda x: " ".join(x)).to_dict()
    )
    notes["all_comments_text"] = notes["笔记ID"].map(lambda nid: comm_text_map.get(nid, ""))
    notes["full_note_text"] = (notes["笔记标题"] + " " + notes["笔记正文"]).str.strip()
    notes["clean_note_text"] = notes["full_note_text"].apply(normalize_entities)
    notes["combined_context"] = notes["full_note_text"] + " " + notes["all_comments_text"]

    # 识别跨账号完全克隆的矩阵通稿指纹（去话题后长度>=12字 且 出现>=2次）
    notes["_fp"] = notes.apply(make_template_fp, axis=1)
    fp_counts = notes[notes["_fp"].str.len() >= 12]["_fp"].value_counts()
    cloned_fps = set(fp_counts[fp_counts >= 2].index)

    # =========================================================================
    # A. 笔记级规则预清洗与原因分类
    # =========================================================================
    cocoa_ip_re = re.compile(
        r"可可|云漫|橙巧|黑森林|巧|阿华田|美禄|蒙奇奇|萌趣趣|monchhichi|冰箱贴|挂卡|盲盒",
        re.I,
    )
    hard_ad_note_re = re.compile(
        r"代下|代点|0\.01r|0\.01元|内部券|私信领|进群|闲鱼|转转|拼单群|免费➗|➗霸王茶姬", re.I
    )
    ai_slop_prefix_re = re.compile(r"^\s*(标题[:：]|正文[:：]|文案[:：])")
    official_account_re = re.compile(
        r"^(CHAGEE|霸王茶姬)|霸王茶姬.*店$|官方旗舰店|万达店|吾悦店|中百霸王茶姬|霸王茶姬[（(]",
        re.I,
    )

    def classify_note_rule(row):
        # R1：无字空壳帖且评论区也无关
        if row["full_note_text"] == "" and not cocoa_ip_re.search(row["all_comments_text"]):
            return "R1_无字空壳且评论无相关讨论"
        # R2：10月20日新品预热前发布，且全文+评论均不含可可/IP关键词（旧品泛匹配帖）
        if row["笔记发布时间"] < "2026-10-20" and not cocoa_ip_re.search(row["combined_context"]):
            return "R2_上市前旧品泛匹配噪音帖"
        # R3：上市后发布，但正文与评论区完全不提及可可系列或萌趣趣周边（他牌/旧单品帖）
        if not cocoa_ip_re.search(row["combined_context"]):
            return "R3_非可可系列及联名无关帖"
        # R4：硬性代下单/引流/闲鱼出券正则命中
        if hard_ad_note_re.search(row["full_note_text"]):
            return "R4_代下单与免单券交易引流帖"
        # R5：跨账号一字不差批量克隆的矩阵软广 或 忘删 "标题：" 的 AI slop
        if row["_fp"] in cloned_fps or ai_slop_prefix_re.search(row["笔记正文"]):
            return "R5_矩阵号批量克隆通稿与AI_Slop"
        # OFFICIAL：品牌官方蓝V及各地分公司/门店账号宣发帖（单独归档，不混入消费者UGC口碑，但其评论区保留）
        if official_account_re.search(row["笔记作者"]):
            return "OFFICIAL_品牌官方及门店宣发帖"
        return "KEEP_UGC"

    notes["预清洗分类"] = notes.apply(classify_note_rule, axis=1)

    export_note_cols = (
        ["笔记ID"]
        + note_meta_cols
        + ["评论总数", "消费者评论数", "作者回复数", "clean_note_text", "预清洗分类"]
    )
    notes_ugc = notes[notes["预清洗分类"] == "KEEP_UGC"][export_note_cols].copy()
    notes_official = notes[notes["预清洗分类"] == "OFFICIAL_品牌官方及门店宣发帖"][
        export_note_cols
    ].copy()
    notes_rejected = notes[
        ~notes["预清洗分类"].isin(["KEEP_UGC", "OFFICIAL_品牌官方及门店宣发帖"])
    ][export_note_cols].copy()

    notes_ugc.to_csv(
        os.path.join(OUT_DIR, "notes_consumer_precleaned.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    notes_official.to_csv(
        os.path.join(OUT_DIR, "notes_official_accounts.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    notes_rejected.to_csv(
        os.path.join(OUT_DIR, "notes_rejected_rules.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    # =========================================================================
    # B. 评论级父评论上下文绑定与规则预清洗
    # =========================================================================
    parent_text_map = (
        comments_all[comments_all["评论层级"] == "一级评论"]
        .set_index("评论ID")["评论内容"]
        .to_dict()
    )
    comments_all["父评论内容"] = comments_all["父评论ID"].map(
        lambda pid: parent_text_map.get(pid, "") if pid else ""
    )
    comments_all["clean_comment_text"] = comments_all["评论内容"].apply(normalize_entities)

    # 消费者有效笔记 + 官方号笔记 下的真实消费者评论都极其有价值！
    valid_note_ids = set(notes_ugc["笔记ID"]) | set(notes_official["笔记ID"])
    url_re = re.compile(r"https?://|wmslz\.com|复z|复制口令|tb\.cn", re.I)
    keep_kw_re = re.compile(
        r"好喝|难喝|甜|苦|腻|淡|水|香|醇|顺滑|丝滑|好|差|雷|冲|顶|绝|爱|喜欢|失望|一般|不错|行|可|冰|热|温|奶|茶|巧|可可|云漫|橙巧|黑森林|睡|失眠|清醒|心慌|心悸|拉肚子|胃|吐|恶心|胖|热量|卡路里|大卡|贵|值|便宜|萌趣趣|蒙奇奇|冰箱贴|挂卡|周边|盲盒|店|员工|售罄|缺货|断货|下架|买|点|喝|尝|试|味|糖|分",
        re.I,
    )
    water_re = re.compile(
        r"^([1234567890dD蹲出求差要私来在了哈啊哦嗯谢滴滴滴呀啦呢吧吗哇噢喔唉嘿哼嗷~～！!？?。.，,、…—\-+=\s]|差\d|求组|组队|拼单|已私|私信|我有|出周边|换周边|同出|明盘|包邮)+$"
    )

    # 标记同用户跨处重复刷屏
    comments_all["_is_dup_user_text"] = False
    mask_candidate_dup = (
        comments_all["笔记ID"].isin(valid_note_ids)
        & (comments_all["是否作者"] == "否")
        & (comments_all["评论人ID"] != "")
        & (comments_all["clean_comment_text"] != "")
    )
    dup_indices = comments_all[mask_candidate_dup].duplicated(
        subset=["评论人ID", "clean_comment_text"], keep="first"
    )
    comments_all.loc[dup_indices[dup_indices].index, "_is_dup_user_text"] = True

    def classify_comment_rule(row):
        if row["笔记ID"] not in valid_note_ids:
            return "C1_所属笔记已被剔除"
        if row["是否作者"] == "是":
            return "KEEP_AUTHOR"
        if url_re.search(row["评论内容"]):
            return "C2_外部链接或口令引流垃圾"
        ct = row["clean_comment_text"]
        if ct == "":
            return "C3_纯表情包或纯艾特好友无文字"
        if row["_is_dup_user_text"]:
            return "C4_同用户跨处重复复制刷屏"
        if not keep_kw_re.search(ct):
            if len(ct) <= 2 or water_re.match(ct):
                return "C5_纯水评或拼单交易黑话"
        return "KEEP_CONSUMER"

    comments_all["预清洗分类"] = comments_all.apply(classify_comment_rule, axis=1)

    export_comm_cols = [
        "笔记ID",
        "笔记标题",
        "笔记作者",
        "作者ID",
        "笔记发布时间",
        "评论ID",
        "评论层级",
        "父评论ID",
        "父评论内容",
        "评论人昵称",
        "评论人ID",
        "评论内容",
        "clean_comment_text",
        "评论点赞数",
        "评论发布时间",
        "评论IP属地",
        "是否作者",
        "预清洗分类",
    ]

    comm_consumer_clean = comments_all[comments_all["预清洗分类"] == "KEEP_CONSUMER"][
        export_comm_cols
    ].copy()
    comm_author = comments_all[comments_all["预清洗分类"] == "KEEP_AUTHOR"][
        export_comm_cols
    ].copy()
    comm_rejected = comments_all[
        ~comments_all["预清洗分类"].isin(["KEEP_CONSUMER", "KEEP_AUTHOR"])
    ][export_comm_cols].copy()

    comm_consumer_clean.to_csv(
        os.path.join(OUT_DIR, "comments_consumer_precleaned.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    comm_author.to_csv(
        os.path.join(OUT_DIR, "comments_author_replies.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    comm_rejected.to_csv(
        os.path.join(OUT_DIR, "comments_rejected_rules.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    summary = {
        "raw_csv_total_rows": raw_total_rows,
        "raw_no_comment_placeholder_rows": int((df["评论层级"] == "无评论").sum()),
        "notes_funnel": {
            "raw_unique_notes": len(notes),
            "kept_consumer_ugc_notes": len(notes_ugc),
            "separated_official_brand_notes": len(notes_official),
            "rejected_notes_total": len(notes_rejected),
            "rejected_breakdown": notes_rejected["预清洗分类"].value_counts().to_dict(),
        },
        "comments_funnel": {
            "raw_actual_comments": len(comments_all),
            "kept_consumer_comments": len(comm_consumer_clean),
            "kept_author_replies_in_valid_notes": len(comm_author),
            "rejected_comments_total": len(comm_rejected),
            "rejected_breakdown": comm_rejected["预清洗分类"].value_counts().to_dict(),
        },
    }
    with open(os.path.join(OUT_DIR, "preclean_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
