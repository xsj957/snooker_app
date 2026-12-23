# -*- coding: utf-8 -*-
"""校验 database.md 三期补全：新增表/字段覆盖、附录计数与快照一致。"""
import io
import json
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DOC = open(r"H:\work\cn_app_plus\_knowledge\技术知识\database.md", encoding="utf-8").read()
sit = json.load(open(r"H:\work\cn_app_plus\tools\schema_sit.json", encoding="utf-8"))
rows = {t["table"]: t["rows"] for t in sit["tables"]}
cols = {t: [c["col"] for c in v] for t, v in sit["columns"].items()}

results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond), str(detail)))

NEW_TABLES = ["ten_user_settings", "ten_user_stats", "ten_competition_daymax", "ten_inning_check",
              "ten_inning_check_daymax", "ten_inning_check_rank_all", "ten_inning_detail",
              "mer_merchant_address_ext", "ad_box_current", "ad_box_mismatch", "live_restart_task",
              "sys_user", "sys_user_expire_log", "shell_test"]
for t in NEW_TABLES:
    check("新表收录 %s" % t, t in DOC)

NEW_FIELDS = [("video_order", "share_news_time"), ("video_client_status", "video_order_id"),
              ("video_combo_order", "is_deleted"), ("mer_merchant_address", "mp_show_news"),
              ("mer_merchant_address", "video_upload_node_id")]
for t, f in NEW_FIELDS:
    check("新字段收录 %s.%s" % (t, f), f in DOC)

for t in ["ten_user_settings", "ten_user_stats", "ten_competition_daymax", "mer_merchant_address_ext",
          "ten_inning_check", "ten_inning_check_daymax", "ten_inning_check_rank_all"]:
    missing = [c for c in cols[t] if c not in DOC]
    check("表 %s 全字段覆盖" % t, not missing, missing)

missing_detail = [c for c in cols["ten_inning_detail"] if c not in ("id", "create_time") and c not in DOC]
check("ten_inning_detail 关键列覆盖", not missing_detail, missing_detail)

# 附录计数与快照一致
app_sec = DOC.split("## 附录：表结构快速参考")[1]
bad = []
for t, n in rows.items():
    m = re.search(r"\|\s*\*{0,2}%s\*{0,2}\s*\|\s*([\d,]+)\s*\|" % re.escape(t), app_sec)
    if m:
        if int(m.group(1).replace(",", "")) != n:
            bad.append((t, m.group(1), n))
check("附录计数与快照一致", not bad, bad)

check("头部更新日期 12-23", "最后更新: 2026-12-23" in DOC)
check("第十章存在", "## 十、三期（v1.0.3）新增表与字段" in DOC)
check("环境口径注记", "仅 SIT 已部署" in DOC)
check("ten_competition 无 create_time 复核", "仍无 create_time 列" in DOC)
check("Redis 章节存在", "### 10.8 Redis 实测" in DOC)
check("asked 键收录", "clubnews:video:asked" in DOC)
check("Redis 连接信息收录", "m903dq2EI822s" in DOC)
check("Jackson 序列化坑收录", "java.lang.Long" in DOC)

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print("PASS" if ok else "FAIL", "-", name, ("| " + detail) if (detail and not ok) else "")
print("=" * 40)
print("总结: %d 项校验, %d 通过, %d 失败" % (len(results), len(results) - len(fails), len(fails)))
sys.exit(1 if fails else 0)
