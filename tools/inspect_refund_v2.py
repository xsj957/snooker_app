# -*- coding: utf-8 -*-
"""检查 (1).xlsx：直接从 zip 解析 drawing XML + rels 得到 行->media 的权威映射，
并与 openpyxl 的 anchor 配对对比；dump 数据区。"""
import io
import os
import re
import sys
import zipfile

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from openpyxl import load_workbook
from xml.etree import ElementTree as ET

SRC = r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单(1).xlsx"
OUTDIR = r"H:\work\cn_app_plus\tools\imgs_check"
os.makedirs(OUTDIR, exist_ok=True)

NS = {
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

z = zipfile.ZipFile(SRC)
print("namelist media:", [n for n in z.namelist() if "media" in n])
print("drawings:", [n for n in z.namelist() if "drawings/drawing" in n and n.endswith(".xml")])

# workbook -> sheet -> drawing 映射
wb_xml = ET.fromstring(z.read("xl/workbook.xml"))
rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
rid2target = {r.get("Id"): r.get("Target") for r in rels}
sheets = []
for sh in wb_xml.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet"):
    rid = sh.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
    sheets.append((sh.get("name"), rid2target[rid]))
print("sheets:", sheets)

for sname, spath in sheets:
    sp = "xl/" + spath.replace("/xl/", "").lstrip("/")
    relp = os.path.dirname(sp) + "/_rels/" + os.path.basename(sp) + ".rels"
    if relp not in z.namelist():
        print(f"[{sname}] no rels -> no drawing")
        continue
    srels = ET.fromstring(z.read(relp))
    drawing = None
    for r in srels:
        if r.get("Type", "").endswith("/drawing"):
            drawing = os.path.normpath(os.path.join(os.path.dirname(sp), r.get("Target"))).replace("\\", "/")
    if not drawing or drawing not in z.namelist():
        print(f"[{sname}] drawing not found: {drawing}")
        continue
    drels_path = "xl/drawings/_rels/" + os.path.basename(drawing) + ".rels"
    drels = {}
    if drels_path in z.namelist():
        for r in ET.fromstring(z.read(drels_path)):
            drels[r.get("Id")] = os.path.normpath(
                os.path.join("xl/drawings", r.get("Target"))).replace("\\", "/")
    tree = ET.fromstring(z.read(drawing))
    print(f"--- [{sname}] drawing={drawing}")
    for anchor in list(tree):
        frm = anchor.find("xdr:from/xdr:row", NS)
        if frm is None:
            continue
        row1 = int(frm.text) + 1
        pic = anchor.find(".//xdr:pic", NS)
        if pic is None:
            continue
        blip = pic.find(".//a:blip", NS)
        embed = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed") if blip is not None else None
        name_el = pic.find("xdr:nvPicPr/xdr:cNvPr", NS)
        print(f"  anchor tag={anchor.tag.split('}')[-1]:16s} row={row1:3d} embed={embed} media={drels.get(embed)} desc={name_el.get('name') if name_el is not None else ''}")

# openpyxl 视角对比
wb = load_workbook(SRC)
for sname in [s[0] for s in sheets]:
    ws = wb[sname]
    rows = sorted(img.anchor._from.row + 1 for img in ws._images)
    print(f"openpyxl [{sname}] imgs={len(ws._images)} anchor_rows={rows}")

# dump 主数据 sheet
ws = wb.worksheets[0]
print(f"=== data dump [{ws.title}] max_row={ws.max_row}")
for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
    vals = [str(c.value).replace("\n", " ")[:28] if c.value is not None else "" for c in row]
    if any(vals):
        print("  r%-3d | %s" % (row[0].row, " | ".join(vals)))

# 导出每行对应的真实 media 图，供肉眼核对
anchor2media = {}
for sname, spath in sheets[:1]:
    sp = "xl/" + spath.lstrip("/")
    relp = os.path.dirname(sp) + "/_rels/" + os.path.basename(sp) + ".rels"
    srels = ET.fromstring(z.read(relp))
    drawing = [os.path.normpath(os.path.join(os.path.dirname(sp), r.get("Target"))).replace("\\", "/")
               for r in srels if r.get("Type", "").endswith("/drawing")][0]
    drels_path = "xl/drawings/_rels/" + os.path.basename(drawing) + ".rels"
    drels = {r.get("Id"): os.path.normpath(os.path.join("xl/drawings", r.get("Target"))).replace("\\", "/")
             for r in ET.fromstring(z.read(drels_path))}
    tree = ET.fromstring(z.read(drawing))
    for anchor in tree:
        frm = anchor.find("xdr:from/xdr:row", NS)
        pic = anchor.find(".//xdr:pic", NS)
        if frm is None or pic is None:
            continue
        row1 = int(frm.text) + 1
        embed = pic.find(".//a:blip", NS).get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        anchor2media[row1] = drels.get(embed)
import json
print("row->media:", json.dumps(anchor2media, ensure_ascii=False, indent=1))
for r, m in anchor2media.items():
    if m and m in z.namelist():
        with open(os.path.join(OUTDIR, "row%02d%s" % (r, os.path.splitext(m)[1])), "wb") as f:
            f.write(z.read(m))
print("dumped to", OUTDIR)
