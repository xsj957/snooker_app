# -*- coding: utf-8 -*-
"""重写《测试支付功能垫付款申请退回清单》：删除10月记录，录入11月支付记录（17笔，合计171.00）
   数据源：第二期报销图片/ 8张微信账单详情(_6) + 9张Apple订单收据(_343，张梓聪 13538506002@163.com)
   风格复刻原表：微软雅黑10、thin边框、居中换行、F列嵌图(OneCellAnchor 600075x1333500)、行高192.65"""
import os, shutil, datetime, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage
from openpyxl.drawing.spreadsheet_drawing import OneCellAnchor, AnchorMarker
from openpyxl.drawing.xdr import XDRPositiveSize2D

DIR = r'H:/work/cn_app_plus/第二期报销图片'
SRC = os.path.join(DIR, '测试支付功能垫付款申请退回清单(1).xlsx')
BAK = os.path.join(DIR, '备份-10月清单-原始.xlsx')
if not os.path.exists(BAK):
    shutil.copy2(SRC, BAK)
    print('BACKUP ->', BAK)

# (支付时间, 商户订单号, 金额, 退款原因, 交易单号/文稿编号, 截图文件, 备注)
ROWS = [
    ('2026年11月4日 12:00:22',  '202611041200140938', 9,  '测试退回', '4500000509202611049413551596', '微信图片_20261216145636_329_6.jpg', '微信支付（零钱）·打球视频'),
    ('2026年11月9日 19:43',     'MSD4SGHX5S',         3,  '测试退回', '800216768974',  '微信图片_20261216144522_78_343.jpg', 'Apple账单（张梓聪）·视频解锁3.00共1笔'),
    ('2026年11月10日 11:38~14:19','MSD4SJB9XK',       13, '测试退回', '770217398709',  '微信图片_20261216144521_77_343.jpg', 'Apple账单·视频解锁3.00×4+1.00×1共5笔'),
    ('2026年11月10日 14:26',    'MSD4SJ2X4',          1,  '测试退回', '838217619145',  '微信图片_20261216144519_76_343.jpg', 'Apple账单·视频解锁1.00共1笔'),
    ('2026年11月10日 14:33~17:16','MSD4SJMGH1',       30, '测试退回', '688217329234',  '微信图片_20261216144518_75_343.jpg', 'Apple账单·视频解锁3.00×4+视频套餐9.00×2共6笔'),
    ('2026年11月11日 10:47:16', '202611111047090402', 3,  '测试退回', '4500000565202611116331049955', '微信图片_20261216145634_325_6.jpg', '微信支付（零钱）·视频解锁'),
    ('2026年11月11日 14:42~17:57','MSD4SM2X5Y',       21, '测试退回', '758218070401',  '微信图片_20261216144512_74_343.jpg', 'Apple账单·视频套餐9.00×2+视频解锁3.00×1共3笔'),
    ('2026年11月11日 17:25:52', '202611111725460075', 9,  '测试退回', '4500000545202611114390323059', '微信图片_20261216145634_326_6.jpg', '微信支付（零钱）·打球视频'),
    ('2026年11月11日 17:37:49', '202611111737420445', 9,  '测试退回', '4500000391202611116941082626', '微信图片_20261216145635_328_6.jpg', '微信支付（零钱）·打球视频'),
    ('2026年11月11日 19:01',    'MSD4SMM0G0',         9,  '测试退回', '760217857756',  '微信图片_20261216144504_73_343.jpg', 'Apple账单·视频套餐9.00共1笔'),
    ('2026年11月11日 19:14:01', '202611111913550174', 9,  '测试退回', '4500000545202611115375780301', '微信图片_20261216145635_327_6.jpg', '微信支付（零钱）·视频套餐'),
    ('2026年11月11日 20:19:00', '202611112018530618', 9,  '测试退回', '4500000545202611114021104474', '微信图片_20261216145633_324_6.jpg', '微信支付（零钱）·视频套餐'),
    ('2026年11月12日 16:58:36', '202611121658300912', 9,  '测试退回', '4500000543202611121063188479', '微信图片_20261216145633_323_6.jpg', '微信支付（零钱）·打球视频'),
    ('2026年11月13日 10:17~10:36','MSD4SVL4F3',       13, '测试退回', '722218637746',  '微信图片_20261216144502_72_343.jpg', 'Apple账单·视频解锁3.00+10.00共2笔'),
    ('2026年11月30日 14:13~14:43','MSD4VK4WFY',       18, '测试退回', '764227001748',  '微信图片_20261216144459_71_343.jpg', 'Apple账单·视频券套餐9.00（App内购）+视频套餐9.00（微信）共2笔'),
    ('2026年11月30日 15:36:11', '202611301536040923', 1,  '测试退回', '4500000524202611303424339654', '微信图片_20261216145632_322_6.jpg', '微信支付（零钱）·视频解锁'),
    ('2026年11月30日 19:22~19:29','MSD4VL0DJW',       5,  '测试退回', '816226762424',  '微信图片_20261216144453_70_343.jpg', 'Apple账单·视频解锁3.00+精彩视频1.00（App内购）+视频解锁1.00共3笔'),
]

