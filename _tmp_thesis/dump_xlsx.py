# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from openpyxl import load_workbook
wb = load_workbook(sys.argv[1], data_only=True)
for ws in wb.worksheets:
    print('==== SHEET:', ws.title, ws.max_row, 'x', ws.max_column)
    for r in range(1, min(ws.max_row, 60) + 1):
        vals = [str(ws.cell(row=r, column=c).value)[:40] for c in range(1, ws.max_column + 1)
                if ws.cell(row=r, column=c).value is not None]
        line = ' | '.join(vals)
        if r <= 3 or '谢仕杰' in line or '2551102232' in line:
            print('r%d: %s' % (r, line))
