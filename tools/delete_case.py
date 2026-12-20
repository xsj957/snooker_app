# -*- coding: utf-8 -*-
"""通用单条用例删除：预检→取消合并→删行→后续编号-1→合并区/行高上移→另存时间戳新文件
用法: python -X utf8 tools/delete_case.py <xlsx路径> <行号> <期望编号后缀如0086>"""
import re, sys
from datetime import datetime
import openpyxl

SRC, DEL_ROW, EXPECT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
PAT = re.compile(r"^(斯诺克大师V1\.0\.3-)(\d{4})$")

wb = openpyxl.load_workbook(SRC)
ws = wb["第三期功能"]

# ---- 预检 ----
assert DEL_ROW <= ws.max_row, "行号超出范围"
got = str(ws.cell(row=DEL_ROW, column=1).value or "")
assert got.endswith(EXPECT), f"行{DEL_ROW}编号为 {got}，与预期 {EXPECT} 不符"
overlap = [str(m) for m in ws.merged_cells.ranges if m.min_row <= DEL_ROW <= m.max_row]
assert not overlap, f"删除行落在合并区 {overlap} 内"

merges = [str(m) for m in list(ws.merged_cells.ranges)]
heights = {r: (ws.row_dimensions[r].height if r in ws.row_dimensions else None)
           for r in range(1, ws.max_row + 1)}

for m in merges:
    ws.unmerge_cells(m)
ws.delete_rows(DEL_ROW, 1)

# 后续编号 -1
for r in range(DEL_ROW, ws.max_row + 1):
    v = str(ws.cell(row=r, column=1).value or "").strip()
    mm = PAT.match(v)
    if mm:
        ws.cell(row=r, column=1).value = f"{mm.group(1)}{int(mm.group(2))-1:04d}"

# 合并区上移
for m in merges:
    mm = re.match(r"A(\d+):J(\d+)", m)
    r1, r2 = int(mm.group(1)), int(mm.group(2))
    if r1 > DEL_ROW:
        r1 -= 1
        r2 -= 1
    ws.merge_cells(f"A{r1}:J{r2}")

# 行高上移
for r in range(DEL_ROW, ws.max_row + 1):
    h = heights.get(r + 1)
    if h is not None:
        ws.row_dimensions[r].height = h

ts = datetime.now().strftime("%Y%m%d_%H%M")
out = re.sub(r"-\d{8}_\d{4}(?:_\d{2})?\.xlsx$", f"-{ts}.xlsx", SRC)
try:
    wb.save(out)
except PermissionError:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = re.sub(r"-\d{8}_\d{4}(?:_\d{2})?\.xlsx$", f"-{ts}.xlsx", SRC)
    wb.save(out)
print("SAVED:", out)
