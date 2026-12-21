# -*- coding: utf-8 -*-
"""排行榜模块 Section 扩容：在 0169(全国榜) 后插入 7 条新用例（原0170迁移卡片及之后编号+7）
   流程：取消合并→insert_rows→填值/复制样式→顺序重编号→合并区下移→行高重映射+新行高计算→另存时间戳新文件
   源：iter-v1.0.3-第三期/国内APP第三期测试用例.xlsx（204条，谢仕杰12-21指令：排行榜历史bug多，补全国榜大数据量数据正确性）"""
import math
import re
from copy import copy
from datetime import datetime
import openpyxl

SRC = "iter-v1.0.3-第三期/国内APP第三期测试用例.xlsx"
INS_ROW = 178          # 0169 在第177行，新用例从178起
PAT = re.compile(r"^(斯诺克大师V1\.0\.3-)(\d{4})$")
WID = {"A":12,"B":19,"C":12,"D":12,"E":23,"F":39,"G":32,"H":52,"I":39,
       "J":10,"K":14,"L":18,"M":14,"N":14,"O":18,"P":14,"Q":24,"R":18,"S":14,"T":30}

CASES = [
 {  # X1
  "B":"斯诺克大师国内APP","C":"排行榜","D":"功能","E":"榜单迁移",
  "F":"俱乐部榜迁移至俱乐部页后排行榜页仅存全国榜无俱乐部榜残留",
  "G":"1. 已安装v1.0.3\n2. 账号有所属俱乐部且俱乐部榜有数据",
  "H":"1. 进入排行榜模块页，查看榜单类别与内容\n2. 在排行榜页查找俱乐部评级榜/单杆榜/胜率榜入口\n3. 进入俱乐部动态页，通过双榜卡片访问俱乐部榜单",
  "I":"1. 排行榜页展示全国榜（评级/单杆/胜率三类）\n2. 无俱乐部榜入口与俱乐部榜数据，不再混排\n3. 俱乐部榜经俱乐部页正常访问，数据与迁移前一致（双榜细节见用例0052-0056，不重复验证）",
  "J":"P1","T":"溯源§4-1；俱乐部2榜≠全国榜3类（A3确认/PRD§8#12误述）",
 },
 {  # X2
  "B":"斯诺克大师国内APP","C":"排行榜","D":"功能","E":"全国榜-评级",
  "F":"全国评级榜名次连续无并列断号且评级变更后榜单名次实时更新",
  "G":"1. 全国榜用户量较大（数百人以上）\n2. 存在多个同评级级数用户\n3. 用户A可打比赛使评级上升",
  "H":"1. 查看全国评级榜前若干名的排序与名次编号\n2. 核对同级数用户相对次序及名次编号整体连续性\n3. 用户A评级升一级后刷新全国评级榜，查看A的名次与数值",
  "I":"1. 级数高者在前、排序稳定不错乱（规则按PRD字面+二期基线，⚪B18细节实测记录）\n2. 并列处理口径唯一，无重复名次/跳号/翻页前后名次突变\n3. 名次与级数按当前实时评级同步更新，无旧快照残留（实时性实测记录）",
  "J":"P1","T":"溯源§4-1/§8-9；全国/省/市均按人数排序同义（⚪B19），弹窗与省市见0187/0188",
 },
 {  # X3
  "B":"斯诺克大师国内APP","C":"排行榜","D":"功能","E":"全国榜-单杆",
  "F":"全国单杆榜跨俱乐部汇总与个人最高单杆一致且刷新纪录后更新",
  "G":"1. 多个不同俱乐部均有最高单杆纪录用户\n2. 用户A当日比赛将刷新个人最高单杆",
  "H":"1. 查看全国单杆榜上榜范围与数值排序\n2. 核对榜首用户单杆值与其记录页最高单杆数据\n3. 用户A刷新最高单杆后刷新全国单杆榜",
  "I":"1. 全国用户跨俱乐部汇总上榜，按单杆分值降序\n2. 榜单值与个人记录一致，同一用户各入口数值不错位\n3. 新纪录更新榜单与排名（更新频率⚪B18实测记录），榜首易主后排序正确",
  "J":"P1","T":"溯源§4-1；与记录页最高单杆卡片同源（§1-1）",
 },
 {  # X4
  "B":"斯诺克大师国内APP","C":"排行榜","D":"功能","E":"全国榜-胜率",
  "F":"全国胜率榜小样本并列除零与胜率精度等大数据量边界正确",
  "G":"1. 造数：1场1胜、多场高胜率、同胜率不同场次、全败、无有效比赛各若干用户",
  "H":"1. 查看全国胜率榜排序\n2. 核对同胜率不同场次用户的相对次序与次级排序\n3. 查看胜率数值显示精度\n4. 查看未打过比赛/无有效比赛用户是否上榜",
  "I":"1. 有有效比赛用户按胜率降序\n2. 同胜率次级排序稳定可复现（俱乐部双榜并列=时间晚在前、荣誉榜=最先达成在前口径不同，全国榜实测记录）\n3. 显示精度统一（整数或固定小数位），无33.33333%类异常\n4. 无有效数据用户不上榜、不占名次（含未评级口径⚪B18实测记录）",
  "J":"P1","T":"溯源§三/§4-1；胜率榜仅全国榜有（A3确认）",
 },
 {  # X5
  "B":"斯诺克大师国内APP","C":"排行榜","D":"功能","E":"全国榜-大数据量",
  "F":"全国榜大数据量连续上滑分页加载用户不重复不遗漏名次连续",
  "G":"1. 全国榜用户数远超单屏（至少数页）\n2. 测试期间另有账号可刷新榜首成绩",
  "H":"1. 进入全国榜连续上滑加载5页以上\n2. 检查已加载列表中用户是否重复、遗漏及名次编号连续性\n3. 另一账号刷新榜首成绩后下拉重新加载\n4. 滑动至列表末尾查看尾态",
  "I":"1. 加载流畅、保持浏览位置，无白屏/崩溃\n2. 无重复无遗漏，名次跨页连续\n3. 刷新后排名正确更新，无旧榜首滞留或错乱\n4. 到底显示无更多提示；数据不足一页时不出现空加载",
  "J":"P1","T":"溯源§4-1；分页规则未定（⚪B18），实测记录每页条数/翻页方式",
 },
 {  # X6
  "B":"斯诺克大师国内APP","C":"排行榜","D":"功能","E":"全国榜-回归",
  "F":"全国榜大数据量下头像批量加载正常且已注销用户头像点击弹toast",
  "G":"1. 榜单含自定义头像、默认头像、已注销用户\n2. 可模拟弱网",
  "H":"1. 快速滑动全国榜至中后段，观察头像加载\n2. 点击榜单中已注销用户的头像\n3. 弱网下头像加载失败后恢复网络",
  "I":"1. 头像短时间内显示，无长期灰块（回归二期排行榜遗留bug\"头像加载慢/失败\"，全国榜数据量大更易复现）\n2. 弹toast\"该用户已注销\"，不进入空白页（二期基线）\n3. 网络恢复后头像补拉显示，不长期空白",
  "J":"P1","T":"溯源二期需求遗留问题#6/#3；二期修复后于三期新场景验证",
 },
 {  # X7
  "B":"斯诺克大师国内APP","C":"排行榜","D":"性能","E":"全国榜-性能",
  "F":"全国榜大数据量下首屏加载与滑动流畅度可用",
  "G":"1. 测试环境全国榜用户量达数千级\n2. 使用中低端机型",
  "H":"1. 冷启动后进入全国榜，重复3次记录首屏展示时间\n2. 列表全速上下滑动\n3. 在榜单页反复切换三类榜单5分钟后观察稳定性",
  "I":"1. 首屏秒级加载无明显等待（记录实测值，超出基线反馈开发）\n2. 滑动无明显卡顿/白屏/错位，加载占位及时出现\n3. 无崩溃、无内存异常增长",
  "J":"P2","T":"溯源§4-1；项目无官方性能指标，实测数据记录供开发评估",
 },
]

