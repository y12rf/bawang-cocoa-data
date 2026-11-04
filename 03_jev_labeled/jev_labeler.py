# -*- coding: utf-8 -*-
"""
第二阶段：Jev System One 决策模型语义精洗与多维业务打标脚本 (jev_labeler.py)
支持：
  - --stage notes    : 对 02_preclean/notes_consumer_precleaned.csv (779 篇) 进行语义精洗与13维打标
  - --stage comments : 对通过笔记级精洗的有效笔记下的消费者评论进行语义精洗与16维打标（State 含笔记标题+笔记正文+父评论+当前评论，并含 info_sufficiency 信息充分度评分）
  - 实时 JSONL 断点续传缓存，绝不重复扣费
"""
import argparse
import concurrent.futures
import json
import os
import sys
import threading
import time
from pathlib import Path
import pandas as pd
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

API_URL = "https://openrouter.ai/api/alpha/decisions"
MODEL_NAME = "typesafe/jev-1.13"
OUT_DIR = "03_jev_labeled"
os.makedirs(OUT_DIR, exist_ok=True)


def load_api_key() -> str:
    env = {}
    if os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    key = env.get("API_KEY") or env.get("OPENROUTER_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("未找到 .env 中的 API_KEY")
    return key


# =============================================================================
# 1. 笔记级 Jev 问题定义（13 题：含 info_sufficiency 信息充分度）
# =============================================================================
NOTE_QUESTIONS = {
    "info_sufficiency": {
        "type": "score",
        "instructions": "当前提供的笔记文本与评论摘要，信息量是否足够支持对其产品体验和态度做出可靠判断？",
        "criteria": [
            "信息极少：几乎只有标题或话题标签，缺乏具体文字描述，主要内容可能在图片中",
            "信息一般：有简短的主观感受或部分线索，基本可推断态度但细节有限",
            "信息充足：有明确的品尝体验、周边描述、好恶态度或具体细节，完全足以支撑可靠判断",
        ],
    },
    "is_relevant": {
        "type": "noul",
        "instructions": "该帖子是否实质性讨论霸王茶姬可可系列（云漫可可、橙巧可可、可可黑森林、可可冰淇淋/蛋糕）或其萌趣趣（Monchhichi）联名周边？",
        "criteria": {
            "true": "核心内容或评论区围绕霸王茶姬可可系列口味、点单、联名周边或门店活动展开",
            "false": "主要讨论其他品牌（喜茶、奈雪、爷爷不泡茶等）或霸王茶姬其他旧单品（归云南、伯牙绝弦等），与本次可可系列无关",
        },
    },
    "is_ad_or_slop": {
        "type": "noul",
        "instructions": "该帖子是否为营销推广软广、AI生成的宣传水文（AI slop）、品牌宣发互动帖，或0.01元领券/代下单/出周边交易帖？",
        "criteria": {
            "true": "包含0.01元/免单券/代点/出周边交易引流，或通篇堆砌官方宣传词、机械排比套话、互动小游戏等缺乏真实个人品尝体验的AI水文/软广",
            "false": "真实普通消费者的主观品尝测评、真诚种草、吐槽避雷、日常晒单或提问互动",
        },
    },
    "noise_subtype": {
        "type": "choice",
        "instructions": "如果判断该帖的性质，它最符合以下哪一类？",
        "criteria": {
            "authentic_ugc": "真实消费者的主观体验、测评、晒周边、吐槽或日常提问",
            "ai_slop_soft_ad": "AI生成的营销套话水文、探店公关软广或官方宣发互动帖",
            "coupon_trade": "0.01元薅羊毛教程、出免单券、买一送一拼单、代下单或周边买卖交易",
            "off_topic": "主要讨论其他品牌或非可可系列的其他饮品",
        },
    },
    "driver": {
        "type": "choice",
        "instructions": "作者购买或关注本次霸王茶姬新品的核心驱动力是什么？",
        "criteria": {
            "taste_driven": "产品口味驱动：主要冲着可可系列饮品本身的口味、配方或新品尝鲜",
            "ip_driven": "IP周边驱动：主要冲着萌趣趣（Monchhichi）联名周边（冰箱贴、挂卡、贴纸、包材、主题店）",
            "dual_driven": "双重驱动：既详细评价了可可饮品口味，又重点展示了萌趣趣联名周边",
            "promo_driven": "优惠活动驱动：主要冲着买一送一、免单券或低价活动去购买",
        },
    },
    "post_type": {
        "type": "choice",
        "instructions": "该笔记的主要内容体裁是什么？",
        "criteria": {
            "multi_review": "多款横评或点单攻略（同时测评对比2款及以上可可新品）",
            "single_review": "单品品鉴或日常打卡（针对某一款可可饮品的品尝体验）",
            "merch_show": "晒联名周边、开盲盒、包材DIY手工改造或主题店打卡",
            "complaint": "避雷拔草或维权吐槽（针对难喝、失眠、缺货或门店敷衍）",
            "discuss_ask": "喝前求助提问、求推荐哪款好喝或日常互动",
        },
    },
    "main_product": {
        "type": "choice",
        "instructions": "该笔记主要讨论或推荐的核心单品是哪一款？",
        "criteria": {
            "yunman": "云漫可可（含普洱/茶底的可可）",
            "chengqiao": "橙巧可可（含橙香/橙皮丁的可可）",
            "heisenlin": "可可黑森林（纯牛乳黑巧/无茶底或含桂花冻搭配）",
            "gelato_cake": "橙巧可可Gelato冰淇淋或可可蛋糕等甜品限定",
            "all_series": "可可系列多款并重或未特指单一饮品",
            "merch_only": "主要讨论萌趣趣联名周边/包材，未重点讨论具体饮品",
        },
    },
    "sentiment": {
        "type": "score",
        "instructions": "作者对霸王茶姬可可系列或本次联名体验的整体情感态度如何？",
        "criteria": [
            "强烈负面：明确避雷、觉得极难喝或对门店/周边极度愤怒",
            "偏负面：失望、觉得一般、不值或指出明显缺点",
            "中立或喜忧参半：客观评价优缺点、对不同单品褒贬不一，或仅为喝前提问",
            "偏正面：觉得好喝、周边可爱，整体满意",
            "强烈正面：极力推荐、惊艳、表示会多次回购",
        ],
    },
    "note_pro_taste": {
        "type": "noul",
        "instructions": "作者是否明确夸赞可可饮品好喝、醇厚丝滑或风味搭配出色？",
    },
    "note_pro_ip": {
        "type": "noul",
        "instructions": "作者是否明确夸赞萌趣趣（Monchhichi）联名周边可爱、有质感或包材颜值高？",
    },
    "note_pain_taste": {
        "type": "noul",
        "instructions": "作者是否抱怨饮品太甜腻、太苦涩、味道怪异或寡淡难喝？",
    },
    "note_pain_health": {
        "type": "noul",
        "instructions": "作者是否提及热量过高怕胖、咖啡因导致失眠心悸，或喝完肠胃不适/头疼？",
    },
    "note_pain_ops": {
        "type": "noul",
        "instructions": "作者是否抱怨周边缺货抢不到、买一送一核销难、或门店员工服务敷衍？",
    },
}


# =============================================================================
# 2. 评论级 Jev 问题定义（16 题：含笔记正文上下文 + info_sufficiency 信息充分度）
# =============================================================================
COMMENT_QUESTIONS = {
    "info_sufficiency": {
        "type": "score",
        "instructions": "结合所属笔记标题、笔记正文、父评论和当前评论内容，信息是否足够支持判断该评论者的真实意图与态度？",
        "criteria": [
            "信息不足：即使结合上下文，评论仍然过于模糊、指代不明或无实质内容，难以可靠判断",
            "基本足够：结合笔记正文或父评论上下文，可以合理推断评论者的态度或所指对象",
            "非常充足：评论本身及上下文表达清晰明确，完全足以支撑高把握度的判断",
        ],
    },
    "is_valid": {
        "type": "noul",
        "instructions": "结合上下文，该评论是否表达了与霸王茶姬饮品口味、联名周边、价格、生理反应、门店体验或购买意愿相关的有效观点或真实提问？",
        "criteria": {
            "true": "表达了好恶评价、口味感受、周边讨论、点单咨询、身体反应或购买意向",
            "false": "与饮品和周边无关的闲聊、单纯玩笑玩梗、无意义附和或无法识别意图的水评",
        },
    },
    "is_spam_slop": {
        "type": "noul",
        "instructions": "该评论是否为优惠券/周边买卖交易、拼单组队、代下单引流，或AI生成的虚假刷评（AI slop）？",
        "criteria": {
            "true": "涉及出券、收周边、换盲盒、拼单、有偿代下，或机械浮夸的公关水军刷评",
            "false": "普通消费者的真实评论、吐槽、安利或正常交流",
        },
    },
    "product": {
        "type": "choice",
        "instructions": "结合笔记标题、笔记正文和父评论，该评论主要针对或讨论的是哪款产品？",
        "criteria": {
            "yunman": "云漫可可",
            "chengqiao": "橙巧可可（或橙巧Gelato）",
            "heisenlin": "可可黑森林",
            "series_general": "可可系列整体、多款对比或未指明具体哪一款可可",
            "merch_pack": "仅讨论萌趣趣（蒙奇奇）联名周边、冰箱贴、挂卡、贴纸或包材",
            "other_drink": "主要讨论其他品牌（如喜茶、奈雪、阿华田）或霸王茶姬其他老单品（如归云南、碎银子）",
        },
    },
    "motivation": {
        "type": "choice",
        "instructions": "从该评论中反映出消费者关注或购买的核心驱动力是什么？",
        "criteria": {
            "taste": "口味与饮品品质（关注好不好喝、甜度、茶味、可可味、热量或咖啡因）",
            "ip_merch": "IP联名周边（关注萌趣趣/蒙奇奇冰箱贴、挂卡、盲盒、杯身包装）",
            "promo_price": "价格与优惠活动（关注买一送一、价格高低、划算与否）",
            "unspecified": "评论简短或未明显体现具体驱动维度",
        },
    },
    "sentiment": {
        "type": "score",
        "instructions": "该评论对所讨论的霸王茶姬产品、周边或服务的整体情感倾向如何？",
        "criteria": [
            "强烈负面：觉得极难喝、一口扔、踩大雷、严重失眠拉肚子或对门店极度气愤",
            "偏负面：觉得不好喝、太甜太苦、不值、没货失望或指出缺点",
            "中性客观：单纯提问咨询、客观陈述甜度/配料建议，或褒贬参半",
            "偏正面：觉得好喝、不错、周边可爱或表达想喝的期待",
            "强烈正面：惊为天人、极力安利、连喝多天或全套周边集齐狂喜",
        ],
    },
    "repurchase": {
        "type": "score",
        "instructions": "该评论反映出的尝试或复购意愿如何？",
        "criteria": [
            "明确抗拒或拔草：表示绝不再买、劝退别人、后悔购买或果断放弃",
            "观望或一般：仅作常规评价、询问建议，未表现出强烈复购或抗拒",
            "积极种草或复购：表示很想尝试、还要再点、已经连喝多杯或强烈推荐他人购买",
        ],
    },
    "p_sweet_greasy": {
        "type": "noul",
        "instructions": "【痛点：甜腻糊嘴】评论是否反映饮品太甜、发腻、齁甜、奶油顶腻，或像廉价巧克力奶/阿华田？",
    },
    "p_bitter_weird": {
        "type": "noul",
        "instructions": "【痛点：苦涩怪味】评论是否反映饮品太苦、中药味、像39感冒灵/急支糖浆、茶涩，或橙子配巧克力味道怪异黑暗？",
    },
    "p_bland_watery": {
        "type": "noul",
        "instructions": "【痛点：寡淡无味】评论是否反映饮品味道寡淡、水感重、可可味不浓，或喝不出茶香/桂花香/橙香？",
    },
    "p_insomnia": {
        "type": "noul",
        "instructions": "【痛点：失眠心悸】评论是否反映喝完后因咖啡因导致失眠、半夜清醒睡不着、心慌心悸或头晕头疼？",
    },
    "p_stomach": {
        "type": "noul",
        "instructions": "【痛点：肠胃不适】评论是否反映喝完后拉肚子、腹泻、窜稀、反胃恶心或肚子疼？",
    },
    "p_calorie": {
        "type": "noul",
        "instructions": "【痛点：热量焦虑】评论是否担心饮品热量太高、卡路里爆炸、怕胖或糖分油脂负担重？",
    },
    "p_price": {
        "type": "noul",
        "instructions": "【痛点：价格嫌贵】评论是否觉得饮品或套餐价格贵（如18-20多元一杯）、外卖溢价高、不值这个价？",
    },
    "p_merch_scarce": {
        "type": "noul",
        "instructions": "【痛点：周边断货或规则坑】评论是否抱怨萌趣趣冰箱贴/挂卡/徽章缺货下架、门店不给周边、盲盒重复，或套餐捆绑规则坑？",
    },
    "p_service_bad": {
        "type": "noul",
        "instructions": "【痛点：门店体验差】评论是否抱怨门店员工态度差、制作敷衍（如没摇匀、少给料）、出餐慢，或小程序买一送一核销难？",
    },
}


def call_jev_with_retry(session: requests.Session, api_key: str, state: dict, questions: dict, max_retries: int = 4):
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL_NAME,
        "state": state,
        "questions": questions,
    }
    for attempt in range(max_retries):
        try:
            resp = session.post(API_URL, headers=headers, json=payload, timeout=45)
            if resp.status_code == 200:
                data = resp.json()
                if "answers" in data:
                    return data
            if resp.status_code in (429, 500, 502, 503, 504, 529):
                wait = (2 ** attempt) + 0.5
                time.sleep(wait)
                continue
            return {"error": f"HTTP {resp.status_code}: {resp.text[:200]}"}
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep((2 ** attempt) + 0.5)
            else:
                return {"error": str(e)}
    return {"error": "Max retries exceeded"}


