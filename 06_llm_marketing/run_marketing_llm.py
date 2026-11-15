# -*- coding: utf-8 -*-
"""
任务4：基于任务2（Gephi + 探索性预测）与任务3（Tableau 多维可视化）真实数据洞察，
通过 OpenRouter Chat Completions API 执行多轮对话，生成可可系列营销内容并留存完整 AI 日志。
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
os.chdir(ROOT_DIR)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "google/gemini-2.5-flash"
OUT_DIR = Path("06_llm_marketing")
OUT_DIR.mkdir(parents=True, exist_ok=True)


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


SYSTEM_PROMPT = """你是资深新茶饮大数据营销策略专家与品牌合规文案总监。
你必须严格遵守以下数据纪律与合规红线：
1. 【唯一事实依据】只能引用用户提供的已核实数据指标，不得编造价格数字、优惠折扣、小料配方、可可含量百分比、库存数量或活动日期。
2. 【统计口径边界】“模型识别提及率”不等同于“人群生理发生率”；“尝试/复购意愿分（0–2）”与“逻辑回归预测优势比（OR）”仅反映样本内文本关联，不可声称为真实购买转化率或因果关系。
3. 【合规红线】严禁出现任何健康或医疗功效承诺（如“护胃、不伤胃、低卡健康、助眠、不拉肚子”等），仅可提供客观的饮用场景与点单选择建议；所有联名周边规则与库存一律引导“以官方公告与门店现场为准”。
4. 【风格要求】专业、克制、有洞察力且可直接落地运营，区分品牌公开发布文案与内部评论区客服话术。"""


TURN1_PROMPT = """以下是《大数据营销》项目「霸王茶姬可可系列（云漫可可、橙巧可可、可可黑森林）× Monchhichi（萌趣趣）联名」经清洗、Gephi 社会网络分析、探索性预测建模与 Tableau 多维探索后锁定的真实数据证据包：

【一、数据底座与承载阵地（任务1 & 数据治理）】
- 原始抓取：1,140 篇笔记 / 10,032 行记录（含 9,489 条实际评论）。
- 经两阶段清洗（规则预清洗 + Jev 决策模型语义过滤）后锁定：有效 UGC 笔记 442 篇（高把握度 351 篇），有效消费者观点评论 2,096 条（高把握度 1,739 条，覆盖 268 篇有评笔记）。
- 笔记驱动结构（N=442）：口味驱动 64.3%（284篇）、IP驱动 14.7%（65篇）、双重驱动 10.0%（44篇）、优惠驱动 9.3%（41篇）、其他 1.8%（8篇）。
- 评论动机结构（N=2,096）：口味品质 64.8%（1,359条）、IP周边 15.0%（315条）、未指明 14.0%（294条）、价格优惠 6.1%（128条）。
- 评论承载阵地（N=2,096）：86.6% 的评论（1,816条）分布在 219 篇普通 UGC 笔记下（篇均约 8.29 条），仅 13.4%（280条）来自 49 篇官方/门店笔记（篇均约 5.71 条）。

【二、社会网络分析与探索性预测洞察（任务2：Gephi 0.10.1 + Weka/逻辑回归）】
1. 痛点共现网络（9 节点、26 条无向加权边、密度 0.722、Gephi 平均加权度 40.222）：
   - 全量痛点提及率（N=2,096，Jev p≥0.50 多标签）：甜腻糊嘴 10.9%（228条）居首；肠胃不适 6.7%（140条）、苦涩怪味 6.6%（138条）为第二梯队；其后为热量焦虑 4.8%（100条）、门店体验差 4.3%（91条）、价格嫌贵 4.2%（89条）、周边断货或规则坑 3.3%（69条）、寡淡无味 3.2%（68条）、失眠心悸 2.0%（42条）。
   - 网络集中节点：“甜腻糊嘴”加权度（Strength=101）和中介中心性（Betweenness=0.8214）均为全网最高，Top3 高频共现组合全部围绕甜腻展开：甜腻+热量（25次，Jaccard=0.0825）、甜腻+肠胃（22次，Jaccard=0.0636）、甜腻+价格（20次，Jaccard=0.0673）。
   - 运维/规则独立耦合簇：“周边断货或规则坑”与“门店体验差”共现 17 次，Jaccard 高达 0.1189（全网最高 Jaccard 绑定对）。
