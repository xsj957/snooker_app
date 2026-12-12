# -*- coding: utf-8 -*-
"""全国版:遍历参照表 70 个国内城市坐标,统计约球 userList 用户地理位置完整性
与接口字段缺失情况,输出全国维度 HTML 报告。

口径:
  city_only = city 非空且 county、town 均为空;
  断层      = town 有值但 county 为空(疑似区划解析丢失);
  无定位    = city/county/town 全空;
  字段缺失  = 接口返回字段为 null/空串/缺失(动态收集全部字段)。
每城最多抓 3 轮,卡死(翻页不前进)则重试,取抓取量最大的一轮。
逐城写入 national_checkpoint.jsonl 断点,重跑自动续抓(FRESH=1 强制全量重抓)。
token 经环境变量 API_TOKEN 传入,不落盘。
"""
import datetime
import html
import json
import os
import time
import urllib.error
import urllib.request
from collections import Counter

URL = "https://api.supervisions.cn/mp/challenge/userList?lang=zh_CN"
TOKEN = "".join(os.environ.get("API_TOKEN", "").split())
# token 校验下沉到 fetch:断点续跑重建报告时不需要 token

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKPOINT = os.path.join(HERE, "national_checkpoint.jsonl")

# (省份, 城市, 纬度, 经度) —— WGS-84 市中心,来自 _knowledge/技术知识/全国城市经纬度坐标参照表.md
CITIES = [
    ("北京", "北京市", 39.9042, 116.4074),
    ("天津", "天津市", 39.3434, 117.3616),
    ("河北", "石家庄市", 38.0428, 114.5149),
    ("山西", "太原市", 37.8706, 112.5489),
    ("内蒙古", "呼和浩特市", 40.8424, 111.7490),
    ("辽宁", "沈阳市", 41.8057, 123.4315),
    ("吉林", "长春市", 43.8171, 125.3235),
    ("黑龙江", "哈尔滨市", 45.8038, 126.5340),
    ("上海", "上海市", 31.2304, 121.4737),
    ("江苏", "南京市", 32.0603, 118.7969),
    ("浙江", "杭州市", 30.2741, 120.1551),
    ("安徽", "合肥市", 31.8206, 117.2272),
    ("福建", "福州市", 26.0745, 119.2965),
    ("江西", "南昌市", 28.6820, 115.8579),
    ("山东", "济南市", 36.6518, 117.1201),
    ("河南", "郑州市", 34.7466, 113.6254),
    ("湖北", "武汉市", 30.5928, 114.3055),
    ("湖南", "长沙市", 28.2282, 112.9388),
    ("广东", "广州市", 23.1291, 113.2644),
    ("广西", "南宁市", 22.8170, 108.3665),
    ("海南", "海口市", 20.0444, 110.1999),
    ("重庆", "重庆市", 29.5630, 106.5516),
    ("四川", "成都市", 30.5728, 104.0668),
    ("贵州", "贵阳市", 26.6470, 106.6302),
    ("云南", "昆明市", 25.0389, 102.7183),
    ("西藏", "拉萨市", 29.6520, 91.1721),
    ("陕西", "西安市", 34.3416, 108.9398),
    ("甘肃", "兰州市", 36.0611, 103.8343),
    ("青海", "西宁市", 36.6171, 101.7782),
    ("宁夏", "银川市", 38.4872, 106.2309),
    ("新疆", "乌鲁木齐市", 43.8256, 87.6168),
    ("台湾", "台北市", 25.0330, 121.5654),
    ("香港", "香港", 22.3193, 114.1694),
    ("澳门", "澳门", 22.1987, 113.5439),
    ("广东", "深圳市", 22.5431, 114.0579),
    ("山东", "青岛市", 36.0671, 120.3826),
    ("辽宁", "大连市", 38.9140, 121.6147),
    ("浙江", "宁波市", 29.8683, 121.5440),
    ("福建", "厦门市", 24.4798, 118.0894),
    ("江苏", "苏州市", 31.2989, 120.5853),
    ("江苏", "无锡市", 31.4918, 120.0716),
    ("江苏", "常州市", 31.8113, 119.9740),
    ("浙江", "温州市", 27.9938, 120.6994),
    ("福建", "泉州市", 24.8741, 118.6757),
    ("河北", "唐山市", 39.6305, 118.1818),
    ("河北", "保定市", 38.8740, 115.4646),
    ("河南", "洛阳市", 34.6197, 112.4540),
    ("湖北", "襄阳市", 32.0090, 112.1440),
    ("广东", "佛山市", 23.0218, 113.1219),
    ("广东", "东莞市", 23.0430, 113.7633),
    ("广东", "珠海市", 22.2710, 113.5767),
    ("广东", "湛江市", 21.2707, 110.3594),
    ("海南", "三亚市", 18.2528, 109.5117),
    ("四川", "绵阳市", 31.4679, 104.6796),
    ("贵州", "遵义市", 27.7264, 106.9276),
    ("内蒙古", "包头市", 40.6574, 109.8405),
    ("新疆", "喀什市", 39.4547, 75.9797),
    ("湖南", "株洲市", 27.8274, 113.1339),
    ("湖南", "湘潭市", 27.8283, 112.9390),
    ("湖南", "衡阳市", 26.9000, 112.6000),
    ("湖南", "邵阳市", 27.2398, 111.4614),
    ("湖南", "岳阳市", 29.3573, 113.1290),
    ("湖南", "常德市", 29.0402, 111.6880),
    ("湖南", "张家界市", 29.1171, 110.4770),
    ("湖南", "益阳市", 28.5539, 112.3550),
    ("湖南", "娄底市", 27.7397, 112.0000),
    ("湖南", "郴州市", 25.7772, 113.0160),
    ("湖南", "永州市", 26.4270, 111.6140),
    ("湖南", "怀化市", 27.5500, 110.0010),
    ("湖南", "湘西州(吉首)", 28.3146, 109.7440),
]

