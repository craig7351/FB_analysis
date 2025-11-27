#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分析留言者的 Facebook 朋友數量
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import json
import time
import re
import sys
import os

# 設定即時輸出（無緩衝）
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
sys.stderr.reconfigure(encoding='utf-8') if hasattr(sys.stderr, 'reconfigure') else None

def print_debug(msg, flush=True):
    """即時輸出 debug 訊息"""
    print(msg, flush=flush)

def load_cookies_from_file(cookie_file='cookies.json'):
    """從檔案載入 Cookies"""
    try:
        if not os.path.exists(cookie_file):
            print_debug(f"⚠️  Cookie 檔案 {cookie_file} 不存在")
            return None
        
        with open(cookie_file, 'r', encoding='utf-8') as f:
            cookies_data = json.load(f)
        
        print_debug(f"✅ 成功載入 Cookies 從 {cookie_file}")
        return cookies_data
    except Exception as e:
        print_debug(f"⚠️  載入 Cookies 時發生錯誤：{e}")
        return None

def add_cookies_to_driver(driver, cookies_data):
    """將 Cookies 添加到 WebDriver"""
    try:
        if not cookies_data:
            return False
        
        # 先訪問 Facebook 主頁面以設置域名
        driver.get('https://www.facebook.com')
        time.sleep(2)
        
        selenium_cookies = []
        for cookie in cookies_data:
            try:
                # 轉換為 Selenium Cookie 格式
                selenium_cookie = {
                    'name': cookie.get('name', ''),
                    'value': cookie.get('value', ''),
                    'domain': cookie.get('domain', '.facebook.com'),
                    'path': cookie.get('path', '/'),
                }
                
                # 添加可選屬性
                if 'expires' in cookie:
                    selenium_cookie['expires'] = cookie['expires']
                if 'secure' in cookie:
                    selenium_cookie['secure'] = cookie['secure']
                if 'httpOnly' in cookie:
                    selenium_cookie['httpOnly'] = cookie['httpOnly']
                
                driver.add_cookie(selenium_cookie)
                selenium_cookies.append(selenium_cookie['name'])
            except Exception as e:
                print_debug(f"⚠️  無法添加 Cookie {cookie.get('name', 'unknown')}: {e}")
        
        print_debug(f"✅ 成功添加 {len(selenium_cookies)} 個 Cookies: {', '.join(selenium_cookies[:5])}...")
        return True
    except Exception as e:
        print_debug(f"❌ 添加 Cookies 時發生錯誤：{e}")
        return False

def get_friend_count(driver, profile_url, use_cookies=True, debug_print=None):
    """獲取 Facebook 個人頁面的朋友數量
    
    Args:
        driver: Selenium WebDriver 實例
        profile_url: Facebook 個人頁面 URL
        use_cookies: 是否使用 Cookies
        debug_print: 日誌輸出函數
    
    Returns:
        int: 朋友數量，如果無法獲取則返回 None
    """
    if debug_print is None:
        debug_print = print_debug
    
    try:
        # 訪問個人頁面
        debug_print(f"正在訪問: {profile_url}")
        driver.get(profile_url)
        time.sleep(5)  # 等待頁面載入
        
        # 處理通知權限彈窗（如果有的話）
        try:
            allow_selectors = [
                "//button[contains(text(), '允許')]",
                "//span[contains(text(), '允許')]",
                "//button[contains(text(), 'Allow')]",
                "//span[contains(text(), 'Allow')]",
            ]
            for selector in allow_selectors:
                try:
                    allow_button = driver.find_element(By.XPATH, selector)
                    if allow_button.is_displayed():
                        driver.execute_script("arguments[0].click();", allow_button)
                        debug_print("✅ 已點擊「允許」按鈕")
                        time.sleep(2)
                        break
                except:
                    continue
        except:
            pass
        
        # 滾動頁面以載入內容
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        
        # 方法 1: 尋找「朋友」連結或按鈕
        friend_count = None
        
        # 嘗試多種選擇器來找到朋友數量
        selectors = [
            # 直接尋找包含「朋友」的文字
            "//a[contains(@href, '/friends')]",
            "//a[contains(@href, '/friends/')]",
            "//span[contains(text(), '位朋友')]",
            "//span[contains(text(), 'friends')]",
            "//a[contains(text(), '朋友')]",
            "//a[contains(text(), 'Friends')]",
            # 尋找包含數字的連結（可能是朋友數量）
            "//a[contains(@href, '/friends')]//span",
            "//div[contains(@data-pagelet, 'ProfileTilesFeed')]//a[contains(@href, '/friends')]",
        ]
        
        for selector in selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for element in elements:
                    try:
                        text = element.text.strip()
                        if not text:
                            continue
                        
                        # 使用正則表達式提取數字
                        # 匹配「398 位朋友」或「398 friends」等格式
                        match = re.search(r'(\d+)\s*(?:位|個)?\s*(?:朋友|friends)', text, re.IGNORECASE)
                        if match:
                            friend_count = int(match.group(1))
                            debug_print(f"✅ 找到朋友數量: {friend_count} (從文字: {text})")
                            return friend_count
                    except:
                        continue
            except:
                continue
        
        # 方法 2: 訪問朋友頁面
        try:
            # 構建朋友頁面 URL
            if '/friends' not in profile_url:
                friends_url = profile_url.rstrip('/') + '/friends'
            else:
                friends_url = profile_url
            
            debug_print(f"嘗試訪問朋友頁面: {friends_url}")
            driver.get(friends_url)
            time.sleep(3)
            
            # 在朋友頁面尋找數量
            friend_selectors = [
                "//span[contains(text(), '位朋友')]",
                "//span[contains(text(), 'friends')]",
                "//div[contains(text(), '位朋友')]",
                "//div[contains(text(), 'friends')]",
            ]
            
            for selector in friend_selectors:
                try:
                    elements = driver.find_elements(By.XPATH, selector)
                    for element in elements:
                        text = element.text.strip()
                        match = re.search(r'(\d+)\s*(?:位|個)?\s*(?:朋友|friends)', text, re.IGNORECASE)
                        if match:
                            friend_count = int(match.group(1))
                            debug_print(f"✅ 找到朋友數量: {friend_count} (從朋友頁面)")
                            return friend_count
                except:
                    continue
        except Exception as e:
            debug_print(f"⚠️  訪問朋友頁面時發生錯誤: {e}")
        
        # 方法 3: 從頁面 HTML 中提取
        try:
            page_source = driver.page_source
            # 尋找包含朋友數量的模式
            patterns = [
                r'(\d+)\s*位朋友',
                r'(\d+)\s*friends',
                r'"friendCount":(\d+)',
                r'friends["\']?\s*:\s*(\d+)',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, page_source, re.IGNORECASE)
                if matches:
                    friend_count = int(matches[0])
                    debug_print(f"✅ 找到朋友數量: {friend_count} (從 HTML)")
                    return friend_count
        except Exception as e:
            debug_print(f"⚠️  從 HTML 提取時發生錯誤: {e}")
        
        debug_print(f"⚠️  無法找到朋友數量")
        return None
        
    except Exception as e:
        debug_print(f"❌ 獲取朋友數量時發生錯誤: {e}")
        return None