wb = openpyxl.load_workbook(SRC)
ws = wb["第三期功能"]

# ---- 预检 ----
assert str(ws.cell(177, 1).value).endswith("0169"), f"行177编号={ws.cell(177,1).value!r}"
assert str(ws.cell(178, 1).value).endswith("0170"), f"行178编号={ws.cell(178,1).value!r}"
for m in ws.merged_cells.ranges:
    assert not (m.min_row <= INS_ROW <= m.max_row and m.min_row != INS_ROW), \
        f"插入点落在合并区 {m} 内"

# 记录样式模板(取0170行) / 合并区 / 行高
tpl = {c: (copy(ws.cell(178, c).font), copy(ws.cell(178, c).fill),
           copy(ws.cell(178, c).border), copy(ws.cell(178, c).alignment),
           ws.cell(178, c).number_format, copy(ws.cell(178, c).protection))
       for c in range(1, 21)}
merges = [str(m) for m in list(ws.merged_cells.ranges)]
heights = {r: (ws.row_dimensions[r].height if r in ws.row_dimensions else None)
           for r in range(1, ws.max_row + 1)}

N = len(CASES)
# 1) 取消所有合并
for m in merges:
    ws.unmerge_cells(m)
# 2) 插入行
ws.insert_rows(INS_ROW, N)
# 3) 填新用例 + 复制样式
for i, case in enumerate(CASES):
    r = INS_ROW + i
    for c in range(1, 21):
        cell = ws.cell(r, c)
        (cell.font, cell.fill, cell.border, cell.alignment,
         cell.number_format, cell.protection) = tpl[c]
    for col, v in case.items():
        ws.cell(r, openpyxl.utils.column_index_from_string(col)).value = v
