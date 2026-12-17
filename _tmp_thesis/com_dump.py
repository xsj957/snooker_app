# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import win32com.client as w32

path = sys.argv[1]
app = w32.Dispatch('Word.Application')
app.Visible = False
try:
    app.DisplayAlerts = 0
except Exception:
    pass
doc = app.Documents.Open(path, ReadOnly=True)
print('### FILE:', path.split('/')[-1])
print('paras=%d tables=%d sections=%d' % (doc.Paragraphs.Count, doc.Tables.Count, doc.Sections.Count))
for si in range(1, doc.Sections.Count + 1):
    s = doc.Sections(si)
    ps = s.PageSetup
    print('SEC%d 页%.1fx%.1fcm 上%.2f 下%.2f 左%.2f 右%.2f 页眉距%.2f 页脚距%.2f' % (
        si, ps.PageWidth / 28.35, ps.PageHeight / 28.35,
        ps.TopMargin / 28.35, ps.BottomMargin / 28.35,
        ps.LeftMargin / 28.35, ps.RightMargin / 28.35,
        ps.HeaderDistance / 28.35, ps.FooterDistance / 28.35))
    hdr = s.Headers(1).Range.Text.strip()
    ftr = s.Footers(1).Range.Text.strip()
    print('   页眉:', repr(hdr[:60]), ' 页脚:', repr(ftr[:60]))
for i in range(1, doc.Paragraphs.Count + 1):
    p = doc.Paragraphs(i)
    t = p.Range.Text.rstrip('\r\n\x0c')
    if t.strip():
        f = p.Range.Font
        print('%03d [%s] %s' % (i, (f.Name + '/' + str(round(f.Size, 1)) + ('B' if f.Bold else ''))[:24], t[:90]))
for ti in range(1, doc.Tables.Count + 1):
    tb = doc.Tables(ti)
    print('TABLE', ti, '%dx%d' % (tb.Rows.Count, tb.Columns.Count))
    for r in range(1, min(tb.Rows.Count, 15) + 1):
        cells = []
        for c in range(1, tb.Columns.Count + 1):
            try:
                cells.append(tb.Cell(r, c).Range.Text.replace('\r\x07', '').strip()[:30])
            except Exception:
                cells.append('~')
        print('  r%02d:' % r, ' | '.join(cells))
doc.Close(False)
try:
    app.Quit()
except Exception:
    pass
