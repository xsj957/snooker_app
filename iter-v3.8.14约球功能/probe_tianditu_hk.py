# -*- coding: utf-8 -*-
"""实测天地图逆地理编码接口对不同区域坐标的返回结构(重点对比港澳与大陆)。

token 从本地后端日志 日志/supervisions_mpapi.log 中提取,避免硬编码。
"""
import json
import os
import re
import urllib.parse
import urllib.request

def find_project_root():
    """从脚本所在目录向上查找含 日志/supervisions_mpapi.log 的项目根,
    使脚本放在 tools/ 或迭代目录下都能运行。"""
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        if os.path.isfile(os.path.join(d, "日志", "supervisions_mpapi.log")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    raise SystemExit("未找到 日志/supervisions_mpapi.log,请确认脚本位于本项目内")


BASE = find_project_root()
LOG = os.path.join(BASE, "日志", "supervisions_mpapi.log")

with open(LOG, "r", encoding="utf-8", errors="replace") as f:
    text = f.read()
m = re.search(r"geocoder\?postStr=[^\s&]*&type=geocode&tk=([0-9a-fA-F]{32})", text)
if not m:
    raise SystemExit("未能从日志中提取天地图 tk")
TK = m.group(1)
print("tk 已从日志提取(长度 %d)" % len(TK))

POINTS = [
    ("深圳-南山-深大", 22.53332, 113.93041),
    ("广州-越秀", 23.1291, 113.2644),
    ("香港-中环", 22.2793, 114.1628),
    ("香港-九龙油尖旺", 22.3167, 114.1700),
    ("香港-沙田(新界)", 22.3770, 114.1970),
    ("香港-东涌(大屿山)", 22.2890, 113.9420),
    ("澳门-半岛", 22.1987, 113.5439),
    ("澳门-氹仔", 22.1560, 113.5560),
    ("深圳-福田口岸(边境)", 22.5431, 114.0579),
    ("深圳-罗湖口岸(边境)", 22.5320, 114.1130),
]


def query(lat, lng):
    post = json.dumps({"lon": lng, "lat": lat, "ver": 1},
                      separators=(",", ":")).replace('"', '%22')
    url = ("http://api.tianditu.gov.cn/geocoder?postStr=" + post +
           "&type=geocode&tk=" + TK)
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"_error": "%s: %s" % (type(e).__name__, e)}


KEYS = ["province", "city", "county", "town", "road", "poi",
        "province_code", "city_code", "county_code", "town_code"]

for name, lat, lng in POINTS:
    print("\n=== %s (%.4f, %.4f) ===" % (name, lat, lng))
    resp = query(lat, lng)
    if "_error" in resp:
        print("  请求失败:", resp["_error"])
        continue
    print("  status/msg:", resp.get("status"), resp.get("msg"))
    result = resp.get("result") or {}
    print("  formatted_address:", result.get("formatted_address"))
    comp = result.get("addressComponent") or {}
    for k in KEYS:
        print("    %-14s = %r" % (k, comp.get(k)))