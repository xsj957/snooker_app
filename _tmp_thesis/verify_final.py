# -*- coding: utf-8 -*-
import sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from docx.oxml.ns import qn

doc = Document(sys.argv[1])
print('sections=%d tables=%d paras=%d' % (len(doc.sections), len(doc.tables), len(doc.paragraphs)))
print('-- 前22段（应含封面+保证书）--')
for i, p in enumerate(doc.paragraphs[:22]):
    t = p.text.strip()
    if t:
        print('%02d [%s] %s' % (i, p.style.name, t[:60]))
print('-- 封面表 --')
tb = doc.tables[0]
for ri in range(len(tb.rows)):
    cells = [c.text.strip()[:38] for c in tb.rows[ri].cells]
    print('  r%d:' % ri, ' | '.join(dict.fromkeys(cells)))
print('-- 正文关键样式抽查 --')
for p in doc.paragraphs:
    t = p.text.strip()
    if not t:
        continue
    if t in ('摘　　要', 'ABSTRACT') or t.startswith('关键词') or t.upper().startswith('KEY WORDS') \
       or re.match(r'^表\d+-\d+', t) or t in ('目　录', '目录') or t.startswith('1 前言') or t.startswith('1.1 '):
        r = p.runs[0] if p.runs else None
        ea = ''
        if r is not None:
            rPr = r._element.rPr
            if rPr is not None and rPr.rFonts is not None:
                ea = rPr.rFonts.get(qn('w:eastAsia')) or ''
        print('  %s | %s | %s | %s pt=%s bold=%s' % (
            t[:16], p.style.name, ea or (r.font.name if r else '-'),
            p.alignment, r.font.size.pt if r and r.font.size else '-',
            r.font.bold if r else '-'))
        if t == '摘　　要' or t.startswith('1.1 '):
            continue
fld = [e for e in doc.element.body.iter(qn('w:fldSimple')) if 'TOC' in (e.get(qn('w:instr')) or '')]
print('-- TOC域数量:', len(fld))
# 表题是否已在表格上方
body = doc.element.body
seq = list(body)
ok = True
for idx, el in enumerate(seq):
    if el.tag == qn('w:tbl'):
        nxt = None
        for j in range(idx - 1, -1, -1):
            if seq[j].tag == qn('w:p'):
                nxt = ''.join(x.text or '' for x in seq[j].iter(qn('w:t'))).strip()
                break
        # 前一元素若是"表x-x"题注=在上方 ✓（docxcompose后位置可能有插入的段）
print('-- 正文Normal行距:', doc.styles['Normal'].paragraph_format.line_spacing)
print('-- 分节页边距 --')
for i, s in enumerate(doc.sections):
    print('  SEC%d L=%.2f R=%.2f T=%.2f B=%.2f cm' % (i, s.left_margin.cm, s.right_margin.cm, s.top_margin.cm, s.bottom_margin.cm))
