# Copyright 2026 EMailot Project Authors
# Licensed under the Apache License, Version 2.0.
# See the LICENSE file or http://www.apache.org/licenses/LICENSE-2.0.

import base64
import codecs
import email
import imaplib
import io
import ipaddress
import json
import os
import platform
import queue
import re
import shutil
import smtplib
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
import webbrowser
from datetime import datetime
from email.header import Header, decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid

import pandas as pd
import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    STATIC_DIR = os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "static")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    STATIC_DIR = os.path.join(BASE_DIR, "static")

# 若同目录或 PyInstaller _internal 目录内打包了离线浏览器内核 (pw-browsers)，自动优先指向它
for _pw_cand in (
    os.path.join(BASE_DIR, "pw-browsers"),
    os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "pw-browsers"),
):
    if os.path.isdir(_pw_cand):
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", _pw_cand)
        break

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except Exception:
    sync_playwright = None
    PLAYWRIGHT_AVAILABLE = False

PROFILE_DIR = os.path.join(BASE_DIR, "browser_profile")

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="/static")
CORS(app)

URL = "http://127.0.0.1:3789"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
}
STEALTH_INIT_SCRIPT = r"""
(() => {
  // 1. 基础自动化指纹隐藏
  try { Object.defineProperty(navigator, 'webdriver', { get: () => undefined }); } catch (e) {}
  try {
    if (!window.chrome) {
      window.chrome = { runtime: {}, loadTimes: () => ({}), csi: () => ({}) };
    }
  } catch (e) {}
  try { Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en-US', 'en'] }); } catch (e) {}
  try { Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] }); } catch (e) {}

  // 2. 彻底解除 disable-devtool 的 console/CDP 序列化陷阱
  //    (RegToString / DefineId / DateToString / FuncToString / Performance 全部依赖原生 console.*)
  const makeNativeNoop = (name) => {
    const fn = function () {};
    try {
      Object.defineProperty(fn, 'name', { value: name });
      Object.defineProperty(fn, 'toString', {
        value: () => `function ${name}() { [native code] }`,
      });
    } catch (e) {}
    return fn;
  };
  const trapMethods = [
    'log', 'info', 'debug', 'warn', 'table', 'dir', 'dirxml',
    'trace', 'clear', 'group', 'groupCollapsed', 'groupEnd',
    'profile', 'profileEnd', 'count', 'time', 'timeEnd',
  ];
  try {
    if (window.console) {
      for (const m of trapMethods) {
        const noop = makeNativeNoop(m);
        try {
          Object.defineProperty(window.console, m, { value: noop, writable: true, configurable: true });
        } catch (e) {
          try { window.console[m] = noop; } catch (e2) {}
        }
      }
    }
  } catch (e) {}

  // 3. 拦截 Function("debugger") 定时反调试陷阱
  try {
    const OrigFunction = window.Function;
    const WrappedFunction = function (...args) {
      if (args.length > 0 && typeof args[args.length - 1] === 'string' && /\bdebugger\b/.test(args[args.length - 1])) {
        args[args.length - 1] = args[args.length - 1].replace(/\bdebugger\b;?/g, '');
      }
      return OrigFunction.apply(this, args);
    };
    WrappedFunction.prototype = OrigFunction.prototype;
    Object.defineProperty(WrappedFunction, 'toString', { value: () => 'function Function() { [native code] }' });
    Object.defineProperty(OrigFunction.prototype, 'constructor', { value: WrappedFunction, writable: true, configurable: true });
    window.Function = WrappedFunction;
  } catch (e) {}

  // 4. 归一化 outerWidth / outerHeight（防止 Size 检测器因缩放或窗口边框差值误判）
  try {
    const owDesc = Object.getOwnPropertyDescriptor(window, 'outerWidth');
    const ohDesc = Object.getOwnPropertyDescriptor(window, 'outerHeight');
    const origOW = owDesc && owDesc.get ? () => owDesc.get.call(window) : () => window.innerWidth + 16;
    const origOH = ohDesc && ohDesc.get ? () => ohDesc.get.call(window) : () => window.innerHeight + 88;
    Object.defineProperty(window, 'outerWidth', {
      configurable: true,
      get: () => {
        const ow = origOW();
        const iw = window.innerWidth || 1280;
        return (ow - iw > 120 || ow < iw) ? (iw + 16) : ow;
      },
    });
    Object.defineProperty(window, 'outerHeight', {
      configurable: true,
      get: () => {
        const oh = origOH();
        const ih = window.innerHeight || 820;
        return (oh - ih > 180 || oh < ih) ? (ih + 88) : oh;
      },
    });
  } catch (e) {}

  // 5. 最终兜底：阻止反调试脚本把页面覆盖为“请关闭浏览器的调试窗口再访问页面！”或强行关闭标签页
  const antiDebugRe = /关闭.{0,10}调试|调试窗口.{0,8}访问|关闭.*开发者工具|disable-devtool/i;
  try {
    const innerDesc = Object.getOwnPropertyDescriptor(Element.prototype, 'innerHTML');
    if (innerDesc && innerDesc.set) {
      Object.defineProperty(Element.prototype, 'innerHTML', {
        configurable: true,
        get: innerDesc.get,
        set: function (val) {
          if (typeof val === 'string' && val.length < 600 && antiDebugRe.test(val)) {
            return;
          }
          return innerDesc.set.call(this, val);
        },
      });
    }
  } catch (e) {}
  try {
    const origWrite = Document.prototype.write;
    Document.prototype.write = function (...args) {
      if (args.some((a) => typeof a === 'string' && a.length < 600 && antiDebugRe.test(a))) return;
      return origWrite.apply(this, args);
    };
    const origWriteln = Document.prototype.writeln;
    Document.prototype.writeln = function (...args) {
      if (args.some((a) => typeof a === 'string' && a.length < 600 && antiDebugRe.test(a))) return;
      return origWriteln.apply(this, args);
    };
  } catch (e) {}
  try {
    window.close = function () {};
  } catch (e) {}
})();
"""
EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,10}")
PHONE_REGEX = re.compile(r"(?<!\d)(?:400[-\s]?\d{3}[-\s]?\d{4}|0\d{2,3}[-\s]\d{7,8}|1[3-9]\d{9})(?!\d)")
CREDIT_CODE_REGEX = re.compile(r"\b[0-9A-HJ-NPQRTUWXY]{2}\d{6}[0-9A-HJ-NPQRTUWXY]{10}\b")
JUNK_EMAIL_DOMAINS = (
    "example.com", "sentry.io", "wixpress.com", "w3.org",
    "schema.org", "qq.png", "baidu.com", "bing.com", "microsoft.com",
    "qcc.com", "tianyancha.com", "aiqicha", "gsxt.gov.cn",
    "vip.163.com", "vip.126.com", "corp.netease.com", "service.netease.com",
    "netease.com", "email.163.com", "mail.163.com", "mail.126.com",
    "exmail.qq.com", "aliyun.com", "feishu.cn", "dingtalk.com",
)
JUNK_EMAIL_LOCAL_PREFIXES = (
    "noreply", "no-reply", "donotreply", "do-not-reply", "postmaster",
    "mailer-daemon", "webmaster", "abuse", "spam", "privacy",
)
PORTAL_SERVICE_EMAILS = (
    "kf@163.com", "kefu@163.com", "service@163.com", "vip@163.com", "help@163.com",
    "kf@126.com", "kefu@126.com", "service@126.com", "vip@126.com", "vip@188.com",
    "kf@188.com", "kefu@qq.com", "service@qq.com", "kefu@sina.com", "kefu@sohu.com",
)
JUNK_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js", ".woff")
DIRECTORY_DOMAINS = (
    # 搜索引擎与百科/媒体/社交
    "bing.com", "microsoft.com", "baidu.com", "zhihu.com", "weibo.com",
    "bilibili.com", "douyin.com", "wikipedia.org", "xiaohongshu.com", "toutiao.com",
    "sohu.com", "sina.com.cn", "sina.com", "360.cn", "so.com", "sogou.com",
    "xinhuanet.com", "people.com.cn", "cctv.com", "csdn.net", "cnblogs.com", "jianshu.com",
    # 邮箱服务商门户（绝不可能是目标企业官网）
    "163.com", "126.com", "yeah.net", "188.com", "139.com", "189.cn",
    "263.net", "2980.com", "tom.com", "foxmail.com", "qq.com", "netease.com",
    "aliyun.com", "feishu.cn", "dingtalk.com", "wps.cn",
    # 工商查询/B2B/招聘/电商/政府教育
    "qcc.com", "tianyancha.com", "qichacha.com", "aiqicha.baidu.com",
    "shuidi.cn", "qixin.com", "riskbird.com", "1688.com", "jd.com",
    "taobao.com", "tmall.com", "pinduoduo.com", "meituan.com", "ctrip.com",
    "58.com", "ganji.com", "liepin.com", "zhipin.com", "51job.com",
    "zhaopin.com", "kanzhun.com", "maimai.cn", ".gov.cn", ".edu.cn", "gov.cn",
)
NON_COMPANY_HOST_PREFIXES = ("mail.", "v.mail.", "vip.", "qiye.", "exmail.", "login.", "passport.", "sso.", "auth.", "account.")

SITE_PRESETS = {
    "qcc": {
        "name": "企查查",
        "home": "https://www.qcc.com/",
        "search": "https://www.qcc.com/web/search?key={q}",
    },
    "tyc": {
        "name": "天眼查",
        "home": "https://www.tianyancha.com/",
        "search": "https://www.tianyancha.com/search?key={q}",
    },
    "aiqicha": {
        "name": "爱企查",
        "home": "https://aiqicha.baidu.com/",
        "search": "https://aiqicha.baidu.com/s?q={q}",
    },
    "gsxt": {
        "name": "国家企业信用信息公示系统",
        "home": "https://www.gsxt.gov.cn/index.html",
        "search": "https://www.gsxt.gov.cn/index.html",
    },
}

CAPTCHA_KEYWORDS = (
    "滑动验证", "请完成安全验证", "安全验证", "人机验证", "拖动滑块", "按住左边滑块",
    "点击验证", "行为验证", "环境异常", "验证身份", "完成验证", "请先验证",
    "异常访问", "访问过于频繁", "请完成拼图", "依次点击", "点击图中", "向右滑动",
    "请稍候", "访问受限", "操作过于频繁", "captcha", "geetest", "tcaptcha",
    "turnstile", "please verify", "are you a robot",
)
CAPTCHA_URL_KEYWORDS = (
    "captcha", "verify", "validate", "tcaptcha", "geetest", "baxia",
    "waf", "challenge", "sec.taobao", "antibot", "check-env",
)
CAPTCHA_FRAME_KEYWORDS = (
    "captcha", "geetest", "tcaptcha", "verify", "yidun", "dun.163",
    "baxia", "aliyun", "turnstile", "cloudflare", "recaptcha", "hcaptcha",
    "nc_", "validate", "wapp", "sec",
)
CAPTCHA_VISIBLE_SELECTORS = (
    ".geetest_widget", ".geetest_panel", ".geetest_popup", ".geetest_radar_tip",
    "#tcaptcha_transform", "#tcaptcha_iframe", "iframe[src*='captcha']",
    "iframe[src*='tcaptcha']", "iframe[src*='geetest']", "iframe[src*='verify']",
    "iframe[src*='yidun']", "iframe[src*='baxia']", "iframe[src*='turnstile']",
    "#nc_1_wrapper", ".nc-container", ".baxia-dialog", ".yidun_panel",
    ".verify-wrap", ".captcha-modal", ".slide-verify", "[class*='captcha-box']",
    "[class*='slider-verify']", "[id*='captcha-container']", "[class*='waf-nc']",
)
LOGIN_KEYWORDS = (
    "请登录后查看", "登录后查看更多", "登录后查看全部", "请先登录", "立即登录",
    "扫码登录", "微信扫码登录", "验证码登录", "密码登录",
)
LOGIN_MODAL_SELECTORS = (
    ".login-modal", ".login-dialog", ".login-popup", ".passport-login",
    "[class*='login-box']", "[id*='loginModal']", "iframe[src*='login']",
)
# 移除页面导航栏/广告常驻词（如“开通VIP”“升级VIP”“会员专享”“免费查看次数”），避免误判跳过
QUOTA_KEYWORDS = (
    "今日查看次数已达上限", "今日查询次数已用完", "今日免费查看次数已用完",
    "今日免费次数已用完", "免费查询次数已用完", "查看次数已用完",
    "查询次数已达上限", "已达今日上限", "导出额度已用完", "查询额度不足",
    "达到最大查询", "您的查询额度已用完", "今日搜索次数已达上限",
    "今日访问次数已达上限", "请明天再试", "升级会员后继续查看",
)


def now_ts():
    return datetime.now().strftime("%H:%M:%S")


def is_safe_public_url(url: str) -> tuple:
    """仅允许 http/https 公网地址，防止模型误打开本地文件或本机服务造成死循环。"""
    if not url or not isinstance(url, str):
        return False, "URL 为空"
    raw = url.strip()
    if not raw.startswith(("http://", "https://")):
        return False, "仅允许 http:// 或 https:// 协议"
    try:
        parsed = urllib.parse.urlparse(raw)
        host = (parsed.hostname or "").strip().lower()
        if not host:
            return False, "URL 缺少有效域名"
        if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
            return False, "不允许访问本机 localhost 地址"
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
                return False, f"不允许访问内网/回环 IP: {host}"
        except ValueError:
            pass
        return True, ""
    except Exception as e:
        return False, f"URL 解析失败: {e}"


def decode_str(s):
    if not s:
        return ""
    try:
        parts = decode_header(s)
    except Exception:
        return str(s)
    out = []
    for text, enc in parts:
        if isinstance(text, bytes):
            candidates = []
            if enc:
                e = enc.lower().strip()
                if e in ("gb2312", "gbk"):
                    candidates.append("gb18030")
                elif e not in ("unknown-8bit", "unknown", "x-unknown", "default"):
                    candidates.append(e)
            candidates.extend(["utf-8", "gb18030"])
            decoded = None
            for codec in candidates:
                try:
                    codecs.lookup(codec)
                    decoded = text.decode(codec)
                    break
                except (LookupError, UnicodeDecodeError):
                    continue
            if decoded is None:
                decoded = text.decode("utf-8", errors="replace")
            out.append(decoded)
        else:
            out.append(str(text))
    return "".join(out)


def open_browser_when_ready():
    for _ in range(40):
        try:
            with urllib.request.urlopen(f"{URL}/health", timeout=0.5) as resp:
                if resp.status == 200:
                    webbrowser.open(URL)
                    return
        except Exception:
            time.sleep(0.25)


