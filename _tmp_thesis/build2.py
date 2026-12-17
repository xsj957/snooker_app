# -*- coding: utf-8 -*-
"""纯python-docx方案：学校封面+诚信保证书页+样式规范化修正，docxcompose合并输出。"""
import sys, io, re, shutil, datetime, copy
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docxcompose.composer import Composer

BASE = r'H:\work\cn_app_plus\毕业论文'
TPL = BASE + r'\广州软件学院继续教育学院关于做好2027届成人专升本毕业论文（设计）工作的通知\附件模板表格'
DRAFT = BASE + r'\毕业论文初稿-谢仕杰.docx'
COVER = TPL + r'\附件1：广州软件学院继续教育学院成人专升本毕业论文封面.docx'
ts = datetime.datetime.now().strftime('%Y%m%d_%H%M')
OUT = BASE + r'\毕业论文-谢仕杰-格式修正版-%s.docx' % ts
WORK = r'H:\work\cn_app_plus\_tmp_thesis'
TITLE = '斯诺克智能计分系统多端数据同步与视频链路测试框架的设计与实现'

BLACK = RGBColor(0, 0, 0)

def set_fonts(target_font, ascii_name, ea_name, size, bold=None):
    target_font.name = ascii_name
    el = target_font.element if hasattr(target_font, 'element') else target_font._element
    rPr = el.get_or_add_rPr() if hasattr(el, 'get_or_add_rPr') else None
    if rPr is not None:
        rf = rPr.find(qn('w:rFonts'))
        if rf is None:
            rf = OxmlElement('w:rFonts'); rPr.append(rf)
        rf.set(qn('w:ascii'), ascii_name)
        rf.set(qn('w:hAnsi'), ascii_name)
        rf.set(qn('w:eastAsia'), ea_name)
    target_font.size = Pt(size)
    if bold is not None:
        target_font.bold = bold
    target_font.color.rgb = BLACK

def run_ea(run, ea_name):
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rPr.insert(0, rf)
    rf.set(qn('w:eastAsia'), ea_name)

# ========== A. 封面模板填写 ==========
cov = Document(COVER)
tb = cov.tables[0]
fill = {0: TITLE, 2: '', 3: '计算机科学与技术', 4: '2025级',
        5: '谢仕杰', 6: '金慧', 7: '2026年12月'}
for ri, val in fill.items():
    if not val:
        continue
    cell = tb.cell(ri, 1)
    p = cell.paragraphs[0]
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    r = p.add_run(val)
    set_fonts(r.font, 'Times New Roman', '宋体', 15, True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
cov.save(WORK + r'\cover_filled.docx')
print('[A] 封面已填, 题目行r01 学习形式留空')

# ========== B. 诚信保证书页重建（文字内容与附件2一致） ==========
pl = Document()
sec = pl.sections[0]
from docx.shared import Cm
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.54)
sec.left_margin, sec.right_margin = Cm(3.17), Cm(3.17)
def pl_par(text, ea, size, bold, align, indent=False):
    p = pl.add_paragraph()
    p.alignment = align
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p.paragraph_format.line_spacing = Pt(28)
    r = p.add_run(text)
    set_fonts(r.font, 'Times New Roman', ea, size, bold)
    return p
pl_par('', '宋体', 16, False, WD_ALIGN_PARAGRAPH.LEFT)
pl_par('广州软件学院高等学历继续教育专升本', '黑体', 16, True, WD_ALIGN_PARAGRAPH.CENTER)
pl_par('毕业论文（设计）真实性诚信保证书', '黑体', 22, True, WD_ALIGN_PARAGRAPH.CENTER)
pl_par('', '宋体', 16, False, WD_ALIGN_PARAGRAPH.LEFT)
pl_par('本人声明所提交的设计（论文）是我个人在老师指导下进行的研究工作及取得的研究成果。'
       '尽我所知，除了设计（论文）中特别加以标注和致谢的地方外，设计（论文）中没有弄虚作假，'
       '没有抄袭或复制其他人或集体已经发表或撰写的研究成果，也不包含为获得广州软件学院或其它'
       '教育机构的学位或证书而使用过的材料。对设计（论文）的研究成果做出贡献的个人和集体，'
       '均已作了明确的标明。本人完全意识到本声明的法律后果由本人承担。',
       '仿宋_GB2312', 16, False, WD_ALIGN_PARAGRAPH.LEFT, indent=True)
pl_par('', '宋体', 16, False, WD_ALIGN_PARAGRAPH.LEFT)
for line in ('设计（论文）作者所属教学管理点：起点', '设计（论文）作者签名：谢仕杰', '日期：2026年12月17日'):
    pl_par(line, '仿宋_GB2312', 16, False, WD_ALIGN_PARAGRAPH.LEFT)
pl.save(WORK + r'\pledge.docx')
print('[B] 诚信保证书页已生成')

# ========== C. 正文样式修正 ==========
doc = Document(DRAFT)
paras = doc.paragraphs

