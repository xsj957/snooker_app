# -*- coding: utf-8 -*-
"""按学校规范化要求重排毕业论文：学校封面+诚信保证书+样式修正+TOC，输出修正版 docx。"""
import sys, io, re, shutil, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import win32com.client as w32

BASE = r'H:\work\cn_app_plus\毕业论文'
TPL = BASE + r'\广州软件学院继续教育学院关于做好2027届成人专升本毕业论文（设计）工作的通知\附件模板表格'
DRAFT = BASE + r'\毕业论文初稿-谢仕杰.docx'
COVER = TPL + r'\附件1：广州软件学院继续教育学院成人专升本毕业论文封面.docx'
PLEDGE = TPL + r'\附件2：毕业论文（设计）真实性诚信保证书.doc'
ts = datetime.datetime.now().strftime('%Y%m%d_%H%M')
OUT = BASE + r'\毕业论文-谢仕杰-格式修正版-%s.docx' % ts
shutil.copy(DRAFT, OUT)

WD_STORY, WD_SEC_BREAK = 6, 2
WD_CENTER, WD_LEFT = 1, 0
WD_EXACTLY = 4
TITLE = '斯诺克智能计分系统多端数据同步与视频链路测试框架的设计与实现'

app = w32.Dispatch('Word.Application')
app.Visible = False
try:
    app.DisplayAlerts = 0
except Exception:
    pass
doc = app.Documents.Open(OUT)

def log(m):
    print('[FIX]', m)

# ---------- 1. 删除自制封面（正文首个"摘要"标题之前的全部内容） ----------
abs_i = None
for i in range(1, 40):
    if doc.Paragraphs(i).Range.Text.strip() in ('摘要', '摘　要', '摘　　要'):
        abs_i = i
        break
if abs_i and abs_i > 1:
    doc.Range(0, doc.Paragraphs(abs_i).Range.Start).Delete()
    log('已删除自制封面段')

# ---------- 2. 删除目录占位行 ----------
for i in range(1, doc.Paragraphs.Count):
    if '更新域' in doc.Paragraphs(i).Range.Text:
        r = doc.Paragraphs(i).Range
        r.MoveEnd(1, 1)
        r.Delete()
        log('已删除目录占位文字')
        break

# ---------- 3. 开头插入学校封面模板 + 诚信保证书（各自成节） ----------
sel = app.Selection
sel.HomeKey(WD_STORY)
sel.InsertFile(COVER)
sel.InsertBreak(WD_SEC_BREAK)
sel.InsertFile(PLEDGE)
sel.InsertBreak(WD_SEC_BREAK)
log('已插入封面模板与诚信保证书，共%d节' % doc.Sections.Count)

# ---------- 4. 填写封面表格 ----------
tb = doc.Tables(1)
vals = {1: TITLE, 3: '', 4: '计算机科学与技术', 5: '2025级', 6: '谢仕杰', 7: '金慧', 8: '2026年12月'}
for row, v in vals.items():
    if not v:
        continue
    cell = tb.Cell(row, 2)
    rng = cell.Range
    rng.MoveEnd(1, -1)
    rng.Text = v
    rng.Font.Name = 'Times New Roman'
    rng.Font.NameFarEast = '宋体'
    rng.Font.Size = 15
    rng.Font.Bold = True
    rng.ParagraphFormat.Alignment = WD_CENTER
log('封面表已填（学习形式留空待确认）')

