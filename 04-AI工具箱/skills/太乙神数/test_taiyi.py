# -*- coding: utf-8 -*-
"""
太乙排盘跨库回测：自研 taiyi_paipan vs 基准库 kintaiyi 0.2.3
基准库导入 bug（taiyidict 顶层导入）需把包目录加入 sys.path
"""
import sys
import random
import datetime

SITE = r'C:\Users\Administrator\AppData\Local\Programs\Python\Python310\lib\site-packages'
sys.path.insert(0, SITE)
sys.path.insert(0, SITE + r'\kintaiyi')

import kintaiyi  # noqa: E402  直接加载 kintaiyi.py 文件模块（包内导入 bug 绕过）
Taiyi = kintaiyi.Taiyi
import jieqi  # noqa: E402
sys.path.insert(0, r'D:\Projects\10.应用开发\年轮\04-AI工具箱\skills\太乙神数')
from taiyi_paipan import paipan  # noqa: E402


def kintaiyi_pan(y, m, d, h, mi, ji, method):
    try:
        p = Taiyi(y, m, d, h, mi).pan(ji, method)
        return p
    except Exception as e:
        return {'__error__': str(e)}


FIELDS = [
    ('局式.數', lambda p: p['局式']['數']),
    ('太乙落宮', lambda p: p['太乙落宮']),
    ('太乙', lambda p: p['太乙']),
    ('天乙', lambda p: p['天乙']),
    ('地乙', lambda p: p['地乙']),
    ('四神', lambda p: p['四神']),
    ('直符', lambda p: p['直符']),
    ('文昌', lambda p: p['文昌'][0] if isinstance(p['文昌'], list) else p['文昌']),
    ('始擊', lambda p: p['始擊']),
    ('主算', lambda p: p['主算'][0] if isinstance(p['主算'], list) else p['主算']),
    ('主將', lambda p: p['主將']),
    ('主參', lambda p: p['主參']),
    ('客算', lambda p: p['客算'][0] if isinstance(p['客算'], list) else p['客算']),
    ('客將', lambda p: p['客將']),
    ('客參', lambda p: p['客參']),
    ('定算', lambda p: p['定算'][0] if isinstance(p['定算'], list) else p['定算']),
    ('合神', lambda p: p['合神']),
    ('計神', lambda p: p['計神']),
    ('定目', lambda p: p['定目']),
    ('君基', lambda p: p['君基']),
    ('臣基', lambda p: p['臣基']),
    ('民基', lambda p: p['民基']),
    ('五福', lambda p: p['五福']),
    ('帝符', lambda p: p['帝符']),
    ('太尊', lambda p: p['太尊']),
    ('飛鳥', lambda p: p['飛鳥']),
    ('三風', lambda p: p['三風']),
    ('五風', lambda p: p['五風']),
    ('八風', lambda p: p['八風']),
    ('大游', lambda p: p['大游']),
    ('小游', lambda p: p['小游']),
    ('陽九', lambda p: p['陽九']),
    ('百六', lambda p: p['百六']),
    ('太歲', lambda p: p['太歲']),
    ('八門值事', lambda p: p['八門值事']),
]


def compare(y, m, d, h, mi, ji, method):
    mine = paipan(y, m, d, h, mi, ji, method)
    ref = kintaiyi_pan(y, m, d, h, mi, ji, method)
    if '__error__' in ref:
        return [('基准库报错', '', ref['__error__'])]
    diffs = []
    for name, get in FIELDS:
        try:
            rv = get(ref)
        except Exception:
            continue
        mv = mine.get({  # 我的字段名
            '局式.數': None, '太乙落宮': '太乙落宮', '太乙': '太乙', '天乙': '天乙', '地乙': '地乙',
            '四神': '四神', '直符': '直符', '文昌': '文昌', '始擊': '始擊', '主算': '主算',
            '主將': '主將', '主參': '主參', '客算': '客算', '客將': '客將', '客參': '客參',
            '定算': '定算', '合神': '合神', '計神': '計神', '定目': '定目', '君基': '君基',
            '臣基': '臣基', '民基': '民基', '五福': '五福', '帝符': '帝符', '太尊': '太尊',
            '飛鳥': '飛鳥', '三風': '三風', '五風': '五風', '八風': '八風',
            '大游': '大游', '小游': '小游', '陽九': '陽九', '百六': '百六', '太歲': '太歲',
            '八門值事': '八門值事',
        }.get(name))
        if name == '局式.數':
            mv = mine['局式']['數']
        if mv != rv:
            diffs.append((name, rv, mv))
    return diffs


