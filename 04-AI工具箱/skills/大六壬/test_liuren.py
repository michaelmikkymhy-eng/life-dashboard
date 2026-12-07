# -*- coding: utf-8 -*-
"""大六壬引擎测试
  - 转盘：santeb/daliuren 15 条硬断言（4 古籍课例 + 11 九宗门用例，_大六壬/santeb断言数据.json）
  - 阴盘：王凤麟教材 3 实例
  - 真太阳时：EOT/换日/跨日回退
"""
import json
import os
import datetime
import sxtwl
import liuren_paipan as lp
import liuren as lr

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, '_大六壬', 'santeb断言数据.json')

PASS = FAIL = 0


def ok(cond, name, got=''):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f'  ✓ {name}')
    else:
        FAIL += 1
        print(f'  ✗ {name}  实得: {got}')


def _mk_bifa(**kw):
    """毕法命中合成盘（默认：甲日子月、甲子旬空戌亥、干上子/支上子/三传子丑子）"""
    r = {
        'lessons': [{'u': 0}, {'u': 1}, {'u': 0}, {'u': 1}],
        'san_chuan': [0, 1, 0],
        'day_elem': '木',
        'four_pillars': {'dg': 0, 'mz': 0, 'yz': 0},
        'kong_wang': [10, 11],
        'jiang_pan': {},
        'tianpan': {i: i for i in range(12)},
        'day_lodge': 2, 'day_br': 0,
        'chang_sheng': {},
        'idx60': 0,
        'yima': 2,
    }
    r.update(kw)
    # day_elem 默认随日干联动（显式传 kw 时不覆盖）
    if 'day_elem' not in kw:
        r['day_elem'] = lp.ELEM_S[r['four_pillars']['dg']]
    return r


def _hits(r):
    return [h['n'] for h in lr.bifa_hits(r)]