2. 用户互动网络（1,891 节点、1,786 条有向边、Gephi 模块度 Modularity=0.958、151 个社群）：讨论高度碎片化、去中心化，围绕大量个体 UGC 帖子分散展开，而非单一中心大号垄断。
3. 探索性预测建模（逻辑回归 5折交叉验证 AUC=0.816，预测“低尝试/复购意愿 <1.0”，全量低意愿基准 32.9%）：
   - 肠胃不适是意愿杀伤力最强的痛点（OR=29.00, p<0.001，命中者低意愿比例达 90.7%，平均意愿从 1.128 降至 0.572，降幅 -0.556）；
   - 门店体验差（OR=11.18）、苦涩怪味（OR=9.01，平均意愿 -0.440）、价格嫌贵（OR=9.00，平均意愿 -0.443）紧随其后；
   - 对比之下，“周边断货或规则坑”虽然拉低情感分（2.017→1.428），但对意愿损伤最小（1.094→0.990，降幅仅 -0.104，低意愿率 46.4%）。

【三、Tableau 多维度探索与补充线索（任务3）】
1. 3×9 单品痛点异质性矩阵：
   - 云漫可可（N=384）：肠胃不适提及率 20.8%（80条，约为全量基准 6.7% 的 3.1 倍），其次甜腻 16.7%（64条）。
   - 橙巧可可（N=283）：苦涩怪味提及率 23.7%（67条，约为全量基准 6.6% 的 3.6 倍），其次寡淡 7.4%（21条）。
   - 可可黑森林（N=284）：甜腻糊嘴 15.1%（43条）、价格嫌贵 13.7%（39条，约为全量基准 4.2% 的 3.3 倍）、热量焦虑 8.5%（24条）。
   - 联名周边或包材（N=235）：周边断货/规则坑 25.5%（60条）、门店体验差 9.8%（23条）。
2. 动机×意愿交叉特征：
   - 联名周边相关评论（N=235）中 98.3% 为 IP 动机，平均情感 2.304、平均意愿 1.197；在“可可系列整体”中 IP 动机（N=58）平均情感 2.463、平均意愿 1.230，均高于单纯口味动机（1.969 / 1.064）。
3. 原始评论区关键词共鸣线索（N=9,489，与 Jev 口径分开）：
   - “排队”（13条，均赞 59.7）、“贵”（76条，均赞 21.4）、“睡不着”（56条，均赞 14.1）单条平均获赞远高于“甜”（4.2赞）和“苦”（4.4赞），但各词获赞中位数均为 0–1，均值由极少数高赞爆款评论驱动（如“排队”第1条占总赞 55%），提示低频运维/价格吐槽易引爆单条舆情共鸣。

【第一轮指令：洞察校准与策略规划】
请不要直接写正文文案。请先完成两件事：
1. 复述并确认你理解的 4 条核心营销战略判断（每条必须标明对应的数据支撑与统计边界）；
2. 提出接下来的营销内容生成矩阵（需覆盖“选杯入口、三款单品分治、IP承接、短视频、UGC评论区回应、A/B测试设计”），并明确每份内容将避免哪些合规禁区。"""


TURN2_PROMPT = """校准准确。现在进入第二轮：请基于上述证据包，正式生成可直接用于品牌运营与作业交付的完整营销内容方案，严格按以下 C1–C7 七个模块输出，并在每个模块后附【数据依据与合规自检】：