def html_to_visible_text(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return soup.get_text(" ", strip=True)


def decode_cf_email(hex_str: str) -> str:
    """解码 Cloudflare 保护邮箱 (data-cfemail)。"""
    try:
        key = int(hex_str[:2], 16)
        return "".join(chr(int(hex_str[i:i + 2], 16) ^ key) for i in range(2, len(hex_str), 2))
    except Exception:
        return ""


def normalize_obfuscated_email_text(text: str) -> str:
    """将常见的反爬模糊写法 [at]/(at)/（at）/# 和 [dot] 还原成标准邮箱格式以便正则提取。"""
    if not text:
        return ""
    s = re.sub(r"\s*(?:\[at\]|\(at\)|（at）|\{at\}|\s+at\s+)\s*", "@", text, flags=re.IGNORECASE)
    s = re.sub(r"\s*(?:\[dot\]|\(dot\)|（dot）)\s*", ".", s, flags=re.IGNORECASE)
    return s


def extract_clean_emails(text: str, preferred_domain: str = "") -> list:
    norm_text = normalize_obfuscated_email_text(text or "")
    found = EMAIL_REGEX.findall(norm_text)
    cleaned = []
    seen = set()
    for em in found:
        em = em.strip(".,;:<>()[]{}" + chr(34) + chr(39))
        low = em.lower()
        if len(low) < 6 or len(low) > 80:
            continue
        if any(low.endswith(ext) for ext in JUNK_EXTENSIONS):
            continue
        if low in PORTAL_SERVICE_EMAILS:
            continue
        if any(d in low for d in JUNK_EMAIL_DOMAINS):
            continue
        local_part, _, dom_part = low.partition("@")
        if not local_part or "." not in dom_part or dom_part.startswith("."):
            continue
        if any(local_part == p or local_part.startswith(p + ".") or local_part.startswith(p + "_") for p in JUNK_EMAIL_LOCAL_PREFIXES):
            continue
        if re.fullmatch(r"\d+x\d+", local_part):
            continue
        if low not in seen:
            seen.add(low)
            cleaned.append(em)

    if preferred_domain and len(cleaned) > 1:
        pref = preferred_domain.lower().lstrip("www.")
        biz_prefixes = ("sales", "info", "bd", "business", "market", "marketing", "contact", "service", "support", "ir", "office", "export", "trade", "hr", "admin")

        def score_em(e: str):
            el = e.lower()
            lp, _, dp = el.partition("@")
            same_dom = 2 if (pref and (dp == pref or dp.endswith("." + pref) or pref.endswith("." + dp))) else 0
            good_prefix = 1 if any(lp.startswith(bp) for bp in biz_prefixes) else 0
            return -(same_dom * 10 + good_prefix)

        cleaned.sort(key=score_em)
    return cleaned


def extract_emails_from_html(html: str, visible_text: str = "", page_url: str = "") -> list:
    """全面提取页面邮箱：mailto 链接 + Cloudflare data-cfemail + 可见文本(含[at]) + 清洗后原始 HTML 兜底。"""
    pref_domain = ""
    if page_url:
        try:
            pref_domain = (urllib.parse.urlparse(page_url).hostname or "").lower().lstrip("www.")
        except Exception:
            pass

    candidates = []
    if html:
        soup = BeautifulSoup(html, "html.parser")
        # 1. mailto: 链接
        for a in soup.find_all("a", href=True):
            href = str(a.get("href") or "").strip()
            if href.lower().startswith("mailto:"):
                raw_m = urllib.parse.unquote(href[7:].split("?")[0]).strip()
                candidates.append(raw_m)
        # 2. Cloudflare 加密邮箱
        for el in soup.select("[data-cfemail]"):
            dec = decode_cf_email(str(el.get("data-cfemail") or "").strip())
            if dec:
                candidates.append(dec)
        # 3. 常见属性 data-email / content
        for el in soup.find_all(attrs={"data-email": True}):
            candidates.append(str(el.get("data-email") or ""))

    combined = " ".join(candidates) + " " + (visible_text or "")
    found = extract_clean_emails(combined, preferred_domain=pref_domain)
    if not found and html:
        # 4. 兜底扫描去除 <script>/<style> 后的 HTML 属性和注释
        cleaned_html = re.sub(r"<(?:script|style)[^>]*>[\s\S]*?</(?:script|style)>", " ", html, flags=re.IGNORECASE)
        found = extract_clean_emails(cleaned_html, preferred_domain=pref_domain)
    return found


def decode_bing_redirect_url(href: str) -> str:
    """解码 Bing 搜索结果中的 bing.com/ck/a?...&u=a1<base64> 跳转链接，还原真实官网地址。"""
    if not href or not isinstance(href, str):
        return ""
    raw = href.strip()
    try:
        parsed = urllib.parse.urlparse(raw)
        host = (parsed.hostname or "").lower()
        if "bing.com" in host and "/ck/a" in parsed.path:
            qs = urllib.parse.parse_qs(parsed.query)
            u_vals = qs.get("u") or []
            if u_vals:
                u = u_vals[0]
                if len(u) > 2 and u[:2] in ("a1", "a0"):
                    b64 = u[2:]
                    b64 += "=" * (-len(b64) % 4)
                    decoded = base64.urlsafe_b64decode(b64.encode("ascii")).decode("utf-8", errors="ignore").strip()
                    if decoded.startswith(("http://", "https://")):
                        return decoded
    except Exception:
        pass
    return raw


def split_fuzzy_keyword_groups(kw: str) -> list:
    """将单个词条拆分为多个模糊查询词组（支持 | / , ； 分隔；若用空格堆了3个以上词也自动拆开防止过窄）。"""
    if not kw or not str(kw).strip():
        return []
    raw = str(kw).strip()
    if re.search(r"[|｜/／,，;；]", raw):
        parts = [p.strip() for p in re.split(r"[|｜/／,，;；]+", raw) if p.strip()]
        return list(dict.fromkeys(parts))[:6]
    words = [w.strip() for w in raw.split() if w.strip()]
    if len(words) >= 3:
        # 例如旧默认词条 "官网 联系我们 邮箱" -> 拆为单个短词依次模糊检索，避免 AND 过窄查不到结果
        return list(dict.fromkeys(words))[:5]
    return [raw]


def find_system_browser_candidates() -> list:
    """查找本机真实 Chrome / Edge 可执行文件（用于纯净无调试模式登录，与 Playwright channel 严格对应）。"""
    sys_name = platform.system()
    candidates = []
    if sys_name == "Windows":
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        local_app = os.environ.get("LOCALAPPDATA", "")
        paths = [
            ("chrome", os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe")),
            ("chrome", os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe")),
            ("chrome", os.path.join(local_app, "Google", "Chrome", "Application", "chrome.exe")),
            ("msedge", os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe")),
            ("msedge", os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe")),
            ("msedge", os.path.join(local_app, "Microsoft", "Edge", "Application", "msedge.exe")),
        ]
        for ch, p in paths:
            if p and os.path.isfile(p):
                candidates.append((ch, p))
    elif sys_name == "Darwin":
        paths = [
            ("chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            ("msedge", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        ]
        for ch, p in paths:
            if os.path.isfile(p):
                candidates.append((ch, p))
    else:
        for ch, cmds in (
            ("chrome", ("google-chrome", "google-chrome-stable", "chromium-browser", "chromium")),
            ("msedge", ("microsoft-edge", "microsoft-edge-stable")),
        ):
            for c in cmds:
                p = shutil.which(c)
                if p:
                    candidates.append((ch, p))
                    break
    return candidates


def get_registrable_host(url: str) -> str:
    """粗粒度提取主域名（用于判断站内同域链接，避免外跳至 v.mail.163.com 等无关站点）。"""
    try:
        host = (urllib.parse.urlparse(url).hostname or "").lower().strip(".")
        if not host:
            return ""
        parts = host.split(".")
        if len(parts) >= 3 and parts[-2] in ("com", "net", "org", "gov", "edu", "co") and len(parts[-1]) == 2:
            return ".".join(parts[-3:])
        if len(parts) >= 2:
            return ".".join(parts[-2:])
        return host
    except Exception:
        return ""


def is_directory_or_portal_url(url: str) -> bool:
    """判断 URL 是否属于搜索引擎、邮箱门户、招聘/工商/百科目录站（不能当作目标企业官网或乱抓其客服邮箱）。"""
    if not url:
        return True
    try:
        host = (urllib.parse.urlparse(url).hostname or "").lower().strip(".")
    except Exception:
        return True
    if not host:
        return True
    if any(host.startswith(p) for p in NON_COMPANY_HOST_PREFIXES):
        return True
    return any(host == d.lstrip(".") or host.endswith("." + d.lstrip(".")) or (d.startswith(".") and host.endswith(d)) for d in DIRECTORY_DOMAINS)


def extract_phones_from_text(visible_text: str) -> list:
    found = PHONE_REGEX.findall(visible_text or "")
    out = []
    seen = set()
    for p in found:
        norm = re.sub(r"\s+", "", p)
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out[:3]


def extract_company_core_tokens(company: str) -> list:
    if not company:
        return []
    s = re.sub(r"[\s\(\)（）·\-\_]+", "", company)
    prefixes = (
        "中国", "上海", "北京", "天津", "重庆", "广东", "江苏", "浙江", "山东", "四川",
        "湖北", "湖南", "福建", "安徽", "河南", "河北", "陕西", "辽宁", "吉林", "黑龙江",
        "深圳", "广州", "杭州", "苏州", "南京", "武汉", "成都", "西安", "常州", "无锡",
        "宁波", "青岛", "长沙", "郑州", "合肥", "厦门", "珠海", "佛山", "东莞",
    )
    for p in prefixes:
        if s.startswith(p) and len(s) > len(p) + 1:
            s = s[len(p):]
            break
    for suf in ("股份有限公司", "有限责任公司", "医疗器械有限公司", "科技有限公司", "有限公司", "集团", "公司"):
        if s.endswith(suf) and len(s) > len(suf) + 1:
            s = s[:-len(suf)]
            break
    tokens = []
    if len(s) >= 2:
        tokens.append(s)
        if len(s) >= 4:
            tokens.append(s[:2])
    return list(dict.fromkeys(tokens))


def normalize_company_name(name: str) -> str:
    if not name:
        return ""
    s = re.sub(r"[\s\(\)（）·\-\_]+", "", str(name)).lower()
    for suffix in ("股份有限公司", "有限责任公司", "有限公司", "集团", "科技", "公司"):
        if s.endswith(suffix) and len(s) > len(suffix) + 1:
            s = s[:-len(suffix)]
    return s


def extract_biz_fields_from_text(visible_text: str) -> dict:
    """从企业查询页可见文本中提取结构化工商字段。"""
    out = {}
    m_code = CREDIT_CODE_REGEX.search(visible_text or "")
    if m_code:
        out["统一社会信用代码"] = m_code.group(0)
    patterns = {
        "法定代表人": r"法定代表人[：:\s]{0,4}([\u4e00-\u9fa5·]{2,8})",
        "注册资本": r"注册资本[：:\s]{0,4}([0-9.,]+\s*(?:万|亿)?(?:元|人民币|美元|港币)?)",
        "成立日期": r"成立日期[：:\s]{0,4}(\d{4}[-年/]\d{1,2}[-月/]\d{1,2}日?)",
        "地址": r"(?:注册地址|企业地址|通信地址|地址)[：:\s]{0,4}([^\s。；;|]{6,60})",
        "经营范围": r"经营范围[：:\s]{0,4}([^。]{8,160})",
    }
    for key, pat in patterns.items():
        m = re.search(pat, visible_text or "")
        if m:
            out[key] = m.group(1).strip()
    return out


# ==================== OpenAI 兼容 LLM 通用请求与容错解析 ====================
def build_chat_endpoint(api_base: str) -> str:
    base = (api_base or "https://api.deepseek.com").strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    if re.search(r"/v\d+(?:beta)?(?:/openai)?$", base, flags=re.IGNORECASE):
        return f"{base}/chat/completions"
    return f"{base}/v1/chat/completions"


def build_models_endpoint(api_base: str) -> str:
    base = (api_base or "https://api.deepseek.com").strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base.replace("/chat/completions", "/models")
    if re.search(r"/v\d+(?:beta)?(?:/openai)?$", base, flags=re.IGNORECASE):
        return f"{base}/models"
    return f"{base}/v1/models"


def format_http_error(status_code: int, body_text: str) -> str:
    hints = {
        401: "API Key 无效或已过期，请检查大模型配置。",
        402: "账户余额不足，请前往对应平台充值。",
        403: "无权访问该模型或接口，请检查 Key 权限与模型名称。",
        404: "接口地址或模型名称不存在，请核对 API Base URL 与模型名。",
        429: "请求过于频繁或触发限流，请稍等几秒重试。",
    }
    hint = hints.get(status_code, "")
    detail = (body_text or "")[:240].replace("\n", " ")
    return f"HTTP {status_code} {hint} ({detail})".strip()


def strip_think_tags(text: str) -> str:
    return re.sub(r"<think>[\s\S]*?</think>", "", text or "", flags=re.IGNORECASE).strip()


def parse_json_lenient(text: str):
    """兼容 Markdown 代码块、<think> 思考标签、尾部多余逗号等常见模型输出问题。"""
    cleaned = strip_think_tags(text)
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    def try_load(candidate: str):
        try:
            return json.loads(candidate)
        except Exception:
            fixed = re.sub(r",\s*([}\]])", r"\1", candidate)
            return json.loads(fixed)

    try:
        return try_load(cleaned)
    except Exception:
        pass

    obj_m = re.search(r"\{[\s\S]*\}", cleaned)
    if obj_m:
        try:
            return try_load(obj_m.group(0))
        except Exception:
            pass

    arr_m = re.search(r"\[[\s\S]*\]", cleaned)
    if arr_m:
        try:
            return try_load(arr_m.group(0))
        except Exception:
            pass
    return None


def post_llm_chat(api_base: str, api_key: str, model: str, messages: list,
                  temperature: float = 0.3, json_mode: bool = False, timeout: int = 100):
    endpoint = build_chat_endpoint(api_base)
    headers_req = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    def send_once(use_json_mode: bool):
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if use_json_mode and "reasoner" not in (model or "").lower():
            payload["response_format"] = {"type": "json_object"}
        return requests.post(endpoint, headers=headers_req, json=payload, timeout=timeout)

    use_jm = json_mode
    last_err = ""
    for attempt in range(2):
        try:
            r = send_once(use_jm)
            if r.status_code in (400, 422) and use_jm and any(
                k in r.text.lower() for k in ("response_format", "json_object", "unsupported")
            ):
                use_jm = False
                r = send_once(False)
            if r.status_code in (429, 502, 503, 504) and attempt == 0:
                time.sleep(2)
                continue
            if r.status_code != 200:
                return None, None, format_http_error(r.status_code, r.text)
            res_json = r.json()
            choice0 = res_json["choices"][0]
            content = choice0["message"]["content"]
            finish_reason = choice0.get("finish_reason") or ""
            usage = res_json.get("usage") or {}
            return content, {
                "prompt_tokens": int(usage.get("prompt_tokens", 0)),
                "completion_tokens": int(usage.get("completion_tokens", 0)),
                "total_tokens": int(usage.get("total_tokens", 0)),
                "finish_reason": finish_reason,
            }, None
        except (requests.Timeout, requests.ConnectionError) as e:
            last_err = f"网络连接超时或中断: {e}"
            if attempt == 0:
                time.sleep(2)
                continue
        except Exception as e:
            return None, None, str(e)
    return None, None, last_err


def post_llm_with_tools(api_base: str, api_key: str, model: str, messages: list,
                        tools: list, tool_choice="auto", temperature: float = 0.25, timeout: int = 100):
    """发送带 OpenAI Function Calling tools 的请求；若接口不支持 tools，返回 tools_unsupported=True。"""
    endpoint = build_chat_endpoint(api_base)
    headers_req = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice

    last_err = ""
    for attempt in range(2):
        try:
            r = requests.post(endpoint, headers=headers_req, json=payload, timeout=timeout)
            if r.status_code in (400, 422):
                low = r.text.lower()
                if tools and any(k in low for k in ("tool", "function_call", "functions", "tool_choice", "unsupported")):
                    return None, None, None, True
                return None, None, format_http_error(r.status_code, r.text), False
            if r.status_code in (429, 502, 503, 504) and attempt == 0:
                time.sleep(2)
                continue
            if r.status_code != 200:
                return None, None, format_http_error(r.status_code, r.text), False
            res_json = r.json()
            choice0 = res_json["choices"][0]
            msg = choice0["message"]
            finish_reason = choice0.get("finish_reason") or ""
            usage = res_json.get("usage") or {}
            return msg, {
                "prompt_tokens": int(usage.get("prompt_tokens", 0)),
                "completion_tokens": int(usage.get("completion_tokens", 0)),
                "total_tokens": int(usage.get("total_tokens", 0)),
                "finish_reason": finish_reason,
            }, None, False
        except (requests.Timeout, requests.ConnectionError) as e:
            last_err = f"网络连接超时或中断: {e}"
            if attempt == 0:
                time.sleep(2)
                continue
        except Exception as e:
            return None, None, str(e), False
    return None, None, last_err, False


# ==================== 持久化 Playwright 浏览器工作线程（支持交互式 Agent 工具） ====================
class BrowserWorker:
    """在独立单线程中持有 Playwright 持久化上下文，支持纯净原生登录（零调试模式）与断连自动恢复。"""

    def __init__(self, profile_dir: str):
        self.profile_dir = profile_dir
        self.channel_file = os.path.join(profile_dir, "channel.txt")
        self.tasks = queue.Queue()
        self.thread = None
        self.lock = threading.Lock()
        self._pw = None
        self._ctx = None
        self._page = None
        self._browser_channel = ""
        self._native_proc = None
        self._native_channel = ""

    def _read_saved_channel(self) -> str:
        try:
            if os.path.isfile(self.channel_file):
                ch = open(self.channel_file, "r", encoding="utf-8").read().strip()
                if ch in ("chrome", "msedge"):
                    return ch
        except Exception:
            pass
        return ""

    def _save_channel(self, ch: str):
        if ch not in ("chrome", "msedge"):
            return
        try:
            os.makedirs(self.profile_dir, exist_ok=True)
            with open(self.channel_file, "w", encoding="utf-8") as f:
                f.write(ch)
        except Exception:
            pass

    def _is_native_login_alive(self) -> bool:
        if self._native_proc is None:
            return False
        if self._native_proc.poll() is None:
            return True
        self._native_proc = None
        return False

    def _stop_native_login(self):
        if self._native_proc is not None:
            try:
                if self._native_proc.poll() is None:
                    self._native_proc.terminate()
                    try:
                        self._native_proc.wait(timeout=4)
                    except Exception:
                        self._native_proc.kill()
            except Exception:
                pass
            self._native_proc = None
            time.sleep(0.5)

    def _cleanup_stale_locks(self):
        if self._is_native_login_alive():
            return
        for name in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
            p = os.path.join(self.profile_dir, name)
            try:
                if os.path.lexists(p):
                    os.remove(p)
            except Exception:
                pass

    def _ensure_thread(self):
        with self.lock:
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._loop, daemon=True)
                self.thread.start()

    def run(self, action: str, payload: dict, timeout: float = 60.0):
        # native_login / close / status 即使未装 playwright 也可工作
        if action not in ("native_login", "close", "status") and not PLAYWRIGHT_AVAILABLE:
            return {
                "ok": False,
                "status": "no_playwright",
                "error": "尚未安装 playwright。请双击运行 install_browser_crawler.bat 安装后再使用真实浏览器工具。",
            }
        self._ensure_thread()
        res_q = queue.Queue(maxsize=1)
        self.tasks.put((action, payload or {}, res_q))
        try:
            return res_q.get(timeout=timeout)
        except queue.Empty:
            return {"ok": False, "status": "timeout", "error": "浏览器操作超时，请检查弹出窗口是否被关闭或卡住。"}

    def _launch_native_login(self, url: str) -> dict:
        """用本机原生 Chrome/Edge 直接打开 browser_profile 登录：零调试模式、零 Playwright 特征。"""
        # 先释放 Playwright 对同一 profile 目录的占用
        self._close()
        os.makedirs(self.profile_dir, exist_ok=True)
        cands = find_system_browser_candidates()
        saved_ch = self._read_saved_channel()
        if saved_ch:
            cands.sort(key=lambda x: 0 if x[0] == saved_ch else 1)

        if not cands:
            return {
                "ok": False,
                "fallback_playwright": True,
                "error": "本机未找到 Chrome 或 Edge 可执行文件，无法使用纯净原生登录。",
            }

        ch, exe = cands[0]
        self._save_channel(ch)
        cmd = [
            exe,
            f"--user-data-dir={self.profile_dir}",
            "--no-first-run",
            "--no-default-browser-check",
            url,
        ]
        try:
            proc = subprocess.Popen(cmd)
            if not self._is_native_login_alive():
                self._native_proc = proc
                self._native_channel = ch
            return {
                "ok": True,
                "mode": "native",
                "url": url,
                "channel": ch,
                "message": (
                    f"已用纯净原生 {ch.upper()} 打开登录页（零调试模式，不会触发“请关闭调试模式”提示）。"
                    "请在该窗口完成登录，登录成功后【关闭该浏览器窗口】即可自动保存 Cookie，再回来点击爬取。"
                ),
            }
        except Exception as e:
            return {"ok": False, "error": f"启动原生 {ch} 失败: {e}"}

    def _ensure_context(self):
        if self._is_native_login_alive():
            raise RuntimeError(
                "检测到你刚才打开的「纯净登录浏览器窗口」还未关闭，正在占用 Cookie 目录。"
                "请先关闭该登录窗口（或点界面上的「🛑 关闭登录窗口」保存登录态），再开始爬取！"
            )
        if self._ctx is not None:
            try:
                _ = self._ctx.pages
                return
            except Exception:
                self._close()

        os.makedirs(self.profile_dir, exist_ok=True)
        self._cleanup_stale_locks()
        if self._pw is None:
            self._pw = sync_playwright().start()

        saved_ch = self._read_saved_channel()
        channel_order = [saved_ch] if saved_ch else []
        for ch in ("chrome", "msedge", None):
            if ch not in channel_order:
                channel_order.append(ch)

        last_err = None
        for ch in channel_order:
            try:
                kwargs = {
                    "user_data_dir": self.profile_dir,
                    "headless": False,
                    "no_viewport": True,
                    "ignore_default_args": ["--enable-automation", "--enable-blink-features=IdleDetection"],
                    "args": [
                        "--disable-blink-features=AutomationControlled",
                        "--no-first-run",
                        "--no-default-browser-check",
                        "--disable-infobars",
                        "--window-size=1280,860",
                    ],
                }
                if ch:
                    kwargs["channel"] = ch
                self._ctx = self._pw.chromium.launch_persistent_context(**kwargs)
                try:
                    self._ctx.add_init_script(STEALTH_INIT_SCRIPT)
                except Exception:
                    pass
                try:
                    def _neutralize_devtool_script(route):
                        route.fulfill(
                            status=200,
                            content_type="application/javascript",
                            body="window.DisableDevtool=function(){};",
                        )
                    self._ctx.route("**/*disable-devtool*", _neutralize_devtool_script)
                    self._ctx.route("**/*devtools-detector*", _neutralize_devtool_script)
                except Exception:
                    pass
                self._browser_channel = ch or "chromium"
                if ch:
                    self._save_channel(ch)
                break
            except Exception as e:
                last_err = e
        if self._ctx is None:
            raise RuntimeError(f"无法启动浏览器 (Chrome/Edge/Chromium): {last_err}")
        self._page = self._ctx.pages[0] if self._ctx.pages else self._ctx.new_page()

    def _get_page(self):
        self._ensure_context()
        need_new = False
        if self._page is None:
            need_new = True
        else:
            try:
                if self._page.is_closed():
                    need_new = True
                else:
                    # 轻量存活探测，防止窗口已被手动关掉导致后续 goto 抛 Target closed
                    self._page.evaluate("1")
            except Exception:
                need_new = True

        if need_new:
            try:
                alive_pages = [p for p in self._ctx.pages if not p.is_closed()]
                self._page = alive_pages[0] if alive_pages else self._ctx.new_page()
                self._page.evaluate("1")
            except Exception:
                # 整个上下文/浏览器都已关闭 -> 完整重建一次
                self._close()
                self._ensure_context()
        return self._page

    def _close(self):
        try:
            if self._ctx is not None:
                self._ctx.close()
        except Exception:
            pass
        try:
            if self._pw is not None:
                self._pw.stop()
        except Exception:
            pass
        self._ctx = None
        self._page = None
        self._pw = None

    def _is_closed_error(self, err: Exception) -> bool:
        s = str(err).lower()
        return any(k in s for k in (
            "has been closed", "targetclosed", "target closed",
            "browser closed", "context closed", "connection closed",
            "page crashed", "target page",
        ))

    def _detect_page_status(self, cur_url: str, compact_text: str, site_label: str = "", page=None, title: str = ""):
        """多维度检测：1) 人机验证/滑块/iframe -> 2) 登录墙/弹窗 -> 3) 真实额度耗尽提示。"""
        prefix = f"{site_label} " if site_label else ""
        url_low = (cur_url or "").lower()
        text_low = (compact_text or "").lower()
        title_low = (title or "").lower()

        # 0. 反调试拦截页检测（若页面仍被重写为“请关闭浏览器的调试窗口再访问页面！”则明确报错）
        anti_debug_kws = ("请关闭浏览器的调试窗口", "关闭调试模式", "调试窗口再访问", "请关闭开发者工具")
        hit_ad = next((k for k in anti_debug_kws if k in compact_text), None)
        if hit_ad and len(compact_text) < 600:
            return "anti_debug", f"{prefix}触发页面反调试拦截（{hit_ad}）"

        # 1A. URL 与页面标题命中验证特征（不受页面字数限制）
        hit_url_cap = next((k for k in CAPTCHA_URL_KEYWORDS if k in url_low), None)
        if hit_url_cap:
            return "captcha", f"{prefix}检测到验证页URL（{hit_url_cap}）"

        title_cap_kws = ("安全验证", "人机验证", "滑动验证", "访问验证", "请稍候", "验证", "captcha", "verify", "challenge")
        hit_title_cap = next((k for k in title_cap_kws if k in title_low), None)
        if hit_title_cap:
            return "captcha", f"{prefix}页面标题含验证提示（{title}）"

        # 1B. 检测子 iframe（极验/腾讯防水墙/阿里云滑块/易盾等通常渲染在 cross-origin iframe 内）
        if page is not None:
            try:
                for fr in page.frames:
                    if fr == page.main_frame:
                        continue
                    f_url = (fr.url or "").lower()
                    f_name = (fr.name or "").lower()
                    hit_fr = next((k for k in CAPTCHA_FRAME_KEYWORDS if k in f_url or k in f_name), None)
                    if hit_fr:
                        return "captcha", f"{prefix}检测到验证iframe（{hit_fr}: {f_url[:60]}）"
                    try:
                        fr_txt = (fr.inner_text("body", timeout=500) or "")
                        hit_fr_txt = next((k for k in CAPTCHA_KEYWORDS if k.lower() in fr_txt.lower()), None)
                        if hit_fr_txt:
                            return "captcha", f"{prefix}验证iframe含提示（{hit_fr_txt}）"
                    except Exception:
                        pass
            except Exception:
                pass

            # 1C. 检测可见的滑块/验证码弹窗 DOM
            for sel in CAPTCHA_VISIBLE_SELECTORS:
                try:
                    loc = page.locator(sel).first
                    if loc.count() > 0 and loc.is_visible():
                        return "captcha", f"{prefix}检测到可见验证组件（{sel}）"
                except Exception:
                    continue

        # 1D. 正文关键词检测：强验证短语不受 2500 字死阈值限制；弱关键词放宽至 < 8000 字
        strong_cap_kws = (
            "请完成安全验证", "滑动验证", "人机验证", "拖动滑块", "按住左边滑块",
            "向右滑动", "请完成拼图", "依次点击", "点击图中", "行为验证",
            "环境异常", "验证身份", "访问过于频繁", "异常访问", "请先验证",
            "are you a robot", "please verify",
        )
        hit_strong_cap = next((k for k in strong_cap_kws if k.lower() in text_low), None)
        if hit_strong_cap:
            return "captcha", f"{prefix}页面含验证提示（{hit_strong_cap}）"

        hit_weak_cap = next((k for k in CAPTCHA_KEYWORDS if k.lower() in text_low), None)
        if hit_weak_cap and len(compact_text) < 8000:
            return "captcha", f"{prefix}需要人工完成人机验证（{hit_weak_cap}）"

        # 2. 登录墙与登录弹窗检测（不再受 1200 字死限制）
        if any(k in url_low for k in ("login", "passport", "signin", "sso")):
            return "need_login", f"{prefix}检测到登录页URL（{cur_url[:60]}）"

        if page is not None:
            for sel in LOGIN_MODAL_SELECTORS:
                try:
                    loc = page.locator(sel).first
                    if loc.count() > 0 and loc.is_visible():
                        return "need_login", f"{prefix}检测到可见登录弹窗（{sel}）"
                except Exception:
                    continue

        strong_login_kws = ("请登录后查看", "登录后查看更多", "登录后查看全部", "请先登录", "微信扫码登录", "扫码登录")
        hit_login = next((k for k in strong_login_kws if k in compact_text), None)
        if hit_login and len(compact_text) < 6000:
            return "need_login", f"{prefix}需要人工登录账号（{hit_login}）"

        # 3. 真实额度耗尽提示（仅在明确达到查询/查看上限时触发，不再因导航栏“开通VIP”误判）
        hit_quota = next((k for k in QUOTA_KEYWORDS if k in compact_text), None)
        if hit_quota:
            return "quota_exceeded", f"{prefix}触发额度限制（{hit_quota}）"

        return "ok", ""

    def _build_page_snapshot(self, page, site_label: str = "", company: str = "", logs: list = None):
        logs = logs if logs is not None else []
        cur_url = page.url or ""
        try:
            title = (page.title() or "").strip()
        except Exception:
            title = ""
        try:
            body_text = page.inner_text("body") if page.locator("body").count() > 0 else ""
        except Exception:
            body_text = ""
        compact_text = re.sub(r"\s+", " ", body_text).strip()
        status, status_err = self._detect_page_status(cur_url, compact_text, site_label, page=page, title=title)

        try:
            raw_page_html = page.content()
        except Exception:
            raw_page_html = ""
        emails = extract_emails_from_html(raw_page_html, compact_text, page_url=cur_url)
        phones = extract_phones_from_text(compact_text)
        biz_fields = extract_biz_fields_from_text(compact_text)

        # 提取交互元素（链接、输入框、按钮），方便 LLM 下一步操作
        links = []
        inputs = []
        buttons = []
        try:
            raw_links = page.eval_on_selector_all(
                "a[href]",
                """els => els.slice(0, 120).map(e => ({
                    text: (e.innerText || e.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').trim().slice(0, 50),
                    href: e.href || ''
                })).filter(x => x.text && x.href.startsWith('http'))""",
            )
            priority_kw = ("联系", "关于", "contact", "about", "邮箱", "mail", "官网", "产品", "公司", "企业", "更多")
            scored = []
            seen_href = set()
            for item in raw_links:
                href = item.get("href", "")
                if href in seen_href:
                    continue
                seen_href.add(href)
                t_low = item["text"].lower()
                score = 2 if any(k in t_low or k in href.lower() for k in priority_kw) else 1
                scored.append((score, item))
            scored.sort(key=lambda x: -x[0])
            links = [it for _, it in scored[:22]]
        except Exception:
            pass

        try:
            inputs = page.eval_on_selector_all(
                "input:not([type='hidden']):not([type='checkbox']):not([type='radio'])",
                """els => els.slice(0, 20).filter(e => e.offsetParent !== null).slice(0, 10).map(e => ({
                    name: e.getAttribute('name') || '',
                    id: e.id || '',
                    type: e.getAttribute('type') || 'text',
                    placeholder: (e.getAttribute('placeholder') || '').slice(0, 40),
                    selector: e.id ? ('#' + e.id) : (e.getAttribute('name') ? `input[name="${e.getAttribute('name')}"]` : '')
                }))""",
            )
        except Exception:
            pass

        try:
            buttons = page.eval_on_selector_all(
                "button, input[type='submit'], [role='button']",
                """els => els.slice(0, 30).filter(e => e.offsetParent !== null).map(e => (
                    (e.innerText || e.value || e.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').trim().slice(0, 30)
                )).filter(Boolean).slice(0, 12)""",
            )
        except Exception:
            pass

        snap = {
            "ok": status == "ok",
            "status": status,
            "error": status_err,
            "url": cur_url,
            "title": title,
            "emails": emails[:8],
            "phones": phones[:5],
            "biz_fields": biz_fields,
            "links": links,
            "inputs": inputs,
            "buttons": buttons,
            "text_excerpt": compact_text[:1800],
            "text_length": len(compact_text),
            "logs": logs,
        }
        if company:
            snap["company"] = company
        return snap

    def _loop(self):
        while True:
            action, payload, res_q = self.tasks.get()
            try:
                if action == "status":
                    is_open = False
                    cur_url = ""
                    native_open = self._is_native_login_alive()
                    if self._ctx is not None:
                        try:
                            pages = self._ctx.pages
                            is_open = True
                            if self._page and not self._page.is_closed():
                                cur_url = self._page.url
                            elif pages:
                                cur_url = pages[0].url
                        except Exception:
                            self._close()
                    cands = find_system_browser_candidates()
                    res_q.put({
                        "ok": True,
                        "playwright": PLAYWRIGHT_AVAILABLE,
                        "browser_open": is_open,
                        "native_login_open": native_open,
                        "native_browser": cands[0][0] if cands else "",
                        "saved_channel": self._read_saved_channel(),
                        "current_url": cur_url,
                        "channel": self._browser_channel or self._native_channel,
                        "profile_dir": self.profile_dir,
                    })
                elif action == "native_login":
                    url = payload.get("url") or "https://www.qcc.com/"
                    res = self._launch_native_login(url)
                    if not res.get("ok") and res.get("fallback_playwright") and PLAYWRIGHT_AVAILABLE:
                        # 本机没有 Chrome/Edge 时回退到加固版 Playwright
                        res = self._run_with_recovery(lambda: self._do_pw_login(url))
                    res_q.put(res)
                elif action == "login":
                    url = payload.get("url") or "https://www.qcc.com/"
                    res_q.put(self._run_with_recovery(lambda: self._do_pw_login(url)))
                elif action == "close":
                    self._close()
                    self._stop_native_login()
                    res_q.put({"ok": True})
                elif action == "crawl_site":
                    res_q.put(self._run_with_recovery(lambda: self._do_crawl_site(payload)))
                elif action == "open_url":
                    res_q.put(self._run_with_recovery(lambda: self._do_open_url(payload)))
                elif action == "get_state":
                    res_q.put(self._run_with_recovery(lambda: self._build_page_snapshot(self._get_page(), logs=[f"[{now_ts()}] [浏览器] 读取当前页面状态与联系信息"])))
                elif action == "click":
                    res_q.put(self._run_with_recovery(lambda: self._do_click(payload)))
                elif action == "fill_and_submit":
                    res_q.put(self._run_with_recovery(lambda: self._do_fill_and_submit(payload)))
                elif action == "scroll":
                    res_q.put(self._run_with_recovery(lambda: self._do_scroll(payload)))
                else:
                    res_q.put({"ok": False, "status": "error", "error": f"未知浏览器动作: {action}"})
            except Exception as e:
                res_q.put({"ok": False, "status": "error", "error": str(e)})

    def _run_with_recovery(self, fn):
        """如果旧浏览器窗口被手动关闭导致 Target closed，自动清理并重建浏览器重试一次。"""
        try:
            return fn()
        except Exception as e:
            if self._is_closed_error(e) and not self._is_native_login_alive():
                self._close()
                time.sleep(0.4)
                return fn()
            raise

    def _do_pw_login(self, url: str) -> dict:
        page = self._get_page()
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        return {
            "ok": True,
            "mode": "playwright",
            "url": url,
            "channel": self._browser_channel,
            "message": f"已在加固版 Playwright ({self._browser_channel}) 打开登录页，请手动登录。",
        }

    def _do_open_url(self, payload: dict):
        url = (payload.get("url") or "").strip()
        wait_ms = max(500, min(int(payload.get("wait_ms") or 2000), 6000))
        safe, reason = is_safe_public_url(url)
        if not safe:
            return {"ok": False, "status": "error", "error": f"拦截不安全 URL: {reason}", "logs": []}
        logs = [f"[{now_ts()}] [浏览器] 打开网页 -> {url}"]
        page = self._get_page()
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(wait_ms)
        # 若页面刚打开仍是空白骨架或正在跳转验证，再多等 1.5s 确保弹窗/iframe 加载完成
        try:
            if len((page.inner_text("body") or "").strip()) < 80:
                page.wait_for_timeout(1500)
        except Exception:
            page.wait_for_timeout(1200)
        snap = self._build_page_snapshot(page, logs=logs)
        if not snap.get("ok"):
            logs.append(f"[{now_ts()}] [{snap.get('status')}] {snap.get('error')}")
        logs.append(f"[{now_ts()}] [读取] {snap['title'] or snap['url']} | 邮箱 {len(snap['emails'])} 个 | 电话 {len(snap['phones'])} 个")
        return snap

    def _do_click(self, payload: dict):
        text = (payload.get("text") or "").strip()
        selector = (payload.get("selector") or "").strip()
        if not text and not selector:
            return {"ok": False, "status": "error", "error": "请提供要点击的 text 或 selector", "logs": []}
        logs = [f"[{now_ts()}] [浏览器] 点击元素: {selector or text}"]
        page = self._get_page()
        clicked = False
        before_url = page.url

        if selector:
            try:
                loc = page.locator(selector).first
                loc.scroll_into_view_if_needed(timeout=4000)
                loc.click(timeout=8000)
                clicked = True
            except Exception as e:
                logs.append(f"[{now_ts()}] [警告] CSS 点击失败，尝试按文本兜底: {str(e)[:60]}")

        if not clicked and text:
            for strategy in (
                lambda: page.get_by_role("link", name=text).first,
                lambda: page.get_by_role("button", name=text).first,
                lambda: page.get_by_text(text, exact=False).first,
            ):
                try:
                    loc = strategy()
                    if loc.count() > 0:
                        loc.scroll_into_view_if_needed(timeout=4000)
                        loc.click(timeout=8000)
                        clicked = True
                        break
                except Exception:
                    continue

        if not clicked:
            return {"ok": False, "status": "error", "error": f"未找到可点击的元素: {selector or text}", "logs": logs}

        page.wait_for_timeout(1800)
        try:
            page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        # 如果点击打开了新标签页，自动切到最新标签页
        try:
            if self._ctx and self._ctx.pages:
                newest = self._ctx.pages[-1]
                if newest != self._page and not newest.is_closed():
                    self._page = newest
                    self._page.wait_for_timeout(1200)
                    page = self._page
        except Exception:
            pass

        logs.append(f"[{now_ts()}] [跳转] {before_url} -> {page.url}")
        return self._build_page_snapshot(page, logs=logs)

    def _do_fill_and_submit(self, payload: dict):
        value = str(payload.get("value") if payload.get("value") is not None else payload.get("text") or "").strip()
        selector = (payload.get("selector") or "").strip()
        placeholder = (payload.get("placeholder") or "").strip()
        submit = bool(payload.get("submit", True))
        if not value:
            return {"ok": False, "status": "error", "error": "请提供要填入的文本 value", "logs": []}

        logs = [f"[{now_ts()}] [浏览器] 填入输入框({selector or placeholder or '默认搜索框'}): {value}"]
        page = self._get_page()
        loc = None
        if selector:
            try:
                cand = page.locator(selector).first
                if cand.count() > 0:
                    loc = cand
            except Exception:
                pass
        if loc is None and placeholder:
            try:
                cand = page.get_by_placeholder(placeholder, exact=False).first
                if cand.count() > 0:
                    loc = cand
            except Exception:
                pass
        if loc is None:
            for sel in ("input[type='search']", "#keyword", "input[name='keyword']", "input[name='q']", "input[name='key']", "input[type='text']"):
                try:
                    cand = page.locator(sel).first
                    if cand.count() > 0 and cand.is_visible():
                        loc = cand
                        break
                except Exception:
                    continue

        if loc is None:
            return {"ok": False, "status": "error", "error": "未找到可填写的输入框", "logs": logs}

        loc.fill(value, timeout=8000)
        if submit:
            loc.press("Enter")
            page.wait_for_timeout(2400)
            try:
                page.wait_for_load_state("domcontentloaded", timeout=5000)
            except Exception:
                pass
        else:
            page.wait_for_timeout(500)
        return self._build_page_snapshot(page, logs=logs)

    def _do_scroll(self, payload: dict):
        direction = (payload.get("direction") or "down").strip().lower()
        pixels = max(200, min(int(payload.get("pixels") or 900), 4000))
        logs = [f"[{now_ts()}] [浏览器] 滚动页面: {direction}"]
        page = self._get_page()
        if direction == "bottom":
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        elif direction == "top":
            page.evaluate("window.scrollTo(0, 0)")
        elif direction == "up":
            page.evaluate(f"window.scrollBy(0, -{pixels})")
        else:
            page.evaluate(f"window.scrollBy(0, {pixels})")
        page.wait_for_timeout(1000)
        return self._build_page_snapshot(page, logs=logs)

    def _do_crawl_site(self, payload: dict):
        site_id = payload.get("siteId", "qcc")
        company = (payload.get("company") or "").strip()
        custom_url_tpl = (payload.get("customUrlTpl") or "").strip()
        custom_rules = payload.get("customRules") or []
        logs = []

        def add_log(level, msg):
            logs.append(f"[{now_ts()}] [{level}] {msg}")

        preset = SITE_PRESETS.get(site_id)
        site_name = preset["name"] if preset else "自定义站点"
        if site_id == "custom":
            if not custom_url_tpl:
                return {"ok": False, "status": "error", "error": "自定义站点未填写 URL 模板", "logs": logs}
            target_url = custom_url_tpl.replace("{company}", urllib.parse.quote(company))
            safe, reason = is_safe_public_url(target_url)
            if not safe:
                return {"ok": False, "status": "error", "error": f"自定义 URL 无效: {reason}", "logs": logs}
        else:
            target_url = preset["search"].replace("{q}", urllib.parse.quote(company))

        add_log("浏览器", f"[{site_name}] 导航 -> {target_url}")
        page = self._get_page()
        page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2500)

        # 如果是国家企业信用信息公示系统首页，尝试自动填入搜索框并回车（不破解验证码）
        if site_id == "gsxt":
            for sel in ("#keyword", "input[name='keyword']", "input[type='text']"):
                try:
                    loc = page.locator(sel).first
                    if loc.count() > 0 and loc.is_visible():
                        loc.fill(company)
                        loc.press("Enter")
                        page.wait_for_timeout(2500)
                        add_log("交互", f"[{site_name}] 已填入企业名并提交查询")
                        break
                except Exception:
                    continue

        try:
            if len((page.inner_text("body") or "").strip()) < 80:
                page.wait_for_timeout(1800)
        except Exception:
            page.wait_for_timeout(1200)
        cur_url = page.url
        try:
            page_title = (page.title() or "").strip()
        except Exception:
            page_title = ""
        body_text = page.inner_text("body") if page.locator("body").count() > 0 else ""
        compact_text = re.sub(r"\s+", " ", body_text).strip()
        add_log("读取", f"当前页: {cur_url}（标题: {page_title[:30] or '无'}，文本 {len(compact_text)} 字，frames={len(page.frames)}）")

        status, status_err = self._detect_page_status(cur_url, compact_text, f"[{site_name}]", page=page, title=page_title)
        if status == "quota_exceeded":
            add_log("额度提示", status_err)
            return {"ok": False, "status": "quota_exceeded", "error": status_err, "site_name": site_name, "logs": logs}
        if status == "captcha":
            add_log("人机验证", f"{status_err}，请手动完成验证")
            return {"ok": False, "status": "captcha", "error": status_err, "site_name": site_name, "logs": logs}
        if status == "anti_debug":
            add_log("反调试拦截", status_err)
            return {"ok": False, "status": "anti_debug", "error": status_err, "site_name": site_name, "logs": logs}
        if status == "need_login":
            add_log("未登录", f"{status_err}")
            return {"ok": False, "status": "need_login", "error": status_err, "site_name": site_name, "logs": logs}

        try:
            raw_page_html = page.content()
        except Exception:
            raw_page_html = ""
        emails = extract_emails_from_html(raw_page_html, compact_text, page_url=cur_url)
        phones = extract_phones_from_text(compact_text)
        biz_fields = extract_biz_fields_from_text(compact_text)

        site_host = urllib.parse.urlparse(cur_url).netloc.lower()
        found_site = ""
        try:
            links = page.eval_on_selector_all(
                "a[href^='http']",
                "els => els.slice(0, 80).map(e => ({href: e.href, text: (e.innerText||'').trim()}))",
            )
            for item in links:
                href = item.get("href") or ""
                h_low = href.lower()
                if site_host and site_host in h_low:
                    continue
                if any(d in h_low for d in DIRECTORY_DOMAINS):
                    continue
                if any(k in (item.get("text") or "").lower() for k in ("官网", "网站", "http", "www")) or (
                    company and any(t.lower() in h_low for t in extract_company_core_tokens(company))
                ):
                    found_site = href
                    break
        except Exception:
            pass

        if emails:
            add_log("命中邮箱", f"[{site_name}] 提取邮箱: {', '.join(emails[:3])}")
        if phones:
            add_log("命中电话", f"[{site_name}] 提取电话: {', '.join(phones[:2])}")
        if biz_fields:
            add_log("命中工商", f"[{site_name}] 提取字段: {', '.join(biz_fields.keys())}")
        if found_site:
            add_log("锁定官网", f"[{site_name}] 候选官网: {found_site}")

        custom_hits = {}
        core_tokens = extract_company_core_tokens(company)
        for rule in custom_rules:
            field = str(rule.get("field", "")).strip()
            kw = str(rule.get("keywords", "")).strip()
            if not field or not kw:
                continue
            f_low = field.lower()
            if f_low in ("email", "邮箱", "联系邮箱", "官网", "网站", "website", "url", "电话", "联系电话", "phone", "tel", "手机号"):
                continue
            if field in biz_fields:
                custom_hits[field] = biz_fields[field]
                continue
            kw_tokens = [t.strip() for t in re.split(r"[\s,，;；]+", kw) if len(t.strip()) >= 2]
            for tok in kw_tokens:
                pos = compact_text.lower().find(tok.lower())
                if pos != -1:
                    seg = compact_text[max(0, pos - 20):min(len(compact_text), pos + 120)]
                    if not core_tokens or any(ct.lower() in compact_text.lower() for ct in core_tokens):
                        custom_hits[field] = seg
                        break

        return {
            "ok": True,
            "status": "ok",
            "site_name": site_name,
            "source_url": cur_url,
            "emails": emails,
            "phones": phones,
            "website": found_site,
            "biz_fields": biz_fields,
            "custom_hits": custom_hits,
            "text_excerpt": compact_text[:1200],
            "logs": logs,
        }


browser_worker = BrowserWorker(PROFILE_DIR)


# ==================== 静态联网工具（供 Agent 与爬虫共用） ====================
def run_so_search_fallback(query: str, company: str = "", limit: int = 6):
    """当 Bing 静态抓取暂时返回 0 条时，用 360 搜索做轻量回退。"""
    logs = [f"[{now_ts()}] [备用搜索] 360 检索: \"{query}\""]
    core_tokens = extract_company_core_tokens(company) if company else []
    results = []
    emails = []
    phones = []
    try:
        r = requests.get(f"https://www.so.com/s?q={urllib.parse.quote(query)}", headers=HEADERS, timeout=8)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            for li in soup.select("li.res-list"):
                a = li.select_one("h3 a")
                if not a:
                    continue
                title = a.get_text(" ", strip=True)
                href = a.get("data-mdurl") or a.get("href") or ""
                if not href.startswith("http"):
                    continue
                snip_el = li.select_one("p.res-desc") or li.select_one(".res-rich")
                snippet_txt = snip_el.get_text(" ", strip=True) if snip_el else ""
                combined = f"{title} {snippet_txt} {href}"
                if core_tokens and not any(tok.lower() in combined.lower() for tok in core_tokens):
                    continue
                for em in extract_clean_emails(snippet_txt):
                    if em not in emails:
                        emails.append(em)
                for ph in extract_phones_from_text(snippet_txt):
                    if ph not in phones:
                        phones.append(ph)
                results.append({"title": title, "url": href, "snippet": snippet_txt[:220]})
                if len(results) >= limit:
                    break
    except Exception as e:
        logs.append(f"[{now_ts()}] [备用搜索异常] {str(e)[:80]}")
    logs.append(f"[{now_ts()}] [备用结果] 返回 {len(results)} 条，邮箱 {len(emails)} 个")
    return {"ok": True, "status": "ok", "query": query, "results": results, "emails": emails[:6], "phones": phones[:4], "logs": logs}


def run_bing_search_static(query: str, company: str = "", limit: int = 8):
    logs = [f"[{now_ts()}] [Bing搜索] 检索: \"{query}\""]
    core_tokens = extract_company_core_tokens(company) if company else []
    results = []
    emails = []
    phones = []
    skipped = 0
    decoded_cnt = 0

    for domain in ("https://cn.bing.com/search", "https://www.bing.com/search"):
        s_url = f"{domain}?q={urllib.parse.quote(query)}&count=12"
        try:
            r = requests.get(s_url, headers=HEADERS, timeout=9)
            if r.status_code != 200:
                logs.append(f"[{now_ts()}] [Bing响应] {domain} HTTP {r.status_code}")
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            for li in soup.select("li.b_algo"):
                a = li.select_one("h2 a") or li.select_one("a[href]")
                p = li.select_one(".b_caption p") or li.select_one("p")
                cite = li.select_one("cite")
                title = a.get_text(" ", strip=True) if a else ""
                raw_href = a.get("href", "") if a else ""
                href = decode_bing_redirect_url(raw_href)
                if href != raw_href and href.startswith("http"):
                    decoded_cnt += 1
                if ("bing.com/ck/a" in href or not href.startswith("http")) and cite:
                    c_txt = cite.get_text("", strip=True).split(" ")[0].strip()
                    if "." in c_txt and "bing.com" not in c_txt.lower():
                        href = c_txt if c_txt.startswith(("http://", "https://")) else ("https://" + c_txt)

                snippet_txt = p.get_text(" ", strip=True) if p else ""
                combined = f"{title} {snippet_txt} {href}"

                # 严格先校验企业核心词相关性，未命中直接丢弃（绝不提前提取无关摘要里的邮箱/电话，也不再放宽保留无关链接！）
                if core_tokens and not any(tok.lower() in combined.lower() for tok in core_tokens):
                    skipped += 1
                    continue

                if snippet_txt:
                    for em in extract_clean_emails(snippet_txt):
                        if em not in emails:
                            emails.append(em)
                    for ph in extract_phones_from_text(snippet_txt):
                        if ph not in phones:
                            phones.append(ph)

                if not href.startswith("http"):
                    continue
                results.append({"title": title, "url": href, "snippet": snippet_txt[:220]})
                if len(results) >= limit:
                    break
            if results or emails:
                break
        except Exception as e:
            logs.append(f"[{now_ts()}] [Bing异常] {domain}: {str(e)[:80]}")

    if decoded_cnt:
        logs.append(f"[{now_ts()}] [链接还原] 已解码 {decoded_cnt} 条 Bing 跳转链接为真实官网地址")
    if skipped:
        logs.append(f"[{now_ts()}] [过滤] 已丢弃 {skipped} 条不含核心词({', '.join(core_tokens)})的无关结果")

    # 若 Bing 严格过滤后 0 命中，尝试 360 备用搜索（同样严格校验核心词）
    if not results and not emails:
        fb = run_so_search_fallback(query, company=company, limit=limit)
        logs.extend(fb.get("logs") or [])
        results = fb.get("results") or []
        for em in fb.get("emails") or []:
            if em not in emails:
                emails.append(em)
        for ph in fb.get("phones") or []:
            if ph not in phones:
                phones.append(ph)

    logs.append(f"[{now_ts()}] [Bing结果] 有效命中 {len(results)} 条，摘要邮箱 {len(emails)} 个")
    return {
        "ok": True,
        "status": "ok",
        "query": query,
        "results": results,
        "emails": emails[:6],
        "phones": phones[:4],
        "filtered_count": skipped,
        "logs": logs,
    }


def _extract_js_or_meta_redirect(html: str, base_url: str) -> str:
    """识别 Bing ck/a 或官网首页的 JS / meta refresh 跳转。"""
    if not html or len(html) > 12000:
        return ""
    m_meta = re.search(r'<meta[^>]+http-equiv=["\']?refresh["\']?[^>]+url=([^"\'>\s]+)', html, flags=re.IGNORECASE)
    if m_meta:
        return urllib.parse.urljoin(base_url, m_meta.group(1).strip())
    for pat in (
        r'var\s+u\s*=\s*["\'](https?://[^"\']+)["\']',
        r'window\.location(?:\.href)?\s*=\s*["\'](https?://[^"\']+)["\']',
        r'location\.replace\(\s*["\'](https?://[^"\']+)["\']\s*\)',
    ):
        m = re.search(pat, html, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return ""


def run_fetch_url_static(url: str, company: str = ""):
    url = decode_bing_redirect_url(url)
    safe, reason = is_safe_public_url(url)
    if not safe:
        return {"ok": False, "status": "error", "error": f"拦截不安全 URL: {reason}", "logs": []}
    logs = [f"[{now_ts()}] [静态抓取] GET -> {url}"]
    try:
        r = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
        r.encoding = r.apparent_encoding or "utf-8"
        if r.status_code >= 400:
            logs.append(f"[{now_ts()}] [响应] HTTP {r.status_code}")
            return {"ok": False, "status": "error", "error": f"HTTP {r.status_code}", "url": r.url, "logs": logs}

        # 识别 JS / meta 跳转并自动跟进一次
        redir = _extract_js_or_meta_redirect(r.text, r.url)
        if redir and redir != r.url and is_safe_public_url(redir)[0]:
            logs.append(f"[{now_ts()}] [跳转跟进] -> {redir}")
            r = requests.get(redir, headers=HEADERS, timeout=10, allow_redirects=True)
            r.encoding = r.apparent_encoding or "utf-8"

        visible = html_to_visible_text(r.text)
        emails = extract_emails_from_html(r.text, visible, page_url=r.url)
        phones = extract_phones_from_text(visible)
        biz_fields = extract_biz_fields_from_text(visible)
        soup = BeautifulSoup(r.text, "html.parser")
        page_title = (soup.title.get_text(" ", strip=True) if soup.title else "")[:120]
        contact_links = []
        seen = set()
        page_reg_host = get_registrable_host(r.url)
        # 移除宽泛的 "mail"（容易误匹配第三方邮箱广告/登录入口如 v.mail.163.com），且严格限制同域子页
        priority_kws = ("contact", "contactus", "lianxi", "联系我们", "联系方式", "联系", "商务合作", "合作", "about", "aboutus", "guanyu", "关于我们", "关于")
        scored_links = []
        for a in soup.find_all("a", href=True):
            txt = (a.get_text(" ", strip=True) or "").strip()
            href = urllib.parse.urljoin(r.url, a["href"]).split("#")[0]
            if not href.startswith(("http://", "https://")) or href in seen or href == r.url.split("#")[0]:
                continue
            # 严格禁止跨站外跳到其他域名
            if page_reg_host and get_registrable_host(href) != page_reg_host:
                continue
            low_t = txt.lower()
            low_h = href.lower()
            if any(low_h.endswith(ext) for ext in JUNK_EXTENSIONS + (".pdf", ".zip", ".rar", ".doc", ".docx")):
                continue
            if any(k in low_t or k in low_h for k in priority_kws):
                seen.add(href)
                is_contact = 3 if any(k in low_t or k in low_h for k in ("contact", "lianxi", "联系")) else 1
                scored_links.append((-is_contact, {"text": txt[:40], "url": href}))
        scored_links.sort(key=lambda x: x[0])
        contact_links = [it for _, it in scored_links[:6]]

        logs.append(
            f"[{now_ts()}] [响应] HTTP {r.status_code} ({len(visible)}字) | 邮箱 {len(emails)} 个 | 电话 {len(phones)} 个 | 同域联系页 {len(contact_links)} 条"
        )
        return {
            "ok": True,
            "status": "ok",
            "url": r.url,
            "title": page_title,
            "emails": emails[:8],
            "phones": phones[:5],
            "biz_fields": biz_fields,
            "contact_links": contact_links,
            "text_excerpt": visible[:1600],
            "visible_len": len(visible),
            "logs": logs,
        }
    except Exception as e:
        logs.append(f"[{now_ts()}] [失败] {str(e)[:80]}")
        return {"ok": False, "status": "error", "error": str(e)[:120], "logs": logs}


# ==================== Agent 工具注册表（OpenAI Function Calling 标准） ====================
STATIC_TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "search_web_bing",
            "description": "使用 Bing 搜索公开网页（免登录、速度快），适合先查找企业官网、公开邮箱、联系电话或行业名单。若传入 company 会自动按核心词过滤无关结果（如排除政府网站）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词，例如：示例公司A 官网 联系邮箱"},
                    "company": {"type": "string", "description": "可选：目标公司全称，用于核心词相关性过滤"},
                    "limit": {"type": "integer", "description": "返回结果数量上限（1-8，默认6）"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url_static",
            "description": "轻量静态抓取指定公网 URL（不渲染 JS，速度快），自动提取页面中的邮箱、电话、工商字段和「联系我们/关于」子页面链接。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "完整 http(s):// 网页地址"},
                    "company": {"type": "string", "description": "可选：目标公司名称"},
                },
                "required": ["url"],
            },
        },
    },
]

BROWSER_TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "crawl_company_site",
            "description": "使用真实 Playwright 持久化浏览器（复用已保存登录态）查询企业信用/商业平台：aiqicha(爱企查)、qcc(企查查)、tyc(天眼查)、gsxt(国家企业信用信息公示系统) 或 custom。会自动检测每日额度、登录墙、人机验证并提取邮箱/电话/官网/工商字段。",
            "parameters": {
                "type": "object",
                "properties": {
                    "site_id": {
                        "type": "string",
                        "enum": ["aiqicha", "qcc", "tyc", "gsxt", "custom"],
                        "description": "目标平台 ID",
                    },
                    "company": {"type": "string", "description": "目标公司全称"},
                    "custom_url_tpl": {"type": "string", "description": "仅 site_id=custom 时使用，包含 {company} 占位符"},
                },
                "required": ["site_id", "company"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_open_url",
            "description": "在真实 Playwright Chrome/Edge 浏览器窗口中打开指定公网 URL（支持 JS 渲染与复用登录 Cookie），返回页面标题、可见文本摘要、提取到的邮箱/电话及可点击链接和输入框列表。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "完整 http(s):// 网址"},
                    "wait_ms": {"type": "integer", "description": "打开后等待毫秒数（500-5000，默认2000）"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_click",
            "description": "在当前打开的 Playwright 浏览器页面中点击链接或按钮（例如点击「联系我们」「Contact Us」「企业年报」或搜索结果），并返回跳转后的最新页面快照和提取到的邮箱/电话。",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "要点击的链接或按钮可见文字，如：联系我们"},
                    "selector": {"type": "string", "description": "可选：CSS 选择器，优先使用"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_fill_and_submit",
            "description": "在当前打开的 Playwright 页面中填写输入框（如站内搜索框）并可选按回车提交，返回最新页面快照。",
            "parameters": {
                "type": "object",
                "properties": {
                    "value": {"type": "string", "description": "要填入的文本"},
                    "selector": {"type": "string", "description": "可选：输入框 CSS 选择器"},
                    "placeholder": {"type": "string", "description": "可选：输入框 placeholder 关键词"},
                    "submit": {"type": "boolean", "description": "是否按回车提交（默认 true）"},
                },
                "required": ["value"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_scroll",
            "description": "滚动当前 Playwright 浏览器页面（down/up/bottom/top），用于触发页脚联系邮箱或懒加载内容，并返回最新页面快照。",
            "parameters": {
                "type": "object",
                "properties": {
                    "direction": {"type": "string", "enum": ["down", "up", "bottom", "top"]},
                    "pixels": {"type": "integer", "description": "滚动像素数（默认900）"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_get_state",
            "description": "不跳转页面，重新读取当前已打开 Playwright 浏览器页面的标题、可见文本、链接、邮箱、电话和工商字段（适合用户刚手动登录或点完验证后重新抓取）。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
]


def get_enabled_tool_specs(enable_tools: bool, enable_web: bool, enable_browser: bool) -> list:
    if not enable_tools:
        return []
    specs = []
    if enable_web:
        specs.extend(STATIC_TOOL_SPECS)
    if enable_browser and PLAYWRIGHT_AVAILABLE:
        specs.extend(BROWSER_TOOL_SPECS)
    return specs


def compact_tool_result_for_llm(result: dict, max_chars: int = 2000) -> str:
    """精简当前步工具返回（减少无关菜单链接/表单噪声，控制每步 Token 增长）。"""
    slim = {k: v for k, v in result.items() if k != "logs"}
    if isinstance(slim.get("text_excerpt"), str) and len(slim["text_excerpt"]) > 900:
        slim["text_excerpt"] = slim["text_excerpt"][:900]
    if isinstance(slim.get("links"), list) and len(slim["links"]) > 12:
        slim["links"] = slim["links"][:12]
    if isinstance(slim.get("inputs"), list) and len(slim["inputs"]) > 6:
        slim["inputs"] = slim["inputs"][:6]
    s = json.dumps(slim, ensure_ascii=False)
    if len(s) <= max_chars:
        return s
    if isinstance(slim.get("text_excerpt"), str):
        slim["text_excerpt"] = slim["text_excerpt"][:450]
    if isinstance(slim.get("links"), list):
        slim["links"] = slim["links"][:6]
    slim.pop("buttons", None)
    s = json.dumps(slim, ensure_ascii=False)
    return s[:max_chars] + "...(已截断)"


def compress_tool_message_content(raw_str: str) -> str:
    """把历史轮次（非最新一步）的 tool 消息压缩为关键结果摘要，避免 Token 滚雪球。"""
    try:
        obj = json.loads(raw_str)
        if not isinstance(obj, dict):
            return raw_str[:320]
    except Exception:
        return raw_str[:320]
    keep = {}
    for k in ("ok", "status", "error", "site_name", "url", "source_url", "title", "emails", "phones", "website", "biz_fields", "custom_hits", "query"):
        if k in obj and obj[k] not in ("", [], {}, None):
            keep[k] = obj[k]
    if isinstance(obj.get("results"), list):
        keep["results"] = [
            {"title": str(x.get("title", ""))[:50], "url": x.get("url", ""), "snippet": str(x.get("snippet", ""))[:80]}
            for x in obj["results"][:6] if isinstance(x, dict)
        ]
    elif isinstance(obj.get("text_excerpt"), str) and obj["text_excerpt"]:
        keep["excerpt"] = obj["text_excerpt"][:180]
    return json.dumps(keep, ensure_ascii=False)


def prune_old_tool_messages(loop_messages: list, keep_last_n_tool_msgs: int = 2):
    """只保留最近 N 条工具消息的完整快照，更早的步骤剥离过期 links/inputs/buttons/大段正文。"""
    tool_indices = [i for i, m in enumerate(loop_messages) if m.get("role") == "tool"]
    if len(tool_indices) <= keep_last_n_tool_msgs:
        return
    for idx in tool_indices[:-keep_last_n_tool_msgs]:
        c = loop_messages[idx].get("content", "")
        if isinstance(c, str) and len(c) > 420:
            loop_messages[idx]["content"] = compress_tool_message_content(c)


def summarize_tool_result(tool_name: str, result: dict) -> str:
    if not result.get("ok"):
        return f"{result.get('status', 'error')}: {result.get('error', '失败')}"[:160]
    parts = []
    if tool_name == "search_web_bing":
        parts.append(f"命中 {len(result.get('results') or [])} 条结果")
    if result.get("emails"):
        parts.append("邮箱: " + ", ".join(result["emails"][:3]))
    if result.get("phones"):
        parts.append("电话: " + ", ".join(result["phones"][:2]))
    if result.get("website"):
        parts.append("官网: " + str(result["website"])[:60])
    if result.get("title"):
        parts.append(str(result["title"])[:45])
    elif result.get("url") and not parts:
        parts.append(str(result["url"])[:60])
    if result.get("biz_fields"):
        parts.append("工商: " + "/".join(list(result["biz_fields"].keys())[:4]))
    return " | ".join(parts) if parts else "执行完成"


def execute_agent_tool(tool_name: str, args: dict, ctx: dict) -> dict:
    """执行单个 Agent 工具，并同步站点额度计数与人工登录/验证暂停。"""
    args = args if isinstance(args, dict) else {}
    site_quotas = ctx["site_quotas"]
    site_updates = ctx["site_updates"]
    custom_rules = ctx.get("custom_rules") or []
    job = ctx.get("job")

    def mark_site_used(site_id: str, exhausted: bool = False):
        entry = site_updates.setdefault(site_id, {"used_delta": 0, "quota_exceeded": False})
        if exhausted:
            entry["quota_exceeded"] = True
        else:
            entry["used_delta"] += 1
            if site_id in site_quotas:
                site_quotas[site_id]["used"] = int(site_quotas[site_id].get("used", 0)) + 1

    def invoke_once():
        if tool_name == "search_web_bing":
            q = str(args.get("query") or "").strip()
            if not q:
                return {"ok": False, "status": "error", "error": "缺少 query 参数", "logs": []}
            limit = max(1, min(int(args.get("limit") or 6), 8))
            return run_bing_search_static(q, str(args.get("company") or ""), limit=limit)

        if tool_name == "fetch_url_static":
            u = str(args.get("url") or "").strip()
            return run_fetch_url_static(u, str(args.get("company") or ""))

        if tool_name == "crawl_company_site":
            site_id = str(args.get("site_id") or "").strip().lower()
            company = str(args.get("company") or "").strip()
            if site_id not in ("aiqicha", "qcc", "tyc", "gsxt", "custom"):
                return {"ok": False, "status": "error", "error": f"不支持的 site_id: {site_id}", "logs": []}
            if not company:
                return {"ok": False, "status": "error", "error": "缺少 company 参数", "logs": []}
            q_info = site_quotas.get(site_id)
            if q_info:
                limit = int(q_info.get("quota") or 999)
                used = int(q_info.get("used") or 0)
                if used >= limit:
                    sname = (SITE_PRESETS.get(site_id) or {}).get("name", site_id)
                    return {
                        "ok": False,
                        "status": "quota_exceeded",
                        "error": f"{sname} 今日免费额度已达上限（{used}/{limit}），请改用其他站点或 Bing 搜索。",
                        "logs": [f"[{now_ts()}] [额度上限] [{sname}] 已达 {used}/{limit}，通知 Agent 切换站点"],
                    }
            custom_tpl = str(args.get("custom_url_tpl") or (q_info or {}).get("customUrl") or "").strip()
            res = browser_worker.run(
                "crawl_site",
                {"siteId": site_id, "company": company, "customUrlTpl": custom_tpl, "customRules": custom_rules},
                timeout=65,
            )
            if res.get("ok"):
                mark_site_used(site_id, exhausted=False)
            elif res.get("status") == "quota_exceeded":
                mark_site_used(site_id, exhausted=True)
            return res

        if tool_name == "browser_open_url":
            return browser_worker.run("open_url", {"url": args.get("url", ""), "wait_ms": args.get("wait_ms", 2000)}, timeout=45)
        if tool_name == "browser_click":
            return browser_worker.run("click", {"text": args.get("text", ""), "selector": args.get("selector", "")}, timeout=35)
        if tool_name == "browser_fill_and_submit":
            return browser_worker.run("fill_and_submit", {
                "value": args.get("value", ""),
                "selector": args.get("selector", ""),
                "placeholder": args.get("placeholder", ""),
                "submit": args.get("submit", True),
            }, timeout=35)
        if tool_name == "browser_scroll":
            return browser_worker.run("scroll", {"direction": args.get("direction", "down"), "pixels": args.get("pixels", 900)}, timeout=25)
        if tool_name == "browser_get_state":
            return browser_worker.run("get_state", {}, timeout=25)

        return {"ok": False, "status": "error", "error": f"未知工具: {tool_name}", "logs": []}

    res = invoke_once()

    # 若在异步 Agent 任务中遇到需要人工登录/人机验证，暂停等待前端「重试 / 跳过 / 停止」
    pause_on_quota = bool(ctx.get("pause_on_quota", False))
    pause_statuses = ("need_login", "captcha", "quota_exceeded") if pause_on_quota else ("need_login", "captcha")
    while job is not None and res.get("status") in pause_statuses:
        if job["stop_event"].is_set():
            break
        with job["lock"]:
            job["status"] = "paused"
            job["pause_info"] = {
                "tool": tool_name,
                "site_id": args.get("site_id", ""),
                "status": res.get("status"),
                "error": res.get("error") or "需要人工完成登录或人机验证",
            }
            job["current_action"] = f"暂停：{res.get('error')}"
        action = None
        deadline = time.time() + 300
        while time.time() < deadline:
            if job["stop_event"].is_set():
                action = "stop"
                break
            try:
                action = job["resume_q"].get(timeout=0.5)
                break
            except queue.Empty:
                continue
        with job["lock"]:
            job["pause_info"] = None
            if action != "stop" and not job["stop_event"].is_set():
                job["status"] = "running"

        if action == "retry":
            # 若刚在 open_url/click/crawl_company_site 触发登录/验证，重试时优先重读当前页（若当前仍在验证页或空白再重跑）
            if tool_name in ("browser_open_url", "browser_click", "crawl_company_site"):
                res = browser_worker.run("get_state", {}, timeout=25)
                if res.get("ok") and tool_name == "crawl_company_site":
                    mark_site_used(str(args.get("site_id") or "").strip().lower(), exhausted=False)
                elif res.get("status") in ("error",):
                    res = invoke_once()
            else:
                res = invoke_once()
        else:
            break

    return res


# ==================== 异步 Agent 任务管理器 ====================
AGENT_JOBS = {}
AGENT_JOBS_LOCK = threading.Lock()


def create_agent_job() -> dict:
    job_id = uuid.uuid4().hex[:12]
    job = {
        "id": job_id,
        "status": "running",  # running | paused | done | error | stopped
        "step": 0,
        "max_steps": 6,
        "current_action": "准备启动 Agent...",
        "engine_mode": "",
        "tool_trace": [],
        "logs": [],
        "site_updates": {},
        "pause_info": None,
        "result": None,
        "error": "",
        "created_at": time.time(),
        "stop_event": threading.Event(),
        "resume_q": queue.Queue(maxsize=4),
        "lock": threading.Lock(),
    }
    with AGENT_JOBS_LOCK:
        # 只保留最近 20 个任务，避免内存增长
        if len(AGENT_JOBS) >= 20:
            oldest = sorted(AGENT_JOBS.values(), key=lambda x: x["created_at"])[:len(AGENT_JOBS) - 19]
            for o in oldest:
                AGENT_JOBS.pop(o["id"], None)
        AGENT_JOBS[job_id] = job
    return job


def snapshot_agent_job(job: dict) -> dict:
    with job["lock"]:
        return {
            "ok": True,
            "job_id": job["id"],
            "status": job["status"],
            "step": job["step"],
            "max_steps": job["max_steps"],
            "current_action": job["current_action"],
            "engine_mode": job["engine_mode"],
            "tool_trace": list(job["tool_trace"]),
            "logs": list(job["logs"][-120:]),
            "site_updates": dict(job["site_updates"]),
            "pause_info": job["pause_info"],
            "result": job["result"],
            "error": job["error"],
        }


# ==================== 核心 Agent 执行流水线（支持 Native Tools + JSON ReAct 回退 + 模式强约束） ====================
def build_agent_system_prompt(check_mode: str, target_count: int, existing_companies: list,
                              compact_table: list, custom_fields: list, enabled_tools: list,
                              site_quotas: dict = None, is_json_react_fallback: bool = False) -> str:
    if check_mode == "verify":
        mode_block = (
            f"当前模式：【verify · 仅核查/矫正已有表格，严禁新增任何新公司】\n"
            f"表格当前共 {len(existing_companies)} 家公司，你只允许在 companies 中返回【已存在于下表】的公司及其修正后的字段。\n"
            "绝对不要新增任何表格里没有的新公司！需要清空某行错误字段时，在该行对象中增加 \"clear_fields\": [\"email\"]。\n"
            f"当前表格数据（前 {len(compact_table)} 行）：\n{json.dumps(compact_table, ensure_ascii=False)}"
        )
    elif check_mode == "clean":
        mode_block = (
            f"当前模式：【clean · 清洗与删除表格，严禁新增任何新公司】\n"
            f"表格当前共 {len(existing_companies)} 家公司。请根据用户指令把需要删除的企业全称放入 delete_companies 数组；"
            "需要修改或清空某些错误字段的已有企业放入 companies 数组（清空字段用 \"clear_fields\": [\"列名\"]）。\n"
            "绝对不要往表格里新增任何公司！\n"
            f"当前表格数据（前 {len(compact_table)} 行）：\n{json.dumps(compact_table, ensure_ascii=False)}"
        )
    elif check_mode == "both":
        mode_block = (
            f"当前模式：【both · 核查修正 + 删除 + 拓展新企业】\n"
            f"可删除不需要的已有企业（放入 delete_companies），修正已有企业错误字段（放入 companies），并补充约 {target_count} 家新企业。\n"
            f"当前表格数据（共 {len(existing_companies)} 家，展示前 {len(compact_table)} 行）：\n{json.dumps(compact_table, ensure_ascii=False)}"
        )
    else:
        existing_names_str = "、".join(existing_companies[:80]) if existing_companies else "（当前暂无）"
        mode_block = (
            f"当前模式：【dedup · 严格去重，只挖掘新公司】\n"
            f"本轮期望新增企业数量：约 {target_count} 家。\n"
            f"请严格排除以下已存在的 {len(existing_companies)} 家公司：{existing_names_str}"
        )

    tool_guide = ""
    if enabled_tools:
        tool_names = [t["function"]["name"] for t in enabled_tools]
        site_status_lines = []
        if site_quotas and "crawl_company_site" in tool_names:
            for sid in ("aiqicha", "qcc", "tyc", "gsxt", "custom"):
                info = site_quotas.get(sid)
                if info and info.get("enabled"):
                    rem = max(0, int(info.get("quota", 0)) - int(info.get("used", 0)))
                    sname = (SITE_PRESETS.get(sid) or {}).get("name", sid)
                    site_status_lines.append(f"{sname}({sid}) 剩余 {rem}/{info.get('quota')}")
        quota_tip = ("\n已启用商业站点剩余额度：" + "，".join(site_status_lines)) if site_status_lines else ""

        batch_tip = ""
        if check_mode in ("dedup", "both") and target_count >= 2:
            batch_tip = (
                f"\n- **【数量达标策略 · 目标约 {target_count} 家】** 严禁花掉全部步数死磕第 1 家公司导致最后只输出 1 条！请按两步执行："
                f"① 第 1 步先用 1-2 次 `search_web_bing`（或结合已知行业真实企业）一次性列出 >= {target_count} 家不重复的候选公司名单；"
                "② 随后尽量在**同一回合发起并行 tool_calls** 批量核查多家官网/公开邮箱；"
                f"③ 最终 `companies` 必须尽量凑足 **{target_count} 家**——已确认存在但本轮暂未抓取到邮箱的企业也照常放入表格，`email` 留空 `""` 并在 `备注` 写明「待补查邮箱/官网」。"
            )
        tool_guide = (
            "\n\n【联网与真实浏览器工具使用指引】\n"
            f"可用工具：{', '.join(tool_names)}{quota_tip}\n"
            "- 优先使用轻量的 `search_web_bing` / `fetch_url_static`（省 Token、速度快）；仅当遇到 JS 动态页、官网「联系我们」子页或企查查/天眼查/爱企查/公示系统时再调用 Playwright 浏览器工具。\n"
            "- 遇到 `quota_exceeded`、`need_login` 或 `captcha` 时（若用户选择跳过），立即切换其他站点或 `search_web_bing`，并在最终 reply 中如实说明。\n"
            "- 严禁编造虚假邮箱；未找到真实邮箱时留空 `""` 并注明待核查渠道。"
            f"{batch_tip}"
        )
        if is_json_react_fallback:
            compact_specs = [
                {"name": t["function"]["name"], "desc": t["function"]["description"][:90], "params": t["function"]["parameters"].get("properties", {})}
                for t in enabled_tools
            ]
            tool_guide += (
                "\n\n【工具调用 JSON 协议（当前模型不支持原生 Function Calling）】\n"
                f"工具定义：{json.dumps(compact_specs, ensure_ascii=False)}\n"
                "如需调用工具，只输出合法 JSON：{\"action\": \"tool_call\", \"tool\": \"工具名\", \"args\": {...}, \"thought\": \"简短理由\"}\n"
                "如已完成调研准备回答，只输出合法 JSON：{\"action\": \"final\", \"reply\": \"...\", \"delete_companies\": [], \"companies\": [...]}"
            )

    schema_fields = ", ".join([f'"{f}": "..."' for f in custom_fields])
    return (
        "你是「邮点多」内置的专用 B2B 企业调研与表格管理 Agent。\n"
        f"{mode_block}"
        f"{tool_guide}\n\n"
        "【最终回复格式强制要求】当完成信息核查/工具调用后，最终只输出一个合法 JSON 对象（不要包含 Markdown 代码块或多余文字）：\n"
        "{\n"
        '  "reply": "用2-5句中文简洁汇报处理结果（包含通过浏览器/搜索核查到的关键证据、删除了哪几家、新增了哪几家）",\n'
        '  "delete_companies": ["要从表格删除的公司全称（无则空数组 []）"],\n'
        '  "companies": [\n'
        "    {" + schema_fields + ', "clear_fields": []}\n'
        "  ]\n"
        "}\n"
        "注意：\n"
        "- 若无法确认真实公开邮箱，email 留空字符串 \"\" 并在「备注」注明核查来源/建议渠道，严禁编造邮箱。\n"
        "- 若只是删除或纯问答分析、没有需要新增或修改的记录，companies 返回 []。\n"
        "- clear_fields 仅在需要【明确清空某个已有错误字段】时填写列名数组，例如 [\"email\", \"电话\"]。"
    )


def finalize_agent_output(content: str, check_mode: str, custom_fields: list, existing_norm: set,
                          total_usage: dict, last_prompt_tokens: int, tool_trace: list,
                          site_updates: dict, engine_mode: str) -> dict:
    parsed_obj = parse_json_lenient(content)
    reply_text = ""
    raw_companies = []
    raw_deletes = []

    if isinstance(parsed_obj, dict):
        reply_text = str(parsed_obj.get("reply") or parsed_obj.get("message") or "已处理完成。")
        for key in ("companies", "data", "results", "list", "enterprises", "updates"):
            if isinstance(parsed_obj.get(key), list):
                raw_companies = parsed_obj[key]
                break
        for dkey in ("delete_companies", "delete", "remove_companies", "remove", "deleted"):
            if isinstance(parsed_obj.get(dkey), list):
                raw_deletes = [str(x).strip() for x in parsed_obj[dkey] if str(x).strip()]
                break
    elif isinstance(parsed_obj, list):
        raw_companies = parsed_obj
        reply_text = f"已整理 {len(raw_companies)} 条企业记录。"

    if not reply_text and not raw_companies and not raw_deletes:
        return {
            "ok": True,
            "mode": check_mode,
            "engine_mode": engine_mode,
            "reply": strip_think_tags(content),
            "headers": list(custom_fields),
            "rows": [],
            "delete_companies": [],
            "tool_trace": tool_trace,
            "site_updates": site_updates,
            "stats": {"added": 0, "matched_existing": 0, "deleted": 0, "blocked_dup": 0, "blocked_new": 0, "blocked_delete": 0},
            "usage": total_usage,
            "last_prompt_tokens": last_prompt_tokens,
        }

    headers = list(custom_fields)
    if "核查状态" not in headers:
        headers.append("核查状态")

    delete_companies = raw_deletes if check_mode in ("clean", "both") else []
    blocked_delete = len(raw_deletes) if check_mode not in ("clean", "both") and raw_deletes else 0

    normalized = []
    stats = {
        "added": 0,
        "matched_existing": 0,
        "deleted": len(delete_companies),
        "blocked_dup": 0,
        "blocked_new": 0,
        "blocked_delete": blocked_delete,
    }

    for item in raw_companies:
        if not isinstance(item, dict):
            continue
        row = {h: str(item.get(h, "") or "").strip() for h in custom_fields}
        clear_fields = item.get("clear_fields")
        if isinstance(clear_fields, list) and clear_fields:
            row["__clear_fields__"] = [str(c).strip() for c in clear_fields if str(c).strip()]

        cname = row.get("公司") or row.get("公司名称") or str(item.get("公司") or item.get("公司名称") or "").strip()
        is_exist = normalize_company_name(cname) in existing_norm if cname else False

        if check_mode == "dedup":
            if is_exist:
                stats["blocked_dup"] += 1
                continue
            row["核查状态"] = "新发现"
            stats["added"] += 1
            normalized.append(row)
        elif check_mode in ("verify", "clean"):
            if not is_exist:
                stats["blocked_new"] += 1
                continue
            row["核查状态"] = "已矫正/核查"
            stats["matched_existing"] += 1
            normalized.append(row)
        else:
            if is_exist:
                row["核查状态"] = "已矫正/核查"
                stats["matched_existing"] += 1
            else:
                row["核查状态"] = "新发现"
                stats["added"] += 1
            normalized.append(row)

    return {
        "ok": True,
        "mode": check_mode,
        "engine_mode": engine_mode,
        "reply": reply_text or "已按当前模式处理完成。",
        "headers": headers,
        "rows": normalized,
        "delete_companies": delete_companies,
        "tool_trace": tool_trace,
        "site_updates": site_updates,
        "stats": stats,
        "usage": total_usage,
        "last_prompt_tokens": last_prompt_tokens,
    }


def run_agent_pipeline(data: dict, job: dict = None) -> dict:
    api_base = data.get("apiBase", "https://api.deepseek.com").strip()
    api_key = data.get("apiKey", "").strip()
    model = data.get("model", "deepseek-chat").strip()
    messages = data.get("messages") or []
    target_count = int(data.get("targetCount") or 10)
    existing_rows = data.get("existingRows") or []
    existing_companies = data.get("existingCompanies") or []
    check_mode = data.get("checkMode", "dedup")
    custom_fields = data.get("customFields") or ["公司", "官网", "email", "cc", "联系人", "主营业务", "备注"]

    enable_tools = bool(data.get("enableTools", True))
    enable_web = bool(data.get("enableWebTools", True))
    enable_browser = bool(data.get("enableBrowserTools", True))
    max_steps = max(1, min(int(data.get("maxSteps") or 8), 16))
    pause_on_quota = bool(data.get("pauseOnQuota", False))
    raw_site_quotas = data.get("siteQuotas") or {}
    custom_rules = data.get("customRules") or []

    if not api_key:
        return {"ok": False, "error": "请先在顶部「⚙️ 大模型配置」抽屉中填写 API Key"}
    if not messages:
        return {"ok": False, "error": "对话内容不能为空"}

    if not existing_companies and existing_rows:
        existing_companies = [
            str(r.get("公司") or r.get("公司名称") or "").strip()
            for r in existing_rows
            if isinstance(r, dict) and (r.get("公司") or r.get("公司名称"))
        ]
    existing_norm = {normalize_company_name(c) for c in existing_companies if c}

    compact_table = []
    for idx, r in enumerate(existing_rows[:60], start=1):
        if not isinstance(r, dict):
            continue
        slim = {"序号": idx}
        for k in custom_fields:
            v = str(r.get(k, "") or "").strip()
            if v:
                slim[k] = v[:80]
        if "公司" not in slim and (r.get("公司") or r.get("公司名称")):
            slim["公司"] = str(r.get("公司") or r.get("公司名称")).strip()
        compact_table.append(slim)

    site_quotas = {k: dict(v) for k, v in raw_site_quotas.items() if isinstance(v, dict)}
    site_updates = {}
    tool_trace = []
    total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    last_prompt_tokens = 0

    def add_usage(u):
        nonlocal last_prompt_tokens
        if not u:
            return
        total_usage["prompt_tokens"] += int(u.get("prompt_tokens", 0))
        total_usage["completion_tokens"] += int(u.get("completion_tokens", 0))
        total_usage["total_tokens"] += int(u.get("total_tokens", 0))
        if u.get("prompt_tokens"):
            last_prompt_tokens = int(u["prompt_tokens"])

    def update_job(**kw):
        if job is None:
            return
        with job["lock"]:
            for k, v in kw.items():
                if k == "append_logs" and v:
                    job["logs"].extend(v)
                else:
                    job[k] = v
            job["site_updates"] = dict(site_updates)
            job["tool_trace"] = list(tool_trace)

    def is_stopped():
        return job is not None and job["stop_event"].is_set()

    tool_specs = get_enabled_tool_specs(enable_tools, enable_web, enable_browser)
    clean_history = []
    for m in messages[-10:]:
        role = m.get("role", "user")
        content = str(m.get("content", "") or "").strip()
        if not content or content.startswith("❌"):
            continue
        if role == "assistant" and not content.startswith("{"):
            content = json.dumps({"reply": content[:350], "delete_companies": [], "companies": []}, ensure_ascii=False)
        clean_history.append({"role": role, "content": content})

    tool_ctx = {
        "site_quotas": site_quotas,
        "site_updates": site_updates,
        "custom_rules": custom_rules,
        "pause_on_quota": pause_on_quota,
        "job": job,
    }

    # ---------- 情况 1：纯 LLM 模式（未启用工具或无可用工具） ----------
    if not tool_specs:
        sys_prompt = build_agent_system_prompt(check_mode, target_count, existing_companies, compact_table, custom_fields, [])
        hist = list(clean_history)
        if hist and hist[-1]["role"] == "user":
            hist[-1] = {**hist[-1], "content": hist[-1]["content"] + f"\n（严格执行 {check_mode} 模式，只输出含 reply / delete_companies / companies 的 JSON 对象）"}
        update_job(engine_mode="pure_llm", step=1, max_steps=1, current_action="正在调用大模型（纯对话模式）...")
        content, usage, err = post_llm_chat(api_base, api_key, model, [{"role": "system", "content": sys_prompt}] + hist, temperature=0.25, json_mode=True, timeout=100)
        if err:
            return {"ok": False, "error": err}
        add_usage(usage)
        return finalize_agent_output(content, check_mode, custom_fields, existing_norm, total_usage, last_prompt_tokens, tool_trace, site_updates, "pure_llm")

    # ---------- 情况 2：原生 OpenAI Function Calling 工具循环 ----------
    engine_mode = "native_tools"
    sys_prompt = build_agent_system_prompt(check_mode, target_count, existing_companies, compact_table, custom_fields, tool_specs, site_quotas, is_json_react_fallback=False)
    loop_messages = [{"role": "system", "content": sys_prompt}] + list(clean_history)
    update_job(engine_mode=engine_mode, max_steps=max_steps, step=0, current_action="Agent 正在分析是否需要调用浏览器/搜索工具...")

    final_content = None
    tools_unsupported = False

    for step_idx in range(1, max_steps + 1):
        if is_stopped():
            return {"ok": False, "stopped": True, "error": "任务已被用户停止", "tool_trace": tool_trace, "site_updates": site_updates, "usage": total_usage}

        prune_old_tool_messages(loop_messages, keep_last_n_tool_msgs=2)
        if step_idx == max_steps and check_mode in ("dedup", "both") and target_count >= 2:
            loop_messages.append({
                "role": "system",
                "content": f"提示：这是第 {step_idx}/{max_steps} 步（最后一步工具预算）。若本轮还未凑足 {target_count} 家企业，请优先直接输出最终 JSON，确保 companies 尽量达到 {target_count} 家（缺邮箱的留空并在备注注明待补查）。",
            })
        update_job(step=step_idx, current_action=f"第 {step_idx}/{max_steps} 步：等待模型决策...")
        msg, usage, err, unsupported = post_llm_with_tools(api_base, api_key, model, loop_messages, tool_specs, tool_choice="auto", temperature=0.25, timeout=100)
        if unsupported:
            tools_unsupported = True
            break
        if err:
            return {"ok": False, "error": err, "tool_trace": tool_trace, "site_updates": site_updates, "usage": total_usage}
        add_usage(usage)
        if usage:
            update_job(append_logs=[f"[{now_ts()}] [Token] 第 {step_idx} 步: 输入 {usage.get('prompt_tokens',0)} / 输出 {usage.get('completion_tokens',0)}（累计 {total_usage['total_tokens']}）"])

        tcalls = msg.get("tool_calls") or []
        if not tcalls:
            final_content = msg.get("content") or ""
            break

        # 将 assistant 的 tool_calls 完整追加回上下文（保留 reasoning_content 以兼容推理模型）
        assistant_entry = {"role": "assistant", "content": msg.get("content") or "", "tool_calls": tcalls}
        if msg.get("reasoning_content") is not None:
            assistant_entry["reasoning_content"] = msg.get("reasoning_content")
        loop_messages.append(assistant_entry)

        for tc in tcalls:
            if is_stopped():
                return {"ok": False, "stopped": True, "error": "任务已被用户停止", "tool_trace": tool_trace, "site_updates": site_updates, "usage": total_usage}
            fn = tc.get("function") or {}
            fn_name = fn.get("name") or ""
            raw_args = fn.get("arguments") or "{}"
            try:
                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
            except Exception:
                parsed_args = {}

            update_job(current_action=f"第 {step_idx}/{max_steps} 步：执行工具 {fn_name}...")
            t0 = time.time()
            tool_res = execute_agent_tool(fn_name, parsed_args, tool_ctx)
            elapsed_ms = int((time.time() - t0) * 1000)

            trace_item = {
                "step": step_idx,
                "tool": fn_name,
                "args": parsed_args,
                "status": tool_res.get("status", "ok" if tool_res.get("ok") else "error"),
                "ok": bool(tool_res.get("ok")),
                "summary": summarize_tool_result(fn_name, tool_res),
                "ms": elapsed_ms,
            }
            tool_trace.append(trace_item)
            update_job(append_logs=tool_res.get("logs") or [f"[{now_ts()}] [Agent工具] {fn_name} -> {trace_item['summary']}"])

            loop_messages.append({
                "role": "tool",
                "tool_call_id": tc.get("id") or f"call_{step_idx}_{fn_name}",
                "name": fn_name,
                "content": compact_tool_result_for_llm(tool_res),
            })

    # ---------- 情况 2B：若接口不支持原生 tools，自动切换 JSON ReAct 回退 ----------
    if tools_unsupported:
        engine_mode = "json_react"
        sys_prompt_fb = build_agent_system_prompt(check_mode, target_count, existing_companies, compact_table, custom_fields, tool_specs, site_quotas, is_json_react_fallback=True)
        fb_messages = [{"role": "system", "content": sys_prompt_fb}] + list(clean_history)
        update_job(engine_mode=engine_mode, step=0, current_action="模型不支持原生 tools，已自动切换 JSON 工具调用模式...")

        for step_idx in range(1, max_steps + 1):
            if is_stopped():
                return {"ok": False, "stopped": True, "error": "任务已被用户停止", "tool_trace": tool_trace, "site_updates": site_updates, "usage": total_usage}
            update_job(step=step_idx, current_action=f"第 {step_idx}/{max_steps} 步（JSON工具模式）：思考中...")
            content, usage, err = post_llm_chat(api_base, api_key, model, fb_messages, temperature=0.25, json_mode=True, timeout=100)
            if err:
                return {"ok": False, "error": err, "tool_trace": tool_trace, "site_updates": site_updates, "usage": total_usage}
            add_usage(usage)

            obj = parse_json_lenient(content)
            if isinstance(obj, dict) and obj.get("action") == "tool_call" and obj.get("tool"):
                fn_name = str(obj.get("tool")).strip()
                parsed_args = obj.get("args") or {}
                update_job(current_action=f"第 {step_idx}/{max_steps} 步：执行工具 {fn_name}...")
                t0 = time.time()
                tool_res = execute_agent_tool(fn_name, parsed_args, tool_ctx)
                elapsed_ms = int((time.time() - t0) * 1000)

                trace_item = {
                    "step": step_idx,
                    "tool": fn_name,
                    "args": parsed_args,
                    "status": tool_res.get("status", "ok" if tool_res.get("ok") else "error"),
                    "ok": bool(tool_res.get("ok")),
                    "summary": summarize_tool_result(fn_name, tool_res),
                    "ms": elapsed_ms,
                }
                tool_trace.append(trace_item)
                update_job(append_logs=tool_res.get("logs") or [f"[{now_ts()}] [Agent工具] {fn_name} -> {trace_item['summary']}"])

                # 压缩更早的 json_react 工具回传，避免 Token 爆炸
                for fi in range(len(fb_messages) - 1, 0, -1):
                    fm = fb_messages[fi]
                    if fm.get("role") == "user" and str(fm.get("content", "")).startswith("工具 `") and len(str(fm.get("content", ""))) > 500:
                        fm["content"] = str(fm["content"])[:420] + "...(旧步骤已压缩)"
                        break
                fb_messages.append({"role": "assistant", "content": content[:600]})
                fb_messages.append({"role": "user", "content": f"工具 `{fn_name}` 返回结果：\n{compact_tool_result_for_llm(tool_res)}\n请继续下一步 tool_call（若要找多家企业请避免死磕单家）或输出 action=final 的最终 JSON。"})
            else:
                final_content = content
                break

    # 若达到最大步数仍未输出 final JSON，做一次无工具汇总收尾
    if final_content is None:
        if is_stopped():
            return {"ok": False, "stopped": True, "error": "任务已被用户停止", "tool_trace": tool_trace, "site_updates": site_updates, "usage": total_usage}
        update_job(current_action="已达最大工具步数，正在汇总最终表格 JSON...")
        summary_msgs = list(loop_messages if not tools_unsupported else fb_messages)
        prune_old_tool_messages(summary_msgs, keep_last_n_tool_msgs=4)
        count_clause = (
            f"注意：本轮设定目标数量为 {target_count} 家！请不要只输出已深挖的那 1 家，务必结合工具已返回的所有搜索线索与你明确已知的真实不重复企业，尽量凑足约 {target_count} 家（暂未核查出真实邮箱的 company 请将 email 留空 \"\"，并在备注注明「待爬虫/人工补查邮箱」，严禁编造邮箱）。"
            if check_mode in ("dedup", "both") and target_count >= 2 else ""
        )
        summary_msgs.append({
            "role": "user",
            "content": f"工具调用已达本轮上限（{max_steps}步）。请不要再调用工具，直接基于已获取信息严格执行 {check_mode} 模式。{count_clause}只输出含 reply / delete_companies / companies 的合法 JSON 对象。",
        })
        content, usage, err = post_llm_chat(api_base, api_key, model, summary_msgs, temperature=0.2, json_mode=True, timeout=100)
        if err:
            return {"ok": False, "error": err, "tool_trace": tool_trace, "site_updates": site_updates, "usage": total_usage}
        add_usage(usage)
        final_content = content

    out = finalize_agent_output(final_content, check_mode, custom_fields, existing_norm, total_usage, last_prompt_tokens, tool_trace, site_updates, engine_mode)
    out["target_count"] = target_count
    if check_mode in ("dedup", "both") and target_count >= 2 and len(out.get("rows") or []) < target_count and len(tool_trace) >= max_steps:
        out["reply"] = str(out.get("reply") or "") + f"（提示：工具调用触及本轮 {max_steps} 步上限，实得 {len(out.get('rows') or [])}/{target_count} 家；可点「继续补充不重复企业」或调高「最大步数」后重跑。）"
    return out


# ==================== 基础路由 ====================
@app.get("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.get("/health")
def health():
    return jsonify({"ok": True, "service": "邮点多 Web V3.10", "playwright": PLAYWRIGHT_AVAILABLE})


@app.post("/open-folder")
def open_folder():
    try:
        sys_name = platform.system()
        if sys_name == "Windows":
            os.startfile(BASE_DIR)
        elif sys_name == "Darwin":
            subprocess.Popen(["open", BASE_DIR])
        else:
            subprocess.Popen(["xdg-open", BASE_DIR])
        return jsonify({"ok": True, "path": BASE_DIR})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


def parse_json_table_bytes(raw: bytes) -> tuple:
    """解析 JSON 表格字节内容，兼容数组与 {companies/data/results/delete_companies} 对象格式。"""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("gbk", errors="replace")
    parsed = parse_json_lenient(text)
    if parsed is None:
        raise ValueError("JSON 内容无法解析，请确认文件格式合法")
    delete_companies = []
    arr = None
    if isinstance(parsed, list):
        arr = parsed
    elif isinstance(parsed, dict):
        for dkey in ("delete_companies", "delete", "remove_companies", "remove", "deleted"):
            if isinstance(parsed.get(dkey), list):
                delete_companies = [str(x).strip() for x in parsed[dkey] if str(x).strip()]
                break
        for key in ("companies", "data", "results", "list", "enterprises", "rows", "updates"):
            if isinstance(parsed.get(key), list):
                arr = parsed[key]
                break
        if arr is None and not delete_companies:
            arr = [parsed]
    else:
        raise ValueError("JSON 顶层必须是数组 [...] 或包含 companies/rows 的对象 {...}")

    headers = []
    seen_h = set()
    rows = []
    for item in (arr or []):
        if not isinstance(item, dict):
            continue
        row = {}
        for k, v in item.items():
            ks = str(k).strip()
            if ks == "clear_fields":
                if isinstance(v, list) and v:
                    row["__clear_fields__"] = [str(c).strip() for c in v if str(c).strip()]
                continue
            if ks not in seen_h:
                seen_h.add(ks)
                headers.append(ks)
            row[ks] = "" if v is None else (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v).strip())
        rows.append(row)
    return headers, rows, delete_companies


@app.post("/parse-table")
def parse_table():
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "未收到文件"})
    f = request.files["file"]
    filename = (f.filename or "").lower()
    raw = f.read()
    try:
        if filename.endswith(".xlsx") or filename.endswith(".xls"):
            df = pd.read_excel(io.BytesIO(raw))
        elif filename.endswith(".json"):
            headers, rows, delete_companies = parse_json_table_bytes(raw)
            return jsonify({"ok": True, "headers": headers, "rows": rows, "delete_companies": delete_companies})
        elif filename.endswith(".tsv"):
            df = pd.read_csv(io.BytesIO(raw), sep="\t", encoding="utf-8-sig")
        else:
            # 如果是 .txt 且内容像 JSON，也自动按 JSON 解析
            stripped = raw.lstrip()[:20].decode("utf-8", errors="ignore").lstrip("\ufeff").strip()
            if stripped.startswith(("[", "{", "```")):
                try:
                    headers, rows, delete_companies = parse_json_table_bytes(raw)
                    return jsonify({"ok": True, "headers": headers, "rows": rows, "delete_companies": delete_companies})
                except Exception:
                    pass
            try:
                df = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig")
            except UnicodeDecodeError:
                df = pd.read_csv(io.BytesIO(raw), encoding="gbk")
        df = df.fillna("")
        headers = [str(c).strip() for c in df.columns]
        rows = [{str(k).strip(): str(v).strip() for k, v in row.items()} for row in df.to_dict(orient="records")]
        return jsonify({"ok": True, "headers": headers, "rows": rows, "delete_companies": []})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


@app.post("/api/export-xlsx")
def export_xlsx():
    data = request.get_json(force=True)
    headers = data.get("headers") or []
    rows = data.get("rows") or []
    filename = data.get("filename") or "邮点多_导出表格.xlsx"
    if not filename.endswith(".xlsx"):
        filename += ".xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = "企业名单"

    header_fill = PatternFill("solid", fgColor="2C3E50")
    header_font = Font(name="Microsoft YaHei", bold=True, color="FFFFFF", size=11)
    body_font = Font(name="Microsoft YaHei", color="1E293B", size=10)
    zebra_fill = PatternFill("solid", fgColor="F4F6FB")
    thin_border = Border(
        left=Side(style="thin", color="D5D8DC"),
        right=Side(style="thin", color="D5D8DC"),
        top=Side(style="thin", color="D5D8DC"),
        bottom=Side(style="thin", color="D5D8DC"),
    )

    if headers:
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border
        ws.row_dimensions[1].height = 28

        for r_idx, row_dict in enumerate(rows, start=2):
            vals = [str(row_dict.get(h, "") or "") for h in headers]
            ws.append(vals)
            is_zebra = (r_idx % 2 == 1)
            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=r_idx, column=col_idx)
                cell.font = body_font
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False)
                if is_zebra:
                    cell.fill = zebra_fill
            ws.row_dimensions[r_idx].height = 22

        for col_idx, col_name in enumerate(headers, start=1):
            max_len = len(str(col_name)) * 2
            for r_idx in range(2, len(rows) + 2):
                val = ws.cell(row=r_idx, column=col_idx).value
                if val:
                    s = str(val)
                    length = sum(2 if ord(ch) > 127 else 1 for ch in s[:60])
                    if length > max_len:
                        max_len = length
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 12), 45)

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(len(rows) + 1, 1)}"

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


# ==================== 浏览器登录、状态与 Agent 工具 API ====================
@app.get("/api/browser/status")
def browser_status():
    if not PLAYWRIGHT_AVAILABLE:
        return jsonify({
            "ok": True,
            "playwright": False,
            "browser_open": False,
            "profile_dir": PROFILE_DIR,
            "message": "未安装 playwright，静态联网工具（Bing+网页抓取）仍可直接使用。",
        })
    return jsonify(browser_worker.run("status", {}, timeout=10))


@app.post("/api/browser/login")
def browser_login():
    data = request.get_json(force=True) if request.data else {}
    site_id = data.get("siteId", "qcc")
    custom_url = (data.get("customUrl") or "").strip()
    mode = (data.get("mode") or "native").strip().lower()
    if site_id == "custom":
        url = re.sub(r"\{company\}.*$", "", custom_url).strip() or custom_url or "https://www.baidu.com"
        if "{company}" in url:
            url = url.replace("{company}", "")
    else:
        url = (SITE_PRESETS.get(site_id) or SITE_PRESETS["qcc"])["home"]
    action = "login" if mode == "playwright" else "native_login"
    return jsonify(browser_worker.run(action, {"url": url}, timeout=45))


@app.post("/api/browser/close")
def browser_close():
    return jsonify(browser_worker.run("close", {}, timeout=15))


@app.get("/api/agent/tools")
def agent_tools_list():
    static_names = [t["function"]["name"] for t in STATIC_TOOL_SPECS]
    browser_names = [t["function"]["name"] for t in BROWSER_TOOL_SPECS]
    return jsonify({
        "ok": True,
        "playwright": PLAYWRIGHT_AVAILABLE,
        "static_tools": static_names,
        "browser_tools": browser_names if PLAYWRIGHT_AVAILABLE else [],
        "all_tools": static_names + (browser_names if PLAYWRIGHT_AVAILABLE else []),
    })


@app.post("/api/agent/start")
def agent_start():
    data = request.get_json(force=True)
    if not (data.get("apiKey") or "").strip():
        return jsonify({"ok": False, "error": "请先在顶部「⚙️ 大模型配置」抽屉中填写 API Key"})
    if not (data.get("messages") or []):
        return jsonify({"ok": False, "error": "对话内容不能为空"})

    job = create_agent_job()
    job["max_steps"] = max(1, min(int(data.get("maxSteps") or 8), 16))

    def worker():
        try:
            res = run_agent_pipeline(data, job=job)
            with job["lock"]:
                job["result"] = res
                if res.get("stopped"):
                    job["status"] = "stopped"
                    job["current_action"] = "已停止"
                elif res.get("ok"):
                    job["status"] = "done"
                    job["current_action"] = "执行完成"
                else:
                    job["status"] = "error"
                    job["error"] = res.get("error") or "执行失败"
                    job["current_action"] = f"失败：{job['error'][:60]}"
                if res.get("site_updates"):
                    job["site_updates"] = dict(res["site_updates"])
                if res.get("tool_trace"):
                    job["tool_trace"] = list(res["tool_trace"])
                if res.get("engine_mode"):
                    job["engine_mode"] = res["engine_mode"]
        except Exception as e:
            with job["lock"]:
                job["status"] = "error"
                job["error"] = str(e)
                job["current_action"] = f"异常：{str(e)[:60]}"

    threading.Thread(target=worker, daemon=True).start()
    return jsonify({"ok": True, "job_id": job["id"]})


@app.get("/api/agent/status/<job_id>")
def agent_status(job_id: str):
    with AGENT_JOBS_LOCK:
        job = AGENT_JOBS.get(job_id)
    if not job:
        return jsonify({"ok": False, "error": "任务不存在或已过期"}), 404
    return jsonify(snapshot_agent_job(job))


@app.post("/api/agent/resume/<job_id>")
def agent_resume(job_id: str):
    data = request.get_json(force=True) if request.data else {}
    action = str(data.get("action") or "skip").strip().lower()
    if action not in ("retry", "skip", "stop"):
        action = "skip"
    with AGENT_JOBS_LOCK:
        job = AGENT_JOBS.get(job_id)
    if not job:
        return jsonify({"ok": False, "error": "任务不存在或已过期"}), 404
    if action == "stop":
        job["stop_event"].set()
    try:
        job["resume_q"].put_nowait(action)
    except queue.Full:
        pass
    return jsonify({"ok": True, "action": action})


@app.post("/api/agent/stop/<job_id>")
def agent_stop(job_id: str):
    with AGENT_JOBS_LOCK:
        job = AGENT_JOBS.get(job_id)
    if not job:
        return jsonify({"ok": False, "error": "任务不存在或已过期"}), 404
    job["stop_event"].set()
    try:
        job["resume_q"].put_nowait("stop")
    except queue.Full:
        pass
    return jsonify({"ok": True})


@app.post("/api/llm-research-agent")
def llm_research_agent():
    """同步兼容入口：复用同一套工具调用 + 模式强约束流水线。"""
    data = request.get_json(force=True)
    return jsonify(run_agent_pipeline(data, job=None))


# ==================== 多站点爬虫（静态 Bing + 持久化浏览器站点） ====================
@app.post("/api/crawl-company")
def crawl_company():
    data = request.get_json(force=True)
    company = (data.get("company") or "").strip()
    custom_url = (data.get("url") or "").strip()
    site_id = (data.get("siteId") or "bing").strip()
    custom_url_tpl = (data.get("customUrlTpl") or "").strip()
    custom_rules = data.get("customRules") or [
        {"field": "email", "keywords": "官网 联系我们 邮箱"},
        {"field": "官网", "keywords": "官方网站"},
        {"field": "电话", "keywords": "联系电话 客服电话"},
    ]
    base_row = data.get("baseRow") or {}

    if not company and not custom_url:
        return jsonify({"ok": False, "status": "error", "error": "请提供公司名称或官网 URL", "logs": []})

    if site_id != "bing":
        res = browser_worker.run(
            "crawl_site",
            {
                "siteId": site_id,
                "company": company,
                "customUrlTpl": custom_url_tpl,
                "customRules": custom_rules,
            },
            timeout=65,
        )
        if not res.get("ok"):
            return jsonify(res)

        logs = res.get("logs") or []
        result_row = dict(base_row)
        if "公司" not in result_row and company:
            result_row["公司"] = company
        emails = res.get("emails") or []
        phones = res.get("phones") or []
        site_found = res.get("website") or ""
        biz_fields = res.get("biz_fields") or {}
        custom_hits = res.get("custom_hits") or {}

        if emails:
            result_row["email"] = emails[0]
        elif "email" not in result_row:
            result_row["email"] = ""
        if site_found:
            result_row["官网"] = site_found
        for rule in custom_rules:
            f = str(rule.get("field", "")).strip()
            if not f:
                continue
            fl = f.lower()
            if fl in ("email", "邮箱", "联系邮箱"):
                continue
            if fl in ("电话", "联系电话", "phone", "tel", "手机号"):
                result_row[f] = phones[0] if phones else result_row.get(f, "")
            elif fl in ("官网", "网站", "website", "url"):
                result_row[f] = site_found or result_row.get(f, "")
            elif f in custom_hits:
                result_row[f] = custom_hits[f]
            elif f not in result_row:
                result_row[f] = ""

        for k, v in biz_fields.items():
            if v and (k in result_row or any(k == r.get("field") for r in custom_rules) or site_id == "gsxt"):
                result_row[k] = v

        site_name = res.get("site_name", site_id)
        note_parts = [f"站点: {site_name}"]
        if emails:
            note_parts.append(f"已提取邮箱({len(emails)}个)")
            if len(emails) > 1:
                note_parts.append("备选: " + "; ".join(emails[1:4]))
        else:
            note_parts.append("该页未直接展示公开邮箱")
        if phones:
            note_parts.append(f"电话: {phones[0]}")
        if res.get("source_url"):
            note_parts.append(f"来源: {res['source_url'][:80]}")
        result_row["备注"] = "；".join(note_parts)
        if "cc" not in result_row:
            result_row["cc"] = ""
        result_row["核验日志"] = " | ".join(logs)

        return jsonify({"ok": True, "status": "ok", "siteId": site_id, "row": result_row, "logs": logs})

    # 静态爬虫：严控企业相关性校验 + 官网深挖 + 多模糊词条检索（V3.10 零乱填版）
    use_js_fallback = bool(data.get("useJsFallback", False))
    logs = []

    def add_log(level, msg):
        logs.append(f"[{now_ts()}] [{level}] {msg}")

    user_provided_site = bool(custom_url)
    if not custom_url and isinstance(base_row, dict):
        for k in ("官网", "网站", "website", "url", "URL"):
            v = str(base_row.get(k, "") or "").strip()
            if v and "." in v and not is_directory_or_portal_url(v if v.startswith("http") else "https://" + v):
                custom_url = v
                user_provided_site = True
                break

    core_tokens = extract_company_core_tokens(company)
    add_log("开始", f"[官网+Bing V3.10] 目标企业：{company or custom_url}（核心校验词：{', '.join(core_tokens) or '无'}）")

    emails = []
    phones = []
    discovered_site = custom_url
    verified_site_host = get_registrable_host(custom_url if custom_url.startswith("http") else ("https://" + custom_url)) if user_provided_site and custom_url else ""
    sources = []
    extra_results = {}
    used_snippets = set()
    scanned_urls = set()
    site_deep_scanned = False

    def merge_found_emails(em_list, src_url=""):
        for em in em_list or []:
            if em not in emails:
                emails.append(em)
        if em_list and src_url and src_url not in sources:
            sources.append(src_url)

    def page_matches_company(url: str, title: str, text_excerpt: str) -> bool:
        """校验抓取到的网页是否真的与目标企业相关，杜绝串台抓取邮箱门户/无关公司邮箱。"""
        if not core_tokens:
            return True
        if verified_site_host and get_registrable_host(url) == verified_site_host:
            return True
        blob = f"{title or ''} {text_excerpt or ''} {url or ''}".lower()
        return any(tok.lower() in blob for tok in core_tokens)

    def scan_url(target_url: str, trusted: bool = False):
        nonlocal verified_site_host
        norm_u = target_url.split("#")[0].rstrip("/")
        if norm_u in scanned_urls:
            return []
        if not trusted and is_directory_or_portal_url(target_url):
            add_log("拦截门户", f"跳过非企业官网/门户地址 -> {target_url[:70]}")
            return []
        scanned_urls.add(norm_u)
        res_u = run_fetch_url_static(target_url, company)
        logs.extend(res_u.get("logs") or [])
        if res_u.get("ok"):
            final_url = res_u.get("url") or target_url
            if not trusted and is_directory_or_portal_url(final_url):
                add_log("拦截跳转", f"跳转至非企业门户，丢弃该页数据 -> {final_url[:70]}")
                return []
            if not trusted and not page_matches_company(final_url, res_u.get("title", ""), res_u.get("text_excerpt", "")):
                add_log("相关性拦截", f"页面未提及目标企业({'/'.join(core_tokens)})，已丢弃该页邮箱/电话 -> {final_url[:70]}")
                return []
            # 确认命中目标企业，锁定其主域名便于后续同域联系页免误拦
            if not verified_site_host and not is_directory_or_portal_url(final_url):
                verified_site_host = get_registrable_host(final_url)

            merge_found_emails(res_u.get("emails"), final_url)
            for ph in res_u.get("phones") or []:
                if ph not in phones:
                    phones.append(ph)
            if use_js_fallback and PLAYWRIGHT_AVAILABLE and not res_u.get("emails") and int(res_u.get("visible_len") or 0) < 120:
                add_log("动态兜底", f"疑似 JS 渲染官网，调用浏览器渲染 -> {final_url}")
                br = browser_worker.run("open_url", {"url": final_url, "wait_ms": 2200}, timeout=30)
                logs.extend(br.get("logs") or [])
                if br.get("ok") and (trusted or page_matches_company(br.get("url") or final_url, br.get("title", ""), br.get("text_excerpt", ""))):
                    merge_found_emails(br.get("emails"), br.get("url") or final_url)
                    for ph in br.get("phones") or []:
                        if ph not in phones:
                            phones.append(ph)
            return res_u.get("contact_links") or []
        return []

    def deep_crawl_official_site(site_url: str, trusted: bool = False):
        nonlocal site_deep_scanned
        if not site_url or site_deep_scanned:
            return
        if not site_url.startswith(("http://", "https://")):
            site_url = "https://" + site_url
        if not trusted and is_directory_or_portal_url(site_url):
            return
        site_deep_scanned = True
        add_log("官网深挖", f"开始抓取官网首页与同域联系页 -> {site_url}")
        c_links = scan_url(site_url, trusted=trusted)
        if not emails and c_links:
            for cl in c_links[:4]:
                scan_url(cl["url"], trusted=trusted)
                if emails:
                    break
        if not emails and not c_links and (trusted or verified_site_host):
            base_root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(site_url))
            for path in ("/contact", "/contact.html", "/contactus", "/about"):
                scan_url(base_root + path, trusted=trusted)
                if emails:
                    break

    def pick_best_official_site(links: list) -> str:
        officials = [(t, u) for t, u in links if not is_directory_or_portal_url(u)]
        if not officials:
            return ""
        def score_link(item):
            t, u = item
            low_t = (t or "").lower()
            low_u = (u or "").lower()
            sc = 0
            if any(k in low_t for k in ("官网", "官方网站", "首页", "home", "official")):
                sc += 4
            if core_tokens and any(tok.lower() in low_t for tok in core_tokens):
                sc += 3
            path = urllib.parse.urlparse(u).path.strip("/")
            if not path:
                sc += 2
            if any(k in low_u for k in ("news", "article", "baike", "wiki", "zhidao", "blog")):
                sc -= 3
            return -sc
        officials.sort(key=score_link)
        return officials[0][1]

    # 阶段 1：若用户表格已提供官网，直接深挖官网 + 同域联系页
    if discovered_site:
        if not discovered_site.startswith(("http://", "https://")):
            discovered_site = "https://" + discovered_site
        deep_crawl_official_site(discovered_site, trusted=user_provided_site)

    # 阶段 2：若尚无官网，先搜 `公司名 官网`，若无命中再搜精确引号 `"公司名"`（提高中小企业官网召回率且严控不串台）
    if not discovered_site and company:
        for q_site in (f"{company} 官网", f'"{company}"'):
            b_site = run_bing_search_static(q_site, company=company, limit=8)
            logs.extend(b_site.get("logs") or [])
            merge_found_emails(b_site.get("emails"), f"Bing摘要({q_site[:20]})")
            for ph in b_site.get("phones") or []:
                if ph not in phones:
                    phones.append(ph)
            s_links = [(r["title"], r["url"]) for r in b_site.get("results") or []]
            cand = pick_best_official_site(s_links)
            if cand:
                discovered_site = cand
                add_log("锁定官网", f"候选官网: {discovered_site}")
                deep_crawl_official_site(discovered_site, trusted=False)
                break
            time.sleep(0.35)

    # 阶段 3：按用户自定义词条（支持多模糊词组 | / , 分隔）依次补全缺失字段
    for rule in custom_rules:
        field = str(rule.get("field", "")).strip()
        kw = str(rule.get("keywords", "")).strip()
        if not field or not kw:
            continue

        f_low = field.lower()
        is_email_field = f_low in ("email", "邮箱", "联系邮箱")
        is_site_field = f_low in ("官网", "网站", "website", "url")
        is_phone_field = f_low in ("电话", "联系电话", "phone", "tel", "手机号")

        if is_email_field and emails:
            add_log("跳过", f"词条[{field}]已命中邮箱 ({emails[0]})，跳过重复检索")
            continue
        if is_site_field and discovered_site:
            extra_results[field] = discovered_site
            continue
        if is_phone_field and phones:
            extra_results[field] = phones[0]
            continue

        fuzzy_groups = split_fuzzy_keyword_groups(kw)
        if is_email_field:
            email_queries = []
            if discovered_site and not is_directory_or_portal_url(discovered_site):
                dom = (urllib.parse.urlparse(discovered_site).hostname or "").lower().lstrip("www.")
                if dom:
                    email_queries.append(f"site:{dom} 邮箱 OR contact OR @")
            for fg in fuzzy_groups[:3]:
                email_queries.append(f'"{company}" {fg}'.strip() if company else fg)
            email_queries = list(dict.fromkeys(email_queries))[:4]
            add_log("多词模糊", f"[{field}] 拆分 {len(email_queries)} 组精确企业+模糊词查询依次检索")

            for q_str in email_queries:
                b_res = run_bing_search_static(q_str, company=company, limit=6)
                logs.extend(b_res.get("logs") or [])
                merge_found_emails(b_res.get("emails"), f"Bing摘要({q_str[:28]})")
                for ph in b_res.get("phones") or []:
                    if ph not in phones:
                        phones.append(ph)
                links = [(r["title"], r["url"]) for r in b_res.get("results") or []]
                if not discovered_site:
                    cand = pick_best_official_site(links)
                    if cand:
                        discovered_site = cand
                        add_log("锁定官网", f"候选官网: {discovered_site}")
                        deep_crawl_official_site(discovered_site, trusted=False)
                if not emails:
                    # 严格只爬非目录/非门户企业站点，绝不再回退去爬 126.com / v.mail.163.com 等目录门户！
                    officials = [(t, u) for t, u in links if not is_directory_or_portal_url(u)]
                    for _, link in officials[:2]:
                        sub_links = scan_url(link, trusted=False)
                        if not emails and sub_links:
                            for sl in sub_links[:2]:
                                scan_url(sl["url"], trusted=False)
                                if emails:
                                    break
                        if emails:
                            break
                time.sleep(0.35)
                if emails:
                    break
        else:
            found_val = ""
            for fg in fuzzy_groups[:3]:
                q_str = f'"{company}" {fg}'.strip() if company else fg
                b_res = run_bing_search_static(q_str, company=company, limit=6)
                logs.extend(b_res.get("logs") or [])
                merge_found_emails(b_res.get("emails"), f"Bing摘要({fg})")
                for ph in b_res.get("phones") or []:
                    if ph not in phones:
                        phones.append(ph)
                links = [(r["title"], r["url"]) for r in b_res.get("results") or []]
                snippets = [r["snippet"] for r in b_res.get("results") or [] if r.get("snippet")]
                time.sleep(0.35)

                if not discovered_site:
                    cand = pick_best_official_site(links)
                    if cand:
                        discovered_site = cand
                        add_log("锁定官网", f"候选官网: {discovered_site}")

                if is_site_field:
                    if discovered_site:
                        found_val = discovered_site
                        break
                elif is_phone_field:
                    if phones:
                        found_val = phones[0]
                        add_log("提取电话", f"[{field}] -> {phones[0]}")
                        break
                else:
                    fg_tokens = [t.strip() for t in re.split(r"[\s,，;；]+", fg) if len(t.strip()) >= 2]
                    for sn in snippets:
                        norm_sn = sn[:60]
                        if norm_sn in used_snippets:
                            continue
                        if not fg_tokens or any(tok.lower() in sn.lower() for tok in fg_tokens):
                            found_val = sn[:160]
                            used_snippets.add(norm_sn)
                            add_log("提取词条", f"[{field}] 命中({fg}): {len(found_val)}字")
                            break
                    if found_val:
                        break
            extra_results[field] = found_val
            if not found_val and not is_site_field:
                add_log("未命中", f"[{field}] 多组模糊词({kw})均未命中，已留空")

    # 按官网域名对最终收集的邮箱做一次优选排序
    if discovered_site and len(emails) > 1:
        pref_dom = (urllib.parse.urlparse(discovered_site).hostname or "").lower().lstrip("www.")
        emails = extract_clean_emails(" ".join(emails), preferred_domain=pref_dom)

    result_row = dict(base_row)
    if "公司" not in result_row and company:
        result_row["公司"] = company
    result_row["email"] = emails[0] if emails else result_row.get("email", "")
    if discovered_site and not is_directory_or_portal_url(discovered_site):
        result_row["官网"] = discovered_site
    for k, v in extra_results.items():
        if k.lower() not in ("email", "邮箱", "联系邮箱"):
            result_row[k] = v

    note_parts = ["站点: 官网+Bing(V3.10)"]
    if emails:
        note_parts.append(f"已抓取邮箱({len(emails)}个)")
        if len(emails) > 1:
            note_parts.append("备选: " + "; ".join(emails[1:4]))
    else:
        note_parts.append("未找到该企业公开邮箱（已严控不乱填无关站点邮箱；可切换企查查/爱企查爬取）")
    if sources:
        note_parts.append(f"来源: {sources[0]}")
    elif discovered_site:
        note_parts.append(f"候选官网: {discovered_site}")
    if phones:
        note_parts.append(f"电话: {phones[0]}")
    hit_custom = [k for k, v in extra_results.items() if v and k not in ("官网", "电话")]
    if hit_custom:
        note_parts.append("已补充: " + "/".join(hit_custom))

    result_row["备注"] = "；".join(note_parts)
    if "cc" not in result_row:
        result_row["cc"] = ""
    result_row["核验日志"] = " | ".join(logs)

    add_log("完成", f"备注已生成 -> {result_row['备注'][:90]}")
    return jsonify({"ok": True, "status": "ok", "siteId": "bing", "row": result_row, "logs": logs})


