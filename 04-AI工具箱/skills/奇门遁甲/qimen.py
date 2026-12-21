# -*- coding: utf-8 -*-
"""奇门遁甲断卦工具统一入口：时间 + 问题 → 预测结果

用法：
  python qimen.py 年 月 日 时 "所问之事" [--method chaibu|zhirun] [--boundary zi_start|midnight] [--json]
  python qimen.py --year 2024 --month 12 --day 26 --hour 3 --question "求财" [--json]

输出：盘面 + 断法定式 + 用神落宫 + 应期提示（供 AI 按 SKILL.md 断法规则生成最终吉凶结论）

版本: 1.0.0（updated 2026-12-04）
变更: 初始归档；脚本自身版本与引用的上游基准版本（排盘库版本、回测断言数等）分开记录，不得混写。
"""
import argparse, json, sys
import qimen_paipan as qp


def main():
    ap = argparse.ArgumentParser(description='奇门遁甲断卦（时间+问题→预测）')
    ap.add_argument('pos', nargs='*', help='位置参数：年 月 日 时 [分] [秒] "问题"')
    ap.add_argument('--year', type=int, help='年')
    ap.add_argument('--month', type=int, help='月')
    ap.add_argument('--day', type=int, help='日')
    ap.add_argument('--hour', type=int, help='时（0-23）')
    ap.add_argument('--minute', type=int, default=0, help='分')
    ap.add_argument('--second', type=int, default=0, help='秒')
    ap.add_argument('--question', '-q', default='', help='所问之事（如：求财、婚姻、工作调动）')
    ap.add_argument('--boundary', choices=['zi_start', 'midnight'], default='zi_start',
                    help='换日规则：zi_start=23点子初换日（默认），midnight=0点换日')
    ap.add_argument('--method', choices=['chaibu', 'zhirun'], default='chaibu',
                    help='定局法：chaibu=拆补（默认），zhirun=置闰（古籍及《神奇之门》早期实例）')
    ap.add_argument('--nianming', type=int, default=None,
                    help='求测人出生年（公历），用于「年命」用神（婚姻/工作/考试/寻人尤其重要）')
    ap.add_argument('--json', action='store_true', help='输出 JSON')
    a = ap.parse_args()

    # 解析时间与问题
    nums = [x for x in a.pos if isinstance(x, str) and x.strip().lstrip('-').isdigit()]
    question = a.question or (' '.join(x for x in a.pos if not x.strip().lstrip('-').isdigit())).strip()

    if len(nums) >= 4:
        year, month, day, hour = (int(x) for x in nums[:4])
        minute = int(nums[4]) if len(nums) > 4 else 0
        second = int(nums[5]) if len(nums) > 5 else 0
    else:
        if not all([a.year, a.month, a.day, a.hour is not None]):
            sys.exit('请提供时间：位置参数「年 月 日 时」或 --year --month --day --hour')
        year, month, day, hour = a.year, a.month, a.day, a.hour
        minute, second = a.minute, a.second

    if not question:
        question = '综合运势'

    d = qp.duangua(year, month, day, hour, question, minute, second, a.boundary, a.method, a.nianming)

    if a.json:
        out = dict(d)
        out['r'] = d['r']
        out['a'] = d['a']
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(qp._render_duangua(d))


if __name__ == '__main__':
    main()
