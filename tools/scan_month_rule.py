# -*- coding: utf-8 -*-
"""扫描三期用例中涉及 按月分组/支付时间/解锁时间/制作完成时间/比赛时间、俱乐部名称截断、开关默认值 的用例"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from openpyxl import load_workbook

path = r"H:/work/cn_app_plus/iter-v1.0.3-第三期/国内APP第三期测试用例-20261215_1932.xlsx"
wb = load_workbook(path, data_only=True)

KEYS = ["支付时间", "pay_time", "解锁时间", "制作完成时间", "比赛时间", "月份归属", "按月",
        "字符", "省略", "俱乐部名称", "俱乐部名", "默认值", "默认为关", "开关默认"]

for ws in wb.worksheets:
    print(f"\n===== Sheet: {ws.title} (max_row={ws.max_row}) =====")
    for r in range(1, ws.max_row + 1):
        cells = []
        for c in range(1, 21):
            v = ws.cell(row=r, column=c).value
            if v is not None:
                cells.append((c, str(v)))
        joined = " || ".join(f"[{c}]{v}" for c, v in cells)
        hits = [k for k in KEYS if k in joined]
        if hits:
            tc = next((v for c, v in cells if c == 1), "")
            title = next((v for c, v in cells if c == 6), "")
            sec = ""
            # find section header above
            for rr in range(r, 0, -1):
                a = ws.cell(row=rr, column=1).value
                if a and not str(a).startswith(("TC", "SM", "用例编号")) and len(str(a)) > 3 and ws.cell(row=rr, column=6).value is None:
                    sec = str(a)
                    break
            print(f"row{r} {tc} | sec={sec[:28]} | 命中={hits} | {title[:60]}")
