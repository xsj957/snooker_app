# -*- coding: utf-8 -*-
"""遍历广东省内城市坐标(取自 _knowledge/技术知识/全国城市经纬度坐标参照表.md),
统计约球 userList 中"只有城市、无区/街道"用户,输出 HTML 报告。

口径:city_only = city 非空且 county、town 均为空;
     断层     = town 有值但 county 为空(疑似区划解析丢失);
每城最多抓 3 轮,卡死(翻页不前进)则重试,取抓取量最大的一轮。
token 经环境变量 API_TOKEN 传入,不落盘。
"""
import datetime
import html
import json
import os
import urllib.error
import urllib.request
from collections import Counter

URL = "https://api.supervisions.cn/mp/challenge/userList?lang=zh_CN"
# 去除可能因粘贴换行混入的空白字符
TOKEN = "".join(os.environ.get("API_TOKEN", "").split())
if not TOKEN:
    raise SystemExit("请先设置环境变量 API_TOKEN")

# (城市, 纬度, 经度) —— WGS-84 市中心,来自坐标参照表
CITIES = [
    ("广州市", 23.1291, 113.2644),
    ("深圳市", 22.5431, 114.0579),
    ("佛山市", 23.0218, 113.1219),
    ("东莞市", 23.0430, 113.7633),
    ("珠海市", 22.2710, 113.5767),
    ("湛江市", 21.2707, 110.3594),
]

MAX_ROUNDS = 3
PAGE_SIZE = 50
MAX_PAGES = 200


def fetch(lat, lng, page_no):
    body = {
        "userId": "85301b24-306b-49e7-bb7c-6eca3db03fe9",
        "pageNo": page_no,
        "pageSize": PAGE_SIZE,
        "sortingFields": [{"field": "distance", "order": "asc"}],
        "latitude": lat,
        "longitude": lng,
    }
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + TOKEN,
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def collect_once(lat, lng, tag):
    """抓一个城市一轮,返回 dict(结果)"""
    users = {}
    total_first = total_last = None
    page = 1
    stuck = 0
    stuck_abort = False
    page_log = []
    error = None
    while True:
        try:
            data = fetch(lat, lng, page)["data"]
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                body = ""
            error = "HTTP %d %s | %s" % (e.code, e.reason, body)
            print("    响应体: %s" % body, flush=True)
            break
        except Exception as e:  # 其他网络错误,本轮作废
            error = "%s: %s" % (type(e).__name__, e)
            print("    [%s] 第 %d 页请求失败: %s" % (tag, page, error), flush=True)
            break
        total_last = data["total"]
        if total_first is None:
            total_first = total_last
        lst = data["list"]
        before = len(users)
        for u in lst:
            users[u["userId"]] = u
        page_log.append((page, len(lst), len(users), total_last))
        if len(users) == before and before > 0:
            stuck += 1
            if stuck >= 2:
                stuck_abort = True
                break
        else:
            stuck = 0
        if not lst or len(users) >= (total_last or 0) or page >= MAX_PAGES:
            break
        page += 1
    complete = (not stuck_abort and not error
                and total_last is not None and len(users) >= total_last)
    return {"users": users, "total_first": total_first, "total_last": total_last,
            "stuck": stuck_abort, "error": error, "complete": complete,
            "page_log": page_log}


def stats(run):
    users = run["users"]
    city_only = [u for u in users.values()
                 if u.get("city") and not u.get("county") and not u.get("town")]
    broken = [u for u in users.values()
              if u.get("town") and not u.get("county")]
    no_loc = [u for u in users.values()
              if not u.get("city") and not u.get("county") and not u.get("town")]
    combo = Counter(
        ("city" if u.get("city") else "-") + "/" +
        ("county" if u.get("county") else "-") + "/" +
        ("town" if u.get("town") else "-")
        for u in users.values())
    claimed_city = Counter(u["city"] for u in city_only)
    return city_only, broken, no_loc, combo, claimed_city