# ---------- 毕法赋命中（santeb 12 组合成盘 + 扩充条文自造盘） ----------
def test_bifa_hits():
    print('== 毕法赋命中引擎 ==')
    has = lambda r, n: n in _hits(r)
    # santeb test.js 黄金断言（合成盘）
    h1 = _mk_bifa(lessons=[{'u': 4}, {'u': 6}, {'u': 2}, {'u': 4}], san_chuan=[4, 6, 8])
    ok(has(h1, 5) and 6 not in _hits(h1), '六阳格：辰午寅申全阳命中法5、不误中法6', _hits(h1))
    ok(has(h1, 8), '权摄不正：支上寅为甲禄命中法8', _hits(h1))
    h2 = _mk_bifa(four_pillars={'dg': 5, 'mz': 0, 'yz': 0}, kong_wang=[8, 9],
                  lessons=[{'u': 9}, {'u': 11}, {'u': 5}, {'u': 7}], san_chuan=[11, 1, 3])
    ok(has(h2, 6) and 5 not in _hits(h2), '六阴格：全阴支命中法6', _hits(h2))
    h3 = _mk_bifa(four_pillars={'dg': 1, 'mz': 0, 'yz': 0}, kong_wang=[0, 1],
                  lessons=[{'u': 3}, {'u': 3}, {'u': 3}, {'u': 3}])
    ok(has(h3, 7), '旺禄临身：干上卯为乙禄且不空命中法7', _hits(h3))
    h4 = _mk_bifa(kong_wang=[6, 7], lessons=[{'u': 7}, {'u': 7}, {'u': 7}, {'u': 7}],
                  jiang_pan={7: '天空'})
    ok(has(h4, 16), '空上乘空：干上未落空乘天空命中法16', _hits(h4))
    h5 = _mk_bifa(four_pillars={'dg': 8, 'mz': 0, 'yz': 0}, kong_wang=[2, 3],
                  lessons=[{'u': 0}, {'u': 1}, {'u': 3}, {'u': 2}], san_chuan=[2, 3, 4])
    ok(has(h5, 17) and 18 not in _hits(h5), '进茹空亡：寅卯辰全空顺行命中法17', _hits(h5))
    h6 = _mk_bifa(four_pillars={'dg': 4, 'mz': 0, 'yz': 0}, kong_wang=[2, 3],
                  lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[3, 2, 1])
    ok(has(h6, 18) and 17 not in _hits(h6), '脚踏空亡：卯寅丑逆行命中法18', _hits(h6))
    h7 = _mk_bifa(four_pillars={'dg': 6, 'mz': 0, 'yz': 0}, day_br=2, day_lodge=8,
                  lessons=[{'u': 11}, {'u': 0}, {'u': 5}, {'u': 0}])
    ok(has(h7, 21) and 22 not in _hits(h7), '交车相合：亥合寅支、巳合申寄宫命中法21', _hits(h7))
    h8 = _mk_bifa(four_pillars={'dg': 6, 'mz': 0, 'yz': 0}, day_br=2, day_lodge=8,
                  lessons=[{'u': 5}, {'u': 0}, {'u': 11}, {'u': 0}])
    ok(has(h8, 22) and 21 not in _hits(h8), '上下皆合：命中法22', _hits(h8))
    h9 = _mk_bifa(four_pillars={'dg': 3, 'mz': 0, 'yz': 0},
                  lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[11, 3, 7])
    ok(has(h9, 31), '三传递生：亥卯未木局生丁火命中法31', _hits(h9))
    h10 = _mk_bifa(four_pillars={'dg': 6, 'mz': 0, 'yz': 0}, kong_wang=[8, 9],
                   lessons=[{'u': 1}, {'u': 1}, {'u': 1}, {'u': 1}], san_chuan=[2, 7, 0])
    ok(has(h10, 32), '三传互克：寅克未、未克子命中法32', _hits(h10))
    h11 = _mk_bifa(lessons=[{'u': 4}, {'u': 6}, {'u': 2}, {'u': 4}], san_chuan=[4, 6, 8],
                   tianpan={i: v for i, v in enumerate([0, 1, 2, 4, 6, 8, 10, 0, 2, 4, 6, 8])},
                   jiang_pan={4: '六合'})
    ok(has(h11, 85), '初遭夹克：辰上六合克、下卯克命中法85', _hits(h11))
    h12 = _mk_bifa(kong_wang=[8, 9], lessons=[{'u': 10}, {'u': 10}, {'u': 9}, {'u': 10}])
    ok(has(h12, 2), '一旬周遍：干上旬首戌、支上旬尾酉命中法2', _hits(h12))
    ok(len(_hits(_mk_bifa())) == 0, '无特征盘零命中（不硬编）', _hits(_mk_bifa()))
    # 扩充条文（通说定义，自造盘逐条验证）
    t14 = _mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[1, 7, 10])
    ok(has(t14, 14), '传财太旺：三传皆妻财命中法14', _hits(t14))
    t27 = _mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[1, 7, 8])
    ok(has(t27, 27), '传财化鬼：初中财末鬼命中法27', _hits(t27))
    t28 = _mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[8, 9, 1])
    ok(has(t28, 28), '传鬼化财：初中鬼末财命中法28', _hits(t28))
    t29 = _mk_bifa(lessons=[{'u': 0}, {'u': 1}, {'u': 9}, {'u': 1}], san_chuan=[0, 0, 0])
    ok(has(t29, 29) and 30 not in _hits(t29), '人旺宅衰：干上子旺、支上酉休命中法29', _hits(t29))
    t30 = _mk_bifa(lessons=[{'u': 9}, {'u': 1}, {'u': 0}, {'u': 1}], san_chuan=[0, 0, 0])
    ok(has(t30, 30) and 29 not in _hits(t30), '宅旺人衰：命中法30', _hits(t30))
    t33 = _mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[11, 1, 8])
    ok(has(t33, 33), '有始无终：初传亥生日干、末传申克日干命中法33', _hits(t33))
    t34 = _mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[8, 1, 11])
    ok(has(t34, 34), '苦去甘来：初克末生命中法34', _hits(t34))
    t41 = _mk_bifa(lessons=[{'u': 2}, {'u': 1}, {'u': 2}, {'u': 1}], yima=2,
                   four_pillars={'dg': 0, 'mz': 0, 'yz': 0})
    ok(has(t41, 41), '富贵干支逢禄马：禄马分临干支命中法41', _hits(t41))
    t51 = _mk_bifa(lessons=[{'u': 9}, {'u': 4}, {'u': 11}, {'u': 4}], san_chuan=[10, 6, 8],
                   tianpan={i: i for i in range(12)})
    t51['tianpan'][11] = 10
    ok(has(t51, 51), '魁度天门：戌加亥发用命中法51', _hits(t51))
    t52 = _mk_bifa(lessons=[{'u': 9}, {'u': 4}, {'u': 11}, {'u': 4}], san_chuan=[9, 4, 11],
                   tianpan={i: i for i in range(12)})
    t52['tianpan'][2] = 4
    ok(has(t52, 52), '罡塞鬼户：辰加寅命中法52', _hits(t52))
    t55 = _mk_bifa(lessons=[{'u': 3}, {'u': 1}, {'u': 1}, {'u': 1}], san_chuan=[0, 0, 0])
    ok(has(t55, 55), '罗网：干上乘干前一辰、支上乘支前一辰命中法55', _hits(t55))
    t59 = _mk_bifa(lessons=[{'u': 4}, {'u': 6}, {'u': 2}, {'u': 4}], san_chuan=[4, 6, 8])
    ok(has(t59, 59), '华盖覆日：华盖辰覆日干上命中法59', _hits(t59))
    t61 = _mk_bifa(lessons=[{'u': 7}, {'u': 7}, {'u': 7}, {'u': 7}],
                   chang_sheng={'未': '墓'}, jiang_pan={7: '白虎'})
    ok(has(t61, 61), '干乘墓虎：干上未为甲墓乘白虎命中法61', _hits(t61))
    t62 = _mk_bifa(lessons=[{'u': 9}, {'u': 9}, {'u': 4}, {'u': 9}], jiang_pan={4: '白虎'})
    ok(has(t62, 62), '支乘墓虎：支上辰为支墓乘白虎命中法62', _hits(t62))
    t63 = _mk_bifa(lessons=[{'u': 8}, {'u': 1}, {'u': 1}, {'u': 1}])
    ok(has(t63, 63) and 64 not in _hits(t63), '彼此全伤：申克干、丑克支命中法63', _hits(t63))
    t64 = _mk_bifa(lessons=[{'u': 1}, {'u': 1}, {'u': 8}, {'u': 1}])
    ok(has(t64, 64), '夫妇芜淫：丑克支、申克干命中法64', _hits(t64))
    t70 = _mk_bifa(lessons=[{'u': 0}, {'u': 1}, {'u': 8}, {'u': 1}])
    ok(has(t70, 70), '鬼临三四：申鬼临第三课命中法70', _hits(t70))
    t83 = _mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[11, 3, 7])
    ok(has(t83, 83), '三六合：亥卯未三合局命中法83', _hits(t83))
    ok(83 not in _hits(_mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}],
                                san_chuan=[9, 9, 9])), '三传归一不算三合局（酉酉酉不中法83）',
       _hits(_mk_bifa(lessons=[{'u': 0}, {'u': 0}, {'u': 0}, {'u': 0}], san_chuan=[9, 9, 9])))
    t89 = _mk_bifa(lessons=[{'u': 9}, {'u': 11}, {'u': 5}, {'u': 7}], san_chuan=[2, 3, 4])
    ok(has(t89, 89), '任信丁马：旬丁寅与驿马寅并入传命中法89', _hits(t89))
    t91 = _mk_bifa(lessons=[{'u': 8}, {'u': 8}, {'u': 8}, {'u': 8}], jiang_pan={8: '白虎'})
    ok(has(t91, 91), '虎临干鬼：申鬼乘白虎临干上命中法91', _hits(t91))
    t92 = _mk_bifa(lessons=[{'u': 9}, {'u': 11}, {'u': 5}, {'u': 7}],
                   chang_sheng={'亥': '长生'}, jiang_pan={11: '青龙'})
    ok(has(t92, 92), '龙加生气：青龙临甲长生亥位命中法92', _hits(t92))


