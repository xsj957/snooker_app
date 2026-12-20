# -*- coding: utf-8 -*-
"""删除行73(编号0069)：先取消合并→删行→行73之后编号-1→合并区/行高上移→另存时间戳新文件"""
import re
from datetime import datetime
import openpyxl

SRC = "iter-v1.0.3-第三期/国内APP第三期测试用例-20261217_1423.xlsx"
DEL_ROW = 73
EXPECT_NO = "斯诺克大师V1.0.3-0069"
PAT = re.compile(r"^(斯诺克大师V1\.0\.3-)(\d{4})$")

wb = openpyxl.load_workbook(SRC)
ws = wb["第三期功能"]

# ---- 预检 ----
assert DEL_ROW <= ws.max_row
assert ws.cell(row=DEL_ROW, column=1).value == EXPECT_NO, "行号与编号不匹配"
overlap = [str(m) for m in ws.merged_cells.ranges
           if m.min_row <= DEL_ROW <= m.max_row]
assert not overlap, f"删除行落在合并区 {overlap} 内"

# ---- 记录删除前状态 ----
merges = [str(m) for m in list(ws.merged_cells.ranges)]
heights = {r: (ws.row_dimensions[r].height if r in ws.row_dimensions else None)
           for r in range(1, ws.max_row + 1)}

# 1) 取消所有合并
for m in merges:
    ws.unmerge_cells(m)

# 2) 删除目标行
ws.delete_rows(DEL_ROW, 1)

# 3) 编号重排：行>=DEL_ROW 的编号 -1（从原行74=新行73 开始）
for r in range(DEL_ROW, ws.max_row + 1):
    v = ws.cell(row=r, column=1).value
    if v and PAT.match(str(v).strip()):
        no = int(PAT.match(str(v).strip()).group(2))
        ws.cell(row=r, column=1).value = f"{PAT.match(str(v).strip()).group(1)}{no-1:04d}"

# 4) 合并区上移（原行号>DEL_ROW 的 section 头 -1；<DEL_ROW 不变）
for m in merges:
    mm = re.match(r"A(\d+):J(\d+)", m)
    r1, r2 = int(mm.group(1)), int(mm.group(2))
    if r1 > DEL_ROW:
        r1 -= 1
        r2 -= 1
    ws.merge_cells(f"A{r1}:J{r2}")

# 5) 行高上移
for r in range(DEL_ROW, ws.max_row + 1):
    old_h = heights.get(r + 1)
    if old_h is not None:
        ws.row_dimensions[r].height = old_h

# ---- 另存时间戳新文件 ----
ts = datetime.now().strftime("%Y%m%d_%H%M")
out = f"iter-v1.0.3-第三期/国内APP第三期测试用例-{ts}.xlsx"
try:
    wb.save(out)
except PermissionError:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = f"iter-v1.0.3-第三期/国内APP第三期测试用例-{ts}.xlsx"
    wb.save(out)
print("SAVED:", out)
