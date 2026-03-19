"""
東京都内クリニック看護師募集メールアドレス収集スクリプト

Google検索で各エリアのクリニック採用情報を検索し、
メールアドレス等を抽出してExcelに出力する。
"""

import re
import time
import random
import urllib.parse
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

# --- 設定 ---
AREAS = ["新宿", "渋谷", "品川", "港", "中央", "千代田", "豊島", "文京", "台東", "墨田"]
TOP_N = 5
WAIT_MIN = 2.0
WAIT_MAX = 3.0

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# 除外ドメイン（求人サイト・SNS等）
EXCLUDED_DOMAINS = [
    "jobmedley", "jopus", "indeed", "kyujin-box", "求人ボックス",
    "stanby", "careerjet", "求人", "mynavi", "rikunabi",
    "doda", "nurse-senka", "medical-tsunagu", "guppy",
    "coworker", "mcsg", "m3", "medley", "nursejinzaibank",
    "kangoshi-kyujin", "nursepower", "supernurse",
    "twitter.com", "x.com", "facebook.com", "instagram.com",
    "youtube.com", "tiktok.com", "linkedin.com",
    "wikipedia.org", "tabelog.com", "google.com",
    "bing.com", "yahoo.co.jp",
]

# 病院除外キーワード（URLやタイトルに含まれる場合）
HOSPITAL_KEYWORDS = ["総合病院", "大学病院", "医療センター", "hospital"]

# メールアドレス正規表現
EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
)

# 画像・CSS等の偽メールを除外するパターン
FAKE_EMAIL_PATTERNS = [
    r".*\.(png|jpg|jpeg|gif|svg|css|js|woff|ttf)$",
    r"^example@",
    r"^test@",
    r"^info@example",
    r"^user@",
    r"^email@",
    r".*@sentry",
    r".*@webpack",
]


def wait():
    """リクエスト間のウェイト"""
    time.sleep(random.uniform(WAIT_MIN, WAIT_MAX))


def is_excluded_url(url):
    """除外対象のURLかどうかを判定"""
    url_lower = url.lower()
    for domain in EXCLUDED_DOMAINS:
        if domain.lower() in url_lower:
            return True
    return False


def is_hospital(text):
    """病院（クリニック・診療所以外）かどうかを判定"""
    for kw in HOSPITAL_KEYWORDS:
        if kw in text:
            return True
    return False


def is_valid_email(email):
    """有効なメールアドレスかどうかを判定"""
    email_lower = email.lower()
    for pattern in FAKE_EMAIL_PATTERNS:
        if re.match(pattern, email_lower):
            return False
    return True


def fetch_page(url, timeout=15):
    """ページを取得してBeautifulSoupオブジェクトを返す"""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or "utf-8"
        return BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        print(f"  [WARN] ページ取得失敗: {url} ({e})")
        return None


def google_search(query):
    """
    Google検索で上位URLを取得する。
    除外対象・病院は除き、最大TOP_N件を返す。
    """
    encoded_query = urllib.parse.quote_plus(query)
    # num=20で多めに取得し、フィルタ後にTOP_N件を選ぶ
    search_url = f"https://www.google.co.jp/search?q={encoded_query}&num=20&hl=ja"

    soup = fetch_page(search_url)
    if soup is None:
        return []

    urls = []
    for a_tag in soup.select("a"):
        href = a_tag.get("href", "")
        # Google検索結果のリンクを抽出
        if href.startswith("/url?q="):
            real_url = href.split("/url?q=")[1].split("&")[0]
            real_url = urllib.parse.unquote(real_url)
        elif href.startswith("http") and "google" not in href:
            real_url = href
        else:
            continue

        if not real_url.startswith("http"):
            continue
        if is_excluded_url(real_url):
            continue

        # タイトルテキストで病院判定
        title_text = a_tag.get_text(strip=True)
        if is_hospital(title_text):
            continue

        # 重複チェック
        if real_url not in urls:
            urls.append(real_url)

        if len(urls) >= TOP_N:
            break

    return urls


def extract_clinic_name(soup, url):
    """ページからクリニック名を抽出"""
    # <title>タグから取得
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
        # 「|」「-」「–」で区切られた最初の部分をクリニック名とする
        for sep in ["|", "｜", " - ", "–", "―"]:
            if sep in title:
                title = title.split(sep)[0].strip()
                break
        return title

    # OGPタグ
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        return og_title["content"].strip()

    return "取得不可"


def extract_emails(soup):
    """ページからメールアドレスを抽出"""
    emails = set()

    # ページ全体のテキストからメールアドレスを抽出
    page_text = soup.get_text()
    found = EMAIL_REGEX.findall(page_text)
    for email in found:
        if is_valid_email(email):
            emails.add(email)

    # mailto:リンクから抽出
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"]
        if "mailto:" in href:
            email = href.replace("mailto:", "").split("?")[0].strip()
            if EMAIL_REGEX.match(email) and is_valid_email(email):
                emails.add(email)

    return list(emails)