# ---------- 类神三传（《壬归》三才门） ----------
def test_class_san_chuan():
    print('== 类神三传 ==')
    # santeb test.js 用 calc(2026,11,19,10)：第三参为时支 hb=10（酉时）→ 本引擎 hour=20
    r = lp.paipan_zhuanpan(2026, 11, 19, 20)
    c = lr.class_san_chuan(r, 'cai')
    ok(c and c['jiang'] == '青龙' and [c['chu'], c['zhang'], c['mo']] == [2, 7, 0],
       '青龙乘神寅→阴未→再阴子', c and [lp.ZHI[c['chu']], lp.ZHI[c['zhang']], lp.ZHI[c['mo']]])
    g = lr.class_san_chuan(r, 'gui')
    ok(g and g['fb'] == '贵人' and [g['chu'], g['zhang'], g['mo']] == [1, 6, 11],
       '替代链·贵人不入课传→取大吉丑，丑午亥', g and [lp.ZHI[g['chu']], lp.ZHI[g['zhang']], lp.ZHI[g['mo']]])
    x = lr.class_san_chuan(r, 'xue')
    ok(x and x['offKT'] and x['fb'] is None and x['jiang'] == '朱雀' and x['chu'] == 11,
       '无替代链不上课传→照取乘神亥并标注', x and lp.ZHI[x['chu']])


