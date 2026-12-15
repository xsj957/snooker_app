# -*- coding: utf-8 -*-
"""独立校验：国内APP第三期测试用例 Excel（格式/编号/步骤预期对齐/行高/合并/下拉/条件格式/两平台同步）。"""
import math, os, sys, re
import openpyxl
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tc_v103_structure import SECTIONS
from tc_v103_data_b import SMOKE

EXPECT_N = {'第三期功能': sum(len(cs) for _, _, cs in SECTIONS), '冒烟测试': len(SMOKE)}

WIDTHS = [12, 19, 12, 12, 23, 39, 32, 52, 39, 10, 14, 18, 14, 14, 18, 14, 24, 18, 14, 30]
fails, passes = [], 0


def check(name, ok, detail=''):
    global passes
    if ok:
        passes += 1
        print('PASS', name)
    else:
        fails.append(name)
        print('FAIL', name, detail)


def vlines(text, width):
    return sum(max(1, math.ceil(len(seg) / width)) for seg in str(text or '').split('\n'))


path = sys.argv[1]
wb = openpyxl.load_workbook(path)
check('sheet名称(单功能Sheet+冒烟,不拆平台)', wb.sheetnames == ['第三期功能', '冒烟测试'], str(wb.sheetnames))

titles = {}
for sn in wb.sheetnames:
    ws = wb[sn]
    prefix = 'SM-' if sn == '冒烟测试' else '斯诺克大师V1.0.3-'
    ids, tc_rows, sec_rows = [], [], []
    merged = {str(m) for m in ws.merged_cells.ranges}
    for r in range(2, ws.max_row + 1):
        a = ws.cell(row=r, column=1).value
        if a and str(a).startswith(prefix):
            ids.append(str(a))
            tc_rows.append(r)
        elif a:
            sec_rows.append(r)
    expect_ids = [prefix + ('%03d' % i if sn == '冒烟测试' else '%04d' % i)
                  for i in range(1, len(ids) + 1)]
    check('%s 编号连续无断号' % sn, len(ids) > 0 and ids == expect_ids,
          '首尾=%s..%s n=%d' % (ids[0] if ids else '-', ids[-1] if ids else '-', len(ids)))
    check('%s 用例数与数据源一致(%d)' % (sn, EXPECT_N[sn]), len(ids) == EXPECT_N[sn], 'n=%d' % len(ids))
    check('%s 合并仅Section行A:J' % sn,
          merged == {'A%d:J%d' % (r, r) for r in sec_rows}, str(merged - {'A%d:J%d' % (r, r) for r in sec_rows}))
    ok_align, ok_height, ok_style, ok_dv_cf = True, True, True, True
    detail = []
    for r in tc_rows:
        vals = [ws.cell(row=r, column=i).value for i in range(1, 21)]
        sid, sysv, mod, typ, scene, title, pre, steps, exps, prio = vals[:10]
        if not all([sysv, mod, typ, scene, title, pre, steps, exps, prio]):
            ok_align = False; detail.append('r%d空字段' % r)
        if sysv != '斯诺克大师国内APP':
            ok_align = False; detail.append('r%d系统取值' % r)
        if prio not in ('P0', 'P1', 'P2'):
            ok_align = False; detail.append('r%d优先级' % r)
        if sn == '冒烟测试' and prio != 'P0':
            ok_align = False; detail.append('r%d冒烟非P0' % r)
        ns, ne = len(str(steps).split('\n')), len(str(exps).split('\n'))
        if ns != ne:
            ok_align = False; detail.append('r%d步骤%d预期%d' % (r, ns, ne))
        if not re.match(r'^1\. ', str(steps)) or not re.match(r'^1\. ', str(exps)):
            ok_align = False; detail.append('r%d步骤未编号' % r)
        need = max(25, max(vlines(v, WIDTHS[i]) for i, v in enumerate(vals)) * 18)
        got = ws.row_dimensions[r].height or 0
        if got < need - 0.01:
            ok_height = False; detail.append('r%d行高%d<%d' % (r, got, need))
        for i in range(1, 21):
            c = ws.cell(row=r, column=i)
            if c.fill.fgColor.rgb != 'FFFCE4EC' or c.font.name != '微软雅黑' or c.font.size != 10 \
               or c.alignment.vertical != 'center' or not c.alignment.wrap_text:
                ok_style = False; detail.append('r%d c%d样式' % (r, i)); break
    check('%s 字段/取值/步骤预期对齐' % sn, ok_align, ';'.join(detail[:6]))
    check('%s 行高匹配内容' % sn, ok_height, ';'.join(detail[:6]))
    check('%s TC行样式' % sn, ok_style, ';'.join(detail[:6]))
    widths_ok = all(abs((ws.column_dimensions[get_column_letter(i)].width or 0) - w) < 0.01
                    for i, w in enumerate(WIDTHS, 1))
    check('%s 列宽符合标准' % sn, widths_ok)
    dvs = ws.data_validations.dataValidation
    dv_ok = len(dvs) == 3 and all(len(str(dv.sqref).split()) == 3 for dv in dvs)
    check('%s 下拉验证3组各3列' % sn, dv_ok, str([str(dv.sqref) for dv in dvs]))
    check('%s 条件格式K/N/Q' % sn, len(list(ws.conditional_formatting)) == 3,
          str(len(list(ws.conditional_formatting))))
    hdr = [ws.cell(row=1, column=i).value for i in range(1, 21)]
    check('%s 表头20列' % sn, hdr[0] == '用例编号' and hdr[19] == '备注' and len(hdr) == 20)
    for r in sec_rows:
        c = ws.cell(row=r, column=1)
        if not (c.font.bold and c.font.color.rgb == 'FFFFFFFF' and c.fill.fgColor.rgb == 'FF2F5496'):
            ok_dv_cf = False
        # B:J 为合并区，视觉随 A 的底色；校验 A 与未合并的 K:T
        for i in [1] + list(range(11, 21)):
            if ws.cell(row=r, column=i).fill.fgColor.rgb != 'FF2F5496':
                ok_dv_cf = False
    check('%s Section样式(底色占满A:T整行)' % sn, ok_dv_cf)
    titles[sn] = [ws.cell(row=r, column=6).value for r in tc_rows]
    dup = len(titles[sn]) != len(set(titles[sn]))
    check('%s 标题无重复' % sn, not dup)

main_titles = titles['第三期功能']
check('Apple专属用例在单Sheet内且备注标iOS端执行',
      any('Apple登录App开关动作仅影响App端' == t for t in main_titles))
ws = wb['第三期功能']
apple_ok = False
for r in range(2, ws.max_row + 1):
    if ws.cell(row=r, column=6).value == 'Apple登录App开关动作仅影响App端':
        apple_ok = 'iOS端执行' in str(ws.cell(row=r, column=20).value)
check('Apple用例备注含iOS端执行', apple_ok)
sec_titles = [str(ws.cell(row=r, column=1).value) for r in range(2, ws.max_row + 1)
              if ws.cell(row=r, column=1).value
              and not str(ws.cell(row=r, column=1).value).startswith('斯诺克大师V1.0.3-')]
check('Section顺序与PRD页面树一致', sec_titles == [t for t, _, _ in SECTIONS],
      str(sec_titles))
print('---')
print('TOTAL PASS=%d FAIL=%d' % (passes, len(fails)))
if fails:
    print('FAILED:', fails)
    sys.exit(1)