results = []
for name, lat, lng in CITIES:
    print("=== %s (%.4f, %.4f) ===" % (name, lat, lng), flush=True)
    best = None
    for rnd in range(1, MAX_ROUNDS + 1):
        run = collect_once(lat, lng, "%s R%d" % (name, rnd))
        n = len(run["users"])
        print("  第 %d 轮: 抓到 %d 条, total %s→%s, 卡死=%s, 完整=%s" % (
            rnd, n, run["total_first"], run["total_last"],
            run["stuck"], run["complete"]), flush=True)
        if best is None or n > len(best["users"]):
            best = run
        if run["complete"]:
            break
    best["rounds"] = rnd
    best["name"] = name
    results.append(best)

# ---------- 生成 HTML ----------
now = datetime.datetime.now().strftime("%Y%m%d_%H%M")
out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "广东约球用户城市统计-%s.html" % now)


def esc(x):
    return html.escape(str(x if x is not None else "-"))


def badge(run):
    if run["complete"] and run["total_first"] == run["total_last"]:
        return '<span class="ok">可信(全量)</span>'
    if run["complete"]:
        return '<span class="part">全量但 total 波动</span>'
    if run["stuck"]:
        return '<span class="bad">不可信(翻页卡死)</span>'
    if run["error"]:
        return '<span class="bad">请求出错</span>'
    return '<span class="part">部分数据</span>'


def detail_table(users, cols):
    if not users:
        return "<p class='none'>（无）</p>"
    head = "".join("<th>%s</th>" % c for c, _ in cols)
    rows = []
    for u in sorted(users, key=lambda x: x.get("distance") or 0):
        tds = []
        for _, fn in cols:
            tds.append("<td>%s</td>" % fn(u))
        rows.append("<tr>%s</tr>" % "".join(tds))
    return ("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>"
            % (head, "".join(rows)))


COLS = [
    ("ID", lambda u: esc(u.get("id"))),
    ("距离", lambda u: "%.1f km" % ((u.get("distance") or 0) / 1000)),
    ("昵称", lambda u: esc(u.get("nickname") or "(无昵称)")),
    ("位置", lambda u: esc(u.get("locationDesc"))),
    ("city", lambda u: esc(u.get("city"))),
    ("county", lambda u: esc(u.get("county"))),
    ("town", lambda u: esc(u.get("town"))),
    ("最近活跃", lambda u: esc(u.get("lastActiveTimeDesc"))),
]

sum_rows = []
city_sections = []
for run in results:
    users = run["users"]
    city_only, broken, no_loc, combo, claimed = stats(run)
    total = run["total_last"] or 0
    cover = (100.0 * len(users) / total) if total else 0.0
    sum_rows.append(
        "<tr><td>%s</td><td>%s → %s</td><td>%d</td><td>%.0f%%</td>"
        "<td class='%s'>%d</td><td>%d</td><td>%d</td><td>%s</td></tr>" % (
            esc(run["name"]), run["total_first"], run["total_last"],
            len(users), cover,
            "hot" if city_only else "zero", len(city_only),
            len(broken), len(no_loc), badge(run)))

    combo_rows = "".join(
        "<tr><td>%s</td><td>%d</td></tr>" % (k, n)
        for k, n in combo.most_common())
    claimed_rows = ("".join("<li>%s × %d</li>" % (esc(c), n)
                            for c, n in claimed.most_common())
                    or "<li>（无）</li>")
    pagelog = "".join("<tr><td>%d</td><td>%d</td><td>%d</td><td>%s</td></tr>" % p
                      for p in run["page_log"])
    city_sections.append("""
<h2>%(name)s <small>%(lat).4f, %(lng).4f · 共抓 %(rounds)d 轮</small></h2>
<p>接口 total: <b>%(tf)s → %(tl)s</b> ｜ 实抓去重 <b>%(got)d</b> ｜ %(badge)s</p>
<h3>「只有城市、无区/街道」：%(nco)d 人</h3>
%(codetail)s
<h3>「有街道、无区」断层：%(nbr)d 人</h3>
%(brdetail)s
<h3>完全无定位：%(nnl)d 人</h3>
<h3>city/区/街道 组合分布</h3>
<table><thead><tr><th>组合</th><th>人数</th></tr></thead><tbody>%(combo)s</tbody></table>
<h3>city_only 用户自报城市</h3><ul>%(claimed)s</ul>
<details><summary>翻页明细（页号/本页条数/累计/total）</summary>
<table><thead><tr><th>页</th><th>本页</th><th>累计</th><th>total</th></tr></thead>
<tbody>%(pagelog)s</tbody></table></details>
""" % {
        "name": esc(run["name"]), "lat": [c for c in CITIES if c[0] == run["name"]][0][1],
        "lng": [c for c in CITIES if c[0] == run["name"]][0][2],
        "rounds": run["rounds"], "tf": run["total_first"], "tl": run["total_last"],
        "got": len(users), "badge": badge(run), "nco": len(city_only),
        "codetail": detail_table(city_only, COLS),
        "nbr": len(broken), "brdetail": detail_table(broken, COLS),
        "nnl": len(no_loc), "combo": combo_rows, "claimed": claimed_rows,
        "pagelog": pagelog})

