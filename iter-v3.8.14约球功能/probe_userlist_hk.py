# -*- coding: utf-8 -*-
"""用港澳坐标调约球 userList,观察 city/county/town/locationDesc 实际返回。

token 经环境变量 API_TOKEN 传入。
"""
import json
import os
import urllib.error
import urllib.request

URL = "https://api.supervisions.cn/mp/challenge/userList?lang=zh_CN"
TOKEN = "".join(os.environ.get("API_TOKEN", "").split())
if not TOKEN:
    raise SystemExit("请先设置环境变量 API_TOKEN")

POINTS = [
    ("香港-中环", 22.2793, 114.1628),
    ("香港-九龙", 22.3167, 114.1700),
    ("澳门-半岛", 22.1987, 113.5439),
    ("深圳-福田", 22.5431, 114.0579),
]


def fetch(lat, lng, page_no=1, page_size=10):
    body = {
        "userId": "85301b24-306b-49e7-bb7c-6eca3db03fe9",
        "pageNo": page_no,
        "pageSize": page_size,
        "sortingFields": [{"field": "distance", "order": "asc"}],
        "latitude": lat,
        "longitude": lng,
    }
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + TOKEN,
                 "Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


for name, lat, lng in POINTS:
    print("\n=== %s (%.4f, %.4f) ===" % (name, lat, lng))
    try:
        data = fetch(lat, lng)["data"]
    except urllib.error.HTTPError as e:
        print("  HTTP", e.code, e.read().decode("utf-8", "replace")[:300])
        continue
    except Exception as e:
        print("  请求失败:", e)
        continue
    print("  total=%s, 本页=%d" % (data.get("total"), len(data.get("list") or [])))
    for u in (data.get("list") or [])[:10]:
        print("  id=%-7s %6.1fkm city=%-8r county=%-8r town=%-8r desc=%r" % (
            u.get("id"), (u.get("distance") or 0) / 1000,
            u.get("city"), u.get("county"), u.get("town"),
            u.get("locationDesc")))