# -*- coding: utf-8 -*-
"""只读 dump supervisions 库 schema（SIT/PRE），用于三期 database.md 补全。
仅 SELECT information_schema，不做任何写操作。"""
import io
import json
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pymysql

ENVS = {
    "sit": dict(host="121.40.243.17", port=3306, user="linjiakun",
                password="Ljk@123456", database="supervisions"),
    "pre": dict(host="47.112.30.64", port=3306, user="xsj",
                password="W7!7789aef@37", database="supervisions"),
}

for name, cfg in ENVS.items():
    try:
        conn = pymysql.connect(connect_timeout=10, read_timeout=120, **cfg)
    except Exception as e:
        print("[%s] CONNECT FAIL: %s" % (name, e))
        continue
    cur = conn.cursor()
    cur.execute("SELECT VERSION()")
    ver = cur.fetchone()[0]
    cur.execute("""SELECT TABLE_NAME, TABLE_COMMENT, TABLE_ROWS, CREATE_TIME, UPDATE_TIME
                   FROM information_schema.TABLES
                   WHERE TABLE_SCHEMA='supervisions' AND TABLE_TYPE='BASE TABLE'
                   ORDER BY TABLE_NAME""")
    tables = [dict(zip(("table", "comment", "rows", "create_time", "update_time"),
                       (r[0], r[1], r[2], str(r[3]) if r[3] else None, str(r[4]) if r[4] else None)))
              for r in cur.fetchall()]
    cur.execute("""SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_COMMENT
                   FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA='supervisions'
                   ORDER BY TABLE_NAME, ORDINAL_POSITION""")
    cols = {}
    for t, c, ct, nu, df, cc in cur.fetchall():
        cols.setdefault(t, []).append(dict(col=c, type=ct, nullable=nu, default=df, comment=cc))
    out = {"env": name, "version": ver, "tables": tables, "columns": cols}
    path = r"H:\work\cn_app_plus\tools\schema_%s.json" % name
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("[%s] ok version=%s tables=%d -> %s" % (name, ver, len(tables), path))
    recent = [t for t in tables if t["create_time"] and t["create_time"] >= "2026-10-09"]
    print("[%s] 文档更新(2026-10-09)之后新建的表 %d 张:" % (name, len(recent)))
    for t in recent:
        print("   %-32s rows=%-8s created=%s  %s" % (t["table"], t["rows"], t["create_time"], t["comment"]))
    conn.close()