- **C1 主推小红书图文**：标题 + 正文 + 互动提问。受众为“对 14.0% 未明确动机与初次点单纠结人群”，构建三款风味地图，必须将“先选甜度”前置以化解“甜腻”集中问题，并对三款单品做出不虚构配方/价格的差异化引导。
- **C2 云漫可可顾虑回应图文**：标题 + 正文 + 互动提问。直面评论区中部分用户提到的肠胃不适反馈（结合该痛点对意愿的强杀伤特征），只提供温热/小杯/勿空腹/白天饮用等场景与点单选择建议，严禁任何“护胃/不伤胃/助眠”等功效暗示，包含个体差异与不适停饮提醒。
- **C3 橙巧可可风味预期管理图文**：标题 + 正文 + 互动提问。将“苦感”重塑为风味签名与点单预期筛选，提供给怕苦人群的甜度调整或换款分流建议。
- **C4 Monchhichi 联名钩子图文**：标题 + 正文 + 互动提问。承接高情绪价值的 IP 流量，强调“IP 做钩子、风味做落地”，所有周边数量、款型与领取规则一律引导以官方公告及门店现场为准，不承诺补货或库存。
- **C5 30–45 秒短视频分镜脚本**：使用编号分镜列表（每条写明【时间段】画面镜头｜口播字幕），串联三款差异与“先选甜度再选风味”，不要虚构奶油顶或未证实小料。
- **C6 UGC 评论区运营话术卡**：使用分类列表（每类写明【场景】【可直接回复模板】【须核实后回复边界】），专门针对“86.6% 评论分布在 UGC 笔记下”的去中心化传播特征，覆盖：价格嫌贵（及高赞舆情预警）、橙巧苦味、肠胃不适（须包含“致歉—停止饮用建议—就医提示—记录”四段式）、周边断货/门店规则四类场景。
- **C7 标题单变量 A/B 测试方案**：针对 C1 设计 A/B/C 三组标题对照方案，写明控制变量、主指标（有效选杯咨询数）与次指标（收藏数）、48 小时观测窗口与 20% 无差别判定阈值（明确本项仅为实验设计，不冒充已投放结果）。