MAX_ROUNDS = 3
PAGE_SIZE = 50
MAX_PAGES = 200
REQUEST_GAP = 0.2      # 每请求间隔,防限流
DETAIL_CAP = 100       # 每类异常明细表最多展示行数


def fetch(lat, lng, page_no):
    if not TOKEN:
        raise SystemExit("请先设置环境变量 API_TOKEN(断点续跑重建报告无需 token)")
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
            if e.code in (401, 403):
                raise SystemExit("token 失效/无权限(HTTP %d),已抓进度在 checkpoint 中: %s"
                                 % (e.code, body))
            error = "HTTP %d %s | %s" % (e.code, e.reason, body)
            print("    响应体: %s" % body, flush=True)
            break
        except Exception as e:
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
        time.sleep(REQUEST_GAP)
    complete = (not stuck_abort and not error
                and total_last is not None and len(users) >= total_last)
    return {"users": users, "total_first": total_first, "total_last": total_last,
            "stuck": stuck_abort, "error": error, "complete": complete,
            "page_log": page_log}


def geo_stats(users):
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
    claimed = Counter(u["city"] for u in city_only)
    return city_only, broken, no_loc, combo, claimed


def field_missing(users):
    """动态收集全部接口字段,统计 null/空串/缺失。返回 {field: (缺失数, 总数)}"""
    keys = set()
    for u in users.values():
        keys.update(u.keys())
    out = {}
    for k in sorted(keys):
        miss = sum(1 for u in users.values()
                   if u.get(k) is None or u.get(k) == "" or u.get(k) == [])
        out[k] = (miss, len(users))
    return out


