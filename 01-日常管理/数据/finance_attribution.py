#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财务明细双口径只读汇总：现金收付月(B) vs 归属月(G)，并单独列示预计/应收/应付。

用法（在 数据/ 目录下）：
    python3 finance_attribution.py                 # 全部年份
    python3 finance_attribution.py --year 2027     # 指定年（按现金月或归属月命中）
    python3 finance_attribution.py --month 2027-01 # 指定月（现金月或归属月命中）
    python3 finance_attribution.py --top 8

字段：
    A 日期 B 月份(实际收付/扣款月) C 名称 D 类型 E 金额 F 分类
    G 归属月 H 收入来源 I 支出属性 J 子分类标签 K 收付/确认状态 L 备注/跟进

口径：
- 现金口径只统计已实际收付/扣款的行（K 为空视为已发生，兼容 2026 历史）。
- 预计收入、已确认未收(应收)、预计支出、应付未付 不进现金/归属合计，单独成块。
- 归属口径按 G，G 缺失回退 B，并统计未填笔数（2026 历史不强制回填）。
- 收入按 H 分组；支出按 I/J/F 分组；退款/冲回为负数自然抵减。
- 2027 年起缺归属月、缺来源或处于待确认/应收状态的行，在“待跟进”中提示。
只读，不写台账、不调用 sync.py，可随时删除本文件回滚。
"""
import argparse
import os
from collections import defaultdict

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "生活数据总台账.xlsx")

# 未发生实际现金流动的状态
NONCASH_INCOME = {"预计收入（未确认）", "已确认未收（应收）"}
NONCASH_EXPENSE = {"预计支出（未扣）", "应付未付"}
OPEN_STATUS = NONCASH_INCOME | NONCASH_EXPENSE | {"待确认"}


def month_of(v, date_v):
    if v not in (None, ""):
        return str(v)[:7]
    return str(date_v)[:7] if date_v else "未知月份"


def money(x):
    return f"{x:>11.2f}"


def top_items(d, n):
    return sorted(d.items(), key=lambda kv: -abs(kv[1]))[:n]


def main():
    ap = argparse.ArgumentParser(description="财务双口径汇总（现金/归属/应收预计）")
    ap.add_argument("--year", default=None, help="只看某年，如 2027（现金月或归属月命中）")
    ap.add_argument("--month", default=None, help="只看某月，如 2027-01（现金月或归属月命中）")
    ap.add_argument("--top", type=int, default=10, help="分组明细最多显示条数")
    a = ap.parse_args()

    wb = openpyxl.load_workbook(LEDGER, data_only=True, read_only=True)
    ws = wb["财务明细"]

    cash = defaultdict(lambda: [0.0, 0.0])      # [收入, 支出]
    attr = defaultdict(lambda: [0.0, 0.0])
    expected_in = defaultdict(float)             # 预计/应收收入（按归属月）
    expected_out = defaultdict(float)            # 预计/应付支出（按归属月）
    src = defaultdict(float)
    exp_attr = defaultdict(float)
    exp_tag = defaultdict(float)
    exp_cat = defaultdict(float)
    unattr = 0
    n = 0
    followups = []                               # (优先级, 月份, 日期, 名称, 金额, 状态, 备注)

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
        status = str(r[10] if len(r) > 10 else "" or "").strip()
        note = str(r[11] if len(r) > 11 else "" or "").strip()
        n += 1

        is_open_in = typ == "income" and status in NONCASH_INCOME
        is_open_out = typ != "income" and status in NONCASH_EXPENSE

        # 预计/应收/应付：不进现金与归属合计，单独按归属月列示
        if is_open_in:
            expected_in[attr_m] += amt
            followups.append(("应收/预计收入", attr_m, str(date_v)[:10], name, amt, status, note))
            continue
        if is_open_out:
            expected_out[attr_m] += amt
            followups.append(("应付/预计支出", attr_m, str(date_v)[:10], name, amt, status, note))
            continue

        if typ == "income":
            cash[cash_m][0] += amt
            attr[attr_m][0] += amt
            src[str(r[7] or "未填来源")] += amt
        else:
            cash[cash_m][1] += amt
            attr[attr_m][1] += amt
            exp_attr[str(r[8] or "未填属性")] += amt
            exp_cat[str(cat or "未分类")] += amt
            raw_tags = str(r[9] or "").replace("，", ",").replace("、", ",").replace(";", ",")
            for t in raw_tags.split(","):
                t = t.strip()
                if t:
                    exp_tag[t] += amt

        # 2027 年起主动跟进：待确认、缺归属月、收入缺来源
        if cash_m >= "2027-01":
            missing = []
            if r[6] in (None, ""):
                missing.append("缺归属月")
            if typ == "income" and r[7] in (None, ""):
                missing.append("缺收入来源")
            if status == "待确认":
                missing.append("状态待确认")
            if missing:
                followups.append(("；".join(missing), cash_m, str(date_v)[:10], name, amt,
                                  status or "已发生未标状态", note))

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
    print(f"财务双口径汇总 · {scope} · 现金口径命中 {n} 行（不含预计/应收/应付）")
    ci, ce = block("现金收付口径（按实际收款/扣款月 B）", cash)
    ai, ae = block("归属口径（按归属月 G，缺失回退现金月）", attr)

    if expected_in or expected_out:
        print("\n== 预计/应收/应付（未计入现金，按归属月） ==")
        for m in sorted(set(expected_in) | set(expected_out)):
            print(f"  {m:<9} 预计/应收收入 {money(expected_in.get(m, 0.0))}   "
                  f"预计/应付支出 {money(expected_out.get(m, 0.0))}")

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

    if followups:
        print(f"\n== 待跟进 {len(followups)} 笔（不静默猜测，需老板确认） ==")
        for kind, m, d, name, amt, status, note in followups[:50]:
            extra = f"｜{note[:60]}" if note else ""
            print(f"  [{kind}] {d} {str(name)[:28]:<28} {money(amt)} {status}{extra}")

    # 全年（或整段）两口径总额应一致，仅月份分布不同；单月筛选会因跨期不一致，属正常
    if not a.month:
        ok = abs(ci - ai) < 0.01 and abs(ce - ae) < 0.01
        print(f"\n勾稽：现金与归属年度总额{'一致 ✅' if ok else '不一致 ❌（请检查）'}")
    if unattr:
        print(f"提示：{unattr} 行未填归属月 G，已按现金月回退（2026 历史未强制回填）。")


if __name__ == "__main__":
    main()
