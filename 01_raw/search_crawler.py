# -*- coding: utf-8 -*-
"""
小红书搜索与评论多级抓取 CLI 工具 (search_crawler.py)
特性实现：
1. 【笔记ID合法性校验】正则 ^[0-9a-f]{24}$ 过滤非标准广告/聚合卡片；
2. 【干净链接】笔记链接去除所有 ? 查询参数，只保留规范直链；
3. 【笔记元数据去冗余】笔记标题、正文、作者、作者ID、点赞数、链接、命中关键词、抓取时间、发布时间、属地仅在每篇笔记首行保存一次，后续评论行留空；
4. 【日期转绝对日期】相对日期统一转为 YYYY-MM-DD，同时提取笔记自身发布时间与属地；
5. 【表头顺序严格保持】前 17 列严格不变，末尾追加 命中关键词、抓取时间、笔记发布时间、笔记IP属地；
6. 【多关键词 + 跨词去重 + 断点续抓】支持多关键词传入，启动读取已有数据断点续抓，跨词全局去重；
7. 【样本集中度控制】--max-sub-comments 默认 3，--max-comments-total-per-note 默认 40；
8. 【空评论ID去重兜底】无ID评论采用复合键去重，杜绝误判；
9. 【点赞数区分 0 与 未知】无数字文本记 0，无数据或无法解析记 None (落表空串)；
10. 【筛选失败即停 + 运行元信息】排序筛选未激活直接抛错终止，运行结束产出 {输出}.meta.json。
"""

import os
import re
import sys
import csv
import json
import time
import random
import argparse
import urllib.parse
from datetime import datetime, timedelta
from DrissionPage import Chromium, ChromiumOptions
from DrissionPage.common import Settings

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass


# 核心表头定义 (保持原有前 17 列严格不变，末尾追加 4 列)
CSV_HEADERS = [
    "笔记ID",
    "笔记标题",
    "笔记正文",
    "笔记作者",
    "作者ID",
    "笔记点赞数",
    "笔记链接",
    "评论ID",
    "评论层级",
    "父评论ID",
    "评论人昵称",
    "评论人ID",
    "评论内容",
    "评论点赞数",
    "评论发布时间",
    "评论IP属地",
    "是否作者",
    "命中关键词",
    "抓取时间",
    "笔记发布时间",
    "笔记IP属地",
]


def to_absolute_date(raw_date_str: str, now: datetime = None) -> tuple:
    """
    将相对时间或简写日期转换为绝对日期 YYYY-MM-DD
    返回: (绝对日期字符串, 是否成功解析)
    """
    if not raw_date_str:
        return "", True

    now = now or datetime.now()
    s = raw_date_str.strip()
    s = re.sub(r'^(编辑于|发布于)\s*', '', s)

    # 1. 刚刚 / 秒前 / 刚刚发布
    if '刚刚' in s or re.search(r'\d+\s*秒前', s):
        return now.strftime('%Y-%m-%d'), True

    # 2. x分钟前
    m = re.search(r'(\d+)\s*分钟前', s)
    if m:
        dt = now - timedelta(minutes=int(m.group(1)))
        return dt.strftime('%Y-%m-%d'), True

    # 3. x小时前
    m = re.search(r'(\d+)\s*小时前', s)
    if m:
        dt = now - timedelta(hours=int(m.group(1)))
        return dt.strftime('%Y-%m-%d'), True

    # 4. 昨天 / 前天
    if s.startswith('昨天'):
        dt = now - timedelta(days=1)
        return dt.strftime('%Y-%m-%d'), True
    if s.startswith('前天'):
        dt = now - timedelta(days=2)
        return dt.strftime('%Y-%m-%d'), True

    # 5. x天前
    m = re.search(r'(\d+)\s*天前', s)
    if m:
        dt = now - timedelta(days=int(m.group(1)))
        return dt.strftime('%Y-%m-%d'), True

    # 6. YYYY-MM-DD / YYYY.MM.DD
    m = re.search(r'(\d{4})[-./](\d{1,2})[-./](\d{1,2})', s)
    if m:
        y, month, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            dt = datetime(y, month, d)
            return dt.strftime('%Y-%m-%d'), True
        except Exception:
            pass

    # 7. MM-DD / MM.DD
    m = re.search(r'(\d{1,2})[-./](\d{1,2})', s)
    if m:
        month, d = int(m.group(1)), int(m.group(2))
        try:
            dt = datetime(now.year, month, d)
            if dt > now:
                dt = datetime(now.year - 1, month, d)
            return dt.strftime('%Y-%m-%d'), True
        except Exception:
            pass

    # 无法解析则保留原文并打标
    return f"{s}[未解析]", False


def parse_count(val):
    """
    点赞数区分 0 与 未知：
    - 原文为“赞/点赞/收藏”等文本无数字：返回 0
    - 原文为真实有效数字：返回标准整数
    - 原文为空或无法解析：返回 None (落表写空串)
    """
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    if s in ('赞', '点赞', '收藏', '评论'):
        return 0

    s_clean = s.rstrip('+')
    try:
        if '万' in s_clean or 'w' in s_clean.lower():
            num = float(s_clean.replace('万', '').replace('w', '').replace('W', ''))
            return int(num * 10000)
        return int(float(s_clean))
    except Exception:
        return None


def format_count_cell(cnt):
    """格式化写入 CSV 的数字单元格，None 转为空串"""
    if cnt is None:
        return ""
    return str(cnt)


