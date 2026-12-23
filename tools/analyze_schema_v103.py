# -*- coding: utf-8 -*-
"""对比 live schema 与 database.md 基线：新增表 / 核心表新增字段 / 双环境差异。"""
import io
import json
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DOC_TABLES = set("""video_list video_order video_combo video_combo_order video_coupon_record video_event
video_price video_refund video_source video_client_status video_promotion video_list_found video_black_club
video_price_apply pay_order pay_refund pay_cash_order aggregate_pay_order pay_user pay_user_balance_log
ten_user_ext ten_user_auth ten_user_favorite_event ten_user_favorite_shot ten_user_license ten_user_prompt
ten_user_res app_devinfo app_optlog ten_user ten_inning ten_score ten_competition ten_competition3
mer_merchant_address dev_device_info ten_hit_info ten_participants""".split())

DOC_COLS = {
 "video_order": "id user_id union_id video_id create_time pay_time pay_status url wx_orderid amount transaction_id surplus video_status remark upload_time left_play_times size cover duration combo_order_id to_club_news is_viewed view_time asked_once merchant_address_id pay_channel refund_status bin_url make_by",
 "video_list": "id competition_id inning_id frame_index category content price duration create_time nickname_a nickname_b buy_times amount status last_pay_time merchant_address_id table_number flag path player live replay replay_duration break_score turnover turnover_duration country_id prov_id city_id area_id",
 "video_client_status": "id video_id client_id status created_at updated_at",
 "video_source": "id order_id create_time url_video url_bin",
 "video_combo": "id price video_count single_price save_money status display_order month",
 "video_combo_order": "id combo_id video_count used_count create_time pay_time pay_status wx_orderid amount transaction_id user_id union_id video_order_id end_time channel pay_channel refund_status",
 "video_coupon_record": "id user_id coupon_id draw_time end_date status order_id",
 "video_refund": "id create_time wx_orderid transaction_id combo_order_id out_refund_no status auditor auditTime wx_refund_time wx_refund_result remark amount user_id order_id wx_notify_result",
 "video_event": "id type from_type from_device video_id event_time play_count play_ms create_time",
 "video_price": "id category base_price discount_price discount latest_begin_time latest_end_time apply_times is_regular create_time create_user update_time update_user",
 "video_promotion": "id start_time end_time discount status",
 "video_list_found": "order_id create_time download_time download_count",
 "video_black_club": "club_id",
 "video_price_apply": "id dev_id start_time end_time status apply_times info create_time update_time create_user update_user",
 "pay_order": "id amount channel csm_group_id csm_type csm_user_id mch_group_id mch_type mch_user_id pay_order_no pay_wx_order_no remark status time_expire time_pay time_start name",
 "pay_cash_order": "id amount balance cash_order_no cash_wx_order_no remark status audit time_expire time_start user_id nickname open_id merchant_address_id",
 "aggregate_pay_order": "id pay_order_no biz_order_no src_order_no pay_order_amt product_name pay_channel pay_platform pay_way pay_status pay_type pay_start_time pay_end_time pay_time_out pay_info pay_callback_url pay_callback_info wechat_app_id wechat_open_id error_code error_msg remark create_time update_time",
 "pay_user": "id balance frozen telephone union_id update_time",
 "pay_user_balance_log": "id balance_before balance_after amount name remark union_id type unit_id cash_order_no create_time",
 "ten_user_ext": "id user_id enable_challenge anonymous location location_desc province province_code city city_code county county_code town town_code last_active_time notice_read notice_read_time create_time update_time",
 "ten_user_auth": "id user_id auth_type provider_user_id refresh_token refresh_token_expire_time last_login_time bind_device email nickname avatar_url extra_data is_deleted create_time update_time",
 "ten_user_res": "id user_id headimgurl res_version_id status create_time update_time",
 "ten_user_favorite_event": "id user_id event_type event_id shot_type page_id event_time favored_count club sn create_time",
 "ten_user_favorite_shot": "id user_id speed thickness user_a user_b score_a score_b cue_score url cue_uuid cover_url deleted create_time",
 "ten_user_license": "union_id lience_version agree_time",
 "ten_user_prompt": "id user_id prompt_type create_time update_time",
 "app_devinfo": "dev_id enable_upload runtime matchtime matchcount framecount",
 "app_optlog": "id dev_id opt_time opt_type opt_content opt_page focus_button",
 "ten_competition": "id deviceinfo_id merchant_address_id table_number begin_time end_time invalid",
 "dev_device_info": "id device_sn merchant_address_id snooker_number box_id android_id client_device_id",
 "mer_merchant_address": "id name merchant_id address club_status is_video",
}
for k in DOC_COLS:
    DOC_COLS[k] = set(DOC_COLS[k].split())

sit = json.load(open(r"H:\work\cn_app_plus\tools\schema_sit.json", encoding="utf-8"))
try:
    pre = json.load(open(r"H:\work\cn_app_plus\tools\schema_pre.json", encoding="utf-8"))
except FileNotFoundError:
    pre = None

live_tables = {t["table"]: t for t in sit["tables"]}
print("== SIT 表总数:", len(live_tables))

new_tables = sorted(set(live_tables) - DOC_TABLES)
recent = [t for t in new_tables if live_tables[t]["create_time"] and live_tables[t]["create_time"] >= "2026-10-09"]
old_undoc = [t for t in new_tables if t not in recent]
print("\n== 文档未收录且 2026-10-09 后新建（三期候选新表）%d 张:" % len(recent))
for t in recent:
    info = live_tables[t]
    print("  %-34s rows=%-7s created=%s  # %s" % (t, info["rows"], info["create_time"], info["comment"]))
print("\n== 文档未收录的更早旧表 %d 张（仅列名）:" % len(old_undoc))
print("  " + ", ".join(old_undoc))

print("\n== 核心表 live 有、文档未记的字段（新增字段候选）:")
for t, docset in DOC_COLS.items():
    if t not in sit["columns"]:
        print("  [%s] 表在 live 不存在!" % t)
        continue
    extra = [c for c in sit["columns"][t] if c["col"] not in docset]
    if extra:
        print("  [%s]" % t)
        for c in extra:
            print("     + %-24s %-22s # %s" % (c["col"], c["type"], c["comment"]))

print("\n== 三期候选新表完整结构:")
for t in recent:
    print("  --- %s (%s) rows=%s" % (t, live_tables[t]["comment"], live_tables[t]["rows"]))
    for c in sit["columns"].get(t, []):
        print("     %-26s %-24s null=%s default=%s # %s" % (c["col"], c["type"], c["nullable"], c["default"], c["comment"]))

if pre:
    pre_tables = {t["table"] for t in pre["tables"]}
    print("\n== 双环境表差异: sit-only=%s pre-only=%s" % (
        sorted(set(live_tables) - pre_tables), sorted(pre_tables - set(live_tables))))
    diff_cols = []
    for t in sorted(set(live_tables) & pre_tables):
        s = {c["col"] for c in sit["columns"].get(t, [])}
        p = {c["col"] for c in pre["columns"].get(t, [])}
        if s != p:
            diff_cols.append((t, sorted(s - p), sorted(p - s)))
    print("== 双环境字段差异:", diff_cols if diff_cols else "无")
