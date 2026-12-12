# -*- coding: utf-8 -*-
"""独立校验:全国统计 checkpoint 与 HTML 报告一致性。跑完抓取后执行。
用法: python verify_national_report.py [报告html路径]
不传路径则自动取目录下最新的 全国约球用户地理位置统计-*.html
"""
import glob
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CP = os.path.join(HERE, "national_checkpoint.jsonl")

EXPECT_CITIES = 70
fails = []


def check(name, ok, detail=""):
    print("[%s] %s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        fails.append(name)


runs = {}
with open(CP, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            rec = json.loads(line)
            runs[rec["name"]] = rec["run"]

check("checkpoint 城市数=70", len(runs) == EXPECT_CITIES, "实际 %d" % len(runs))

global_users = {}
n_complete = n_stuck = n_error = 0
for name, r in runs.items():
    if r["complete"]:
        n_complete += 1
    if r["stuck"]:
        n_stuck += 1
    if r["error"]:
        n_error += 1
    for uid, u in r["users"].items():
        global_users.setdefault(uid, u)
    # 每城内部:userId 唯一(dict 天然保证)、total 非负
    if (r["total_last"] or 0) < 0:
        fails.append("total负值:" + name)

co = [u for u in global_users.values()
      if u.get("city") and not u.get("county") and not u.get("town")]
br = [u for u in global_users.values() if u.get("town") and not u.get("county")]
nl = [u for u in global_users.values()
      if not u.get("city") and not u.get("county") and not u.get("town")]
print("全局: 去重用户 %d | city_only %d | 断层 %d | 无定位 %d | 可信城 %d 卡死城 %d 出错城 %d"
      % (len(global_users), len(co), len(br), len(nl), n_complete, n_stuck, n_error))

if len(sys.argv) > 1:
    path = sys.argv[1]
else:
    cands = sorted(glob.glob(os.path.join(HERE, "全国约球用户地理位置统计-*.html")))
    if not cands:
        check("报告存在", False, "未找到 HTML")
        sys.exit(1 if fails else 0)
    path = cands[-1]
print("校验报告:", path)
html_text = open(path, encoding="utf-8").read()

m = re.search(r"全国总览（去重用户 (\d+) 人）", html_text)
check("HTML 去重用户数与 checkpoint 一致",
      m is not None and int(m.group(1)) == len(global_users),
      "html=%s cp=%d" % (m.group(1) if m else None, len(global_users)))

m = re.search(r"只有城市无区/街道 <b class=\"bad\">(\d+)</b> 人 ｜ 有镇无区断层 <b>(\d+)</b> 人 ｜ 完全无定位 <b>(\d+)</b>", html_text)
check("HTML 地理异常三数与 checkpoint 一致",
      m is not None and [int(x) for x in m.groups()] == [len(co), len(br), len(nl)],
      "html=%s cp=%s" % (m.groups() if m else None, (len(co), len(br), len(nl))))

n_sec = len(re.findall(r'<h2 id="c\d+">', html_text))
check("HTML 分城市明细 section 数=70", n_sec == EXPECT_CITIES, "实际 %d" % n_sec)

n_anchor = len(re.findall(r"<a href='#c\d+'>", html_text))
check("汇总表锚点数=70", n_anchor == EXPECT_CITIES, "实际 %d" % n_anchor)

# 字段缺失表:每个字段行缺失数 <= 总数
rows = re.findall(r"<tr><td>([a-zA-Z_]+)</td><td>(\d+)</td><td>(\d+)</td><td class='(?:hot|zero)'>([\d.]+)%</td></tr>", html_text)
bad_rate = [r for r in rows if int(r[1]) > int(r[2])]
check("字段缺失表 缺失数<=总数", not bad_rate, str(bad_rate[:3]))
check("字段缺失表非空", len(rows) > 0, "%d 行" % len(rows))

print("\n%s" % ("ALL PASS" if not fails else "FAIL: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