def extract_user_id(href_or_id: str) -> str:
    """提取干净的 24 位唯一 user_id"""
    if not href_or_id:
        return ""
    m = re.search(r'/user/profile/([a-zA-Z0-9_-]+)', href_or_id)
    if m:
        return m.group(1)
    return href_or_id.split('?')[0].strip('/')


def clean_note_url(raw_url: str, note_id: str) -> str:
    """去除笔记链接后的所有 ? 查询参数，只保留干净的标准直链"""
    return f"https://www.xiaohongshu.com/explore/{note_id}"


def parse_date_and_location(date_el, now: datetime = None) -> tuple:
    """从评论 .info .date 元素中分离绝对发布时间与 IP 属地"""
    if not date_el:
        return "", ""
    try:
        loc_el = date_el.ele('css:.location, span.location', timeout=0.1)
        location = loc_el.text.strip() if loc_el else ""

        spans = date_el.eles('tag:span')
        date_text = ""
        for s in spans:
            st = s.text.strip()
            if s != loc_el and st != location:
                date_text = st
                break

        if not date_text:
            full_text = date_el.text.strip()
            if location and full_text.endswith(location):
                date_text = full_text[:-len(location)].strip()
            else:
                date_text = full_text

        abs_date, _ = to_absolute_date(date_text, now)
        return abs_date, location
    except Exception:
        return date_el.text.strip() if hasattr(date_el, 'text') else "", ""


def parse_note_publish_info(tab, now: datetime = None) -> tuple:
    """在笔记详情弹窗中抓取笔记自身的绝对发布时间与属地"""
    try:
        date_el = tab.ele('css:div.bottom-container span.date, .note-container span.date', timeout=0.5)
        if not date_el:
            date_el = tab.ele('css:div.bottom-container, .publish-date', timeout=0.3)
        if not date_el:
            return "", ""

        text = date_el.text.strip()
        text = re.sub(r'^(编辑于|发布于)\s*', '', text)
        parts = text.split()
        if len(parts) >= 2:
            raw_date = " ".join(parts[:-1])
            loc = parts[-1]
            abs_date, _ = to_absolute_date(raw_date, now)
            return abs_date, loc
        elif len(parts) == 1:
            abs_date, _ = to_absolute_date(parts[0], now)
            return abs_date, ""
        return "", ""
    except Exception:
        return "", ""


def load_existing_csv_data(file_path: str) -> tuple:
    """
    读取已存在的 CSV 文件，支持断点续抓并返回 (existing_note_ids, existing_rows)
    """
    if not os.path.exists(file_path):
        return set(), []

    existing_note_ids = set()
    existing_rows = []
    try:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            header = next(reader, None)
            for row in reader:
                if row and len(row) > 0:
                    existing_rows.append(row)
                    note_id = row[0].strip()
                    if note_id:
                        existing_note_ids.add(note_id)
        print(f"[*] 检测到已有输出文件 {file_path}，已加载 {len(existing_note_ids)} 篇历史笔记，开启断点续抓！")
    except Exception as e:
        print(f"[!] 读取已有 CSV 出现异常: {e}")

    return existing_note_ids, existing_rows


def save_merged_csv(file_path: str, all_rows: list):
    """将全量合并数据以原子替换方式写入 CSV 文件"""
    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    tmp_path = file_path + ".tmp"
    with open(tmp_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADERS)
        writer.writerows(all_rows)

    os.replace(tmp_path, file_path)
    print(f"[+] 数据已成功原子更新至 CSV: {os.path.abspath(file_path)} (当前共 {len(all_rows)} 行记录)")