def analyze_commenters_friends(commenters, use_cookies=True, log_callback=None):
    """分析留言者的朋友數量
    
    Args:
        commenters: 留言者列表，每個項目包含 author_url 和 author_name
        use_cookies: 是否使用 Cookies
        log_callback: 日誌回調函數
    
    Returns:
        dict: {user_id: friend_count} 格式的字典
    """
    # 使用 log_callback 或預設的 print_debug
    if log_callback:
        def debug_print(msg, flush=True):
            log_callback(msg)
    else:
        debug_print = print_debug
    
    results = {}
    
    # 設定 Chrome 選項
    chrome_options = Options()
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    driver = None
    try:
        debug_print("=" * 60)
        debug_print("開始分析留言者的朋友數量")
        debug_print("=" * 60)
        
        # 初始化 WebDriver
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # 執行腳本隱藏 webdriver 特徵
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # 載入並添加 Cookies
        if use_cookies:
            cookies_data = load_cookies_from_file()
            if cookies_data:
                add_cookies_to_driver(driver, cookies_data)
        
        # 處理每個留言者
        total = len(commenters)
        for idx, commenter in enumerate(commenters, 1):
            author_url = commenter.get('author_url')
            author_name = commenter.get('author_name', '未知')
            
            if not author_url:
                debug_print(f"[{idx}/{total}] ⚠️  {author_name}: 沒有 URL，跳過")
                continue
            
            # 從 URL 提取用戶 ID（使用 URL 作為 ID）
            user_id = author_url.split('facebook.com/')[-1].split('?')[0].split('/')[0]
            
            debug_print(f"\n[{idx}/{total}] 分析 {author_name} ({user_id})...")
            
            friend_count = get_friend_count(driver, author_url, use_cookies, debug_print)
            
            if friend_count is not None:
                results[user_id] = friend_count
                debug_print(f"✅ {author_name}: {friend_count} 位朋友")
            else:
                results[user_id] = None
                debug_print(f"⚠️  {author_name}: 無法獲取朋友數量")
            
            # 避免請求過快
            time.sleep(2)
        
        debug_print("\n" + "=" * 60)
        debug_print("分析完成！")
        debug_print("=" * 60)
        
        return results
        
    except Exception as e:
        debug_print(f"\n❌ 發生錯誤：{str(e)}")
        import traceback
        debug_print(traceback.format_exc())
        return results
        
    finally:
        if driver:
            driver.quit()
            debug_print("瀏覽器已關閉")

if __name__ == "__main__":
    # 測試
    test_commenters = [
        {'author_url': 'https://www.facebook.com/kizushikl', 'author_name': '測試用戶'}
    ]
    results = analyze_commenters_friends(test_commenters, use_cookies=True)
    print(json.dumps(results, indent=2, ensure_ascii=False))

