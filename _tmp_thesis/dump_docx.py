# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from docx.shared import Cm

path = sys.argv[1]
doc = Document(path)
print('paras=%d tables=%d sections=%d' % (len(doc.paragraphs), len(doc.tables), len(doc.sections)))
for i, s in enumerate(doc.sections):
    def cm(v):
        return round(v.cm, 2) if v else None
    print('SEC%d 页宽x高=%sx%s 边距 上%s 下%s 左%s 右%s 页眉%s 页脚%s' % (
        i, cm(s.page_width), cm(s.page_height), cm(s.top_margin), cm(s.bottom_margin),
        cm(s.left_margin), cm(s.right_margin), cm(s.header_distance), cm(s.footer_distance)))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
for i, p in enumerate(doc.paragraphs[:n]):
    t = p.text.strip()
    if not t:
        continue
    runs = p.runs
    fonts = []
    for r in runs[:3]:
        f = r.font
        ea = r.element.rPr.rFonts.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia') if r.element.rPr is not None and r.element.rPr.rFonts is not None else None
        fonts.append('%s/%s/%s%s' % (f.name, ea or '-', f.size.pt if f.size else '-', 'B' if f.bold else ''))
    align = p.alignment
    print('%03d [%s|%s] %s || %s' % (i, p.style.name, str(align)[:6], t[:70], ' , '.join(fonts)))
