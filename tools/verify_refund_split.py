# -*- coding: utf-8 -*-
"""独立校验拆分结果，输出 PASS/FAIL。"""
import io
import sys
import glob
from openpyxl import load_workbook

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

SRC = r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单.xlsx"
OUT = sorted(glob.glob(r"H:\work\cn_app_plus\iter-v1.0.3-第三期\测试支付功能垫付款申请退回清单-微信苹果分类-*.xlsx"))[-1]
print("检查文件:", OUT)

results = []

def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))

src = load_workbook(SRC)
s1 = src["Sheet1"]
src_rows = [(s1.cell(r, 2).value, s1.cell(r, 3).value) for r in range(3, 20)]
src_total = sum(float(v) for _, v in src_rows)

wb = load_workbook(OUT)
check("Sheet 齐全", set(["Sheet1", "微信支付", "苹果支付", "filedemo (1)"]).issubset(set(wb.sheetnames)), str(wb.sheetnames))

def sheet_stats(name, expect_prefix):
    ws = wb[name]
    # 数据行 = 表头(2) 之后直到合计行之前
    vals, imgs = [], []
    r = 3
    while ws.cell(r, 1).value and "合计" not in str(ws.cell(r, 1).value):
        vals.append((ws.cell(r, 2).value, ws.cell(r, 3).value))
        r += 1
    for img in ws._images:
        imgs.append((img.anchor._from.row + 1, img.anchor._from.col + 1))
    total_label = ws.cell(r, 1).value
    sum_formula = ws.cell(r, 3).value
    amt = sum(float(v) for _, v in vals)
    ok_prefix = all(expect_prefix(str(b)) for b, _ in vals)
    check(f"[{name}] 全部行符合规则", ok_prefix, str([b for b, _ in vals] if not ok_prefix else ""))
    check(f"[{name}] 图片数=数据行数 且都在F列", len(imgs) == len(vals) and all(c == 6 for _, c in imgs),
          f"imgs={len(imgs)} rows={len(vals)} cols={sorted(set(c for _, c in imgs))}")
    check(f"[{name}] 合计行文案", total_label and "合计" in total_label, str(total_label))
    check(f"[{name}] SUM 范围正确", sum_formula == "=SUM(C3:C%d)" % (2 + len(vals)), str(sum_formula))
    return len(vals), amt

n_wx, amt_wx = sheet_stats("微信支付", lambda b: b.startswith("202611"))
n_ap, amt_ap = sheet_stats("苹果支付", lambda b: "MSD" in b.upper())
check("微信 8 笔", n_wx == 8, n_wx)
check("苹果 9 笔", n_ap == 9, n_ap)
check("金额守恒 58+113=171", abs(amt_wx - 58) < 0.01 and abs(amt_ap - 113) < 0.01 and abs(amt_wx + amt_ap - src_total) < 0.01,
      f"wx={amt_wx} apple={amt_ap} src={src_total}")

# 与源表逐行核对：每笔订单号在两表并集中与源表 17 笔完全一致
s1_wx = sorted(b for b, _ in src_rows if str(b).startswith("202611"))
s1_ap = sorted(b for b, _ in src_rows if "MSD" in str(b).upper())
wx = wb["微信支付"]
ap = wb["苹果支付"]
got_wx = sorted(str(wx.cell(r, 2).value) for r in range(3, 3 + 8))
got_ap = sorted(str(ap.cell(r, 2).value) for r in range(3, 3 + 9))
check("微信订单号与源表一致", got_wx == sorted(s1_wx), f"{got_wx} vs {sorted(s1_wx)}")
check("苹果订单号与源表一致", got_ap == sorted(s1_ap), f"{got_ap} vs {sorted(s1_ap)}")

# 原 Sheet1 在新文件中保持完整
ws1 = wb["Sheet1"]
check("新文件内 Sheet1 数据未动", ws1.max_row == 20 and len(ws1._images) == 17,
      f"max_row={ws1.max_row} imgs={len(ws1._images)}")
check("行高/筛选保留", ws1.row_dimensions[3].height and wb["微信支付"].auto_filter.ref and wb["苹果支付"].auto_filter.ref,
      f"wx filter={wb['微信支付'].auto_filter.ref}")

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print("PASS" if ok else "FAIL", "-", name, ("| " + str(detail)) if detail and not ok else "")
print("=" * 40)
print("总结: %d 项校验, %d 项通过, %d 项失败" % (len(results), len(results) - len(fails), len(fails)))