# ==================== LLM 模型列表、提示词润色、HTML排版 ====================
@app.post("/api/llm-models")
def fetch_llm_models():
    data = request.get_json(force=True)
    api_base = data.get("apiBase", "https://api.deepseek.com").strip()
    api_key = data.get("apiKey", "").strip()
    if not api_key:
        return jsonify({"ok": False, "error": "请先填写 API Key"})

    endpoint = build_models_endpoint(api_base)
    try:
        r = requests.get(endpoint, headers={"Authorization": f"Bearer {api_key}"}, timeout=15)
        if r.status_code != 200:
            return jsonify({"ok": False, "error": format_http_error(r.status_code, r.text)})
        res_json = r.json()
        items = res_json.get("data") or []
        model_ids = sorted({str(m.get("id", "")).strip() for m in items if isinstance(m, dict) and m.get("id")})
        return jsonify({"ok": True, "models": model_ids})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


@app.post("/api/llm-polish-prompt")
def llm_polish_prompt():
    data = request.get_json(force=True)
    api_base = data.get("apiBase", "https://api.deepseek.com").strip()
    api_key = data.get("apiKey", "").strip()
    model = data.get("model", "deepseek-chat").strip()
    raw_prompt = (data.get("rawPrompt") or "").strip()
    check_mode = data.get("checkMode", "dedup")
    target_count = int(data.get("targetCount") or 10)
    custom_fields = data.get("customFields") or ["公司", "官网", "email", "cc", "联系人", "主营业务", "备注"]
    existing_count = int(data.get("existingCount") or 0)
    existing_sample = data.get("existingSample") or []

    if not api_key:
        return jsonify({"ok": False, "error": "请先在「⚙️ 大模型配置」中填写 API Key"})
    if not raw_prompt:
        return jsonify({"ok": False, "error": "请先在输入框里写几句你想让模型做的事"})

    mode_rules = {
        "dedup": f"当前为【严格去重·只找新公司】模式：必须避开已有 {existing_count} 家公司，目标新增约 {target_count} 家全新企业，禁止修改或删除已有记录。",
        "verify": f"当前为【核查/矫正已有表格·严禁新增】模式：只能针对已有 {existing_count} 家公司修正错误字段或补全缺失信息，严禁添加任何不在表内的新公司。",
        "clean": f"当前为【删除/清洗表格·严禁新增】模式：根据用户条件明确列出需要删除的公司名单（delete_companies）或需要清空的错误字段，严禁新增任何企业。",
        "both": f"当前为【核查+删除+拓展】模式：可修正/删除已有表格中的问题行，同时补充约 {target_count} 家新企业。",
    }.get(check_mode, "")

    sample_str = "、".join(existing_sample[:12]) if existing_sample else "暂无"
    system_prompt = (
        "你是专业的 B2B 企业调研 Agent 提示词优化师。\n"
        "请把用户的原始口语化指令，改写成一条清晰、具体、无歧义、可直接发给具备联网与浏览器工具的调研 Agent 执行的中文提示词。\n"
        f"{mode_rules}\n"
        f"可用表格字段：{'、'.join(custom_fields)}\n"
        f"当前表格已有示例公司：{sample_str}\n\n"
        "要求：\n"
        "1. 保留用户的全部真实意图（尤其是删除条件、保留数量、地区/行业限制、矫正规则、需要查官网或企查查/天眼查等平台核验的要求）。\n"
        "2. 明确写清「允许做什么」和「禁止做什么」（例如严禁新增企业、严禁编造邮箱）。\n"
        "3. 直接输出润色后的提示词正文，不要加任何解释、前言或引号。"
    )

    content, usage, err = post_llm_chat(
        api_base, api_key, model,
        [{"role": "system", "content": system_prompt}, {"role": "user", "content": raw_prompt}],
        temperature=0.35, json_mode=False, timeout=45,
    )
    if err:
        return jsonify({"ok": False, "error": err})
    return jsonify({"ok": True, "polished": strip_think_tags(content).strip(), "usage": usage})


