# -*- coding: utf-8 -*-
"""内容级校验拆分结果：输出文件中每行的图片字节 md5 必须等于源表该订单行的权威图 md5。"""
import io
import os
import re
import sys
import glob
import hashlib
from xml.etree import ElementTree as ET

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from openpyxl import load_workbook

SRC = r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单(1).xlsx"
import zipfile

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), str(detail)))


def row_media_map(z):
    NS = {"xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
          "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    result = {}
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    wrels = {r.get("Id"): r.get("Target")
             for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    for sh in wb.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet"):
        sname = sh.get("name")
        t = wrels[sh.get(RID + "id")]
        sp = t.lstrip("/") if t.startswith("/") else "xl/" + t
        relp = os.path.dirname(sp) + "/_rels/" + os.path.basename(sp) + ".rels"
        if relp not in z.namelist():
            result[sname] = {}
            continue
        def norm(base, target):
            return os.path.normpath(os.path.join(base, target)).replace("\\", "/").lstrip("/")
        drawing = None
        for r in ET.fromstring(z.read(relp)):
            if r.get("Type", "").endswith("/drawing"):
                drawing = norm(os.path.dirname(sp), r.get("Target"))
        drels = {}
        drp = "xl/drawings/_rels/" + os.path.basename(drawing) + ".rels" if drawing else ""
        if drp and drp in z.namelist():
            drels = {r.get("Id"): norm(os.path.dirname(drawing), r.get("Target"))
                     for r in ET.fromstring(z.read(drp))}
        m = {}
        for anchor in ET.fromstring(z.read(drawing)):
            frm = anchor.find("xdr:from/xdr:row", NS)
            pic = anchor.find(".//xdr:pic", NS)
            if frm is None or pic is None:
                continue
            blip = pic.find(".//a:blip", NS)
            media = drels.get(blip.get(RID + "embed"))
            if media:
                m[int(frm.text) + 1] = media
        result[sname] = m
    return result


def md5s(z, mapping):
    return {r: hashlib.md5(z.read(p)).hexdigest() for r, p in mapping.items()}


zs = zipfile.ZipFile(SRC)
src_md5 = md5s(zs, row_media_map(zs)["Sheet1"])
src_wb = load_workbook(SRC)
s1 = src_wb["Sheet1"]
order_of = {r: str(s1.cell(r, 2).value) for r in range(3, 20)}
wechat = [r for r in range(3, 20) if order_of[r].startswith("202611")]
apple = [r for r in range(3, 20) if "MSD" in order_of[r]]

OUT = sorted(glob.glob(r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单-微信苹果分类-2*.xlsx"))[-1]
print("校验文件:", OUT)
zo = zipfile.ZipFile(OUT)
maps = row_media_map(zo)

wb = load_workbook(OUT)
check("Sheet 齐全", all(n in wb.sheetnames for n in ("Sheet1", "微信支付", "苹果支付", "filedemo (1)")), wb.sheetnames)

# 输出 Sheet1：每行图与源 md5 一致
out1 = md5s(zo, maps.get("Sheet1", {}))
bad1 = [r for r in src_md5 if out1.get(r) != src_md5[r]]
check("Sheet1 每行图片与源一致(17/17)", not bad1, bad1)


def verify_sheet(sheet, expect_src_rows):
    m = maps.get(sheet, {})
    out_md5 = {r: hashlib.md5(zo.read(p)).hexdigest() for r, p in m.items()}
    ws = wb[sheet]
    n = len(expect_src_rows)
    dst_rows = list(range(3, 3 + n))
    check(f"[{sheet}] 行数={n}", all(ws.cell(r, 2).value for r in dst_rows) and ws.cell(3 + n, 2).value is None,
          [ws.cell(r, 2).value for r in dst_rows])
    order_ok = [str(ws.cell(d, 2).value) for d in dst_rows] == [order_of[s] for s in expect_src_rows]
    check(f"[{sheet}] 订单号顺序与分类一致", order_ok, str(order_ok))
    mismatch = [d for d, s in zip(dst_rows, expect_src_rows) if out_md5.get(d) != src_md5[s]]
    check(f"[{sheet}] 每行截图 md5 == 源表对应行", len(out_md5) == n and not mismatch,
          "imgs=%d mismatch_rows=%s" % (len(out_md5), mismatch))
    amt = sum(float(ws.cell(r, 3).value) for r in dst_rows)
    return amt


amt_wx = verify_sheet("微信支付", wechat)
amt_ap = verify_sheet("苹果支付", apple)
check("微信合计 8 笔 58 元", amt_wx == 58, amt_wx)
check("苹果合计 9 笔 113 元", amt_ap == 113, amt_ap)
check("金额守恒 171", amt_wx + amt_ap == 171, amt_wx + amt_ap)

ws_wx, ws_ap = wb["微信支付"], wb["苹果支付"]
check("合计行 SUM 公式", ws_wx.cell(11, 3).value == "=SUM(C3:C10)" and ws_ap.cell(12, 3).value == "=SUM(C3:C11)",
      "%s / %s" % (ws_wx.cell(11, 3).value, ws_ap.cell(12, 3).value))
check("筛选已设", ws_wx.auto_filter.ref == "A2:F10" and ws_ap.auto_filter.ref == "A2:F11",
      "%s / %s" % (ws_wx.auto_filter.ref, ws_ap.auto_filter.ref))

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print("PASS" if ok else "FAIL", "-", name, ("| " + detail) if (detail and not ok) else "")
print("=" * 40)
print("总结: %d 项校验, %d 通过, %d 失败" % (len(results), len(results) - len(fails), len(fails)))
sys.exit(1 if fails else 0)