# ---------- 断点续跑 ----------
done = {}
if os.path.exists(CHECKPOINT) and not os.environ.get("FRESH"):
    with open(CHECKPOINT, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                done[rec["name"]] = rec["run"]
    print("断点续跑:已完成 %d 城,跳过" % len(done), flush=True)

results = []
for idx, (prov, name, lat, lng) in enumerate(CITIES, 1):
    if name in done:
        run = done[name]
        run["name"], run["prov"] = name, prov
        results.append(run)
        continue
    print("[%d/%d] === %s %s (%.4f, %.4f) ===" % (
        idx, len(CITIES), prov, name, lat, lng), flush=True)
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
    best["name"], best["prov"] = name, prov
    best["lat"], best["lng"] = lat, lng
    results.append(best)
    with open(CHECKPOINT, "a", encoding="utf-8") as f:
        f.write(json.dumps({"name": name, "run": best}, ensure_ascii=False) + "\n")

# ---------- 全国去重 ----------
global_users = {}
for run in results:
    for uid, u in run["users"].items():
        global_users.setdefault(uid, u)
g_city_only, g_broken, g_no_loc, g_combo, g_claimed = geo_stats(global_users)
g_fields = field_missing(global_users)

# 断层按用户自报 city 归因(查询城市会跨城返回,不能用来归因)
NO_DISTRICT = {"东莞市", "中山市", "儋州市", "嘉峪关市"}  # 不设区的地级市,市直辖镇/街道
g_br_attr = Counter(u.get("city") for u in g_broken)
g_real_broken = [u for u in g_broken if u.get("city") not in NO_DISTRICT]
attr_text = "、".join("%s ×%d" % (esc(c), n) for c, n in g_br_attr.most_common()) or "（无）"

# ---------- 生成 HTML ----------
now = datetime.datetime.now().strftime("%Y%m%d_%H%M")
out_path = os.path.join(HERE, "全国约球用户地理位置统计-%s.html" % now)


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


def detail_table(users, cols, cap=DETAIL_CAP):
    if not users:
        return "<p class='none'>（无）</p>"
    shown = users[:cap]
    head = "".join("<th>%s</th>" % c for c, _ in cols)
    rows = []
    for u in sorted(shown, key=lambda x: x.get("distance") or 0):
        tds = ["<td>%s</td>" % fn(u) for _, fn in cols]
        rows.append("<tr>%s</tr>" % "".join(tds))
    more = ("<p class='none'>…仅展示前 %d 条,共 %d 条</p>" % (cap, len(users))
            if len(users) > cap else "")
    return ("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>%s"
            % (head, "".join(rows), more))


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

# 汇总表(按 CITIES 顺序,带锚点)
sum_rows = []
for i, run in enumerate(results):
    users = run["users"]
    co, br, nl, _, _ = geo_stats(users)
    total = run["total_last"] or 0
    cover = (100.0 * len(users) / total) if total else 0.0
    sum_rows.append(
        "<tr><td>%s</td><td><a href='#c%d'>%s</a></td><td>%s → %s</td><td>%d</td>"
        "<td>%.0f%%</td><td class='%s'>%d</td><td>%d</td><td>%d</td><td>%s</td></tr>" % (
            esc(run["prov"]), i, esc(run["name"]),
            run["total_first"], run["total_last"], len(users), cover,
            "hot" if co else "zero", len(co), len(br), len(nl), badge(run)))

# 省份 rollup
prov_roll = {}
for run in results:
    co, br, nl, _, _ = geo_stats(run["users"])
    p = prov_roll.setdefault(run["prov"], [0, 0, 0, 0, 0])
    p[0] += 1
    p[1] += len(run["users"])
    p[2] += len(co)
    p[3] += len(br)
    p[4] += len(nl)
prov_rows = "".join(
    "<tr><td>%s</td><td>%d</td><td>%d</td><td class='%s'>%d</td><td>%d</td><td>%d</td></tr>"
    % (esc(k), v[0], v[1], "hot" if v[2] else "zero", v[2], v[3], v[4])
    for k, v in prov_roll.items())

# 全国字段缺失表(缺失率降序)
field_rows = "".join(
    "<tr><td>%s</td><td>%d</td><td>%d</td><td class='%s'>%.1f%%</td></tr>" % (
        esc(k), miss, tot, "hot" if miss else "zero", 100.0 * miss / tot if tot else 0)
    for k, (miss, tot) in sorted(g_fields.items(), key=lambda kv: -kv[1][0]))

# 每城明细
city_sections = []
for i, run in enumerate(results):
    users = run["users"]
    co, br, nl, combo, claimed = geo_stats(users)
    combo_rows = "".join("<tr><td>%s</td><td>%d</td></tr>" % (k, n)
                         for k, n in combo.most_common())
    claimed_rows = ("".join("<li>%s × %d</li>" % (esc(c), n)
                            for c, n in claimed.most_common(10))
                    or "<li>（无）</li>")
    pagelog = "".join("<tr><td>%d</td><td>%d</td><td>%d</td><td>%s</td></tr>" % p
                      for p in run["page_log"])
    city_sections.append("""
<h2 id="c%(i)d">%(prov)s · %(name)s <small>%(lat).4f, %(lng).4f · 共抓 %(rounds)d 轮</small></h2>
<p>接口 total: <b>%(tf)s → %(tl)s</b> ｜ 实抓去重 <b>%(got)d</b> ｜ %(badge)s</p>
<h3>「只有城市、无区/街道」：%(nco)d 人</h3>
%(codetail)s
<h3>「有街道、无区」断层：%(nbr)d 人</h3>
%(brdetail)s
<h3>完全无定位：%(nnl)d 人</h3>
%(nldetail)s
<h3>city/区/街道 组合分布</h3>
<table><thead><tr><th>组合</th><th>人数</th></tr></thead><tbody>%(combo)s</tbody></table>
<h3>city_only 用户自报城市(Top10)</h3><ul>%(claimed)s</ul>
<details><summary>翻页明细（页号/本页条数/累计/total）</summary>
<table><thead><tr><th>页</th><th>本页</th><th>累计</th><th>total</th></tr></thead>
<tbody>%(pagelog)s</tbody></table></details>
""" % {
        "i": i, "prov": esc(run["prov"]), "name": esc(run["name"]),
        "lat": run["lat"], "lng": run["lng"], "rounds": run["rounds"],
        "tf": run["total_first"], "tl": run["total_last"],
        "got": len(users), "badge": badge(run),
        "nco": len(co), "codetail": detail_table(co, COLS),
        "nbr": len(br), "brdetail": detail_table(br, COLS),
        "nnl": len(nl), "nldetail": detail_table(nl, COLS),
        "combo": combo_rows, "claimed": claimed_rows, "pagelog": pagelog})

n_ok = sum(1 for r in results if r["complete"])
n_bad = sum(1 for r in results if r["stuck"] or r["error"])
page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>全国约球用户地理位置与字段完整性统计 %(now)s</title>
<style>
body{font-family:"Microsoft YaHei",sans-serif;margin:24px;color:#222;max-width:1200px}
h1{font-size:22px}h2{font-size:17px;border-left:4px solid #2F5496;padding-left:8px;margin-top:36px}
h2 small{color:#888;font-weight:normal;font-size:12px}h3{font-size:14px;margin:14px 0 6px}
table{border-collapse:collapse;font-size:12px;margin:6px 0}
th,td{border:1px solid #ccc;padding:4px 8px;text-align:left}
th{background:#2F5496;color:#fff}tr:nth-child(even){background:#f4f6fa}
td.hot{color:#9C0006;font-weight:bold}td.zero{color:#006100}
.ok{color:#006100;font-weight:bold}.part{color:#9C6500;font-weight:bold}
.bad{color:#9C0006;font-weight:bold}.none{color:#888;font-size:12px}
.note{background:#FFF4E5;border:1px solid #FFB74D;padding:10px 14px;font-size:13px;border-radius:4px}
a{color:#2F5496}
</style></head><body>
<h1>约球 userList 全国用户地理位置与接口字段完整性统计</h1>
<p>生成时间：%(now)s ｜ 接口：POST /mp/challenge/userList?lang=zh_CN ｜ 排序 distance asc ｜ pageSize %(ps)d</p>
<div class="note"><b>覆盖范围</b>：参照表 70 个国内城市（34 省会/首府 + 23 常用非省会 + 13 湖南补全，含港澳台），
<b>非全国全部地级市</b>；坐标为 WGS-84 市中心近似值。<br>
<b>统计口径</b>：只有城市 = city 非空且 county、town 均空；断层 = town 有值但 county 空；无定位 = 三级全空；
字段缺失 = 接口字段为 null/空串/缺失（全国去重用户口径）。<br>
<b>⚠️ 已知服务端 bug</b>：部分坐标下 pageNo 翻页失效（约第 3 页起重复返回）、total 不稳定。
每城最多重试 %(mr)d 轮取最优；「不可信」城市计数仅代表已抓样本。本次可信 %(nok)d 城 / 不可信或部分 %(nbad)d 城。</div>
<h2>一、全国总览（去重用户 %(gu)d 人）</h2>
<p>地理异常：只有城市无区/街道 <b class="bad">%(gco)d</b> 人 ｜ 有镇无区断层 <b>%(gbr)d</b> 人 ｜ 完全无定位 <b>%(gnl)d</b> 人</p>
<p><b>断层归因（按用户自报 city，非查询城市）</b>：%(attr)s。<br>
其中东莞/中山/儋州/嘉峪关为<b>不设区的地级市</b>（市直辖镇/街道），county 空属正确区划、不算 bug；
扣除后<b>真·区划解析丢失 %(realbr)d 人</b>。分城市明细中的断层计数按查询城市统计，含跨城返回，勿直接当 bug 数。</p>
<h3>接口字段缺失统计（全国去重，缺失率降序）</h3>
<table><thead><tr><th>字段</th><th>缺失数</th><th>总记录数</th><th>缺失率</th></tr></thead>
<tbody>%(fields)s</tbody></table>
<h3>省份汇总</h3>
<table><thead><tr><th>省份</th><th>城市数</th><th>抓取用户(含跨城重复)</th><th>只有城市</th><th>断层</th><th>无定位</th></tr></thead>
<tbody>%(prov)s</tbody></table>
<h2>二、城市汇总（点击城市名跳转明细）</h2>
<table><thead><tr><th>省份</th><th>城市</th><th>total(首→末)</th><th>实抓</th><th>覆盖率</th>
<th>只有城市无区/街道</th><th>断层(有镇无区)</th><th>完全无定位</th><th>数据可信度</th></tr></thead>
<tbody>%(sum)s</tbody></table>
<h2>三、分城市明细</h2>
%(sections)s
</body></html>""" % {
    "now": now, "ps": PAGE_SIZE, "mr": MAX_ROUNDS,
    "nok": n_ok, "nbad": n_bad, "gu": len(global_users),
    "gco": len(g_city_only), "gbr": len(g_broken), "gnl": len(g_no_loc),
    "attr": attr_text, "realbr": len(g_real_broken),
    "fields": field_rows, "prov": prov_rows,
    "sum": "".join(sum_rows), "sections": "".join(city_sections)}

with open(out_path, "w", encoding="utf-8") as f:
    f.write(page)
print("\n全国去重用户: %d | city_only %d | 断层 %d | 无定位 %d" % (
    len(global_users), len(g_city_only), len(g_broken), len(g_no_loc)), flush=True)
print("HTML 报告已生成:", out_path, flush=True)
