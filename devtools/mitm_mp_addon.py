#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mitmproxy addon：小程序 HTTPS 抓包 → 过滤业务域名 → 终端摘要 + JSONL 落盘

由 capture_mp.py 以 `mitmdump -s 本文件` 方式加载，依赖环境变量：
  MP_TARGET_HOSTS  逗号分隔的业务域名白名单（空 = 不过滤，记录全部）
  MP_OUT_PATH      JSONL 输出文件路径
  MP_SHOW_POLL     0/1 是否显示轮询类接口（埋点等），默认 1
"""

import os
import sys
import json
from datetime import datetime

# 复用 devtools.server 的接口中文注释表 / 环境识别（in-process 加载时通常已可用）
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)
try:
    from devtools.server import API_DESC, detect_env, get_env_label, extract_path
except Exception:  # 独立运行兜底：没有注释表也能正常抓包
    API_DESC, detect_env, get_env_label = {}, (lambda u: "unknown"), (lambda e: e)
    def extract_path(uri):
        from urllib.parse import urlparse
        return urlparse(uri).path

TARGET_HOSTS = {h.strip().lower() for h in os.environ.get("MP_TARGET_HOSTS", "").split(",") if h.strip()}
OUT_PATH = os.environ.get("MP_OUT_PATH", "")
SHOW_POLL = os.environ.get("MP_SHOW_POLL", "1") != "0"
POLL_PATHS = {"/mp/event/track", "/mp/app/domestic/version/check", "/mp/app/version/check"}

MAX_BODY_CHARS = 200_000          # 单条 body 落盘上限，防止视频/大 JSON 撑爆文件
_TEXT_CTAINS = ("json", "text", "xml", "html", "javascript", "urlencoded")

_count = 0


def _is_text(ct):
    ct = (ct or "").lower()
    return any(k in ct for k in _TEXT_CTAINS)


def _body_text(part):
    """尽力提取文本 body；二进制/被流式转发的返回占位说明"""
    try:
        ct = part.headers.get("content-type", "")
        if not _is_text(ct):
            return f"[binary {ct or '?'} {len(part.content or b'')}B]", False, ct
        txt = part.get_text(strict=False)
        if txt is None:
            return "[streamed]", False, ct
        trunc = len(txt) > MAX_BODY_CHARS
        return (txt[:MAX_BODY_CHARS] if trunc else txt), trunc, ct
    except Exception as e:
        return f"[read failed: {e}]", False, ""


def response(flow):
    host = (flow.request.pretty_host or "").lower()
    path = extract_path(flow.request.url)
    if TARGET_HOSTS and host not in TARGET_HOSTS:
        return
    if not SHOW_POLL and path in POLL_PATHS:
        return

    global _count
    _count += 1

    req, resp = flow.request, flow.response
    req_body, req_trunc, _ = _body_text(req)
    resp_body, resp_trunc, resp_ct = _body_text(resp)
    dur_ms = None
    try:
        if resp.timestamp_end and req.timestamp_start:
            dur_ms = round((resp.timestamp_end - req.timestamp_start) * 1000)
    except Exception:
        pass

    env = detect_env(req.url)
    api = API_DESC.get(path, "")
    ts = datetime.now().strftime("%H:%M:%S")
    size = len(resp.content) if resp.content else 0
    poll_tag = " (轮询)" if path in POLL_PATHS else ""
    name_tag = f"  {api}" if api else ""
    print(f"[{_count:>4}] {ts} {req.method:<6} {path}  → {resp.status_code}  "
          f"{size}B  {dur_ms if dur_ms is not None else '?'}ms  "
          f"[{get_env_label(env)}]{name_tag}{poll_tag}")

    rec = {
        "idx": _count,
        "ts": datetime.now().isoformat(timespec="milliseconds"),
        "env": env,
        "method": req.method,
        "url": req.url,
        "host": host,
        "path": path,
        "api": api,
        "status": resp.status_code,
        "dur_ms": dur_ms,
        "req_headers": dict(req.headers),
        "req_body": req_body,
        "req_body_truncated": req_trunc,
        "resp_headers": dict(resp.headers),
        "resp_content_type": resp_ct,
        "resp_body": resp_body,
        "resp_body_truncated": resp_trunc,
        "resp_size": size,
    }
    if OUT_PATH:
        try:
            with open(OUT_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
        except Exception as e:
            print(f"  !! 写入 JSONL 失败: {e}")


def error(flow):
    """请求失败（连接被拒/TLS 校验失败等）也要可见——排查证书问题时关键"""
    host = (flow.request.pretty_host or "").lower() if flow.request else ""
    if TARGET_HOSTS and host not in TARGET_HOSTS:
        return
    if flow.error:
        print(f"[!!!!] {flow.request.method if flow.request else '?'} https://{host}"
              f"{extract_path(flow.request.url) if flow.request else ''}  ✗ {flow.error.msg}")
