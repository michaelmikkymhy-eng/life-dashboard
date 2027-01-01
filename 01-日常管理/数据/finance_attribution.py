#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财务明细双口径只读汇总：现金收付月(B) vs 归属月(G)。

用法（在 数据/ 目录下）：
    python3 finance_attribution.py                 # 全部年份
    python3 finance_attribution.py --year 2027   # 指定年（按现金月或归属月命中）
    python3 finance_attribution.py --month 2027-01 # 指定月（现金月或归属月命中）
    python3 finance_attribution.py --year 2027 --top 8

说明：
- 只读，不写台账、不调用 sync.py，可随时删除本文件回滚。
- 归属月 G 为空时回退为现金月 B，并在结尾统计“未填归属月”的笔数。
- 收入按 H「收入来源」分组；支出按 I「支出属性」、J「子分类标签」、F「大类」分组。
- 退款/冲回为负数，自然抵减对应口径。
"""
import argparse
import os
from collections import defaultdict

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "生活数据总台账.xlsx")


def month_of(v, date_v):
    if v not in (None, ""):
        return str(v)[:7]
    return str(date_v)[:7] if date_v else "未知月份"


def money(x):
    return f"{x:>11.2f}"


def top_items(d, n):
    return sorted(d.items(), key=lambda kv: -abs(kv[1]))[:n]


def main():
    ap = argparse.ArgumentParser(description="财务双口径汇总（现金/归属）")
    ap.add_argument("--year", default=None, help="只看某年，如 2027（现金月或归属月命中）")
    ap.add_argument("--month", default=None, help="只看某月，如 2027-01（现金月或归属月命中）")
    ap.add_argument("--top", type=int, default=10, help="分组明细最多显示条数")
    a = ap.parse_args()

    wb = openpyxl.load_workbook(LEDGER, data_only=True, read_only=True)
    ws = wb["财务明细"]

    cash = defaultdict(lambda: [0.0, 0.0])      # [收入, 支出]
    attr = defaultdict(lambda: [0.0, 0.0])
    src = defaultdict(float)                     # 收入来源
    exp_attr = defaultdict(float)                # 支出属性
    exp_tag = defaultdict(float)                # 子分类标签（多标签拆分累加）
    exp_cat = defaultdict(float)                # 支出大类
    unattr = 0
    n = 0

    for r in ws.iter_rows(min_row=2, values_only=True):
        date_v, cash_m, name, typ, amt, cat = r[0], r[1], r[2], r[3], r[4], r[5]
        if date_v is None:
            continue
        cash_m = month_of(cash_m, date_v)
        attr_m = month_of(r[6], date_v)
        if r[6] in (None, ""):
            unattr += 1

        if a.year and not (cash_m.startswith(a.year) or attr_m.startswith(a.year)):
            continue
        if a.month and cash_m != a.month and attr_m != a.month:
            continue

        amt = float(amt or 0)
        typ = str(typ or "").strip().lower()
        n += 1

        if typ == "income":
            cash[cash_m][0] += amt
            attr[attr_m][0] += amt
            src[str(r[7] or "未填来源")] += amt
        else:  # expense；负数为退款/冲回，按原分类带符号冲减
            cash[cash_m][1] += amt
            attr[attr_m][1] += amt
            exp_attr[str(r[8] or "未填属性")] += amt
            exp_cat[str(cat or "未分类")] += amt
            raw_tags = str(r[9] or "").replace("，", ",").replace("、", ",").replace(";", ",")
            for t in raw_tags.split(","):
                t = t.strip()
                if t:
                    exp_tag[t] += amt

    def block(title, data):
        print(f"\n== {title} ==")
        print(f"{'月份':<9}{'收入':>12}{'支出':>12}{'净结余':>12}")
        ti = te = 0.0
        for m in sorted(data):
            i, e = data[m]
            ti += i
            te += e
            print(f"{m:<9}{money(i)}{money(e)}{money(i - e)}")
        print(f"{'合计':<9}{money(ti)}{money(te)}{money(ti - te)}")
        return ti, te

    scope = a.month or (f"{a.year}年" if a.year else "全部年份")
    print(f"财务双口径汇总 · {scope} · 命中 {n} 行")
    ci, ce = block("现金收付口径（按实际收款/扣款月 B）", cash)
    ai, ae = block("归属口径（按归属月 G，缺失回退现金月）", attr)

    print("\n== 收入来源（按归属口径归集） ==")
    for k, v in top_items(src, a.top):
        print(f"  {k:<16}{money(v)}")

    print("\n== 支出属性（按归属口径归集） ==")
    for k, v in top_items(exp_attr, a.top):
        print(f"  {k:<16}{money(v)}")

    print("\n== 子分类标签 TOP ==")
    for k, v in top_items(exp_tag, a.top):
        print(f"  {k:<22}{money(v)}")

    print("\n== 支出大类 TOP ==")
    for k, v in top_items(exp_cat, a.top):
        print(f"  {k:<16}{money(v)}")

    # 全年（或整段）两口径总额应一致，仅月份分布不同；单月筛选会因跨期不一致，属正常
    if not a.month:
        ok = abs(ci - ai) < 0.01 and abs(ce - ae) < 0.01
        print(f"\n勾稽：现金与归属年度总额{'一致 ✅' if ok else '不一致 ❌（请检查）'}")
    if unattr:
        print(f"提示：{unattr} 行未填归属月 G，已按现金月回退（2026 历史未强制回填）。")


if __name__ == "__main__":
    main()