class XiaohongshuSearchCrawler:
    def __init__(
        self,
        port: int = 9333,
        headless: bool = False,
        cookies_file: str = 'cookies.json',
        user_data_path: str = None,
    ):
        self.port = port
        self.headless = headless
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.tmp_dir = os.path.join(self.base_dir, 'tmp')
        os.makedirs(self.tmp_dir, exist_ok=True)

        self.cookies_file = os.path.join(self.base_dir, cookies_file)
        self.user_data_path = user_data_path or os.path.join(self.tmp_dir, 'browser_user_data')

        self.browser = None
        self.tab = None

        # 统计指标
        self.skipped_invalid_cards = 0
        self.keyword_stats = {}

    def connect_or_init_browser(self):
        """连接已运行的 Chrome 端口，或启动新的 Chromium 实例"""
        print(f"[*] [1/5] 连接或初始化浏览器 (端口: {self.port})...")
        Settings.set_language('zh_cn')

        co = ChromiumOptions()
        co.set_local_port(self.port)
        co.set_user_data_path(os.path.abspath(self.user_data_path))

        if self.headless:
            co.headless(True)
            co.set_argument('--window-size=1920,1080')
            print("[*] 启用无头模式 (Headless)")

        co.set_argument('--no-first-run')
        co.set_argument('--no-default-browser-check')

        self.browser = Chromium(co)
        self.tab = self.browser.latest_tab

        # 检查是否已处于小红书登录态
        print("[*] 检查登录状态...")
        cookies = self.tab.cookies().as_dict()
        if 'web_session' not in cookies:
            if os.path.exists(self.cookies_file):
                print("[*] 正在从 cookies.json 恢复登录凭证...")
                with open(self.cookies_file, 'r', encoding='utf-8') as f:
                    cdata = json.load(f)
                cookies_to_load = cdata.get('cookies') or cdata.get('cookies_dict')
                if cookies_to_load:
                    self.tab.get('https://www.xiaohongshu.com/explore')
                    time.sleep(1.5)
                    self.tab.set.cookies(cookies_to_load)
                    self.tab.refresh()
                    time.sleep(2)

        cookies_after = self.tab.cookies().as_dict()
        if 'web_session' in cookies_after:
            print("[+] 登录态有效，准备执行搜索！")
        else:
            print("[!] 警告: 未检测到有效 web_session，建议先运行 login.py 完成扫码登录。")

    def check_and_wait_captcha(self, timeout: int = 60) -> bool:
        """检测滑块验证码并等待用户手动滑动通过"""
        captcha = self.tab.ele('css:.captcha-modal, #captcha_container, [class*=captcha], text=拖动滑块', timeout=0.5)
        if captcha:
            print("\n" + "!" * 60)
            print("[!] 触发滑块验证码！请在桌面的 Chrome 浏览器中手动完成滑动。")
            print(f"[!] 脚本将暂停并等待滑动通过 (最长等待 {timeout} 秒)...")
            print("!" * 60)
            start_t = time.time()
            while time.time() - start_t < timeout:
                time.sleep(1.5)
                if not self.tab.ele('css:.captcha-modal, #captcha_container, [class*=captcha], text=拖动滑块', timeout=0.3):
                    print("[+] 检测到滑块已通过，继续执行抓取！")
                    time.sleep(1.5)
                    return True
            print("[-] 等待滑块超时，请留意后续页面状态。")
            return False
        return True

    def search_keyword(self, keyword: str):
        """
        进入搜索结果页，具备强状态校验与双重触发保障：
        1. 确保关闭所有残留的详情弹窗；
        2. 使用带完整参数的标准搜索 URL 导航；
        3. 循环校验直到搜索结果页关键容器（search_result URL 与 filter/channel 元素）完全就绪，绝不提前进入下一流程。
        """
        print(f"\n[*] [2/5] 正在搜索关键词: 「{keyword}」...")

        # 先清理可能残留的弹窗
        self._close_detail_modal()
        time.sleep(0.5)

        encoded_kw = urllib.parse.quote(keyword)
        search_url = f"https://www.xiaohongshu.com/search_result?keyword={encoded_kw}&source=web_search_result_notes&type=51"

        ready = False
        for attempt in range(1, 4):
            # 导航至搜索结果页
            self.tab.get(search_url)

            # 强校验等待页面渲染就绪
            start_t = time.time()
            while time.time() - start_t < 10:
                self.check_and_wait_captcha()
                if 'search_result' in self.tab.url:
                    ready_el = self.tab.ele('css:div.filter, div.channel-scroll-container, section.note-item, div.search-layout__top', timeout=0.5)
                    if ready_el:
                        ready = True
                        break
                time.sleep(0.5)

            if ready:
                print(f"[+] 搜索结果页已成功加载并就绪 (耗时 {time.time() - start_t:.1f}s)")
                break
            else:
                print(f"[!] 第 {attempt} 次等待搜索结果页就绪超时，正在重试...")
                time.sleep(1.5)

        if not ready:
            raise RuntimeError(f"无法进入关键词「{keyword}」的搜索结果页，请检查网络或账号状态！")

        time.sleep(random.uniform(1.5, 2.5))
        self.check_and_wait_captcha()

    def apply_filters(
        self,
        sort: str = "最新",
        note_type: str = "不限",
        time_range: str = "不限",
        search_range: str = "不限",
        distance: str = "不限",
    ):
        """
        自动化配置筛选选项，若排序筛选未能成功激活则抛出异常停止运行
        """
        print(f"[*] [3/5] 应用筛选参数:")
        print(f"    - 排序依据: {sort}")
        print(f"    - 笔记类型: {note_type}")
        print(f"    - 发布时间: {time_range}")
        print(f"    - 搜索范围: {search_range}")
        print(f"    - 位置距离: {distance}")

        # 若全部为默认值，小红书初始即为综合+不限，直接放行
        if sort == "综合" and all(v == "不限" for v in [note_type, time_range, search_range, distance]):
            print("[+] 当前全为默认筛选（综合 + 不限），无需额外点击")
            return

        filter_btn = self.tab.ele('css:div.filter', timeout=10)
        if not filter_btn:
            raise RuntimeError(f"未能找到筛选按钮，无法应用排序「{sort}」，终止运行！")

        panel = self.tab.ele('css:.filter-panel, .filters-wrapper, .filter-box', timeout=1)
        if not panel:
            for _ in range(3):
                try:
                    self.tab.run_js('arguments[0].click()', filter_btn)
                except Exception:
                    filter_btn.click()
                time.sleep(1.2)
                panel = self.tab.ele('css:.filter-panel, .filters-wrapper, .filter-box', timeout=2)
                if panel:
                    break
                filter_btn.hover()
                time.sleep(1.0)
                panel = self.tab.ele('css:.filter-panel, .filters-wrapper, .filter-box', timeout=2)
                if panel:
                    break

        if not panel:
            raise RuntimeError(f"筛选面板未能弹出，无法激活排序「{sort}」，终止运行！")

        targets = [sort, note_type, time_range, search_range, distance]
        tags_list = panel.eles('css:.tags')

        for target in targets:
            if not target or target == "综合" or target == "不限":
                continue

            matched_tag = None
            for t in tags_list:
                if target == t.text.strip() or target in t.text:
                    matched_tag = t
                    break

            if not matched_tag:
                raise RuntimeError(f"筛选面板中未找到目标选项「{target}」，终止运行！")

            if 'active' in (matched_tag.attr('class') or ''):
                print(f"    [√] 筛选已处于生效状态: 「{target}」")
                continue

            try:
                self.tab.run_js('arguments[0].click()', matched_tag)
            except Exception:
                matched_tag.click()
            time.sleep(1.0)

            # 严格校验激活状态
            re_panel = self.tab.ele('css:.filter-panel, .filters-wrapper, .filter-box', timeout=1)
            is_active = False
            if re_panel:
                for rt in re_panel.eles('css:.tags'):
                    if (target == rt.text.strip() or target in rt.text) and 'active' in (rt.attr('class') or ''):
                        is_active = True
                        break

            filter_text = filter_btn.text.strip()
            if is_active or '已筛选' in filter_text:
                print(f"    [√] 筛选已确认激活: 「{target}」")
            else:
                raise RuntimeError(f"【筛选失败即停】筛选选项「{target}」未能成功激活，为保证样本准确性，终止运行！")

        self.tab.actions.move_to((10, 10))
        time.sleep(random.uniform(1.8, 2.5))
        print("[+] 筛选参数配置与校验完成，搜索结果已刷新")

    def collect_notes(self, max_notes: int = 10, global_seen_ids: set = None) -> list:
        """
        收集卡片：校验 24 位合法 note_id，并提取干净直链
        """
        print(f"[*] [4/5] 正在采集笔记卡片列表 (目标数量: {max_notes})...")
        collected = {}
        no_new_count = 0
        global_seen_ids = global_seen_ids or set()
        invalid_in_this_kw = 0
        page_seen_ids = set()
        prev_page_seen = 0

        while len(collected) < max_notes and no_new_count < 8:
            self.check_and_wait_captcha()
            cards = self.tab.eles('css:section.note-item', timeout=1)

            for card in cards:
                if len(collected) >= max_notes:
                    break

                try:
                    note_id = card.attr('data-note-id') or ""

                    # 校验 24 位 16 进制字符串
                    if not re.match(r'^[0-9a-f]{24}$', note_id):
                        if note_id:
                            self.skipped_invalid_cards += 1
                            invalid_in_this_kw += 1
                        continue

                    page_seen_ids.add(note_id)

                    # 跨词及断点去重
                    if note_id in collected or note_id in global_seen_ids:
                        continue

                    title_ele = card.ele('css:a.title', timeout=0.1)
                    title = title_ele.text.strip() if title_ele else ""

                    cover_ele = card.ele('css:a.cover', timeout=0.1)
                    raw_cover_url = cover_ele.attr('href') if cover_ele else ""
                    # 【改动】清洗链接，规范直链
                    cover_url = clean_note_url(raw_cover_url, note_id)
                    token_part = raw_cover_url.split('?')[-1] if '?' in raw_cover_url else ''
                    token_url = f"https://www.xiaohongshu.com/explore/{note_id}?{token_part}" if token_part else f"https://www.xiaohongshu.com/explore/{note_id}"

                    author_ele = card.ele('css:a.author', timeout=0.1)
                    author_name = ""
                    author_id = ""
                    if author_ele:
                        name_ele = author_ele.ele('css:.name')
                        author_name = name_ele.text.strip() if name_ele else ""
                        author_id = extract_user_id(author_ele.attr('href') or "")

                    like_ele = card.ele('css:.like-wrapper .count', timeout=0.1)
                    raw_likes = like_ele.text.strip() if like_ele else None
                    likes = parse_count(raw_likes)

                    collected[note_id] = {
                        "note_id": note_id,
                        "title": title,
                        "desc": "",
                        "author_name": author_name,
                        "author_id": author_id,
                        "likes": likes,
                        "url": cover_url,
                        "token_url": token_url,
                        "note_pub_date": "",
                        "note_ip_location": "",
                        "comments": [],
                    }

                except Exception:
                    continue

            print(f"    -> 当前已定位: {len(collected)} / {max_notes} 篇有效笔记 (页面已探测 {len(page_seen_ids)} 篇)")

            if len(collected) >= max_notes:
                break

            if len(page_seen_ids) == prev_page_seen:
                no_new_count += 1
            else:
                no_new_count = 0
            prev_page_seen = len(page_seen_ids)

            self.tab.scroll.to_bottom()
            time.sleep(random.uniform(1.2, 2.0))

        # 采集完卡片后，回滚至页面顶部，便于后续按序滚动并点击卡片弹窗
        try:
            self.tab.scroll.to_top()
            time.sleep(1.0)
        except Exception:
            pass

        result_list = list(collected.values())
        print(f"[+] 笔记卡片定位完毕，共获得 {len(result_list)} 篇有效笔记 (本轮跳过无效卡片: {invalid_in_this_kw} 个)")
        return result_list

    def crawl_comments_for_note(
        self,
        note_data: dict,
        max_comments: int = 15,
        max_sub_comments: int = 3,
        max_comments_total_per_note: int = 40,
    ) -> dict:
        """
        打开笔记弹窗，抓取正文描述、多级评论与作者标签 (撤回相关性门与交易帖过滤)
        """
        note_id = note_data["note_id"]
        note_title = note_data["title"] or f"笔记_{note_id}"
        crawl_time = datetime.now()
        note_data["crawl_time_str"] = crawl_time.strftime("%Y-%m-%d %H:%M:%S")

        print(f"\n[*] 处理笔记 [{note_id}]: 《{note_title[:22]}...》")

        try:
            card = self.tab.ele(f'css:section.note-item[data-note-id="{note_id}"]', timeout=0.4)
            if not card:
                for _ in range(6):
                    self.tab.scroll.down(500)
                    time.sleep(0.3)
                    card = self.tab.ele(f'css:section.note-item[data-note-id="{note_id}"]', timeout=0.3)
                    if card:
                        break

            if card:
                cover = card.ele('css:a.cover', timeout=0.2)
                if cover:
                    cover.click()
                else:
                    target_url = note_data.get("token_url") or note_data.get("url")
                    if target_url:
                        self.tab.get(target_url)
            else:
                target_url = note_data.get("token_url") or note_data.get("url")
                if target_url:
                    self.tab.get(target_url)

            time.sleep(random.uniform(1.8, 2.6))
            self.check_and_wait_captcha()

            # 提取详情正文与更完整的标题
            detail_title_el = self.tab.ele('css:#detail-title, .note-container .title', timeout=1.5)
            if detail_title_el and detail_title_el.text:
                note_data["title"] = detail_title_el.text.strip()
                note_title = note_data["title"]

            desc_el = self.tab.ele('css:#detail-desc, .note-container .desc', timeout=0.8)
            if desc_el and desc_el.text:
                note_data["desc"] = desc_el.text.strip()

            # 提取笔记自身发布时间与属地
            note_pub_date, note_ip_loc = parse_note_publish_info(self.tab, now=crawl_time)
            note_data["note_pub_date"] = note_pub_date
            note_data["note_ip_location"] = note_ip_loc

            # 提取详情页更准确的点赞数
            interact_like = self.tab.ele('css:.interact-container .like-wrapper .count, div.like-wrapper .count', timeout=0.3)
            if interact_like:
                cnt = parse_count(interact_like.text)
                if cnt is not None:
                    note_data["likes"] = cnt

            if max_comments <= 0:
                self._close_detail_modal()
                return note_data

            # 检查是否有明确的“暂无评论”提示
            empty_tip = self.tab.ele('text=这是一片荒地, text=暂无评论', timeout=0.4)
            if empty_tip:
                note_data["comments"] = []
                print(f"    [i] 该笔记暂无评论 (页面显示“这是一片荒地”)")
                self._close_detail_modal()
                return note_data

            # 滚动详情容器加载评论
            scroller = self.tab.ele('css:div.note-scroller, div.note-content', timeout=0.8)
            if scroller:
                scroller.scroll.to_bottom()
                time.sleep(1.0)

            comments = []
            scroll_attempts = 0
            max_scroll_attempts = 6
            seen_comment_keys = set()
            total_comment_count = 0

            while len(comments) < max_comments and scroll_attempts < max_scroll_attempts:
                if total_comment_count >= max_comments_total_per_note:
                    print(f"    [i] 达到单篇笔记评论总数上限 ({max_comments_total_per_note})，停止继续加载")
                    break

                parent_items = self.tab.eles('css:div.parent-comment', timeout=0.4)
                new_found = 0

                for p_item in parent_items:
                    if len(comments) >= max_comments or total_comment_count >= max_comments_total_per_note:
                        break

                    c_card = p_item.ele('css:div.comment-item', timeout=0.2)
                    if not c_card:
                        continue

                    cid = c_card.attr('id') or ''
                    cid = cid.replace('comment-', '').strip()

                    user_ele = c_card.ele('css:.author a.name', timeout=0.2)
                    user_name = user_ele.text.strip() if user_ele else "匿名用户"
                    user_id = extract_user_id(user_ele.attr('href') or "")

                    text_ele = c_card.ele('css:.content .note-text', timeout=0.2)
                    content = text_ele.text.strip() if text_ele else ""

                    # 空评论ID去重兜底
                    dedup_key = cid if cid else f"{note_id}_{user_id}_{content[:30]}"
                    if dedup_key in seen_comment_keys:
                        continue
                    seen_comment_keys.add(dedup_key)

                    tag_ele = c_card.ele('css:.author span.tag, span.tag', timeout=0.1)
                    is_author = bool(tag_ele and '作者' in tag_ele.text)

                    # 拆分绝对时间与属地
                    date_el = c_card.ele('css:.info .date', timeout=0.2)
                    c_time, c_loc = parse_date_and_location(date_el, now=crawl_time)

                    like_ele = c_card.ele('css:.info .like .count', timeout=0.2)
                    c_likes = parse_count(like_ele.text if like_ele else None)

                    sub_comments = []

                    # 展开与抓取子评论
                    if max_sub_comments > 0 and total_comment_count + 1 < max_comments_total_per_note:
                        show_more = p_item.ele('css:div.show-more', timeout=0.2)
                        if show_more:
                            try:
                                show_more.click(by_js=True)
                                time.sleep(0.6)
                            except Exception:
                                pass

                        sub_items = p_item.eles('css:div.comment-item-sub', timeout=0.3)
                        for s_item in sub_items[:max_sub_comments]:
                            if total_comment_count + 1 + len(sub_comments) >= max_comments_total_per_note:
                                break

                            s_cid = s_item.attr('id') or ''
                            s_cid = s_cid.replace('comment-', '').strip()

                            s_user_el = s_item.ele('css:.author a.name', timeout=0.1)
                            s_user = s_user_el.text.strip() if s_user_el else "匿名用户"
                            s_uid = extract_user_id(s_user_el.attr('href') or "")

                            s_text_el = s_item.ele('css:.content .note-text', timeout=0.1)
                            s_content = s_text_el.text.strip() if s_text_el else ""

                            s_dedup_key = s_cid if s_cid else f"{note_id}_{s_uid}_{s_content[:30]}"
                            if s_dedup_key in seen_comment_keys:
                                continue
                            seen_comment_keys.add(s_dedup_key)

                            s_tag_el = s_item.ele('css:.author span.tag, span.tag', timeout=0.1)
                            s_is_author = bool(s_tag_el and '作者' in s_tag_el.text)

                            s_date_el = s_item.ele('css:.info .date', timeout=0.1)
                            s_time, s_loc = parse_date_and_location(s_date_el, now=crawl_time)

                            s_like_el = s_item.ele('css:.info .like .count', timeout=0.1)
                            s_likes = parse_count(s_like_el.text if s_like_el else None)

                            sub_comments.append({
                                "comment_id": s_cid,
                                "user_name": s_user,
                                "user_id": s_uid,
                                "content": s_content,
                                "likes": s_likes,
                                "time": s_time,
                                "location": s_loc,
                                "is_author": s_is_author,
                            })

                    comments.append({
                        "comment_id": cid,
                        "user_name": user_name,
                        "user_id": user_id,
                        "content": content,
                        "likes": c_likes,
                        "time": c_time,
                        "location": c_loc,
                        "is_author": is_author,
                        "sub_comments": sub_comments,
                    })

                    new_found += 1
                    total_comment_count += (1 + len(sub_comments))

                if new_found == 0:
                    scroll_attempts += 1
                else:
                    scroll_attempts = 0

                if scroller and len(comments) < max_comments and total_comment_count < max_comments_total_per_note:
                    scroller.scroll.down(600)
                    time.sleep(random.uniform(1.0, 1.6))

            note_data["comments"] = comments
            total_subs = sum(len(c["sub_comments"]) for c in comments)
            print(f"    [√] 采集完成: {len(comments)} 条一级评论，{total_subs} 条子评论 (总计: {total_comment_count})")

        except Exception as e:
            print(f"    [!] 采集笔记详情或评论异常: {e}")

        finally:
            self._close_detail_modal()
            time.sleep(random.uniform(2.0, 3.0))

        return note_data

    def _close_detail_modal(self):
        """关闭笔记详情弹窗，回到搜索列表"""
        try:
            close_btn = self.tab.ele('css:div.close-circle, div.close-button, div.close', timeout=0.4)
            if close_btn:
                close_btn.click()
            else:
                self.tab.actions.key_down('Escape').key_up('Escape')
            time.sleep(0.4)
            if 'search_result' not in self.tab.url:
                self.tab.back()
                time.sleep(1.0)
        except Exception:
            pass

    def run(
        self,
        keywords: list,
        sort: str = "最新",
        note_type: str = "不限",
        time_range: str = "不限",
        search_range: str = "不限",
        distance: str = "不限",
        max_notes: int = 10,
        max_comments: int = 15,
        max_sub_comments: int = 3,
        max_comments_total_per_note: int = 40,
        output_file: str = None,
        target_total_rows: int = None,
    ):
        """
        支持多关键词依次运行、跨词去重与断点续抓
        """
        start_time = time.time()
        start_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 确定主输出文件
        if not output_file or output_file == 'auto':
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_kw = "".join(c for c in keywords[0] if c.isalnum() or c in ('_', '-'))
            output_file = f"xhs_{safe_kw}_{timestamp}.csv"
        elif not output_file.lower().endswith('.csv'):
            output_file = output_file + '.csv'

        meta_file = output_file[:-4] + ".meta.json"

        # 读取已有数据以实现断点续抓
        global_seen_ids, all_csv_rows = load_existing_csv_data(output_file)

        if target_total_rows and len(all_csv_rows) >= target_total_rows:
            print(f"[*] 当前数据文件已有 {len(all_csv_rows)} 行，已达到或超过目标 {target_total_rows} 行，无需继续抓取！")
            return

        try:
            self.connect_or_init_browser()

            for kw_idx, kw in enumerate(keywords, 1):
                if target_total_rows and len(all_csv_rows) >= target_total_rows:
                    break

                print("\n" + "=" * 60)
                print(f"[*] >>> 开始处理关键词 [{kw_idx}/{len(keywords)}]: 「{kw}」 <<<")
                print("=" * 60)

                self.keyword_stats[kw] = {"found": 0, "crawled": 0}

                self.search_keyword(kw)
                self.apply_filters(
                    sort=sort,
                    note_type=note_type,
                    time_range=time_range,
                    search_range=search_range,
                    distance=distance,
                )

                notes = self.collect_notes(max_notes=max_notes, global_seen_ids=global_seen_ids)
                self.keyword_stats[kw]["found"] = len(notes)

                if not notes:
                    print(f"[-] 关键词「{kw}」未找到新的有效笔记，进入下一个关键词。")
                    continue

                print(f"\n[*] 深入采集笔记详情与评论 (关键词「{kw}」目标: {len(notes)} 篇)...")

                for idx, note_item in enumerate(notes, 1):
                    print(f"\n--- 关键词「{kw}」进度 [{idx}/{len(notes)}] (当前累计行数: {len(all_csv_rows)}) ---")
                    note_id = note_item["note_id"]
                    global_seen_ids.add(note_id)

                    crawled = self.crawl_comments_for_note(
                        note_item,
                        max_comments=max_comments,
                        max_sub_comments=max_sub_comments,
                        max_comments_total_per_note=max_comments_total_per_note,
                    )

                    self.keyword_stats[kw]["crawled"] += 1

                    # 将当前笔记的多级评论转化为 CSV 数据行 (笔记级字段首行保留一次，后续留空)
                    rows_for_this_note = self._convert_note_to_rows(crawled, kw)
                    all_csv_rows.extend(rows_for_this_note)

                    # 原子增量保存全部合并数据
                    try:
                        save_merged_csv(output_file, all_csv_rows)
                    except Exception as save_err:
                        print(f"    [!] 增量写入 CSV 异常: {save_err}")

                    if target_total_rows and len(all_csv_rows) >= target_total_rows:
                        print(f"\n[√] 累计数据已达 {len(all_csv_rows)} 行 (达到设定目标: {target_total_rows} 行)，停止采集！")
                        break

            # 统计总结果
            end_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            duration_sec = int(time.time() - start_time)

            final_notes_count = len(set(r[0] for r in all_csv_rows if r))
            total_comments = sum(1 for r in all_csv_rows if r and r[8] in ('一级评论', '子评论'))
            parent_comments = sum(1 for r in all_csv_rows if r and r[8] == '一级评论')
            sub_comments = sum(1 for r in all_csv_rows if r and r[8] == '子评论')
            author_comments = sum(1 for r in all_csv_rows if r and r[16] == '是')

            meta_info = {
                "keywords": keywords,
                "filters": {
                    "sort": sort,
                    "note_type": note_type,
                    "time_range": time_range,
                    "search_range": search_range,
                    "distance": distance,
                },
                "crawler_settings": {
                    "max_notes_per_kw": max_notes,
                    "max_comments": max_comments,
                    "max_sub_comments": max_sub_comments,
                    "max_comments_total_per_note": max_comments_total_per_note,
                },
                "start_time": start_time_str,
                "end_time": end_time_str,
                "duration_seconds": duration_sec,
                "keyword_stats": self.keyword_stats,
                "skipped_invalid_cards": self.skipped_invalid_cards,
                "final_stats": {
                    "total_csv_rows": len(all_csv_rows),
                    "total_notes": final_notes_count,
                    "total_comments": total_comments,
                    "parent_comments": parent_comments,
                    "sub_comments": sub_comments,
                    "author_comments": author_comments,
                }
            }

            with open(meta_file, 'w', encoding='utf-8') as f:
                json.dump(meta_info, f, ensure_ascii=False, indent=2)

            print("\n" + "=" * 60)
            print(f"[√] 全部关键词抓取圆满完成！")
            print(f"    - 数据文件: {os.path.abspath(output_file)}")
            print(f"    - 元数据文件: {os.path.abspath(meta_file)}")
            print(f"    - 总耗时: {duration_sec} 秒")
            print(f"    - 最终笔记数: {final_notes_count} 篇，总行数: {len(all_csv_rows)} 行")
            print(f"    - 一级评论: {parent_comments} 条，子评论: {sub_comments} 条，作者互动: {author_comments} 条")
            print("=" * 60)

        finally:
            if self.headless and self.browser:
                try:
                    self.browser.quit()
                except Exception:
                    pass

    def _convert_note_to_rows(self, note: dict, keyword: str) -> list:
        """
        将单篇笔记转换为扁平 CSV 行：
        【改动】笔记标题、正文、作者、作者ID、点赞数、链接、命中关键词、抓取时间、发布时间、属地
        仅在属于该笔记的第一行保存一次，后续评论行全部留空！
        链接保证不带任何 ? 查询参数。
        """
        rows = []
        note_id = note.get("note_id", "")
        raw_title = note.get("title", "")
        raw_desc = note.get("desc", "")
        raw_author = note.get("author_name", "")
        raw_author_id = extract_user_id(note.get("author_id", ""))
        raw_likes = format_count_cell(note.get("likes"))
        
        # 链接去掉后面的 ? 参数
        raw_url = clean_note_url(note.get("url", ""), note_id)
        raw_keyword = keyword
        raw_crawl_time = note.get("crawl_time_str", "")
        raw_pub_date = note.get("note_pub_date", "")
        raw_ip_loc = note.get("note_ip_location", "")

        comments = note.get("comments", [])

        if not comments:
            rows.append([
                note_id,
                raw_title,
                raw_desc,
                raw_author,
                raw_author_id,
                raw_likes,
                raw_url,
                "",          # 评论ID
                "无评论",    # 评论层级
                "",          # 父评论ID
                "",          # 评论人昵称
                "",          # 评论人ID
                "",          # 评论内容
                "",          # 评论点赞数
                "",          # 评论发布时间
                "",          # 评论IP属地
                "否",        # 是否作者
                raw_keyword,
                raw_crawl_time,
                raw_pub_date,
                raw_ip_loc,
            ])
            return rows

        is_first_row = True
        for c in comments:
            cid = c.get("comment_id", "")
            c_user = c.get("user_name", "")
            c_uid = extract_user_id(c.get("user_id", ""))
            c_content = c.get("content", "")
            c_likes = format_count_cell(c.get("likes"))
            c_time = c.get("time", "")
            c_loc = c.get("location", "")
            c_is_author = "是" if c.get("is_author") else "否"

            # 笔记维度字段仅首行保留一次，后续留空
            t_title = raw_title if is_first_row else ""
            t_desc = raw_desc if is_first_row else ""
            t_author = raw_author if is_first_row else ""
            t_author_id = raw_author_id if is_first_row else ""
            t_likes = raw_likes if is_first_row else ""
            t_url = raw_url if is_first_row else ""
            t_keyword = raw_keyword if is_first_row else ""
            t_crawl_time = raw_crawl_time if is_first_row else ""
            t_pub_date = raw_pub_date if is_first_row else ""
            t_ip_loc = raw_ip_loc if is_first_row else ""

            rows.append([
                note_id,
                t_title,
                t_desc,
                t_author,
                t_author_id,
                t_likes,
                t_url,
                cid,
                "一级评论",
                "",
                c_user,
                c_uid,
                c_content,
                c_likes,
                c_time,
                c_loc,
                c_is_author,
                t_keyword,
                t_crawl_time,
                t_pub_date,
                t_ip_loc,
            ])
            is_first_row = False

            for sub in c.get("sub_comments", []):
                sub_id = sub.get("comment_id", "")
                sub_user = sub.get("user_name", "")
                sub_uid = extract_user_id(sub.get("user_id", ""))
                sub_content = sub.get("content", "")
                sub_likes = format_count_cell(sub.get("likes"))
                sub_time = sub.get("time", "")
                sub_loc = sub.get("location", "")
                sub_is_author = "是" if sub.get("is_author") else "否"

                # 子评论行：笔记维度字段必定留空
                rows.append([
                    note_id,
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    sub_id,
                    "子评论",
                    cid,
                    sub_user,
                    sub_uid,
                    sub_content,
                    sub_likes,
                    sub_time,
                    sub_loc,
                    sub_is_author,
                    "",
                    "",
                    "",
                    "",
                ])

        return rows