# ---------- 5. 逐段样式修正 ----------
n_sec = 0
i = 1
while i <= doc.Paragraphs.Count:
    try:
        p = doc.Paragraphs(i)
    except Exception:
        i += 1
        continue
    try:
        if p.Range.Information(12):  # in table
            i += 1
            continue
    except Exception:
        pass
    sec_idx = p.Range.Sections(1).Index
    if sec_idx < doc.Sections.Count:  # 仅正文节
        continue
    t = p.Range.Text.strip()
    if not t:
        continue
    f = p.Range.Font
    if t == '摘要':
        p.Range.MoveEnd(1, -1)
        p.Range.Text = '摘　　要'
        f = p.Range.Font
        f.NameFarEast = '黑体'; f.Name = 'Times New Roman'; f.Size = 16; f.Bold = True
        p.Range.ParagraphFormat.Alignment = WD_CENTER
        log('摘要标题→三号黑体居中')
    elif t == 'ABSTRACT':
        f.Name = 'Times New Roman'; f.NameFarEast = '黑体'; f.Size = 16; f.Bold = True
        p.Range.ParagraphFormat.Alignment = WD_CENTER
    elif t.startswith('关键词'):
        vals_txt = re.split('[:：]', t, 1)[1].strip().rstrip('。')
        vals_txt = vals_txt.replace('；', '; ').replace(';', '; ')
        rng = p.Range
        rng.End = rng.Start
        rng.Text = '关键词：'
        rng.Font.NameFarEast = '黑体'; rng.Font.Name = 'Times New Roman'
        rng.Font.Size = 16; rng.Font.Bold = True
        rng.Collapse(0)
        rng.Text = vals_txt
        rng.Font.NameFarEast = '宋体'; rng.Font.Name = 'Times New Roman'
        rng.Font.Size = 12; rng.Font.Bold = False
        log('关键词行→标签三号黑体+值小四宋体')
    elif t.upper().startswith('KEY WORDS') or t.upper().startswith('KEYWORDS'):
        vals_txt = re.split('[:：]', t, 1)[1].strip().rstrip('.')
        vals_txt = vals_txt.lower()
        rng = p.Range
        rng.End = rng.Start
        rng.Text = 'KEY WORDS:'
        rng.Font.Name = 'Times New Roman'; rng.Font.Size = 16; rng.Font.Bold = True
        rng.Collapse(0)
        rng.Text = ' ' + vals_txt
        rng.Font.Name = 'Times New Roman'; rng.Font.Size = 12; rng.Font.Bold = False
        log('KEY WORDS行→TNR三号+值小四关键词小写')
    elif t.replace('　', ' ').strip() in ('目录', '目 录'):
        f.NameFarEast = '黑体'; f.Name = 'Times New Roman'; f.Size = 18; f.Bold = True
        p.Range.ParagraphFormat.Alignment = WD_CENTER
        log('目录标题→小二黑体居中')
    elif t in ('参考文献', '致谢') or t == '附录':
        f.NameFarEast = '黑体'; f.Name = 'Times New Roman'; f.Size = 16; f.Bold = True
        p.Range.ParagraphFormat.Alignment = WD_CENTER
        log('%s标题字体MS Gothic→黑体' % t)
    elif re.match(r'^\d+\.\d+\.\d+', t):
        f.NameFarEast = '黑体'; f.Name = 'Times New Roman'; f.Size = 12; f.Bold = True
        p.Range.ParagraphFormat.Alignment = WD_LEFT
        n_sec += 1
    elif re.match(r'^\d+\.\d+', t):
        f.NameFarEast = '黑体'; f.Name = 'Times New Roman'; f.Size = 12; f.Bold = True
        p.Range.ParagraphFormat.Alignment = WD_LEFT
        n_sec += 1
    elif re.match(r'^\d+\s+\S', t) and (f.Bold or 'Heading' in p.Style.NameLocal):
        f.NameFarEast = '黑体'; f.Name = 'Times New Roman'; f.Size = 16; f.Bold = True
        p.Range.ParagraphFormat.Alignment = WD_CENTER
    i += 1
print('[INFO] 节标题改小四黑体左对齐：%d 个' % n_sec)
doc.Save()

# ---------- 6. 正文行距固定 23 磅 ----------
body = doc.Sections(doc.Sections.Count).Range
cnt = 0
bstart, bend = body.Start, body.End
i = 1
while True:
    try:
        p = body.Paragraphs(i)
    except Exception:
        break
    try:
        if not p.Range.Information(12):
            pf = p.Range.ParagraphFormat
            pf.LineSpacingRule = WD_EXACTLY
            pf.LineSpacing = 23
            cnt += 1
    except Exception:
        pass
    i += 1
    if i > 3000:
        break
print('[INFO] 行距固定23磅已设段落数：%d' % cnt)
doc.Save()

# ---------- 7. 表题移到表格上方（规范：表序表题在表格上方居中） ----------
doc.Save()
for ti in range(1, doc.Tables.Count + 1):
    tb2 = doc.Tables(ti)
    tstart = tb2.Range.Start
    tbl_end = tb2.Range.End
    # 表题段落：紧随表格、以"表x-x"开头
    cap = None
    k = 1
    while k <= doc.Paragraphs.Count:
        try:
            p = doc.Paragraphs(k)
            if p.Range.Start >= tbl_end - 1 and p.Range.Text.strip().startswith('表'):
                cap = p
                break
        except Exception:
            pass
        k += 1
    if cap is None:
        continue
    txt = cap.Range.Text.rstrip('\r\n\x0c')
    cap.Range.Delete()
    rng = tb2.Range
    rng.Collapse(1)
    rng.InsertBefore(txt + '\r')
    p2 = doc.Range(tstart, tstart + 1).Paragraphs(1)  # 刚插入的表题段
    p2.Range.Font.NameFarEast = '宋体'
    p2.Range.Font.Size = 10.5
    p2.Range.Font.Bold = True
    p2.Range.ParagraphFormat.Alignment = WD_CENTER
    print('[FIX] 表题已移至表上方：%s' % txt[:20])

# ---------- 8. 生成真实目录域 ----------
toc_title = None
for i in range(1, doc.Paragraphs.Count):
    tt = doc.Paragraphs(i).Range.Text.replace('　', ' ').strip()
    if tt in ('目录', '目 录'):
        toc_title = doc.Paragraphs(i)
        break
if toc_title:
    end = toc_title.Range.End
    doc.Range(end, end).InsertAfter('\r')
    insr = doc.Range(end + 1, end + 1)
    doc.TablesOfContents.Add(insr, True, 3)
    doc.TablesOfContents(1).Update()
    print('[FIX] 目录域已生成（3级标题）')

# ---------- 9. 页码：封面/保证书无页码，正文从1起 ----------
try:
    for si in (1, 2):
        doc.Sections(si).Footers(1).Range.Text = ''
        if si > 1:
            doc.Sections(si).Footers(1).LinkToPrevious = True
    bs = doc.Sections(doc.Sections.Count)
    bs.Footers(1).PageNumbers.RestartNumberingAtSection = True
    bs.Footers(1).PageNumbers.StartingNumber = 1
    print('[FIX] 页码已重排：正文节从1起')
except Exception as e:
    print('[WARN] 页码设置部分失败：', repr(e)[:120])

doc.Save()
doc.Close(False)
try:
    app.Quit()
except Exception:
    pass
print('SAVED:', OUT)