def find_recruit_page(soup, base_url):
    """採用ページのURLを探す"""
    recruit_keywords = ["採用", "求人", "recruit", "career", "hiring", "スタッフ募集", "募集"]

    for a_tag in soup.find_all("a", href=True):
        link_text = a_tag.get_text(strip=True).lower()
        href = a_tag["href"].lower()

        for kw in recruit_keywords:
            if kw in link_text or kw in href:
                full_url = urllib.parse.urljoin(base_url, a_tag["href"])
                return full_url

    return None


def check_nurse_recruitment(soup, recruit_soup=None):
    """看護師募集の有無を判定"""
    nurse_keywords = ["看護師", "ナース", "nurse", "准看護師", "正看護師"]

    texts_to_check = [soup.get_text()]
    if recruit_soup:
        texts_to_check.append(recruit_soup.get_text())

    for text in texts_to_check:
        for kw in nurse_keywords:
            if kw in text:
                return "あり"

    return "不明"


def scrape_clinic(url, area):
    """クリニックのページをスクレイピングして情報を抽出"""
    result = {
        "クリニック名": "取得不可",
        "エリア": area,
        "メールアドレス": "記載なし",
        "採用ページURL": "",
        "看護師募集": "不明",
        "備考": "",
    }

    print(f"  アクセス中: {url}")
    soup = fetch_page(url)
    if soup is None:
        result["備考"] = "ページ取得失敗"
        return result

    # クリニック名
    result["クリニック名"] = extract_clinic_name(soup, url)

    # 病院を再チェック（ページ内容で判定）
    page_text = soup.get_text()
    if is_hospital(result["クリニック名"]):
        result["備考"] = "病院のため対象外の可能性あり"

    # メールアドレス抽出
    emails = extract_emails(soup)

    # 採用ページを探す
    recruit_url = find_recruit_page(soup, url)
    recruit_soup = None
    if recruit_url:
        result["採用ページURL"] = recruit_url
        wait()
        recruit_soup = fetch_page(recruit_url)
        if recruit_soup:
            # 採用ページからもメールアドレスを抽出
            recruit_emails = extract_emails(recruit_soup)
            emails.extend(recruit_emails)

    # メールアドレスの重複排除
    emails = list(dict.fromkeys(emails))
    if emails:
        result["メールアドレス"] = ", ".join(emails)

    # 看護師募集の有無
    result["看護師募集"] = check_nurse_recruitment(soup, recruit_soup)

    return result


def save_to_excel(results):
    """結果をExcelファイルに保存"""
    today = datetime.now().strftime("%Y%m%d")
    filename = f"営業リスト_都内クリニック_{today}.xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = "クリニックリスト"

    # ヘッダー
    columns = ["クリニック名", "エリア", "メールアドレス", "採用ページURL", "看護師募集", "備考"]
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for col_idx, col_name in enumerate(columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    # データ行
    for row_idx, row_data in enumerate(results, 2):
        for col_idx, col_name in enumerate(columns, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=row_data.get(col_name, ""))
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # 列幅の調整
    col_widths = [30, 10, 35, 50, 12, 25]
    for col_idx, width in enumerate(col_widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = width

    # オートフィルター
    ws.auto_filter.ref = ws.dimensions

    # ウィンドウ枠の固定
    ws.freeze_panes = "A2"

    wb.save(filename)
    print(f"\n保存完了: {filename}")
    print(f"合計 {len(results)} 件のデータを出力しました。")
    return filename


def main():
    print("=" * 60)
    print("東京都内クリニック 看護師募集 メールアドレス収集ツール")
    print("=" * 60)

    all_results = []

    for area in AREAS:
        print(f"\n--- エリア: {area} ---")
        query = f"東京 {area} クリニック 看護師募集"
        print(f"検索: {query}")

        wait()
        urls = google_search(query)

        if not urls:
            print(f"  検索結果が取得できませんでした（{area}）")
            continue

        print(f"  {len(urls)}件のURL取得")

        for url in urls:
            wait()
            result = scrape_clinic(url, area)
            result["備考"] = result.get("備考", "")
            if not result["備考"]:
                result["備考"] = url  # 元URLを備考に記録
            else:
                result["備考"] += f" / {url}"
            all_results.append(result)
            print(f"    → {result['クリニック名']} | {result['メールアドレス']}")

    if all_results:
        save_to_excel(all_results)
    else:
        print("\n結果が0件のためExcelファイルは作成されませんでした。")


if __name__ == "__main__":
    main()