page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>广东约球用户「只有城市无区/街道」统计 %(now)s</title>
<style>
body{font-family:"Microsoft YaHei",sans-serif;margin:24px;color:#222;max-width:1100px}
h1{font-size:22px}h2{font-size:18px;border-left:4px solid #2F5496;padding-left:8px;margin-top:36px}
h2 small{color:#888;font-weight:normal;font-size:12px}h3{font-size:14px;margin:14px 0 6px}
table{border-collapse:collapse;font-size:12px;margin:6px 0}
th,td{border:1px solid #ccc;padding:4px 8px;text-align:left}
th{background:#2F5496;color:#fff}tr:nth-child(even){background:#f4f6fa}
td.hot{color:#9C0006;font-weight:bold}td.zero{color:#006100}
.ok{color:#006100;font-weight:bold}.part{color:#9C6500;font-weight:bold}
.bad{color:#9C0006;font-weight:bold}.none{color:#888;font-size:12px}
.note{background:#FFF4E5;border:1px solid #FFB74D;padding:10px 14px;font-size:13px;border-radius:4px}
</style></head><body>
<h1>约球 userList「只有城市、无区/街道」统计 —— 广东省 6 城市</h1>
<p>生成时间：%(now)s ｜ 接口：POST /mp/challenge/userList?lang=zh_CN ｜ 排序 distance asc ｜ pageSize %(ps)d</p>
<div class="note"><b>统计口径</b>：只有城市 = city 非空且 county、town 均为空；断层 = town 有值但 county 为空。<br>
<b>⚠️ 已知服务端 bug</b>：该接口在部分坐标下 pageNo 翻页失效（约第 3 页起重复返回同一批数据）、total 不稳定。
脚本每城最多重试 %(mr)d 轮并取最优，标注「不可信」的城市其计数仅代表已抓样本，非全量结论。</div>
<h2>汇总</h2>
<table><thead><tr><th>城市</th><th>total(首→末)</th><th>实抓</th><th>覆盖率</th>
<th>只有城市无区/街道</th><th>断层(有镇无区)</th><th>完全无定位</th><th>数据可信度</th></tr></thead>
<tbody>%(sum)s</tbody></table>
%(sections)s
</body></html>""" % {
    "now": now, "ps": PAGE_SIZE, "mr": MAX_ROUNDS,
    "sum": "".join(sum_rows), "sections": "".join(city_sections)}

with open(out_path, "w", encoding="utf-8") as f:
    f.write(page)
print("\nHTML 报告已生成:", out_path)
