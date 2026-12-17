# -*- coding: utf-8 -*-
"""把合并后的单节文档拆成 封面/保证书/正文 三节，正文恢复页脚页码+规范边距。"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH

PATH = sys.argv[1]
doc = Document(PATH)
body = doc.element.body

def find_para(text_pred):
    for p in doc.paragraphs:
        if text_pred(p.text.strip()):
            return p
    return None

pledge_p = find_para(lambda t: t == '毕业论文（设计）真实性诚信保证书')
abstract_p = find_para(lambda t: t in ('摘　　要', '摘要'))
assert pledge_p is not None and abstract_p is not None, '定位失败'

def make_pgmar(L, R, T, B, hdr=150, ftr=175):
    pg = OxmlElement('w:pgMar')
    for k, v in (('w:top', T), ('w:right', R), ('w:bottom', B), ('w:left', L),
                 ('w:header', hdr), ('w:footer', ftr), ('w:gutter', 0)):
        pg.set(qn(k), str(v))
    return pg

def make_pgSz():
    pg = OxmlElement('w:pgSz')
    pg.set(qn('w:w'), '11906'); pg.set(qn('w:h'), '16838')
    return pg

def insert_sect_break(before_p, pgmar):
    """在 before_p 前插入分节符(下一页)，管辖此前内容"""
    p = OxmlElement('w:p')
    pPr = OxmlElement('w:pPr')
    sect = OxmlElement('w:sectPr')
    sect.append(make_pgSz())
    sect.append(pgmar)
    pPr.append(sect)
    p.append(pPr)
    before_p._element.addprevious(p)
    return sect

CM = 567  # 1cm ≈ 567 twip
# A节：封面（沿用模板边距 3.17/3.17/2.54/2.54）
insert_sect_break(pledge_p, make_pgmar(int(3.17 * CM), int(3.17 * CM), int(2.54 * CM), int(2.54 * CM)))
# B节：保证书（同上边距）
insert_sect_break(abstract_p, make_pgmar(int(3.17 * CM), int(3.17 * CM), int(2.54 * CM), int(2.54 * CM)))

# C节（文末sectPr=正文）：边距改规范值 3.0/2.6，页码从1起
sectPr = body.find(qn('w:sectPr'))
old = sectPr.find(qn('w:pgMar'))
if old is not None:
    sectPr.remove(old)
sectPr.append(make_pgmar(int(3.0 * CM), int(2.6 * CM), int(2.54 * CM), int(2.54 * CM)))
pgn = OxmlElement('w:pgNumType')
pgn.set(qn('w:start'), '1')
sectPr.append(pgn)

# 正文节页脚：居中 PAGE 域
sec = doc.sections[-1]
sec.footer.is_linked_to_previous = False
fp = sec.footer.paragraphs[0]
fp.text = ''
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = fp.add_run()
f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' PAGE '
f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'end')
run._element.append(f1); run._element.append(it); run._element.append(f2)
run.font.size = Pt(10.5)

doc.save(PATH)
print('OK sections=%d' % len(Document(PATH).sections))
for i, s in enumerate(Document(PATH).sections):
    print('  SEC%d L=%.2f R=%.2f footer_linked=%s' % (i, s.left_margin.cm, s.right_margin.cm, s.footer.is_linked_to_previous))