def build_arg_parser():
    """配置 CLI 参数解析器"""
    parser = argparse.ArgumentParser(
        prog="search_crawler.py",
        description="小红书搜索与评论多级抓取 CLI 工具 (支持多关键词、断点续抓与笔记元数据去冗余)",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument("keyword", nargs="+", type=str, help="搜索关键词列表 (例如: 霸王茶姬可可系列 橙巧可可 云漫可可)")

    filter_group = parser.add_argument_group("搜索筛选参数 (Filters)")
    filter_group.add_argument(
        "--sort", "-s",
        type=str,
        default="最新",
        choices=["综合", "最新", "最多点赞", "最多评论", "最多收藏"],
        help="排序依据 (默认: 最新)",
    )
    filter_group.add_argument(
        "--note-type", "-t",
        type=str,
        default="不限",
        choices=["不限", "视频", "图文"],
        help="笔记类型 (默认: 不限)",
    )
    filter_group.add_argument(
        "--time",
        type=str,
        default="不限",
        choices=["不限", "一天内", "一周内", "半年内"],
        help="发布时间 (默认: 不限)",
    )
    filter_group.add_argument(
        "--range",
        type=str,
        default="不限",
        choices=["不限", "已看过", "未看过", "已关注"],
        help="搜索范围 (默认: 不限)",
    )
    filter_group.add_argument(
        "--distance",
        type=str,
        default="不限",
        choices=["不限", "同城", "附近"],
        help="位置距离 (默认: 不限)",
    )

    crawler_group = parser.add_argument_group("爬虫采集控制 (Crawler Settings)")
    crawler_group.add_argument(
        "--max-notes", "-n",
        type=int,
        default=10,
        help="每个关键词最大爬取笔记数 (默认: 10)",
    )
    crawler_group.add_argument(
        "--max-comments", "-c",
        type=int,
        default=15,
        help="每篇笔记最大一级评论数 (默认: 15, 设为 0 表示不爬评论)",
    )
    crawler_group.add_argument(
        "--max-sub-comments", "-sc",
        type=int,
        default=3,
        help="每条一级评论最大展开子评论数 (默认: 3, 设为 0 表示不展开)",
    )
    crawler_group.add_argument(
        "--max-comments-total-per-note",
        type=int,
        default=40,
        help="单篇笔记一级+子评论总数硬上限 (默认: 40)",
    )

    output_group = parser.add_argument_group("运行与输出 (Output & Runtime)")
    output_group.add_argument(
        "--output", "-o",
        type=str,
        default="auto",
        help="输出 CSV 文件路径 (默认自动生成: xhs_{keyword}_{timestamp}.csv)",
    )
    output_group.add_argument(
        "--target-total-rows",
        type=int,
        default=None,
        help="累计数据总行数达到该目标后自动停止采集 (含表头外的数据行，默认: 不限制)",
    )
    output_group.add_argument(
        "--headless",
        action="store_true",
        help="启用无头模式后台静默运行 (默认: 可视化窗口)",
    )
    output_group.add_argument(
        "--port", "-p",
        type=int,
        default=9333,
        help="Chrome 调试端口 (默认: 9333)",
    )

    return parser


if __name__ == "__main__":
    parser = build_arg_parser()
    args = parser.parse_args()

    crawler = XiaohongshuSearchCrawler(
        port=args.port,
        headless=args.headless,
    )

    crawler.run(
        keywords=args.keyword,
        sort=args.sort,
        note_type=args.note_type,
        time_range=args.time,
        search_range=args.range,
        distance=args.distance,
        max_notes=args.max_notes,
        max_comments=args.max_comments,
        max_sub_comments=args.max_sub_comments,
        max_comments_total_per_note=args.max_comments_total_per_note,
        output_file=args.output,
        target_total_rows=args.target_total_rows,
    )
