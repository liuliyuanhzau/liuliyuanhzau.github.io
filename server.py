#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
访问统计后端 — 学术主页 IP 属地追踪
======================================
功能：
  POST /api/visit   接收前端上报的访客信息，写入 JSONL 日志，返回当前统计数据
  GET  /api/stats   返回完整统计数据
  GET  /api/logs    返回最新 N 条原始访问记录（?n=50）

运行：
  python3 server.py                 # 默认 0.0.0.0:8765
  python3 server.py --port 9000     # 自定义端口
  python3 server.py --host 127.0.0.1

依赖：Python 3.8+，纯标准库，无需 pip install 任何第三方包。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import ssl
import socket
import threading
import urllib.request
import urllib.error
from collections import Counter
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ------------------- 配置 -------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")
LOG_FILE = os.path.join(DATA_DIR, "visits.jsonl")
STATS_CACHE_FILE = os.path.join(DATA_DIR, "stats_cache.json")

# 静态文件根目录（托管学术主页 index.html）
STATIC_DIR = SCRIPT_DIR

# 允许前端域名，* 代表允许所有（GitHub Pages 个人站点使用 * 足够）
CORS_ALLOW_ORIGIN = "*"

# 静态文件 MIME 类型映射
_MIME = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
}

# IP 归属地后端接口（免费 HTTPS，无需 Key）—— 备用链式降级
GEO_PROVIDERS = [
    # 1) ipwho.is - 10k/月免费，HTTPS，直出 JSON
    ("ipwho.is", "https://ipwho.is/{ip}?lang=en"),
    # 2) ipapi.co - 30k/月免费
    ("ipapi.co", "https://ipapi.co/{ip}/json/"),
]

# 请求超时
HTTP_TIMEOUT = 8

# 锁：写日志 & 写缓存时使用
_write_lock = threading.Lock()
_cache_lock = threading.Lock()
_stats_cache = None        # type: dict | None
_cache_dirty = False       # 有新写入但未聚合


# ------------------- 工具 -------------------
def ensure_data_dir():
    if not os.path.isdir(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)
        print(f"[init] 日志目录已创建: {DATA_DIR}", file=sys.stderr)


def china_tz_now() -> datetime:
    return datetime.now(timezone(timedelta(hours=8)))


def iso_now() -> str:
    return china_tz_now().isoformat()


def today_str() -> str:
    return china_tz_now().strftime("%Y-%m-%d")


def _do_http_json(url: str) -> dict:
    """极简 HTTPS GET → JSON，纯标准库。失败抛异常。"""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "VisitTracker/1.0 (+https://liuliyuanhzau.github.io)",
            "Accept": "application/json",
        },
        method="GET",
    )
    # 默认 SSL 上下文（验证证书）
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT, context=ctx) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        return json.loads(body)


def lookup_geo(ip: str) -> dict:
    """链式调用多个 provider，任一成功即返回归一化后的 geo dict。"""
    if not ip or ip in ("127.0.0.1", "::1", "localhost"):
        # 本地回环查不到，直接返回模拟结构避免浪费额度
        return {
            "ip": ip,
            "country": "Localhost",
            "countryCode": "",
            "region": "",
            "city": "",
            "org": "Loopback",
        }

    last_err = None
    for name, url_tpl in GEO_PROVIDERS:
        url = url_tpl.format(ip=ip)
        try:
            data = _do_http_json(url)
            if name == "ipwho.is":
                if not data.get("success", True):
                    # 付费才出现的失败，尝试降级读字段
                    if not data.get("ip"):
                        raise ValueError(data.get("message") or "ipwho.is returned failure")
                return {
                    "ip": data.get("ip") or ip,
                    "country": data.get("country") or data.get("country_name") or "",
                    "countryCode": data.get("country_code") or "",
                    "region": data.get("region") or data.get("region_name") or "",
                    "city": data.get("city") or "",
                    "org": (data.get("connection") or {}).get("org")
                           or data.get("organisation") or data.get("isp") or "",
                    "timezone": (data.get("timezone") or {}).get("id") if isinstance(data.get("timezone"), dict)
                                else (data.get("timezone") or ""),
                    "lat": data.get("latitude"),
                    "lon": data.get("longitude"),
                    "_provider": name,
                }
            elif name == "ipapi.co":
                if data.get("error"):
                    raise ValueError(data.get("reason") or "ipapi.co error")
                return {
                    "ip": data.get("ip") or ip,
                    "country": data.get("country_name") or "",
                    "countryCode": data.get("country_code") or "",
                    "region": data.get("region") or "",
                    "city": data.get("city") or "",
                    "org": data.get("org") or data.get("isp") or "",
                    "timezone": data.get("timezone") or "",
                    "lat": data.get("latitude"),
                    "lon": data.get("longitude"),
                    "_provider": name,
                }
        except Exception as e:  # pragma: no cover
            last_err = f"{name}: {e!s}"
            print(f"[geo] {last_err} — try next provider", file=sys.stderr)
            continue

    # 全部失败
    print(f"[geo] all providers failed; last: {last_err}", file=sys.stderr)
    return {
        "ip": ip, "country": "", "countryCode": "", "region": "", "city": "",
        "org": "", "_error": last_err,
    }


