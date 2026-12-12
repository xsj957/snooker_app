# -*- coding: utf-8 -*-
"""统计约球 userList 接口中 nickname 包含 ** 的用户数(按 userId 去重)"""
import json
import urllib.request

URL = "https://api.supervisions.cn/mp/challenge/userList?lang=zh_CN"
TOKEN = ("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJjanNqIiwiaXNzIjoiY2pzaiIsImV4cCI6"
         "MTgyODI2NDMwMCwidXNlcklkIjoiODUzMDFiMjQtMzA2Yi00OWU3LWJiN2MtNmVj"
         "YTNkYjAzZmU5In0.iqs2PWlB74zo-ISKJZ_dQuKC8hg362RHMvKjqKB7Xy4")

def fetch(page_no, page_size=50):
    body = {
        "userId": "85301b24-306b-49e7-bb7c-6eca3db03fe9",
        "pageNo": page_no,
        "pageSize": page_size,
        "sortingFields": [{"field": "distance", "order": "asc"}],
        "latitude": 22.5333194732666,
        "longitude": 113.93041229248047,
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

users = {}   # userId -> nickname, 自动去重
total = None
page = 1
while True:
    d = fetch(page)
    data = d["data"]
    total = data["total"]
    lst = data["list"]
    for u in lst:
        users[u["userId"]] = u.get("nickname")
    if not lst or len(users) >= total:
        break
    page += 1
    if page > 100:  # 防御死循环
        break

masked = [uid for uid, nick in users.items() if nick and "**" in nick]
single_star = [uid for uid, nick in users.items() if nick and "*" in nick and "**" not in nick]

print("接口报告 total      :", total)
print("实际抓取到用户数(去重):", len(users))
print("nickname 含 ** 的用户:", len(masked))
print("nickname 含单个*但无**: ", len(single_star))
print()
print("含**的昵称明细:")
for uid in masked:
    print("  -", users[uid])