def _sxtwl_month_pillar(y, m, d):
    """sxtwl 节气月柱（权威基准）。
    ⚠️ santeb 的月干公式 (ys%5)*2+mb 在子/丑月比五虎遁少 2 位（如乙年丑月算成丁丑，应为己丑），
    sxtwl 2026-01-17 实测己丑，本引擎与 sxtwl 一致，故月柱不采信 santeb 断言 JSON 的值。"""
    sd = sxtwl.fromSolar(y, m, d)
    gz = sd.getMonthGZ()
    return lp.GAN[gz.tg] + lp.ZHI[gz.dz]


# ---------- 转盘：santeb 断言 ----------
def test_zhuanpan_santeb():
    print('== 转盘：santeb 15 条硬断言 ==')
    cases = json.load(open(JSON_PATH, encoding='utf-8'))
    for c in cases:
        y, m, d, hb = c['年'], c['月'], c['日'], c['时']
        manual = c['月将方式'] == '手动'
        yj = c['月将支'] if manual else None
        r = lp.paipan_zhuanpan(y, m, d, hb * 2, 0, 0, yue_jiang=yj)
        fp = r['four_pillars']
        exp = c['期望']
        # 四柱（月柱以 sxtwl 权威值为准，见 _sxtwl_month_pillar 注释）
        got_pillars = {'年柱': fp['year'], '月柱': fp['month'], '日柱': fp['day'], '时柱': fp['hour']}
        exp_pillars = dict(exp['四柱'])
        exp_pillars['月柱'] = _sxtwl_month_pillar(y, m, d)
        ok(got_pillars == exp_pillars, f"{c['名称']} 四柱", str(got_pillars))
        # 月将
        ok(r['yuejiang_zhi'] == c['月将支'], f"{c['名称']} 月将{r['yuejiang']}", r['yuejiang'])
        # 三传
        got_chuan = ''.join(lp.ZHI[k] for k in r['san_chuan'])
        ok(got_chuan == ''.join(exp['三传']), f"{c['名称']} 三传 {got_chuan}", got_chuan)
        # 四课
        got_lessons = [[lp.ZHI[l['u']], lp.GAN[fp['dg']] if i == 0 else lp.ZHI[l['l']]]
                       for i, l in enumerate(r['lessons'])]
        ok(got_lessons == exp['四课'], f"{c['名称']} 四课", str(got_lessons))
        # 课体（子标签包含检查）
        tags = ['元首', '重审', '比用', '见机', '察微', '复等', '反吟', '伏吟', '遥克', '八专', '别责', '昴星', '涉害', '井栏']
        need = [t for t in tags if t in exp['课体']]
        blob = r['zongmen'] + r['method_note']
        ok(all(t in blob for t in need), f"{c['名称']} 课体 {exp['课体']}", r['zongmen'] + '|' + r['method_note'])