def flatten_note_result(note_id: str, raw_resp: dict) -> dict:
    ans = raw_resp.get("answers", {})
    usage = raw_resp.get("usage", {})
    out = {
        "笔记ID": note_id,
        "jev_model": raw_resp.get("model", ""),
        "jev_cost_usd": usage.get("cost", 0.0),
        "jev_input_tokens": usage.get("input_tokens", 0),
    }
    # Score questions
    for sk in ["info_sufficiency", "sentiment"]:
        s_obj = ans.get(sk, {})
        out[f"{sk}_score"] = round(float(s_obj.get("score", 0.0)), 4)
        out[f"{sk}_conf"] = round(float(s_obj.get("confidence", 0.0)), 4)
    # Choice questions
    for ck in ["noise_subtype", "driver", "post_type", "main_product"]:
        c_obj = ans.get(ck, {})
        out[f"{ck}_choice"] = c_obj.get("choice", "")
        out[f"{ck}_conf"] = round(float(c_obj.get("confidence", 0.0)), 4)
        probs = c_obj.get("probabilities", {})
        for opt_k, opt_p in probs.items():
            out[f"{ck}_prob_{opt_k}"] = round(float(opt_p), 4)
    # Noul questions
    for nk in [
        "is_relevant",
        "is_ad_or_slop",
        "note_pro_taste",
        "note_pro_ip",
        "note_pain_taste",
        "note_pain_health",
        "note_pain_ops",
    ]:
        n_obj = ans.get(nk, {})
        out[f"{nk}_prob"] = round(float(n_obj.get("noul", 0.0)), 4)
    return out