# 4) 全表顺序重编号（原顺序连续，重排即整体+7）
seq = 0
for r in range(1, ws.max_row + 1):
    v = ws.cell(r, 1).value
    is_new = INS_ROW <= r < INS_ROW + N
    if is_new or (v and PAT.match(str(v).strip())):
        seq += 1
        ws.cell(r, 1).value = f"斯诺克大师V1.0.3-{seq:04d}"
assert seq == 204 + N, f"重编号总数异常: {seq}"
# 5) 合并区下移（min_row>=INS_ROW 的 section 头 +N）
for m in merges:
    mm = re.match(r"A(\d+):J(\d+)", m)
    r1, r2 = int(mm.group(1)), int(mm.group(2))
    if r1 >= INS_ROW:
        r1 += N; r2 += N
    ws.merge_cells(f"A{r1}:J{r2}")
# 6) 行高重映射（>=INS_ROW 原行高 +N）+ 新行按公式计算
for r in range(ws.max_row, INS_ROW - 1, -1):
    old_h = heights.get(r - N)
    if old_h is not None:
        ws.row_dimensions[r].height = old_h

def calc_h(r):
    mx = 1
    for col, w in WID.items():
        v = ws.cell(r, openpyxl.utils.column_index_from_string(col)).value
        if not v:
            continue
        lines = sum(max(1, math.ceil(len(seg) / w)) for seg in str(v).split("\n"))
        mx = max(mx, lines)
    return max(25, mx * 18)

for i in range(N):
    ws.row_dimensions[INS_ROW + i].height = calc_h(INS_ROW + i)

# 校准参考：已有行公式值 vs 实际值
for r in (177, 185, 186, 187):
    print(f"校准 行{r}: 公式={calc_h(r)} 实际={ws.row_dimensions[r].height}")

ts = datetime.now().strftime("%Y%m%d_%H%M")
out = f"iter-v1.0.3-第三期/国内APP第三期测试用例-{ts}.xlsx"
try:
    wb.save(out)
except PermissionError:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = f"iter-v1.0.3-第三期/国内APP第三期测试用例-{ts}.xlsx"
    wb.save(out)
print("SAVED:", out)
