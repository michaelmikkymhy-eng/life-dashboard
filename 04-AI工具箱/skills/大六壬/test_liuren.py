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
    print(f'\n结果：{PASS} 通过 / {FAIL} 失败')
    raise SystemExit(1 if FAIL else 0)
