# -*- coding: utf-8 -*-
"""
小红书自动登录与 Cookie 获取脚本
功能：
1. 启动 Chromium 浏览器，加载小红书探索页；
2. 检查当前浏览器（持久化缓存）或本地 cookies.json，如有效则直接免扫码登录并同步 cookies；
3. 未登录时自动点击登录按钮（#login-btn），弹出登录框；
4. 提取 base64 二维码（.qrcode-img），保存为图片并自动唤起图片查看器展示；
5. 轮询等待扫码登录，检测 web_session 等核心登录凭证及页面状态；
6. 登录成功后获取完整 Cookies 并持久化保存至 cookies.json。
"""

import os
import sys
import time
import json
import base64
import platform
import subprocess
from datetime import datetime
from DrissionPage import Chromium, ChromiumOptions
from DrissionPage.common import Settings


class XiaohongshuLogin:
    def __init__(
        self,
        chrome_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        port=9333,
        user_data_path=None,
        cookies_file='cookies.json',
        qr_save_path=None,
        headless=True,
    ):
        """
        初始化登录器配置
        """
        self.chrome_path = chrome_path
        self.port = port
        self.headless = headless
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.tmp_dir = os.path.join(self.base_dir, 'tmp')
        os.makedirs(self.tmp_dir, exist_ok=True)

        self.user_data_path = user_data_path or os.path.join(self.tmp_dir, 'browser_user_data')
        self.cookies_file = os.path.join(self.base_dir, cookies_file)
        self.qr_save_path = qr_save_path or os.path.join(self.tmp_dir, 'qrcode.png')

        self.browser = None
        self.tab = None

    def init_browser(self):
        """初始化并启动 Chromium 浏览器"""
        print(f"[*] [1/5] 初始化浏览器配置...")
        Settings.set_language('zh_cn')

        co = ChromiumOptions()
        if os.path.exists(self.chrome_path):
            co.set_browser_path(self.chrome_path)
        else:
            print(f"[!] 指定的 Chrome 路径不存在: {self.chrome_path}，尝试使用系统默认路径")

        co.set_local_port(self.port)
        co.set_user_data_path(os.path.abspath(self.user_data_path))

        # 常用启动参数优化
        co.set_argument('--no-first-run')
        co.set_argument('--no-default-browser-check')

        # 无头模式与桌面视口配置
        if self.headless:
            co.headless(True)
            co.set_argument('--window-size=1920,1080')
            print("[*] 浏览器已配置为无头模式 (Headless)")

        self.browser = Chromium(co)
        self.tab = self.browser.latest_tab
        print(f"[+] 浏览器启动成功，监听端口: {self.port}")

    def is_logged_in(self) -> bool:
        """
        判断当前是否处于已登录状态
        依据：
        1. 如果页面上存在登录按钮（#login-btn）或二维码弹窗（.qrcode-img），说明未登录
        2. 页面中出现侧边栏头像或“我”字样导航，且存在 web_session
        """
        try:
            # 若能看到登录按钮或二维码，说明未处于登录状态
            if self.tab.ele('#login-btn', timeout=1) or self.tab.ele('.qrcode-img', timeout=1):
                return False

            # 检查是否有已登录特征：头像、“我”、个人中心
            user_avatar = self.tab.ele('.user-avatar, .avatar, [class*=avatar], [class*=user-item]', timeout=1)
            me_btn = self.tab.ele('text=我', timeout=1)
            if user_avatar or me_btn:
                cookies = self.tab.cookies().as_dict()
                if 'web_session' in cookies and cookies['web_session']:
                    return True
        except Exception as e:
            print(f"[!] 检查登录状态异常: {e}")
        return False

    def try_login_with_saved_cookies(self) -> bool:
        """尝试读取已保存的 cookies.json 免扫码登录"""
        if not os.path.exists(self.cookies_file):
            return False

        print(f"[*] 检测到本地存在 {self.cookies_file}，尝试免扫码恢复登录态...")
        try:
            with open(self.cookies_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            cookies_to_load = data.get('cookies') or data.get('cookies_dict') or data
            if not cookies_to_load:
                return False

            self.tab.get('https://www.xiaohongshu.com/explore')
            time.sleep(2)

            self.tab.set.cookies(cookies_to_load)
            self.tab.refresh()
            time.sleep(3)

            if self.is_logged_in():
                print("[+] 本地 Cookies 有效，成功免扫码进入登录状态！")
                return True
            else:
                print("[-] 本地 Cookies 已失效或无法免密登录，将进行扫码登录流程。")
        except Exception as e:
            print(f"[!] 读取或注入 Cookies 失败: {e}")
        return False

    def trigger_login_modal(self) -> bool:
        """
        检测或点击登录按钮，弹出登录弹窗
        """
        print("[*] [2/5] 检查登录弹窗与登录按钮...")
        # 先看页面上是否已经弹出了二维码图片
        if self.tab.ele('.qrcode-img', timeout=2):
            print("[+] 登录弹窗已自动打开")
            return True

        # 寻找 #login-btn 按钮
        login_btn = self.tab.ele('#login-btn', timeout=4)
        if login_btn:
            print("[*] 找到登录按钮，准备执行点击...")
            try:
                login_btn.click(by_js=True)
            except Exception:
                login_btn.click()
            time.sleep(2)

            # 等待二维码出现
            if self.tab.ele('.qrcode-img', timeout=5):
                print("[+] 成功打开登录弹窗，并定位到二维码")
                return True
            else:
                # 兼容处理：寻找“扫码登录”图标或切换按钮
                qr_tab_btn = self.tab.ele('.qrcode-icon, [class*=qrcode], text=扫码登录', timeout=2)
                if qr_tab_btn:
                    print("[*] 点击切换到扫码登录界面...")
                    qr_tab_btn.click(by_js=True)
                    time.sleep(1)
                    if self.tab.ele('.qrcode-img', timeout=5):
                        return True
        else:
            print("[*] 当前页面未发现 #login-btn 按钮")

        return bool(self.tab.ele('.qrcode-img', timeout=2))

    def save_and_show_qrcode(self) -> str:
        """
        提取 base64 二维码图片并保存至本地，同时唤起图片查看器展示
        """
        print("[*] [3/5] 正在提取登录二维码...")
        qr_ele = self.tab.ele('.qrcode-img', timeout=6)
        if not qr_ele:
            raise RuntimeError("未找到 class='qrcode-img' 的二维码图片元素！")

        src = qr_ele.attr('src') or ''
        if 'base64,' not in src:
            print("[*] 二维码非 base64 格式，直接通过元素截图保存...")
            qr_ele.get_screenshot(path=os.path.dirname(self.qr_save_path), name=os.path.basename(self.qr_save_path))
        else:
            base64_data = src.split('base64,', 1)[1]
            img_bytes = base64.b64decode(base64_data)
            with open(self.qr_save_path, 'wb') as f:
                f.write(img_bytes)

        abs_qr_path = os.path.abspath(self.qr_save_path)
        print("=" * 60)
        print(f"[+] 二维码已成功保存至: {abs_qr_path}")
        print("[*] 请使用【小红书 App】或【微信】扫码登录！")
        print("=" * 60)

        # 尝试自动打开系统看图程序
        try:
            if platform.system() == 'Windows':
                os.startfile(abs_qr_path)
            elif platform.system() == 'Darwin':
                subprocess.run(['open', abs_qr_path])
            else:
                subprocess.run(['xdg-open', abs_qr_path])
            print("[+] 已唤起系统默认图片查看器展示二维码")
        except Exception as e:
            print(f"[!] 自动打开图片失败，请手动打开查看: {abs_qr_path} ({e})")

        return src

    def wait_for_scan_login(self, timeout=180, interval=1.5) -> bool:
        """
        轮询等待扫码登录，最长等待 timeout 秒
        """
        print(f"[*] [4/5] 开始轮询等待扫码登录（最长等待 {timeout} 秒）...")
        start_time = time.time()
        last_src = None

        while time.time() - start_time < timeout:
            elapsed = int(time.time() - start_time)

            # 1. 检测页面是否已成功进入登录态（头像、“我”出现且无登录弹窗）
            if self.is_logged_in():
                print(f"\n[+] 页面状态已确认为已登录！(耗时 {elapsed}s)")
                return True

            # 2. 如果二维码弹窗已自动关闭，并且具备 web_session
            qr_ele = self.tab.ele('.qrcode-img', timeout=0.5)
            if not qr_ele:
                cookies = self.tab.cookies().as_dict()
                if cookies.get('web_session'):
                    print(f"\n[+] 登录弹窗已关闭且捕获到 web_session，扫码登录成功！(耗时 {elapsed}s)")
                    return True

            # 3. 检查二维码是否刷新或过期
            try:
                refresh_btn = self.tab.ele('.qrcode-mask, .refresh-btn, text=点击刷新, text=二维码失效', timeout=0.5)
                if refresh_btn:
                    print(f"\n[*] 检测到二维码已失效，正在自动点击刷新...")
                    refresh_btn.click(by_js=True)
                    time.sleep(2)
                    self.save_and_show_qrcode()

                qr_ele = self.tab.ele('.qrcode-img', timeout=0.5)
                if qr_ele:
                    current_src = qr_ele.attr('src')
                    if last_src and current_src and current_src != last_src:
                        print(f"\n[*] 二维码已自动更新，重新保存图片...")
                        self.save_and_show_qrcode()
                    last_src = current_src
            except Exception:
                pass

            print(f"\r[*] 等待扫码中... [{elapsed}/{timeout}s]", end='', flush=True)
            time.sleep(interval)

        print(f"\n[-] 扫码超时（超过 {timeout} 秒未完成扫码）")
        return False

    def save_cookies_and_state(self):
        """
        获取登录态 cookies 并保存到本地 JSON 文件，同时整页截图存档
        """
        print("[*] [5/5] 获取登录态并保存 cookies...")
        time.sleep(2)  # 等待异步 token 写入完毕

        # 获取全量 Cookie 列表与字典形式 Cookie
        raw_cookies = self.tab.cookies(all_info=True)
        cookies_list = [dict(c) for c in raw_cookies]
        cookies_dict = self.tab.cookies().as_dict()

        data = {
            "platform": "xiaohongshu",
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "web_session": cookies_dict.get('web_session', ''),
            "cookies": cookies_list,
            "cookies_dict": cookies_dict,
        }

        with open(self.cookies_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"[+] Cookies 已成功保存至: {os.path.abspath(self.cookies_file)}")

        # 脱敏展示关键 cookies
        keys_to_show = ['web_session', 'a1', 'webId', 'xsecappid']
        print("[*] 关键登录凭证摘要:")
        for k in keys_to_show:
            if k in cookies_dict:
                val = cookies_dict[k]
                masked = val[:6] + '****' + val[-4:] if len(val) > 10 else val
                print(f"    - {k}: {masked}")

    def run(self):
        """主流程运行入口"""
        try:
            self.init_browser()

            # 访问探索页
            self.tab.get('https://www.xiaohongshu.com/explore')
            time.sleep(3)

            # 步骤 1：先检查当前浏览器是否已有登录态（持久化缓存）
            if self.is_logged_in():
                print("[√] 检测到当前浏览器已处于登录状态，无需重复扫码！")
                self.save_cookies_and_state()
                return True

            # 步骤 2：若当前未登录，尝试从 cookies.json 加载
            if self.try_login_with_saved_cookies():
                print("[√] 通过已保存的 cookies.json 成功恢复登录态！")
                self.save_cookies_and_state()
                return True

            # 步骤 3：未登录状态下，打开登录弹窗
            if not self.trigger_login_modal():
                # 若没找到登录按钮，最后再次核对是否处于登录态
                if self.is_logged_in():
                    print("[√] 检查发现当前已处于登录状态！")
                    self.save_cookies_and_state()
                    return True
                raise RuntimeError("无法打开登录弹窗或未找到二维码！")

            # 步骤 4：提取二维码并保存、弹出展示
            self.save_and_show_qrcode()

            # 步骤 5：轮询等待用户扫码登录
            success = self.wait_for_scan_login(timeout=180)
            if not success:
                print("[-] 登录失败或超时")
                return False

            # 步骤 6：保存 Cookies
            self.save_cookies_and_state()
            print("[√] 全部登录及 Cookie 保存流程顺利完成！")
            return True

        finally:
            if self.browser:
                try:
                    print("[*] 正在自动关闭浏览器...")
                    self.browser.quit()
                    print("[+] 浏览器已安全退出")
                except Exception:
                    pass


if __name__ == '__main__':
    login_client = XiaohongshuLogin(
        chrome_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        port=9333,
        cookies_file='cookies.json',
        headless=True,
    )
    login_client.run()