def main():
    random.seed(42)
    cases = []
    # 年计/月计样本
    for _ in range(30):
        y = random.randint(1950, 2030)
        m = random.randint(1, 12)
        d = random.randint(1, 28)
        h = random.randint(0, 23)
        cases.append((y, m, d, h, 0, 0, 0))  # 年计 统宗
        cases.append((y, m, d, h, 0, 1, 0))  # 月计 统宗
        cases.append((y, m, d, h, 0, 0, 1))  # 年计 金镜
        cases.append((y, m, d, h, 0, 0, 2))  # 年计 淘金歌
    # 日计样本
    for _ in range(30):
        y = random.randint(2000, 2030)
        m = random.randint(1, 12)
        d = random.randint(1, 28)
        h = random.randint(0, 23)
        cases.append((y, m, d, h, 0, 2, 0))
        cases.append((y, m, d, h, 0, 2, 1))
        cases.append((y, m, d, h, 0, 2, 3))
    # 时计样本（method 0/1/2）
    for _ in range(30):
        y = random.randint(2000, 2030)
        m = random.randint(1, 12)
        d = random.randint(1, 28)
        h = random.randint(0, 23)
        cases.append((y, m, d, h, 0, 3, 0))
        cases.append((y, m, d, h, 0, 3, 2))
    # 定点样本（658 例）
    cases.append((658, 5, 31, 0, 14, 0, 0))
    cases.append((2026, 12, 21, 12, 0, 0, 0))
    cases.append((2026, 12, 21, 12, 0, 1, 0))
    cases.append((2026, 12, 21, 12, 0, 2, 0))
    cases.append((2026, 12, 21, 12, 0, 3, 0))
    cases.append((2026, 12, 21, 12, 30, 4, 0))

    # 23 点换日豁免样本（基准库 +23 天漂移 bug，本引擎按正确子初换日，见 taiyi_paipan 注释）
    cases.append((2008, 3, 8, 23, 0, 2, 0))
    cases.append((2013, 7, 15, 23, 0, 3, 0))

    total, fail, err, skip, jqskip = 0, 0, 0, 0, 0
    for c in cases:
        y, m, d, h, mi, ji, method = c
        if h == 23:
            skip += 1
            continue  # 基准库 23 点换日 bug，豁免
        if ji >= 3:
            # 时计/分计阴阳遁依赖节气：基准库天文近似 vs sxtwl 精确节气，交界处豁免
            from taiyi_paipan import prev_jieqi as my_jq
            import datetime as _dt
            try:
                ref_jq = jieqi.jq(y, m, d, h)
                mine_jq = my_jq(_dt.datetime(y, m, d, h))
                if mine_jq and mine_jq[1] != ref_jq:
                    jqskip += 1
                    continue
            except Exception:
                pass
        diffs = compare(y, m, d, h, mi, ji, method)
        total += 1
        if any(x[0] == '基准库报错' for x in diffs):
            err += 1
            print('基准库报错', c, diffs[0][2])
            continue
        if diffs:
            fail += 1
            print('不一致', c, diffs)
    print('=== 回测完成：总样本 {}，不一致 {}，基准库报错 {}，23点豁免 {}，节气口径豁免 {} ==='.format(total, fail, err, skip, jqskip))


if __name__ == '__main__':
    main()