# ---------- 阴盘：王凤麟教材实例 ----------
def test_yinpan():
    print('== 阴盘：教材实例 ==')
    # 例1：2008-10-02 12:35（乙亥用神，辰将）
    r = lp.paipan_yinpan(2008, 10, 2, 12, 35)
    fp = r['four_pillars']
    ok((fp['year'], fp['month'], fp['day'], fp['hour']) == ('戊子', '辛酉', '乙亥', '壬午'),
       '例1 四柱 戊子辛酉乙亥壬午', f"{fp['year']} {fp['month']} {fp['day']} {fp['hour']}")
    ok(r['yuejiang'] == '辰', '例1 月将辰', r['yuejiang'])
    ok(r['yongshen'] == '乙亥', '例1 用神乙亥', r['yongshen'])
    ok(r['gan_chuan'] == ['乙', '寅', '子', '戌'], '例1 干三传 乙/寅/子/戌', '/'.join(r['gan_chuan']))
    ok(r['zhi_chuan'] == ['亥', '酉', '未', '巳'], '例1 支三传 亥/酉/未/巳', '/'.join(r['zhi_chuan']))
    # 例2：2008-09-10 9:28 伏吟（月将巳=时支巳，用神癸丑）
    r2 = lp.paipan_yinpan(2008, 9, 10, 9, 28, yongshen='癸丑')
    ok(r2['fu_yin'] is True and r2['yuejiang'] == '巳', '例2 伏吟局（月将巳=时支巳）', r2['yuejiang'])
    ok(r2['gan_chuan'] == ['癸', '丑', '戌', '未'], '例2 干三传 癸/丑/戌/未', '/'.join(r2['gan_chuan']))
    # 例3：2008-10-03 14:48（丙子，月将辰，空亡申酉）
    r3 = lp.paipan_yinpan(2008, 10, 3, 14, 48)
    ok(r3['yongshen'] == '丙子' and r3['yuejiang'] == '辰', '例3 用神丙子 月将辰', r3['yongshen'] + r3['yuejiang'])
    ok(r3['kong_wang'] == ['申', '酉'], '例3 空亡申酉', str(r3['kong_wang']))


# ---------- 真太阳时 ----------
def test_true_solar():
    print('== 真太阳时 ==')
    # 晚子时（23:00+）属次日
    dd, hb, info = lp.true_solar(2026, 1, 1, 23, 30, 120.0)
    ok(hb == 0 and dd == datetime.date(2026, 1, 2), '23:30 属次日，子时', f'{dd} hb={hb}')
    # 西经度跨日回退：00:30 北京时间 @东经76° → 前一日 21:50 亥时
    dd, hb, info = lp.true_solar(2026, 1, 1, 0, 30, 76.0)
    ok(hb == 11 and dd == datetime.date(2025, 12, 31), '00:30@76°E → 前日亥时', f'{dd} hb={hb}')
    # EOT：4 月中接近 0
    ok(abs(lp._eq_of_time(2026, 4, 15)) < 2.0, 'EOT 4月中旬≈0', lp._eq_of_time(2026, 4, 15))
    # 北京中午不跨日且仍为午时
    dd, hb, info = lp.true_solar(2026, 6, 1, 12, 0, 116.41)
    ok(hb == 6 and dd == datetime.date(2026, 6, 1) and info['day_offset'] == 0,
       '北京 12:00 → 午时不换日', f'{dd} hb={hb} off={info["day_offset"]}')
    # 引擎接入：乌鲁木齐（87.62°E）14:00 → 校正后约 11:50 → 午时
    r = lp.paipan_zhuanpan(2026, 6, 1, 14, 0, 0, jingdu=87.62)
    ok(r['four_pillars']['hz'] == 6 and r['solar'] is not None, '乌鲁木齐 14:00 校正后仍午时',
       f"hz={r['four_pillars']['hz']} solar={r['solar']}")


# ---------- 长生十二宫（标准理论口径） ----------
def test_changsheng():
    print('== 长生十二宫 ==')
    std = {'甲': 11, '丙': 2, '戊': 2, '庚': 5, '壬': 8, '乙': 6, '丁': 9, '己': 9, '辛': 0, '癸': 3}
    for g, expect in std.items():
        got = lp.CHANGSHENG_ORDER[g][0]
        ok(got == expect, f'{g}长生在{lp.ZHI[expect]}', f'{lp.ZHI[got]}')


if __name__ == '__main__':
    test_zhuanpan_santeb()
    test_yinpan()
    test_true_solar()
    test_changsheng()
    test_bifa_hits()
    test_class_san_chuan()
    print(f'\n结果：{PASS} 通过 / {FAIL} 失败')
    raise SystemExit(1 if FAIL else 0)
