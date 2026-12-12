# -*- coding: utf-8 -*-
"""统计 userList 接口中"只有城市、没有区/街道"的用户(深圳坐标,全量翻页)"""
import json
import os
import urllib.request
from collections import Counter

URL = "https://api.supervisions.cn/mp/challenge/userList?lang=zh_CN"
# token 不落盘,运行时通过环境变量 API_TOKEN 传入
TOKEN = os.environ.get("API_TOKEN", "")
if not TOKEN:
    raise SystemExit("请先设置环境变量 API_TOKEN")
LAT, LNG = 22.54286003112793, 114.05956268310547  # 广州

def fetch(page_no, page_size=50):
    body = {
        "userId": "85301b24-306b-49e7-bb7c-6eca3db03fe9",
        "pageNo": page_no,
        "pageSize": page_size,
        "sortingFields": [{"field": "distance", "order": "asc"}],
        "latitude": LAT,
        "longitude": LNG,
    }
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

users = {}
total = None
page = 1
stuck = 0
while True:
    data = fetch(page)["data"]
    total = data["total"]
    before = len(users)
    print("page %d: 本页 %d 条, 累计 %d / total %d" % (page, len(data["list"]), before, total), flush=True)
    for u in data["list"]:
        users[u["userId"]] = u
    if len(users) == before and before > 0:
        stuck += 1
        if stuck >= 2:
            print("!!! 警告: 翻页不前进(pageNo 被服务端忽略), 中止抓取, 当前数据不可信", flush=True)
            break
    else:
        stuck = 0
    if not data["list"] or len(users) >= total or page > 200:
        break
    page += 1

city_only = [u for u in users.values() if u.get("city") and not u.get("county") and not u.get("town")]
has_county = [u for u in users.values() if u.get("county")]
no_loc = [u for u in users.values() if not u.get("city") and not u.get("county")]

print("接口 total            :", total)
print("实际抓取(去重)        :", len(users))
print()
print(">>> 只有城市、无区/街道 :", len(city_only))
print("    有区信息            :", len(has_county))
print("    城市也没有(定位缺失) :", len(no_loc))
print()
print("按城市分布(只有城市无区的):")
for city, n in Counter(u["city"] for u in city_only).most_common():
    print("  -", city, n)
print()
print("全部用户的 city/county/town 组合分布:")
combo = Counter(
    ("city" if u.get("city") else "-") + "/" +
    ("county" if u.get("county") else "-") + "/" +
    ("town" if u.get("town") else "-")
    for u in users.values())
for k, n in combo.most_common():
    print("  city/区/街道 = %-16s %d" % (k, n))
print()
print("明细:")
for u in sorted(city_only, key=lambda x: x["distance"]):
    print("  id=%-7s 距%.1fkm %s | %s | 活跃:%s" % (
        u["id"], u["distance"] / 1000, u.get("nickname") or "(无昵称)",
        u.get("locationDesc"), u.get("lastActiveTimeDesc") or "-"))
