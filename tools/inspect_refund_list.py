# -*- coding: utf-8 -*-
"""检查 测试支付功能垫付款申请退回清单.xlsx 结构：数据行、B列取值、嵌入图片锚点。"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from openpyxl import load_workbook

SRC = r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单.xlsx"

wb = load_workbook(SRC)
print("sheets:", wb.sheetnames)
for name in wb.sheetnames:
    ws = wb[name]
    print(f"--- [{name}] max_row={ws.max_row} max_col={ws.max_column} images={len(ws._images)}")
    print("merged:", [str(r) for r in ws.merged_cells.ranges])
    for img in ws._images:
        a = img.anchor
        frm = a._from
        print(f"  img anchor from row={frm.row+1} col={frm.col+1} size={img.width}x{img.height}")
    # dump all rows
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
        vals = []
        for c in row:
            v = c.value
            if v is None:
                vals.append("")
            else:
                s = str(v)
                vals.append(s.replace("\n", "\\n")[:30])
        if any(vals):
            print("  r%-3d | %s" % (row[0].row, " | ".join(vals)))
    # 行高/列宽
    print("  col widths:", {k: round(v.width, 1) for k, v in ws.column_dimensions.items() if v.width})
    heights = {r: ws.row_dimensions[r].height for r in range(1, ws.max_row + 1)
               if r in ws.row_dimensions and ws.row_dimensions[r].height}
    print("  row heights:", heights)