# ------------------- 日志 / 统计 -------------------
def append_log(record: dict) -> None:
    """线程安全地追加一行 JSONL，写后立即 flush。"""
    with _write_lock:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
    global _cache_dirty
    with _cache_lock:
        _cache_dirty = True


def load_all_records(limit: int | None = None):
    """从 JSONL 文件读取所有记录（失败行跳过）。"""
    if not os.path.isfile(LOG_FILE):
        return []
    records = []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
            if limit and len(records) >= limit:
                break
    return records


def _loc_name(geo: dict) -> str:
    parts = []
    if geo.get("country"):
        parts.append(geo["country"])
    if geo.get("region") and geo["region"] != geo.get("country"):
        parts.append(geo["region"])
    if geo.get("city") and geo["city"] != geo.get("region"):
        parts.append(geo["city"])
    return " · ".join(parts) if parts else (geo.get("org") or "Unknown")


def compute_stats(records: list[dict]) -> dict:
    total = len(records)
    today = today_str()
    today_count = sum(1 for r in records if r.get("date") == today)
    uniq_ips = set(r.get("ip") for r in records if r.get("ip"))
    loc_counter: Counter = Counter()
    country_counter: Counter = Counter()
    for r in records:
        geo = r.get("geo") or {}
        loc_counter[_loc_name(geo)] += 1
        if geo.get("country"):
            country_counter[geo["country"]] += 1

    top_locs = [
        {"name": name, "count": cnt}
        for name, cnt in loc_counter.most_common(10)
    ]
    top_countries = [
        {"name": name, "count": cnt}
        for name, cnt in country_counter.most_common(10)
    ]

    # 最近 7 天趋势
    day_counter: Counter = Counter()
    for r in records:
        if r.get("date"):
            day_counter[r["date"]] += 1
    last7 = []
    base = china_tz_now().date()
    for i in range(6, -1, -1):
        d = (base - timedelta(days=i)).isoformat()
        last7.append({"date": d, "count": day_counter.get(d, 0)})

    return {
        "totalVisits": total,
        "todayVisits": today_count,
        "uniqueIPs": len(uniq_ips),
        "topLocations": top_locs,
        "topCountries": top_countries,
        "last7Days": last7,
        "generatedAt": iso_now(),
    }