# C1 删除自制封面（到"摘要"标题为止）
idx = next(i for i, p in enumerate(paras) if p.text.strip() == '摘要')
for p in paras[:idx]:
    p._element.getparent().remove(p._element)
print('[C1] 删除旧封面段 %d 个' % idx)

# C2 删除目录占位段
for p in list(doc.paragraphs):
    if '更新域' in p.text:
        p._element.getparent().remove(p._element)
        print('[C2] 目录占位段已删')
        break

# C3 标题样式（Heading 1/2/3）规范化
for sname in ('Heading 1', 'Heading 2', 'Heading 3'):
    st = doc.styles[sname]
    set_fonts(st.font, 'Times New Roman', '黑体',
              16 if sname == 'Heading 1' else 12, True)
    st.font.italic = False

# C4 逐段处理标题/摘要/关键词等
for p in doc.paragraphs:
    t = p.text.strip()
    if not t:
        continue
    sname = p.style.name
    if sname.startswith('Heading'):
        if t == '摘要':
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            r = p.add_run('摘　　要')
        elif t in ('参考文献', '致谢', '附录', 'ABSTRACT'):
            pass
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h1 = bool(re.match(r'^\d+\s+\S', t)) or t in ('摘　　要', '摘要', 'ABSTRACT', '参考文献', '致谢', '附录')
        for r in p.runs:
            set_fonts(r.font, 'Times New Roman', '黑体', 16 if h1 else 12, True)
        if not h1:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    elif t.replace('　', '').replace(' ', '') == '目录':
        for r in p.runs:
            set_fonts(r.font, 'Times New Roman', '黑体', 18, True)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # 插入目录域
        fldp = OxmlElement('w:p')
        fld = OxmlElement('w:fldSimple')
        fld.set(qn('w:instr'), 'TOC \\o "1-3" \\h \\z \\u')
        r = OxmlElement('w:r'); rt = OxmlElement('w:t')
        rt.text = '（目录为域：全选后按F9或右键“更新域”生成页码）'
        r.append(rt); fld.append(r); fldp.append(fld)
        p._element.addnext(fldp)
        print('[C4] 目录域已插入（打开后F9刷新）')
    elif t.startswith('关键词'):
        vals = re.split('[:：]', t, 1)[1].strip().rstrip('。').replace('；', '; ').replace(';', '; ')
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
        r1 = p.add_run('关键词：')
        set_fonts(r1.font, 'Times New Roman', '黑体', 16, True)
        r2 = p.add_run(vals)
        set_fonts(r2.font, 'Times New Roman', '宋体', 12, False)
        print('[C4] 关键词行重建')
    elif t.upper().startswith('KEY WORDS') or t.upper().startswith('KEYWORDS'):
        vals = re.split('[:：]', t, 1)[1].strip().rstrip('.')
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
        r1 = p.add_run('KEY WORDS:')
        set_fonts(r1.font, 'Times New Roman', '黑体', 16, True)
        r2 = p.add_run(' ' + vals.lower())
        set_fonts(r2.font, 'Times New Roman', '宋体', 12, False)
        print('[C4] KEY WORDS行重建（关键词小写）')

# C5 Normal样式 + 段内行距固定23磅
nst = doc.styles['Normal']
set_fonts(nst.font, 'Times New Roman', '宋体', 12, None)
nst.font.bold = False
nst.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
nst.paragraph_format.line_spacing = Pt(23)
for p in doc.paragraphs:
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(23)
print('[C5] 正文行距固定23磅已设')

# C6 表题移到表格上方
body = doc.element.body
n = 0
for tbl in body.iter(qn('w:tbl')):
    el = tbl.getnext()
    while el is not None:
        if el.tag == qn('w:p'):
            texts = ''.join(t.text or '' for t in el.iter(qn('w:t')))
            if re.match(r'^表\d+-\d+', texts.strip()):
                tbl.addprevious(el)
                n += 1
                print('[C6] 表题上移: %s' % texts.strip()[:20])
                break
        el = el.getnext()
# 表题格式：宋体五号加粗居中
for p in doc.paragraphs:
    if re.match(r'^表\d+-\d+', p.text.strip()):
        for r in p.runs:
            set_fonts(r.font, 'Times New Roman', '宋体', 10.5, True)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

# C7 正文节页码从1开始
sectPr = doc.sections[0]._sectPr
pg = OxmlElement('w:pgNumType')
pg.set(qn('w:start'), '1')
sectPr.append(pg)
doc.save(WORK + r'\body_fixed.docx')
print('[C7] 正文已存, 表题共移%d个' % n)

# ========== D. 合并：封面 → 保证书 → 正文 ==========
master = Document(WORK + r'\cover_filled.docx')
comp = Composer(master)
comp.append(Document(WORK + r'\pledge.docx'))
comp.append(Document(WORK + r'\body_fixed.docx'))
comp.save(OUT)
print('SAVED:', OUT)