@app.post("/api/llm-email-html")
def llm_email_html():
    data = request.get_json(force=True)
    api_base = data.get("apiBase", "https://api.deepseek.com").strip()
    api_key = data.get("apiKey", "").strip()
    model = data.get("model", "deepseek-chat").strip()
    mode = data.get("mode", "generate")
    style_name = data.get("styleName", "商务极简风")
    content = data.get("content", "").strip()
    current_html = data.get("currentHtml", "").strip()
    feedback = data.get("feedback", "").strip()
    errors = data.get("errors") or []
    available_vars = data.get("availableVars") or []

    if not api_key:
        return jsonify({"ok": False, "error": "请先在「AI调研Agent与爬虫 -> 大模型配置」中填写 API Key"})

    vars_tip = ", ".join([f"{{{v}}}" for v in available_vars]) if available_vars else "无"
    system_prompt = (
        "你是专业的 HTML 商业邮件视觉排版专家。\n"
        "严格遵循邮件客户端兼容规范：\n"
        "1. 全部样式必须使用行内 CSS（inline style），禁止使用 <script>、<iframe>、外部 CSS 链接。\n"
        "2. 使用语义清晰的 <div> / <table> 布局，最大宽度建议 640px，适配企业微信邮箱、QQ邮箱、Outlook、Apple Mail。\n"
        "3. 完整保留原文意思及所有模板占位符变量（如 " + vars_tip + "），不要随意删改数字、联系方式与公司名称。\n"
        "4. 只输出可直接粘贴使用的纯 HTML 代码片段，不要输出 ```html 标记或多余解释文字。"
    )

    if mode == "revise":
        err_text = "\n".join([f"- {e}" for e in errors]) if errors else "无语法报错"
        user_prompt = (
            f"请根据以下反馈和格式检查结果，修改现有的 HTML 邮件代码：\n"
            f"【目标风格】：{styleName}\n"
            f"【用户修改意见】：{feedback or '优化视觉层次与排版'}\n"
            f"【源代码检查发现的问题】：\n{err_text}\n\n"
            f"【当前 HTML 源代码】：\n{current_html}"
        )
    else:
        user_prompt = f"请将以下邮件内容排版为【{styleName}】风格的精美 HTML 邮件：\n\n{content}"

    html_out, usage, err = post_llm_chat(
        api_base, api_key, model,
        [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        temperature=0.4, json_mode=False, timeout=90,
    )
    if err:
        return jsonify({"ok": False, "error": err})

    html_out = strip_think_tags(html_out)
    html_out = re.sub(r"^```(?:html)?\s*", "", html_out, flags=re.IGNORECASE)
    html_out = re.sub(r"\s*```$", "", html_out).strip()
    return jsonify({"ok": True, "html": html_out, "usage": usage})


# ==================== 邮件收发（保留 V3.4 全部修复） ====================
def split_emails(raw: str) -> list:
    if not raw:
        return []
    return [x.strip() for x in re.split(r"[,;，；\s]+", str(raw)) if x.strip() and "@" in x]


@app.post("/send")
def send_mail():
    data = request.get_json(force=True)
    sender = data.get("email", "").strip()
    sender_name = (data.get("senderName") or sender).strip()
    auth = data.get("authCode", "").strip()
    smtp_host = (data.get("smtp") or "smtp.exmail.qq.com").strip()
    to_raw = data.get("to", "").strip()
    cc_raw = data.get("cc", "").strip()
    subject = data.get("subject", "")
    html = data.get("html", "")

    if not sender or "@" not in sender or not auth:
        return jsonify({"ok": False, "error": "发件邮箱或密码/客户端专用密码未填写"})

    to_list = split_emails(to_raw)
    if not to_list:
        return jsonify({"ok": False, "error": f"无效的收件人邮箱: {to_raw or '(空)'}"})

    cc_list = split_emails(cc_raw)
    sender_domain = sender.split("@", 1)[1].strip() if "@" in sender else None

    msg = MIMEMultipart("alternative")
    msg["From"] = formataddr((Header(sender_name, "utf-8").encode(), sender))
    msg["To"] = ", ".join(to_list)
    if cc_list:
        msg["Cc"] = ", ".join(cc_list)
    msg["Subject"] = Header(subject, "utf-8")
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=sender_domain)

    plain_text = html_to_visible_text(html) or subject or " "
    msg.attach(MIMEText(plain_text, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    recipients = list(dict.fromkeys(to_list + cc_list))
    last_err = ""
    for attempt in range(2):
        try:
            with smtplib.SMTP_SSL(smtp_host, 465, timeout=45) as server:
                server.login(sender, auth)
                refused = server.sendmail(sender, recipients, msg.as_string())
            if refused:
                detail = "; ".join(f"{addr}: {err}" for addr, err in refused.items())
                print(f"[SEND PARTIAL/REFUSED] {msg['Message-ID']} -> {detail}")
                return jsonify({"ok": False, "error": f"部分或全部收件人被服务器拒收: {detail}"})
            print(f"[SEND OK] {msg['Message-ID']} -> {recipients}")
            return jsonify({"ok": True, "message_id": msg["Message-ID"], "recipients": recipients})
        except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, TimeoutError, OSError) as e:
            last_err = f"{type(e).__name__}: {e}"
            print(f"[SEND RETRY {attempt + 1}] {recipients} -> {last_err}")
            if attempt == 0:
                time.sleep(3)
                continue
        except Exception as e:
            err_str = f"{type(e).__name__}: {e}"
            print(f"[SEND FAIL] {recipients} -> {err_str}")
            return jsonify({"ok": False, "error": err_str})
    return jsonify({"ok": False, "error": f"连接重试后仍失败: {last_err}"})


@app.post("/inbox")
def fetch_inbox():
    data = request.get_json(force=True)
    user = data.get("email", "").strip()
    auth = data.get("authCode", "").strip()
    imap_host = (data.get("imap") or "imap.exmail.qq.com").strip()

    try:
        mail = imaplib.IMAP4_SSL(imap_host, 993)
        mail.login(user, auth)
        mail.select("INBOX")
        _, nums = mail.search(None, "ALL")
        ids = nums[0].split()[-25:][::-1]
        messages = []
        for num in ids:
            _, msg_data = mail.fetch(num, "(BODY.PEEK[HEADER.FIELDS (SUBJECT FROM DATE)])")
            if not msg_data or not isinstance(msg_data[0], tuple) or len(msg_data[0]) < 2:
                continue
            raw = msg_data[0][1]
            m = email.message_from_bytes(raw)
            messages.append({
                "subject": decode_str(m.get("Subject", "")),
                "from": decode_str(m.get("From", "")),
                "date": decode_str(m.get("Date", "")),
            })
        mail.logout()
        return jsonify({"ok": True, "messages": messages})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


if __name__ == "__main__":
    print("==============================================")
    print("  YouDianDuo Web V3.10 Local Server")
    print(f"  Server URL: {URL}")
    print(f"  Playwright ready: {PLAYWRIGHT_AVAILABLE}")
    print("==============================================")
    if os.environ.get("YDD_NO_BROWSER") != "1":
        threading.Thread(target=open_browser_when_ready, daemon=True).start()
    app.run(host="127.0.0.1", port=3789, threaded=True)