def flatten_comment_result(comment_id: str, raw_resp: dict) -> dict:
    ans = raw_resp.get("answers", {})
    usage = raw_resp.get("usage", {})
    out = {
        "评论ID": comment_id,
        "jev_model": raw_resp.get("model", ""),
        "jev_cost_usd": usage.get("cost", 0.0),
        "jev_input_tokens": usage.get("input_tokens", 0),
    }
    for sk in ["info_sufficiency", "sentiment", "repurchase"]:
        s_obj = ans.get(sk, {})
        out[f"{sk}_score"] = round(float(s_obj.get("score", 0.0)), 4)
        out[f"{sk}_conf"] = round(float(s_obj.get("confidence", 0.0)), 4)
    for ck in ["product", "motivation"]:
        c_obj = ans.get(ck, {})
        out[f"{ck}_choice"] = c_obj.get("choice", "")
        out[f"{ck}_conf"] = round(float(c_obj.get("confidence", 0.0)), 4)
        probs = c_obj.get("probabilities", {})
        for opt_k, opt_p in probs.items():
            out[f"{ck}_prob_{opt_k}"] = round(float(opt_p), 4)
    for nk in [
        "is_valid",
        "is_spam_slop",
        "p_sweet_greasy",
        "p_bitter_weird",
        "p_bland_watery",
        "p_insomnia",
        "p_stomach",
        "p_calorie",
        "p_price",
        "p_merch_scarce",
        "p_service_bad",
    ]:
        n_obj = ans.get(nk, {})
        out[f"{nk}_prob"] = round(float(n_obj.get("noul", 0.0)), 4)
    return out


