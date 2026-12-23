# -*- coding: utf-8 -*-
"""只读探针：SIT Redis 俱乐部动态键。仅 PING/SCAN/TYPE/TTL/LRANGE/GET/SCARD，无写操作。"""
import io
import json
import re
import sys
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import redis

r = redis.Redis(host="121.40.243.17", port=6379, db=0, password="m903dq2EI822s",
                socket_timeout=15, socket_connect_timeout=15, decode_responses=True)
print("PING:", r.ping())

keys = []
for k in r.scan_iter(match="clubnews*", count=500):
    keys.append(k)
    if len(keys) >= 3000:
        break
print("clubnews* 键总数(扫到上限3000):", len(keys))

pat = Counter()
lists, ids, zans, reads = [], [], [], []
for k in keys:
    if re.match(r"^clubnews:\d+:\d{4}-\d{2}-\d{2}$", k):
        pat["list clubnews:{club}:{date}"] += 1
        lists.append(k)
    elif k.endswith("-id"):
        pat["id 自增"] += 1
        ids.append(k)
    elif ":zan:" in k:
        pat["zan 点赞Set"] += 1
        zans.append(k)
    elif k.startswith("clubnewsReadLLastId:"):
        pat["已读位点"] += 1
        reads.append(k)
    else:
        pat["其他: " + k[:60]] += 1
for p, c in pat.most_common(12):
    print("  %-40s %d" % (p, c))

lists.sort(reverse=True)
print("\n== 最新 5 个动态 List 键 + TTL + 长度:")
for k in lists[:5]:
    print("  %s  ttl=%s  len=%s" % (k, r.ttl(k), r.llen(k)))

types = Counter()
video_samples, text_samples = [], []
fieldsets = defaultdict(set)
for k in lists[:40]:
    try:
        items = r.lrange(k, 0, 199)
    except Exception as e:
        print("  LRANGE fail", k, e)
        continue
    for raw in items:
        try:
            parsed = json.loads(raw)
        except Exception:
            continue
        elems = parsed if isinstance(parsed, list) else [parsed]
        for it in elems:
            if not isinstance(it, dict):
                continue
            t = it.get("type")
            types[t] += 1
            fieldsets[t].update(it.keys())
            if t in (60, 61, 62) and len(video_samples) < 4:
                video_samples.append((k, it))
            if t not in (60, 61, 62) and len(text_samples) < 2:
                text_samples.append((k, it))
print("\n== 动态 type 分布(抽样40个List):", dict(types))
print("== 各 type 字段集:")
for t, fs in sorted(fieldsets.items(), key=lambda x: (x[0] is None, x[0])):
    print("  type=%s: %s" % (t, sorted(fs)))
print("\n== 视频类样例:")
for k, it in video_samples:
    print("  [%s] %s" % (k, json.dumps(it, ensure_ascii=False)[:600]))
print("\n== 文字类样例:")
for k, it in text_samples:
    print("  [%s] %s" % (k, json.dumps(it, ensure_ascii=False)[:400]))

print("\n== 已读位点样例:")
for k in sorted(reads, reverse=True)[:3]:
    print("  %s = %s ttl=%s" % (k, r.get(k), r.ttl(k)))
print("== 点赞Set样例:")
for k in zans[:3]:
    print("  %s scard=%s ttl=%s" % (k, r.scard(k), r.ttl(k)))

asked = []
for k in r.scan_iter(match="clubnews:video:asked:*", count=500):
    asked.append(k)
    if len(asked) >= 100:
        break
print("\n== clubnews:video:asked:* 键数:", len(asked))
for k in asked[:5]:
    print("  %s = %s ttl=%s" % (k, r.get(k), r.ttl(k)))

top = []
for k in r.scan_iter(match="clubtop:Max:*", count=500):
    top.append(k)
    if len(top) >= 200:
        break
print("\nclubtop:Max:* 键数:", len(top))
for k in sorted(top, reverse=True)[:3]:
    v = r.get(k)
    print("  %s ttl=%s val=%s" % (k, r.ttl(k), (v or "")[:300]))
