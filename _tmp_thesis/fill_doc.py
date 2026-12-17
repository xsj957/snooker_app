# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import win32com.client as w32

src = sys.argv[1]
app = w32.Dispatch('Word.Application')
app.Visible = False
try:
    app.DisplayAlerts = 0
except Exception:
    pass
doc = app.Documents.Open(src, ReadOnly=False)

repl = {
    '设计（论文）作者所属教学管理点': '设计（论文）作者所属教学管理点：起点',
    '设计（论文）作者签名': '设计（论文）作者签名：谢仕杰',
    '日期：': '日期：2026年12月17日',
}
done = set()
for i in range(1, doc.Paragraphs.Count + 1):
    p = doc.Paragraphs(i)
    t = p.Range.Text.strip()
    for key, new in repl.items():
        if key in t and t.startswith(key[:6]) and key not in done:
            rng = p.Range
            font = rng.Font
            name, size, bold = font.Name, font.Size, font.Bold
            try:
                east = font.NameFarEast
            except Exception:
                east = None
            rng.End = rng.End - 1  # 不含段落标记
            rng.Text = new
            rng.Font.Name = name
            if east:
                rng.Font.NameFarEast = east
            rng.Font.Size = size
            rng.Font.Bold = bold
            done.add(key)
            print('FILLED:', new)
missing = set(repl) - done
if missing:
    print('!! NOT FOUND:', missing)

try:
    doc.Save()
    print('SAVED in place:', src)
except Exception as e:
    alt = src.replace('.doc', '-已填写.doc')
    doc.SaveAs2(alt, FileFormat=0)
    print('原文件保存失败(%s)，另存为: %s' % (repr(e)[:120], alt))
doc.Close(False)
app.Quit()
