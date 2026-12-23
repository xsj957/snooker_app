# -*- coding: utf-8 -*-
"""把 测试支付功能垫付款申请退回清单.xlsx 的 Sheet1 按商户订单号拆分为
「微信支付」（202611开头）和「苹果支付」（含MSD）两个 Sheet，值/样式/行高/图片一并迁移。
输出带时间戳的新文件，不修改原文件。"""
import io
import os
import re
import sys
import zipfile
from copy import copy, deepcopy
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.utils import range_boundaries

SRC = r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单.xlsx"
OUT_DIR = r"H:\work\cn_app_plus\iter-v1.0.3-第三期"

DATA_FIRST_ROW = 3
DATA_LAST_ROW = 19
HEADER_ROW = 2
TITLE_ROW = 1
N_COLS = 6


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


def get_img_bytes(img, zipf):
    """openpyxl 读入的图片 ref 流已关闭，直接从源 xlsx 的 zip 里按内部路径取原始字节。"""
    name = (img.path or "").lstrip("/")
    return zipf.read(name)


def remap_image(img, src_row0, dst_row0, zipf):
    """复制图片并把锚点行从 src_row0 改到 dst_row0（0-based），列不变、显示尺寸不变。"""
    new_img = XLImage(io.BytesIO(get_img_bytes(img, zipf)))
    anchor = deepcopy(img.anchor)
    anchor._from = deepcopy(anchor._from)
    anchor._from.row = dst_row0
    if hasattr(anchor, "to") and anchor.to is not None:
        anchor.to = deepcopy(anchor.to)
        anchor.to.row = dst_row0
    new_img.anchor = anchor
    return new_img


def build_sheet(ws_src, ws_dst, row_map, title_text, zipf):
    """row_map: [(src_row, dst_row), ...] 已按顺序排好。"""
    # 标题行
    for c in range(1, N_COLS + 1):
        copy_cell(ws_src.cell(TITLE_ROW, c), ws_dst.cell(TITLE_ROW, c))
    ws_dst.merge_cells(start_row=TITLE_ROW, start_column=1, end_row=TITLE_ROW, end_column=N_COLS)
    ws_dst.cell(TITLE_ROW, 1).value = title_text
    ws_dst.row_dimensions[TITLE_ROW].height = ws_src.row_dimensions[TITLE_ROW].height

    # 表头行
    for c in range(1, N_COLS + 1):
        copy_cell(ws_src.cell(HEADER_ROW, c), ws_dst.cell(HEADER_ROW, c))
    ws_dst.row_dimensions[HEADER_ROW].height = ws_src.row_dimensions[HEADER_ROW].height

    # 数据行
    for src_r, dst_r in row_map:
        for c in range(1, N_COLS + 1):
            copy_cell(ws_src.cell(src_r, c), ws_dst.cell(dst_r, c))
        h = ws_src.row_dimensions[src_r].height
        if h:
            ws_dst.row_dimensions[dst_r].height = h

    n = len(row_map)
    total_row = HEADER_ROW + n + 1
    ws_dst.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=2)
    ws_dst.cell(total_row, 1).value = "合计（共 %d 笔）" % n
    ws_dst.cell(total_row, 3).value = "=SUM(C%d:C%d)" % (HEADER_ROW + 1, HEADER_ROW + n)
    ws_dst.row_dimensions[total_row].height = 21.0

    # 列宽照抄
    for col_letter, dim in ws_src.column_dimensions.items():
        if dim.width:
            ws_dst.column_dimensions[col_letter].width = dim.width

    # 筛选（覆盖表头到数据末行，不含合计）
    ws_dst.auto_filter.ref = "A%d:F%d" % (HEADER_ROW, HEADER_ROW + n)

    # 图片迁移（原锚点都在数据行 col F）
    moved = 0
    for img in ws_src._images:
        src_row = img.anchor._from.row + 1
        if DATA_FIRST_ROW <= src_row <= DATA_LAST_ROW:
            dst = dict(row_map).get(src_row)
            if dst:
                ws_dst.add_image(remap_image(img, src_row - 1, dst - 1, zipf))
                moved += 1
    return n, moved


def main():
    zipf = zipfile.ZipFile(SRC)
    wb = load_workbook(SRC)
    ws = wb["Sheet1"]

    # 重建所有既有 sheet 的图片对象（读入时 ref 流已关闭，直接保存会报错）
    for w in wb.worksheets:
        rebuilt = []
        for img in w._images:
            new_img = XLImage(io.BytesIO(get_img_bytes(img, zipf)))
            new_img.anchor = deepcopy(img.anchor)
            rebuilt.append(new_img)
        w._images = rebuilt

    wechat_rows, apple_rows, unmatched = [], [], []
    for r in range(DATA_FIRST_ROW, DATA_LAST_ROW + 1):
        b = ws.cell(r, 2).value
        kind = classify(b)
        if kind == "apple":
            apple_rows.append(r)
        elif kind == "wechat":
            wechat_rows.append(r)
        else:
            unmatched.append((r, b))
    print("微信支付 %d 笔: %s" % (len(wechat_rows), [ws.cell(r, 2).value for r in wechat_rows]))
    print("苹果支付 %d 笔: %s" % (len(apple_rows), [ws.cell(r, 2).value for r in apple_rows]))
    if unmatched:
        print("!! 无法分类的行: %s" % unmatched)
        sys.exit(1)

    for name in ("微信支付", "苹果支付"):
        if name in wb.sheetnames:
            del wb[name]
    ws_wx = wb.create_sheet("微信支付", 1)
    ws_ap = wb.create_sheet("苹果支付", 2)

    map_wx = [(src, HEADER_ROW + i + 1) for i, src in enumerate(wechat_rows)]
    map_ap = [(src, HEADER_ROW + i + 1) for i, src in enumerate(apple_rows)]
    n1, m1 = build_sheet(ws, ws_wx, map_wx, "测试支付功能垫付款申请退回清单——微信支付", zipf)
    n2, m2 = build_sheet(ws, ws_ap, map_ap, "测试支付功能垫付款申请退回清单——苹果支付", zipf)
    print("微信支付 sheet: %d 行数据, %d 张图" % (n1, m1))
    print("苹果支付 sheet: %d 行数据, %d 张图" % (n2, m2))

    ts = datetime.now().strftime("%Y%m%d_%H%M")
    out = os.path.join(OUT_DIR, "测试支付功能垫付款申请退回清单-微信苹果分类-%s.xlsx" % ts)
    wb.save(out)
    print("saved:", out)


if __name__ == "__main__":
    main()
