# -*- coding: utf-8 -*-
"""从 测试支付功能垫付款申请退回清单(1).xlsx 重新拆分微信支付/苹果支付两 Sheet。
图片字节一律按 drawing XML 的 行->media 权威映射从 zip 直读，
绕开 openpyxl Image.path 恒为 image1 的缺陷（上次全表错图的根因）。"""
import io
import os
import re
import sys
import zipfile
from copy import copy, deepcopy
from datetime import datetime
from xml.etree import ElementTree as ET

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from openpyxl import load_workbook
from openpyxl.drawing.image import Image as XLImage

SRC = r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单(1).xlsx"
OUT_DIR = r"H:\work\cn_app_plus\iter-v1.0.3-第三期"
DATA_FIRST, DATA_LAST, HEADER, N_COLS = 3, 19, 2, 6

NS = {
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def sheet_drawing_row_media(z):
    """返回 {sheet名: {excel行号: zip内media路径}}（图片锚点行->真实图片）。"""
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
            continue
        def norm(base, target):
            return os.path.normpath(os.path.join(base, target)).replace("\\", "/").lstrip("/")
        drawing = None
        for r in ET.fromstring(z.read(relp)):
            if r.get("Type", "").endswith("/drawing"):
                drawing = norm(os.path.dirname(sp), r.get("Target"))
        if not drawing or drawing not in z.namelist():
            continue
        drels = {r.get("Id"): norm(os.path.dirname(drawing), r.get("Target"))
                 for r in ET.fromstring(z.read("xl/drawings/_rels/" + os.path.basename(drawing) + ".rels"))}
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


def classify(order_no):
    b = str(order_no or "").strip().upper()
    if "MSD" in b:
        return "apple"
    if re.match(r"^202611\d+", b):
        return "wechat"
    return None


def copy_cell(src_cell, dst_cell):
    dst_cell.value = src_cell.value
    if src_cell.has_style:
        dst_cell._style = copy(src_cell._style)


def main():
    z = zipfile.ZipFile(SRC)
    row_media = sheet_drawing_row_media(z)["Sheet1"]
    row_bytes = {r: z.read(p) for r, p in row_media.items()}
    print("权威行->图片:", {r: os.path.basename(p) for r, p in sorted(row_media.items())})

    wb = load_workbook(SRC)
    ws = wb["Sheet1"]

    # openpyxl 解析出的锚点(带偏移/尺寸) 按行索引
    anchors = {}
    for img in ws._images:
        anchors.setdefault(img.anchor._from.row + 1, []).append(img.anchor)
    assert sorted(anchors) == sorted(row_media), "openpyxl 锚点行与 XML 映射不一致: %s vs %s" % (
        sorted(anchors), sorted(row_media))

    # 用真实字节重建 Sheet1 的图片对象（保证输出文件里 Sheet1 也不串图）
    fixed = []
    for r, anc_list in sorted(anchors.items()):
        for a in anc_list:
            im = XLImage(io.BytesIO(row_bytes[r]))
            im.anchor = deepcopy(a)
            fixed.append(im)
    ws._images = fixed

    wechat_rows, apple_rows, unmatched = [], [], []
    for r in range(DATA_FIRST, DATA_LAST + 1):
        kind = classify(ws.cell(r, 2).value)
        (apple_rows if kind == "apple" else wechat_rows if kind == "wechat" else unmatched).append(r)
    if unmatched:
        print("!! 无法分类:", [(r, ws.cell(r, 2).value) for r in unmatched])
        sys.exit(1)
    print("微信 %d 笔 %s" % (len(wechat_rows), [ws.cell(r, 2).value for r in wechat_rows]))
    print("苹果 %d 笔 %s" % (len(apple_rows), [ws.cell(r, 2).value for r in apple_rows]))

    for name in ("微信支付", "苹果支付"):
        if name in wb.sheetnames:
            del wb[name]
    ws_wx = wb.create_sheet("微信支付", 1)
    ws_ap = wb.create_sheet("苹果支付", 2)

    def build(ws_dst, src_rows, title):
        rowmap = {s: HEADER + i + 1 for i, s in enumerate(src_rows)}
        for c in range(1, N_COLS + 1):
            copy_cell(ws.cell(1, c), ws_dst.cell(1, c))
        ws_dst.merge_cells(start_row=1, start_column=1, end_row=1, end_column=N_COLS)
        ws_dst.cell(1, 1).value = title
        ws_dst.row_dimensions[1].height = ws.row_dimensions[1].height
        for c in range(1, N_COLS + 1):
            copy_cell(ws.cell(HEADER, c), ws_dst.cell(HEADER, c))
        ws_dst.row_dimensions[HEADER].height = ws.row_dimensions[HEADER].height
        for s, d in rowmap.items():
            for c in range(1, N_COLS + 1):
                copy_cell(ws.cell(s, c), ws_dst.cell(d, c))
            if ws.row_dimensions[s].height:
                ws_dst.row_dimensions[d].height = ws.row_dimensions[s].height
        n = len(src_rows)
        total_row = HEADER + n + 1
        ws_dst.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=2)
        ws_dst.cell(total_row, 1).value = "合计（共 %d 笔）" % n
        ws_dst.cell(total_row, 3).value = "=SUM(C%d:C%d)" % (HEADER + 1, HEADER + n)
        ws_dst.row_dimensions[total_row].height = 21.0
        for col, dim in ws.column_dimensions.items():
            if dim.width:
                ws_dst.column_dimensions[col].width = dim.width
        ws_dst.auto_filter.ref = "A%d:F%d" % (HEADER, HEADER + n)
        moved = 0
        for s, d in rowmap.items():
            for a in anchors[s]:
                na = deepcopy(a)
                na._from.row = d - 1
                im = XLImage(io.BytesIO(row_bytes[s]))
                im.anchor = na
                ws_dst.add_image(im)
                moved += 1
        return n, moved

    n1, m1 = build(ws_wx, wechat_rows, "测试支付功能垫付款申请退回清单——微信支付")
    n2, m2 = build(ws_ap, apple_rows, "测试支付功能垫付款申请退回清单——苹果支付")
    print("微信支付 sheet: %d 行 %d 图 | 苹果支付 sheet: %d 行 %d 图" % (n1, m1, n2, m2))

    ts = datetime.now().strftime("%Y%m%d_%H%M")
    out = os.path.join(OUT_DIR, "测试支付功能垫付款申请退回清单-微信苹果分类-%s.xlsx" % ts)
    wb.save(out)
    z.close()
    print("saved:", out)


if __name__ == "__main__":
    main()