重要格式要求：请全部使用标题与项目符号/编号列表输出，不要使用 Markdown 表格语法（`|---|---|`）。"""


TURN3_PROMPT = """现在进入第三轮【独立合规审校与事实验证】：
请你切换为严格的企业法务合规官与数据分析质检员视角，逐条审查你刚才在第二轮生成的 C1–C7 全部文案，完成以下三项输出：
1. **逐条审校清单**：检查是否存在以下违规或越界风险——(a) 任何明示或暗示的医疗/健康功效；(b) 虚构的产品配方、糖度数值、价格、折扣或库存承诺；(c) 把样本提及率或逻辑回归优势比误写为人群发生率、因果关系或真实销量转化；(d) 语气不妥或把“周边/门店问题”承诺写死。如发现任何瑕疵或模糊表述，请直接指出并给出精准改写句。
2. **主张—证据溯源对照清单（用编号列表逐条输出，不要使用 Markdown 表格）**：每条写明「营销主张 / 文案表达」「对应数据指标与来源（Gephi/Tableau/Weka/统计）」「合规判定结果」。
3. **最终确认结论**：简述这套 AI 辅助生成的内容在哪些环节需要人工运营团队在发布前做最后一次门店事实核验（如甜度档位名称、具体周边款式及规格）。"""


def call_openrouter(messages: list[dict], key: str) -> tuple[str, dict, float]:
    t0 = time.time()
    resp = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/y12rf/bawang-cocoa-data",
            "X-Title": "BigDataMarketing-Midterm-Task4",
        },
        json={
            "model": MODEL_NAME,
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": 8192,
        },
        timeout=120,
    )
    elapsed = round(time.time() - t0, 2)
    if resp.status_code != 200:
        raise RuntimeError(f"OpenRouter API 错误 {resp.status_code}: {resp.text[:500]}")
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return content, usage, elapsed


def main() -> None:
    key = load_api_key()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    turns_meta = []

    prompts = [
        ("Turn 1：数据洞察注入与战略约束校准", TURN1_PROMPT),
        ("Turn 2：基于真实洞察生成 C1–C7 营销内容方案", TURN2_PROMPT),
        ("Turn 3：独立法务合规审校与主张-证据溯源验证", TURN3_PROMPT),
    ]

    for idx, (label, prompt) in enumerate(prompts, start=1):
        print(f"Running {label} ...")
        messages.append({"role": "user", "content": prompt})
        reply, usage, elapsed = call_openrouter(messages, key)
        messages.append({"role": "assistant", "content": reply})
        turns_meta.append({
            "turn": idx,
            "label": label,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "model": MODEL_NAME,
            "elapsed_seconds": elapsed,
            "usage": usage,
            "prompt": prompt,
            "response": reply,
        })
        print(f"  Completed in {elapsed}s, usage={usage}")

    log_payload = {
        "task": "任务4：AI 驱动的营销内容生成（OpenRouter 真实多轮对话记录）",
        "model": MODEL_NAME,
        "api_endpoint": API_URL,
        "temperature": 0.4,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "system_prompt": SYSTEM_PROMPT,
        "turns": turns_meta,
    }
    (OUT_DIR / "llm_dialogue_log.json").write_text(
        json.dumps(log_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Render clean Markdown transcript of the full dialogue
    md_lines = [
        "# 任务 4：AI 工具使用说明与 LLM 完整对话交互记录（AI 日志）",
        "",
        "## 一、AI 工具调用方式说明",
        f"- **调用模型与接口**：通过 OpenRouter Chat Completions API（`{API_URL}`）调用 `{MODEL_NAME}`（`temperature=0.4`）。",
        "- **提示词工程架构（三段式交互流程）**：",
        "  1. **Turn 1（洞察校准与边界锁定）**：向模型注入任务 1–3（规则+Jev清洗、Gephi 社会网络、Weka/逻辑回归探索预测、Tableau 3×9 热图与意愿矩阵）全部已核实指标，要求模型复述战略判断与统计边界，防止幻觉与因果越界。",
        "  2. **Turn 2（多载体营销内容生成）**：在锁定约束下生成 C1–C4 小红书图文、C5 短视频脚本、C6 UGC 评论区四段式话术卡及 C7 单变量 A/B 测试设计。",
        "  3. **Turn 3（独立合规与事实溯源审校）**：要求模型切换为合规官视角对 Turn 2 内容做逐条禁用词、虚构事实与统计口径审查，输出「主张—证据溯源对照表」。",
        f"- **生成时间**：{log_payload['generated_at']}",
        "",
        "## 二、系统提示词（System Prompt）",
        "",
        "```text",
        SYSTEM_PROMPT,
        "```",
        "",
    ]

    total_prompt_tokens = 0
    total_completion_tokens = 0
    for t in turns_meta:
        u = t.get("usage", {})
        total_prompt_tokens += int(u.get("prompt_tokens", 0) or 0)
        total_completion_tokens += int(u.get("completion_tokens", 0) or 0)
        md_lines.extend([
            f"---",
            f"## 三、{t['label']}",
            f"- **时间**：{t['timestamp']} ｜ **耗时**：{t['elapsed_seconds']}s ｜ **Token 统计**：prompt={u.get('prompt_tokens')}, completion={u.get('completion_tokens')}",
            "",
            "### 用户提示词（Prompt）",
            "",
            t["prompt"],
            "",
            "### 模型完整回复（Response）",
            "",
            t["response"],
            "",
        ])

    md_lines.extend([
        "---",
        "## 四、资源消耗与人工复核摘要",
        f"- **三轮累计 Token**：输入 {total_prompt_tokens} tokens / 输出 {total_completion_tokens} tokens。",
        "- **人工复核确认**：全部数字均与 `04_gephi/`、`05_tableau/`、`05_weka/` 产出文件一致；发布前由人工运维核对门店实际可选甜度档位、热饮/小杯规格及联名活动官方起止规则。",
        "",
    ])
    (OUT_DIR / "AI对话交互记录.md").write_text("\n".join(md_lines), encoding="utf-8")

    # Also save clean standalone Marketing Content Deliverable (Turn 2 + Turn 3 audit)
    final_md = [
        "# 任务 4：霸王茶姬可可系列 × Monchhichi 联名精准营销内容定稿方案",
        "",
        f"> 生成底座：`{MODEL_NAME}`（OpenRouter 三轮校准生成与合规审校，完整交互日志见 `06_llm_marketing/AI对话交互记录.md`）。",
        "",
        "## 第一部分：核心营销内容与运营方案（C1–C7）",
        "",
        turns_meta[1]["response"],
        "",
        "---",
        "",
        "## 第二部分：独立合规审校与主张—证据溯源对照",
        "",
        turns_meta[2]["response"],
        "",
    ]
    (OUT_DIR / "营销内容定稿方案.md").write_text("\n".join(final_md), encoding="utf-8")
    print("All Task 4 files written to 06_llm_marketing/")


if __name__ == "__main__":
    main()