wb = load_workbook(BAK if os.path.exists(BAK) else SRC)  # 始终从10月干净备份重建
ws = wb['Sheet1']

# 清旧数据与旧图
ws.unmerge_cells('A25:B25')
ws.unmerge_cells('A1:F1')
ws._images = []
ws.delete_rows(3, ws.max_row - 2)

thin = Side(style='thin')
border = Border(left=thin, right=thin, top=thin, bottom=thin)
f_data = Font(name='微软雅黑', size=10)
a_data = Alignment(horizontal='center', vertical='center', wrap_text=True)

# 表头 + G 列备注
ws['G2'] = '备注'
g2 = ws['G2']
g2.font = Font(name='微软雅黑', size=10, bold=True)
g2.alignment = a_data
g2.border = border
ws.column_dimensions['G'].width = 42

# 数据行
r = 3
for row in ROWS:
    # F 列（账单截图）只嵌图、不写文字；其余列按 时间/订单号/金额/原因/单号/备注 落位
    layout = [row[0], row[1], row[2], row[3], row[4], None, row[6]]
    for ci, val in enumerate(layout, start=1):
        cell = ws.cell(row=r, column=ci, value=val)
        cell.font = f_data
        cell.alignment = a_data
        cell.border = border
    ws.row_dimensions[r].height = 192.65
    # F 列嵌图
    img_path = os.path.join(DIR, row[5])
    img = XLImage(img_path)
    img.anchor = OneCellAnchor(
        _from=AnchorMarker(col=5, colOff=9525, row=r-1, rowOff=9525),
        ext=XDRPositiveSize2D(600075, 1333500))
    ws.add_image(img)
    r += 1

# 合计行
last = r - 1
ws.merge_cells(f'A{r}:B{r}')
ws.cell(row=r, column=1, value=f'合计（共 {len(ROWS)} 笔）')
ws.cell(row=r, column=3, value=f'=SUM(C3:C{last})')
for ci in range(1, 8):
    c = ws.cell(row=r, column=ci)
    c.font = f_data; c.alignment = a_data; c.border = border
ws.row_dimensions[r].height = 21
ws.merge_cells('A1:G1')

OUT = os.path.join(DIR, '测试支付功能垫付款申请退回清单-11月-%s.xlsx' % datetime.datetime.now().strftime('%Y%m%d_%H%M'))
try:
    wb.save(SRC)
    OUT = SRC
except PermissionError:
    wb.save(OUT)
amt = sum(x[2] for x in ROWS)
print(f'SAVED: {OUT}')
print(f'rows={len(ROWS)} total={amt} images_expected={len(ROWS)}')
assert amt == 171, f'金额校验失败: {amt} != 171'
print('DONE')
