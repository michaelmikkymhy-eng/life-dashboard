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


def validate_23h(cases):
    """23 点换日交叉验证：lunar_python（独立历法库）vs 本引擎四柱"""
    from lunar_python import Solar
    n, fail = 0, 0
    for c in cases:
        y, m, d, h, mi, ji, method = c
        p = paipan(y, m, d, h, mi, ji, method)
        gz4 = p['干支']
        s = Solar.fromYmdHms(y, m, d, 23, 40, 0)
        l = s.getLunar()
        lp = [l.getYearInGanZhi(), l.getMonthInGanZhi(), l.getDayInGanZhiExact(), l.getTimeInGanZhi()]
        n += 1
        for i, (a, b) in enumerate(zip(gz4, lp)):
            if a != b:
                fail += 1
                print('  不一致 例{} 柱{} 引擎={} lunar_python={}'.format(c, i, a, b))
    print('  共 {} 例（每例 4 柱），不一致 {} 柱'.format(n, fail))
    return fail == 0


def validate_jieqi():
    """节气时刻交叉验证：ephem 独立天文计算 vs sxtwl（阈值 10 分钟）"""
    import ephem
    import math
    import sxtwl as _sxtwl
    from taiyi_paipan import _jd
    targets = [('冬至', 270.0, 12, 22, 0), ('小寒', 285.0, 1, 5, 1),
               ('春分', 0.0, 3, 21, 6), ('夏至', 90.0, 6, 21, 12),
               ('秋分', 180.0, 9, 23, 18), ('大雪', 255.0, 12, 7, 23)]
    n, fail = 0, 0
    for year in (2020, 2022, 2024, 2026, 2028):
        # sxtwl 年表从立春到次年立春：合并前后两年表，只收落在 year 年内的节气
        jq_map = {}
        for yy in (year - 1, year):
            for info in _sxtwl.getJieQiByYear(yy):
                jd_yyyy = _jd(datetime.datetime(year, 1, 1, 0, 0))
                jd_next = _jd(datetime.datetime(year + 1, 1, 1, 0, 0))
                if jd_yyyy <= info.jd < jd_next:
                    jq_map[info.jqIndex] = info.jd
        for name, lon_deg, mth, day, idx in targets:
            guess = _jd(datetime.datetime(year, mth, day, 12, 0))
            target = math.radians(lon_deg)
            lo, hi = guess - 16, guess + 16
            for _ in range(40):
                mid = (lo + hi) / 2
                # ephem.Date(浮点)/Sun(浮点) 都按 Dublin JD 解释——标准 JD 需减 2415020 偏移；
                # Sun 的 ra/dec 是 J2000 坐标，epoch 必须给 J2000（否则引入岁差误差）
                s = ephem.Sun(ephem.Date(mid - 2415020.0))
                lon = float(ephem.Ecliptic(ephem.Equatorial(s.ra, s.dec, epoch=ephem.J2000)).lon)
                while lon < target - math.pi:
                    lon += 2 * math.pi
                while lon > target + math.pi:
                    lon -= 2 * math.pi
                if lon < target:
                    lo = mid
                else:
                    hi = mid
            jd_ephem = (lo + hi) / 2
            jd_sxtwl = jq_map.get(idx)
            if jd_sxtwl is None:
                continue
            # ephem 出 UT 时刻，sxtwl jd 是东八区口径：+8h 后比较
            diff_min = abs((jd_ephem + 8.0 / 24) - jd_sxtwl) * 1440
            n += 1
            if diff_min > 10:
                fail += 1
                print('  偏差过大 {} {} {:.1f} 分钟'.format(year, name, diff_min))
    print('  共 {} 个节气时刻对比（阈值 10 分钟），超差 {} 个'.format(n, fail))
    return fail == 0


def validate_biannian():
    """行爻编年锚点校验：统宗卷十六 22 条「某年運行某卦某爻」原文对照（含之卦）"""
    from taiyi_paipan import xingyao_biannian
    anchors = [
        (605, '既濟', '初九', '蹇'), (640, '既濟', '六二', '需'), (664, '既濟', '九三', '屯'),
        (700, '既濟', '六四', '革'), (724, '既濟', '九五', '明夷'), (760, '既濟', '上六', '家人'),
        (784, '未濟', '初九', '睽'), (808, '未濟', '九二', '晉'), (844, '未濟', '六三', '鼎'),
        (868, '未濟', '九四', '蒙'), (904, '未濟', '六五', '訟'), (928, '未濟', '上九', '解'),
        (964, '艮', '初六', '賁'), (988, '艮', '六二', '蠱'), (1012, '艮', '九三', '剝'),
        (1048, '艮', '六四', '旅'), (1072, '艮', '六五', '漸'), (1096, '艮', '上九', '謙'),
        (1132, '兌', '初九', '困'), (1168, '兌', '九二', '隨'), (1204, '兌', '六三', '夬'),
        (1228, '兌', '九四', '節'),
    ]
    fail = 0
    for y, g, ya, zhi in anchors:
        r = xingyao_biannian(y)
        if not isinstance(r, dict) or r['卦'] != g or r['爻'] != ya or r['之卦'] != zhi:
            fail += 1
            print('行爻编年不一致', y, g, ya, zhi, r)
    # 边界：604 起、1263 止、1264+ 超范围
    if not isinstance(xingyao_biannian(604), dict) or not isinstance(xingyao_biannian(1263), dict):
        fail += 1
        print('行爻编年边界异常', xingyao_biannian(604), xingyao_biannian(1263))
    if isinstance(xingyao_biannian(1264), dict):
        fail += 1
        print('行爻编年超范围未拦截', xingyao_biannian(1264))
    print('=== 行爻编年锚点校验：{} 例 + 边界 3 项，不一致 {} ==='.format(len(anchors), fail))
    return fail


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

    # 分计样本（补齐回测覆盖：此前仅 1 个定点样本）
    for _ in range(30):
        y = random.randint(2000, 2030)
        m = random.randint(1, 12)
        d = random.randint(1, 28)
        h = random.randint(0, 22)
        mi = random.randint(0, 59)
        cases.append((y, m, d, h, mi, 4, 0))

    # 农历年边界日样本（立春/春节交界，年计+月计+日计各一组）
    _bd = [
        (2027, 2, 3, 12, 0), (2027, 2, 4, 10, 0), (2027, 2, 4, 12, 0), (2027, 2, 5, 12, 0),
        (2027, 2, 6, 12, 0), (2027, 2, 7, 12, 0), (2026, 2, 17, 12, 0), (2027, 1, 22, 12, 0),
    ]
    for c in _bd:
        cases.append(tuple(c) + (0, 0))
        cases.append(tuple(c) + (1, 0))
        cases.append(tuple(c) + (2, 0))

    total, fail, err, skip, jqskip = 0, 0, 0, 0, 0
    cases23 = []
    for c in cases:
        y, m, d, h, mi, ji, method = c
        if h == 23:
            skip += 1
            cases23.append(c)
            continue  # 基准库 23 点换日 bug 豁免；本引擎口径改由 validate_23h 交叉验证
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
    validate_biannian()
    print('=== 交叉验证 1：23 点换日口径（lunar_python 独立历法库，{} 例） ==='.format(len(cases23)))
    validate_23h(cases23)
    print('=== 交叉验证 2：节气时刻（ephem 独立天文计算 vs sxtwl） ===')
    validate_jieqi()


if __name__ == '__main__':
    main()
