# -*- coding: utf-8 -*-
"""生成 国内APP第三期测试用例（不含鸿蒙业务功能）Excel，格式严格遵循全局 CLAUDE.md 模板。"""
import math, os, sys, datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tc_v103_structure import SECTIONS
from tc_v103_data_b import SMOKE

HEADERS = ['用例编号', '测试系统', '测试模块', '测试类型', '测试场景', '用例标题', '前置条件',
           '操作步骤', '预期结果', '优先级', 'sit1执行结果', 'sit1执行时间', 'sit1测试人员',
           'sit2执行结果', 'sit2执行时间', 'sit2测试人员', 'uat执行结果', 'uat执行时间',
           'uat测试人员', '备注']
WIDTHS = [12, 19, 12, 12, 23, 39, 32, 52, 39, 10, 14, 18, 14, 14, 18, 14, 24, 18, 14, 30]
CENTER_COLS = {1, 2, 3, 4, 5, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19}
LEFT_COLS = {6, 7, 8, 9, 20}
SYS = '斯诺克大师国内APP'
STAFF = '张梓聪,谢仕杰,邹德乾'

thin = Side(style='thin')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
FONT = Font(name='微软雅黑', size=10)
FONT_H = Font(name='微软雅黑', size=10, bold=True, color='FFFFFFFF')
FILL_H = PatternFill('solid', fgColor='FF2F5496')
FILL_TC = PatternFill('solid', fgColor='FFFCE4EC')
AL_C = Alignment(horizontal='center', vertical='center', wrap_text=True)
AL_L = Alignment(horizontal='left', vertical='center', wrap_text=True)


def visual_lines(text, width):
    total = 0
    for seg in str(text if text is not None else '').split('\n'):
        total += max(1, math.ceil(len(seg) / width))
    return total


def row_height(values):
    return max(25, max(visual_lines(v, WIDTHS[i]) for i, v in enumerate(values)) * 18)


def numbered(items):
    return '\n'.join('%d. %s' % (i + 1, s) for i, s in enumerate(items))


def add_validations(ws):
    dv_res = DataValidation(type='list', formula1='"通过,失败"', allow_blank=True)
    dv_staff = DataValidation(type='list', formula1='"%s"' % STAFF, allow_blank=True)
    dv_date = DataValidation(type='date', operator='greaterThanOrEqual',
                             formula1='DATE(2025,1,1)', allow_blank=True)
    for dv in (dv_res, dv_staff, dv_date):
        ws.add_data_validation(dv)
    for col in ('K', 'N', 'Q'):
        dv_res.add('%s2:%s10000' % (col, col))
    for col in ('M', 'P', 'S'):
        dv_staff.add('%s2:%s10000' % (col, col))
    for col in ('L', 'O', 'R'):
        dv_date.add('%s2:%s10000' % (col, col))
    for col in ('K', 'N', 'Q'):
        rng = '%s2:%s10000' % (col, col)
        ws.conditional_formatting.add(rng, CellIsRule(
            operator='equal', formula=['"通过"'],
            font=Font(bold=True, color='FF006100'), fill=PatternFill('solid', fgColor='FFC6EFCE')))
        ws.conditional_formatting.add(rng, CellIsRule(
            operator='equal', formula=['"失败"'],
            font=Font(bold=True, color='FF9C0006'), fill=PatternFill('solid', fgColor='FFFFC7CE')))


def write_sheet(ws, sections, prefix, fmt):
    for i, w in enumerate(WIDTHS, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for i, h in enumerate(HEADERS, 1):
        c = ws.cell(row=1, column=i, value=h)
        c.font, c.fill, c.alignment, c.border = FONT_H, FILL_H, AL_C, BORDER
    ws.row_dimensions[1].height = 30
    r, num = 2, 0
    for sec_title, module, cases in sections:
        c = ws.cell(row=r, column=1, value=sec_title)
        c.font, c.fill, c.alignment = FONT_H, FILL_H, AL_L
        # Section 行底色占满整行 A:T（v33 谢仕杰截图反馈：原仅 A:J 合并区有色）
        for i in range(1, 21):
            ws.cell(row=r, column=i).border = BORDER
            ws.cell(row=r, column=i).fill = FILL_H
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=10)
        ws.row_dimensions[r].height = 25
        r += 1
        for case in cases:
            num += 1
            vals = [prefix + (fmt % num), SYS, module, case['typ'], case['scene'], case['title'],
                    case['pre'], numbered(case['steps']), numbered(case['expects']),
                    case['prio'], None, None, None, None, None, None, None, None, None,
                    case['note']]
            for i, v in enumerate(vals, 1):
                c = ws.cell(row=r, column=i, value=v)
                c.font, c.fill, c.border = FONT, FILL_TC, BORDER
                c.alignment = AL_C if i in CENTER_COLS else AL_L
            ws.row_dimensions[r].height = row_height(vals)
            r += 1
    add_validations(ws)
    return num


def main():
    # 谢仕杰 12-15 指令：三期不拆安卓/国内iOS Sheet（功能不涉及支付/登录）；
    # 小程序下载引导与两端联动用例并入同一 Sheet 独立 Section。
    sections = SECTIONS
    wb = openpyxl.Workbook()
    ws_a = wb.active
    ws_a.title = '第三期功能'
    n_a = write_sheet(ws_a, sections, '斯诺克大师V1.0.3-', '%04d')
    ws_s = wb.create_sheet('冒烟测试')
    n_s = write_sheet(ws_s, [('第三期核心主流程（冒烟）', '主流程', SMOKE)], 'SM-', '%03d')
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M')
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       'iter-v1.0.3-第三期', '国内APP第三期测试用例-%s.xlsx' % ts)
    try:
        wb.save(out)
    except PermissionError:
        ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        out = out.replace('.xlsx', '-%s.xlsx' % datetime.datetime.now().strftime('%H%M%S'))
        wb.save(out)
    print('SAVED:', out)
    print('第三期功能=%d 冒烟=%d' % (n_a, n_s))


if __name__ == '__main__':
    main()