def get_or_compute_stats(force: bool = False) -> dict:
    """带内存缓存的统计，有新写入时标记 dirty 后下一次重新计算。"""
    global _stats_cache, _cache_dirty
    with _cache_lock:
        if _stats_cache is None or _cache_dirty or force:
            records = load_all_records()
            _stats_cache = compute_stats(records)
            _cache_dirty = False
            # 异步落盘缓存（可选）
            try:
                with open(STATS_CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump(_stats_cache, f, ensure_ascii=False, indent=2)
            except OSError:
                pass
        return _stats_cache


# ------------------- HTTP Handler -------------------
class VisitHandler(BaseHTTPRequestHandler):
    server_version = "VisitTracker/1.0"

    # ---- 基础工具 ----
    def log_message(self, fmt, *args):  # 覆盖默认的 stderr 日志格式
        msg = "%s - - [%s] %s" % (
            self.address_string(),
            self.log_date_time_string(),
            fmt % args,
        )
        print(msg, file=sys.stderr)

    def _get_real_ip(self) -> str:
        """从 X-Forwarded-For / X-Real-IP 取真实客户端 IP，透传反代场景。"""
        xff = self.headers.get("X-Forwarded-For", "")
        if xff:
            first = xff.split(",")[0].strip()
            if first:
                return first
        xri = self.headers.get("X-Real-IP", "")
        if xri:
            return xri.strip()
        ip = self.client_address[0] if self.client_address else ""
        # threaded server 的 client_address 通常可用
        if not ip and hasattr(self, "request"):
            try:
                ip = self.request.getpeername()[0]
            except Exception:
                ip = ""
        return ip

    def _send_cors_headers(self, extra_methods: str = "GET,POST,OPTIONS"):
        self.send_header("Access-Control-Allow-Origin", CORS_ALLOW_ORIGIN)
        self.send_header("Access-Control-Allow-Methods", extra_methods)
        self.send_header("Access-Control-Allow-Headers",
                         "Content-Type, Authorization, X-Requested-With")
        self.send_header("Access-Control-Max-Age", "86400")

    def _json_response(self, status: int, payload: dict,
                       extra_headers: dict[str, str] | None = None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors_headers()
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return None
        try:
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return None

    # ---- 路由 ----
    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        # 简易路由（不依赖 urllib.parse 也行，但更清晰）
        path = self.path.split("?", 1)[0]
        if path == "/api/stats":
            stats = get_or_compute_stats()
            self._json_response(200, {"ok": True, "stats": stats})
            return
        if path == "/api/logs":
            # ?n=50
            qs = self.path.split("?", 1)[1] if "?" in self.path else ""
            n = 50
            for kv in qs.split("&"):
                if kv.startswith("n="):
                    try:
                        n = max(1, min(500, int(kv[2:])))
                    except ValueError:
                        pass
            recs = load_all_records()
            latest = recs[-n:] if len(recs) > n else recs
            latest_reversed = list(reversed(latest))
            self._json_response(200, {"ok": True, "count": len(latest_reversed),
                                      "records": latest_reversed})
            return
        if path in ("/health", "/healthz"):
            body = (
                "Visit Tracker is running.\n"
                f"Log file: {LOG_FILE}\n"
                f"Records on disk: {len(load_all_records())}\n"
                f"Generated: {iso_now()}\n"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(body)
            return
        # 静态文件托管（含根路径 / → index.html）
        if self._serve_static(path):
            return
        self._json_response(404, {"ok": False, "error": "Not Found", "path": path})

    # ---- 静态文件 ----
    def _serve_static(self, path: str) -> bool:
        """返回 True 表示已完成响应。"""
        # 禁止路径穿越
        raw = path.lstrip("/")
        # 处理百分号编码（简单版，够用）
        try:
            from urllib.parse import unquote
            raw = unquote(raw)
        except Exception:
            pass
        if ".." in raw.split("/") or raw.startswith("/") or raw.startswith("data/"):
            # data 目录是私有日志，不暴露
            self._json_response(403, {"ok": False, "error": "Forbidden"})
            return True
        if raw == "" or raw.endswith("/"):
            raw += "index.html"
        fs_path = os.path.abspath(os.path.join(STATIC_DIR, raw))
        if not fs_path.startswith(os.path.abspath(STATIC_DIR)):
            self._json_response(403, {"ok": False, "error": "Forbidden"})
            return True
        if not os.path.isfile(fs_path):
            return False  # 交给上层 404
        ext = os.path.splitext(fs_path)[1].lower()
        ctype = _MIME.get(ext, "application/octet-stream")
        try:
            st = os.stat(fs_path)
            with open(fs_path, "rb") as f:
                body = f.read()
        except OSError:
            self._json_response(500, {"ok": False, "error": "Read file failed"})
            return True
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Last-Modified", self.date_time_string(int(st.st_mtime)))
        self.send_header("Cache-Control", "public, max-age=0")  # 开发时禁用强缓存
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)
        return True

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/visit":
            self._handle_visit()
            return
        self._json_response(404, {"ok": False, "error": "Not Found", "path": path})

    def _handle_visit(self):
        # 1) 读前端上报体
        payload = self._read_json_body() or {}
        geo_front = payload.get("geo") or {}
        client = payload.get("client") or {}
        ts_ms = payload.get("ts")

        # 2) 真实客户端 IP（服务器端视角）—— 信任反代 XFF；这也用于二次 geo 查询兜底
        real_ip = self._get_real_ip()

        # 3) 选 geo：优先前端（省额度），缺失字段则服务端补查
        geo_final = dict(geo_front) if isinstance(geo_front, dict) else {}
        # 如果前端没给 IP（两个 API 都失败），或 IP 和服务器视角不一致（少见，可能是缓存），
        # 以服务器端 real_ip 为准再查一次
        if not geo_final.get("ip") or not (geo_final.get("country") or geo_final.get("city")):
            svc_geo = lookup_geo(real_ip)
            # 合并：缺失字段才覆盖
            for k, v in svc_geo.items():
                if not geo_final.get(k) and v not in (None, ""):
                    geo_final[k] = v
            if not geo_final.get("ip"):
                geo_final["ip"] = real_ip
        # 信任服务器拿到的真实 IP（前端传的可能是 NAT 内的；但此架构前端走外网查公网 IP，所以一致）
        geo_final["ip"] = geo_final.get("ip") or real_ip

        # 4) 构造日志记录
        dt = china_tz_now()
        record = {
            "ts": ts_ms or int(dt.timestamp() * 1000),
            "date": dt.strftime("%Y-%m-%d"),
            "time": dt.strftime("%H:%M:%S"),
            "iso": dt.isoformat(),
            "ip": geo_final.get("ip") or real_ip,
            "realIp": real_ip,
            "geo": geo_final,
            "client": client,
            "ua": self.headers.get("User-Agent", ""),
            "referer": self.headers.get("Referer", ""),
            "acceptLang": self.headers.get("Accept-Language", ""),
            "locationName": _loc_name(geo_final),
        }
        try:
            append_log(record)
        except OSError as e:
            print(f"[error] failed to write log: {e!r}", file=sys.stderr)
            self._json_response(500, {"ok": False, "error": f"log write failed: {e!r}"})
            return

        # 5) 返回给前端：当前访客属地 + 全量统计
        stats = get_or_compute_stats()
        self._json_response(200, {
            "ok": True,
            "visitor": geo_final,
            "stats": stats,
        })


# ------------------- 入口 -------------------
def main():
    ap = argparse.ArgumentParser(description="Academic Homepage Visit Tracker Backend")
    ap.add_argument("--host", default="0.0.0.0", help="Listen address (default: 0.0.0.0)")
    ap.add_argument("--port", type=int, default=8765, help="Listen port (default: 8765)")
    args = ap.parse_args()

    ensure_data_dir()

    # 预热：启动时载入一次日志，生成缓存
    recs = load_all_records()
    global _stats_cache
    _stats_cache = compute_stats(recs)
    print(f"[init] 已加载历史记录 {len(recs)} 条 | 日志文件: {LOG_FILE}",
          file=sys.stderr)
    print(f"[init] 累计访问 {_stats_cache['totalVisits']} 次 | 独立IP {_stats_cache['uniqueIPs']}",
          file=sys.stderr)

    server = ThreadingHTTPServer((args.host, args.port), VisitHandler)
    # 允许地址重用
    server.allow_reuse_address = True
    url = f"http://{args.host}:{args.port}"
    if args.host == "0.0.0.0":
        url = f"http://localhost:{args.port}"
    print(f"\n✅ Visit Tracker listening on {args.host}:{args.port}  ({url})",
          file=sys.stderr)
    print(f"   /api/visit  →  上报+返回统计    POST", file=sys.stderr)
    print(f"   /api/stats  →  查询统计          GET", file=sys.stderr)
    print(f"   /api/logs?n=50  →  最新访问记录  GET\n", file=sys.stderr)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[bye] Received SIGINT, shutting down.", file=sys.stderr)
        server.server_close()


if __name__ == "__main__":
    main()