def run_notes_stage(api_key: str, workers: int = 20):
    notes_df = pd.read_csv("02_preclean/notes_consumer_precleaned.csv", dtype=str).fillna("")
    comm_df = pd.read_csv("02_preclean/comments_consumer_precleaned.csv", dtype=str).fillna("")

    # 为每篇笔记提取前 5 条消费者评论摘要，辅助图文帖判断
    top_comms = (
        comm_df.groupby("笔记ID")["clean_comment_text"]
        .apply(lambda s: " | ".join(list(s)[:5])[:300])
        .to_dict()
    )

    cache_path = os.path.join(OUT_DIR, "jev_notes_cache.jsonl")
    done_map = {}
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    obj = json.loads(line)
                    if "answers" in obj.get("response", {}):
                        done_map[obj["key"]] = obj["response"]

    todo_rows = [row for _, row in notes_df.iterrows() if row["笔记ID"] not in done_map]
    print(f"[Notes Stage] Total UGC notes: {len(notes_df)}, Already cached: {len(done_map)}, To call Jev: {len(todo_rows)}")

    lock = threading.Lock()
    local_tls = threading.local()

    def get_session():
        if not hasattr(local_tls, "session"):
            local_tls.session = requests.Session()
        return local_tls.session

    completed = 0
    t0 = time.time()

    with open(cache_path, "a", encoding="utf-8") as cache_f:
        def process_one(row):
            nonlocal completed
            nid = row["笔记ID"]
            state = {
                "笔记标题": row["笔记标题"],
                "笔记正文": row["笔记正文"][:1200],
                "评论区前5条摘要": top_comms.get(nid, ""),
            }
            resp = call_jev_with_retry(get_session(), api_key, state, NOTE_QUESTIONS)
            with lock:
                completed += 1
                if "answers" in resp:
                    cache_f.write(json.dumps({"key": nid, "response": resp}, ensure_ascii=False) + "\n")
                    cache_f.flush()
                    done_map[nid] = resp
                if completed % 50 == 0 or completed == len(todo_rows):
                    elapsed = time.time() - t0
                    print(f"  [Notes Progress] {completed}/{len(todo_rows)} ({elapsed:.1f}s)")

        if todo_rows:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                list(ex.map(process_one, todo_rows))

    # 合并并执行笔记级 Jev 精洗门控（结合 info_sufficiency 防止纯图文无字帖被误判为无关帖）
    flat_rows = [flatten_note_result(nid, resp) for nid, resp in done_map.items()]
    jev_df = pd.DataFrame(flat_rows)
    merged = notes_df.merge(jev_df, on="笔记ID", how="left")

    def classify_jev_note(r):
        # 1. 先抓软广/AI Slop 与 优惠券/周边买卖交易
        if r.get("is_ad_or_slop_prob", 0.0) >= 0.60 or r.get("noise_subtype_choice") in (
            "ai_slop_soft_ad",
            "coupon_trade",
        ):
            if r.get("noise_subtype_choice") == "coupon_trade":
                return "JEV_剔除_隐蔽领券代下与周边交易帖"
            return "JEV_剔除_隐蔽软广与AI_Slop水文"
        # 2. 信息极少（正文在图片里且无有效评论摘要）：单独识别为“图文无字帖”，不混入文本打标但区分于无关帖
        if r.get("info_sufficiency_score", 2.0) < 0.25 and int(r.get("消费者评论数", 0)) == 0:
            return "JEV_剔除_纯图片无正文缺乏判断信息"
        # 3. 信息足够时被明确判定为非可可或他牌无关帖
        if r.get("is_relevant_prob", 1.0) < 0.40 or r.get("noise_subtype_choice") == "off_topic":
            return "JEV_剔除_非可可或他牌无关帖"
        return "KEEP_AUTHENTIC_UGC"

    merged["Jev精洗状态"] = merged.apply(classify_jev_note, axis=1)
    merged["高把握度样本"] = (merged["info_sufficiency_score"] >= 0.80) & (
        merged["driver_conf"] >= 0.55
    )

    clean_ugc = merged[merged["Jev精洗状态"] == "KEEP_AUTHENTIC_UGC"].copy()
    rejected_jev = merged[merged["Jev精洗状态"] != "KEEP_AUTHENTIC_UGC"].copy()

    clean_ugc.to_csv(os.path.join(OUT_DIR, "notes_jev_clean_labeled.csv"), index=False, encoding="utf-8-sig")
    rejected_jev.to_csv(os.path.join(OUT_DIR, "notes_rejected_by_jev.csv"), index=False, encoding="utf-8-sig")

    summary = {
        "input_precleaned_ugc_notes": len(merged),
        "kept_authentic_ugc_notes": len(clean_ugc),
        "high_confidence_authentic_notes": int(clean_ugc["高把握度样本"].sum()),
        "rejected_by_jev_total": len(rejected_jev),
        "rejected_by_jev_breakdown": rejected_jev["Jev精洗状态"].value_counts().to_dict(),
        "driver_distribution_in_clean_ugc": clean_ugc["driver_choice"].value_counts().to_dict(),
        "post_type_distribution_in_clean_ugc": clean_ugc["post_type_choice"].value_counts().to_dict(),
        "main_product_distribution_in_clean_ugc": clean_ugc["main_product_choice"].value_counts().to_dict(),
        "mean_sentiment_score_0_to_4": round(float(clean_ugc["sentiment_score"].mean()), 3),
        "mean_info_sufficiency_0_to_2": round(float(clean_ugc["info_sufficiency_score"].mean()), 3),
        "total_cost_usd": round(float(merged["jev_cost_usd"].sum()), 4),
    }
    with open(os.path.join(OUT_DIR, "jev_notes_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


def run_comments_stage(api_key: str, workers: int = 25):
    comm_df = pd.read_csv("02_preclean/comments_consumer_precleaned.csv", dtype=str).fillna("")
    clean_notes_df = pd.read_csv(os.path.join(OUT_DIR, "notes_jev_clean_labeled.csv"), dtype=str).fillna("")
    official_notes_df = pd.read_csv("02_preclean/notes_official_accounts.csv", dtype=str).fillna("")

    # 有效笔记池 = Jev精洗通过的真实UGC笔记 + 官方账号笔记（官方号底下的消费者真实评论同样保留！）
    valid_notes_all = pd.concat(
        [
            clean_notes_df[["笔记ID", "笔记标题", "笔记正文"]],
            official_notes_df[["笔记ID", "笔记标题", "笔记正文"]],
        ],
        ignore_index=True,
    ).drop_duplicates("笔记ID")
    valid_nid_set = set(valid_notes_all["笔记ID"])
    note_body_map = valid_notes_all.set_index("笔记ID")["笔记正文"].to_dict()

    # 级联过滤：剥离已被 Jev 判定为软广/AI Slop/无关帖的笔记下的评论
    comm_cascaded_out = comm_df[~comm_df["笔记ID"].isin(valid_nid_set)].copy()
    comm_candidates = comm_df[comm_df["笔记ID"].isin(valid_nid_set)].copy()
    comm_candidates["笔记正文"] = comm_candidates["笔记ID"].map(lambda nid: note_body_map.get(nid, ""))

    def make_ckey(r):
        if r["评论ID"]:
            return r["评论ID"]
        return f"{r['笔记ID']}_{r['评论人ID']}_{r['clean_comment_text'][:15]}"

    comm_candidates["_ckey"] = comm_candidates.apply(make_ckey, axis=1)

    cache_path = os.path.join(OUT_DIR, "jev_comments_cache.jsonl")
    done_map = {}
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    obj = json.loads(line)
                    if "answers" in obj.get("response", {}):
                        done_map[obj["key"]] = obj["response"]

    todo_rows = [row for _, row in comm_candidates.iterrows() if row["_ckey"] not in done_map]
    print(
        f"[Comments Stage] Cascaded out (from Jev-rejected notes): {len(comm_cascaded_out)} | Candidate comments: {len(comm_candidates)} | Cached: {len(done_map)} | To call Jev: {len(todo_rows)}"
    )

    lock = threading.Lock()
    local_tls = threading.local()

    def get_session():
        if not hasattr(local_tls, "session"):
            local_tls.session = requests.Session()
        return local_tls.session

    completed = 0
    t0 = time.time()

    with open(cache_path, "a", encoding="utf-8") as cache_f:
        def process_one(row):
            nonlocal completed
            ckey = row["_ckey"]
            state = {
                "所属笔记标题": row["笔记标题"],
                "所属笔记正文": row["笔记正文"][:500],
                "父评论内容": row["父评论内容"][:300] if row["父评论内容"] else "（无，此为直接对笔记的一级评论）",
                "当前评论内容": row["评论内容"],
            }
            resp = call_jev_with_retry(get_session(), api_key, state, COMMENT_QUESTIONS)
            with lock:
                completed += 1
                if "answers" in resp:
                    cache_f.write(json.dumps({"key": ckey, "response": resp}, ensure_ascii=False) + "\n")
                    cache_f.flush()
                    done_map[ckey] = resp
                if completed % 200 == 0 or completed == len(todo_rows):
                    elapsed = time.time() - t0
                    rate = completed / elapsed if elapsed > 0 else 0
                    eta = (len(todo_rows) - completed) / rate if rate > 0 else 0
                    print(f"  [Comments Progress] {completed}/{len(todo_rows)} ({elapsed:.1f}s, {rate:.1f} req/s, ETA {eta:.0f}s)")

        if todo_rows:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                list(ex.map(process_one, todo_rows))

    flat_rows = []
    for ckey, resp in done_map.items():
        d = flatten_comment_result(ckey, resp)
        d["_ckey"] = ckey
        flat_rows.append(d)
    jev_df = pd.DataFrame(flat_rows).drop(columns=["评论ID"])
    merged = comm_candidates.merge(jev_df, on="_ckey", how="left").drop(columns=["_ckey"])

    def classify_jev_comment(r):
        if r.get("is_spam_slop_prob", 0.0) >= 0.55:
            return "JEV_剔除_评论区交易拼单或AI水军刷评"
        if r.get("is_valid_prob", 1.0) < 0.40:
            return "JEV_剔除_无实质评价语义闲聊"
        if r.get("info_sufficiency_score", 2.0) < 0.45:
            return "JEV_剔除_结合上下文仍信息不足无法判断"
        if r.get("product_choice") == "other_drink" and r.get("is_valid_prob", 1.0) < 0.65:
            return "JEV_剔除_仅讨论他牌或旧单品"
        return "KEEP_VALID_OPINION"

    merged["Jev精洗状态"] = merged.apply(classify_jev_comment, axis=1)
    merged["高把握度样本"] = (merged["info_sufficiency_score"] >= 1.0) & (
        merged["sentiment_conf"] >= 0.55
    )

    clean_comm = merged[merged["Jev精洗状态"] == "KEEP_VALID_OPINION"].copy()
    rejected_comm = merged[merged["Jev精洗状态"] != "KEEP_VALID_OPINION"].copy()

    comm_cascaded_out["笔记正文"] = ""
    comm_cascaded_out["Jev精洗状态"] = "JEV_级联剔除_所属笔记为软广或无关帖"
    rejected_all = pd.concat([comm_cascaded_out, rejected_comm], ignore_index=True)

    clean_comm.to_csv(os.path.join(OUT_DIR, "comments_jev_clean_labeled.csv"), index=False, encoding="utf-8-sig")
    rejected_all.to_csv(os.path.join(OUT_DIR, "comments_rejected_by_jev.csv"), index=False, encoding="utf-8-sig")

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
    pain_hits = {
        col.replace("_prob", ""): int((clean_comm[col] >= 0.50).sum()) for col in pain_cols
    }

    summary = {
        "input_precleaned_consumer_comments": len(comm_df),
        "cascaded_out_from_rejected_notes": len(comm_cascaded_out),
        "evaluated_by_jev": len(merged),
        "kept_valid_opinion_comments": len(clean_comm),
        "high_confidence_valid_comments": int(clean_comm["高把握度样本"].sum()),
        "rejected_by_jev_direct": len(rejected_comm),
        "rejected_breakdown_all": rejected_all["Jev精洗状态"].value_counts().to_dict(),
        "product_distribution": clean_comm["product_choice"].value_counts().to_dict(),
        "motivation_distribution": clean_comm["motivation_choice"].value_counts().to_dict(),
        "mean_sentiment_score_0_to_4": round(float(clean_comm["sentiment_score"].mean()), 3),
        "mean_repurchase_score_0_to_2": round(float(clean_comm["repurchase_score"].mean()), 3),
        "mean_info_sufficiency_0_to_2": round(float(clean_comm["info_sufficiency_score"].mean()), 3),
        "pain_point_hits_prob_ge_050": pain_hits,
        "total_cost_usd": round(float(merged["jev_cost_usd"].sum()), 4),
    }
    with open(os.path.join(OUT_DIR, "jev_comments_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["notes", "comments", "both"], default="notes")
    parser.add_argument("--workers", type=int, default=20)
    args = parser.parse_args()

    key = load_api_key()
    if args.stage in ("notes", "both"):
        run_notes_stage(key, workers=args.workers)
    if args.stage in ("comments", "both"):
        run_comments_stage(key, workers=args.workers)
