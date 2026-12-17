# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import win32com.client as w32

path = sys.argv[1]
app = None
for prog in ('Word.Application', 'KWPS.Application', 'WPS.Application'):
    try:
        app = w32.Dispatch(prog)
        print('APP =', prog)
        break
    except Exception as e:
        print('skip', prog, repr(e)[:80])
app.Visible = False
try:
    app.DisplayAlerts = 0
except Exception:
    pass
doc = app.Documents.Open(path, ReadOnly=True)
print('paras=%d formfields=%d tables=%d' % (doc.Paragraphs.Count, doc.FormFields.Count, doc.Tables.Count))
for i in range(1, doc.Paragraphs.Count + 1):
    t = doc.Paragraphs(i).Range.Text.rstrip('\r\n')
    print('%02d|%s|' % (i, t))
for i in range(1, doc.FormFields.Count + 1):
    f = doc.FormFields(i)
    print('FIELD', i, f.Name, '=>', repr(f.Result.Text)[:60])
for ti in range(1, doc.Tables.Count + 1):
    tb = doc.Tables(ti)
    print('TABLE', ti, 'rows=%d cols=%d' % (tb.Rows.Count, tb.Columns.Count))
    for r in range(1, min(tb.Rows.Count, 12) + 1):
        cells = []
        for c in range(1, tb.Columns.Count + 1):
            try:
                cells.append(tb.Cell(r, c).Range.Text.replace('\r\x07', '').strip())
            except Exception:
                cells.append('<merge>')
        print('  r%d:' % r, ' | '.join(cells))
doc.Close(False)
app.Quit()
