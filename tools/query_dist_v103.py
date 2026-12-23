# -*- coding: utf-8 -*-
"""只读抽查三期相关数据分布，供 database.md 补全。仅 SELECT。"""
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pymysql

conn = pymysql.connect(host="121.40.243.17", port=3306, user="linjiakun",
                       password="Ljk@123456", database="supervisions",
                       connect_timeout=10, read_timeout=120)
cur = conn.cursor()

QS = [
 ("video_order pay_channel 分布", "SELECT pay_channel, COUNT(*) FROM video_order GROUP BY pay_channel ORDER BY pay_channel"),
 ("video_order make_by 分布", "SELECT make_by, COUNT(*) FROM video_order GROUP BY make_by"),
 ("video_order share_news_time 非空", "SELECT COUNT(*) FROM video_order WHERE share_news_time IS NOT NULL"),
 ("video_order to_club_news 分布", "SELECT to_club_news, COUNT(*) FROM video_order GROUP BY to_club_news"),
 ("video_order asked_once 分布", "SELECT asked_once, COUNT(*) FROM video_order GROUP BY asked_once"),
 ("video_client_status status 分布", "SELECT status, COUNT(*) FROM video_client_status GROUP BY status ORDER BY status"),
 ("video_event from_type 分布", "SELECT from_type, COUNT(*) FROM video_event GROUP BY from_type"),
 ("ten_user_settings 全量", "SELECT id, user_id, share_to_news, create_time FROM ten_user_settings"),
 ("mer_merchant_address mp_show_news 分布", "SELECT mp_show_news, COUNT(*) FROM mer_merchant_address GROUP BY mp_show_news"),
 ("ten_user_stats 样例", "SELECT user_id, max_break_score, total_matches, active_days, statistics_time FROM ten_user_stats ORDER BY statistics_time DESC LIMIT 3"),
 ("ten_competition_daymax 样例", "SELECT userId, day, merchant_address_id, area_parent_id, all_count, win_count FROM ten_competition_daymax ORDER BY day DESC LIMIT 3"),
 ("ten_inning_check_rank_all 样例", "SELECT user_id, break_score, status, start_time, prov, city FROM ten_inning_check_rank_all ORDER BY break_score DESC LIMIT 3"),
 ("ten_inning_check status 分布", "SELECT status, COUNT(*) FROM ten_inning_check GROUP BY status"),
 ("video_list category 含回放?", "SELECT category, COUNT(*) FROM video_list WHERE category LIKE '%回放%' GROUP BY category"),
 ("ten_competition 有无 create_time", "SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='supervisions' AND TABLE_NAME='ten_competition' AND COLUMN_NAME IN ('create_time','begin_time','end_time')"),
]
for name, sql in QS:
    try:
        cur.execute(sql)
        rows = cur.fetchall()
        print("== %s" % name)
        for r in rows[:12]:
            print("   ", r)
    except Exception as e:
        print("== %s FAIL: %s" % (name, e))
conn.close()
