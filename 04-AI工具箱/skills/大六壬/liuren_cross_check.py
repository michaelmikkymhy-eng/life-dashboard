# -*- coding: utf-8 -*-
"""跨语言回测：Python liuren_paipan vs santeb/daliuren（node 原引擎）
样本：2026 全年 × 12 时辰（4380 局）+ 2000-2030 随机 600 局（含真太阳时）。
运行：python liuren_cross_check.py
"""
import json
import os
import random
import subprocess
import sys

import liuren_paipan as lp
import liuren as lr

HERE = os.path.dirname(os.path.abspath(__file__))
LR_DIR = os.path.join(HERE, '_大六壬')
NODE_JS = os.path.join(LR_DIR, 'cross_check.js')
SANTEB_DIR = os.path.join(LR_DIR, 'santeb-daliuren')
SAMPLES = os.path.join(LR_DIR, '_cross_samples.json')
OUT = os.path.join(LR_DIR, '_cross_out.json')


def gen_samples():
    samples = []
    # 2026 全年 × 12 时辰（hour=hb*2，无 23 点段——晚子时换日走真太阳时样本验证）
    import datetime
    d0 = datetime.date(2026, 1, 1)
    for i in range(365):
        d = d0 + datetime.timedelta(days=i)
        for hb in range(12):
            samples.append({'y': d.year, 'm': d.month, 'd': d.day,
                            'hour': hb * 2, 'minute': 0, 'lng': None})
    # 随机 600 局（2000-2030，含真太阳时校正；无校正路径避开 23:xx——
    # santeb 无太阳时路径不做晚子时换日、且按 hb*2=0 时比较节气，属其伪影）
    random.seed(42)
    cities = list(lp.CITIES.values())
    for _ in range(600):
        y = random.randint(2000, 2030)
        m = random.randint(1, 12)
        d = random.randint(1, 28)
        lng = random.choice(cities) if random.random() < 0.6 else None
        hour = random.randint(0, 21) if lng is None else random.randint(0, 23)
        minute = random.choice([0, 7, 30, 58])
        samples.append({'y': y, 'm': m, 'd': d, 'hour': hour, 'minute': minute, 'lng': lng})
    return samples


def main():
    samples = gen_samples()
    json.dump(samples, open(SAMPLES, 'w', encoding='utf-8'), ensure_ascii=False)
    r = subprocess.run(['node', NODE_JS, SAMPLES, OUT], cwd=SANTEB_DIR,
                       capture_output=True, text=True)
    if r.returncode != 0:
        print('node 失败：', r.stderr[-2000:])
        sys.exit(1)
    outs = json.load(open(OUT, encoding='utf-8'))
    assert len(outs) == len(samples)

    bad = {'san': 0, 'zongmen': 0, 'gr': 0, 'lessons': 0, 'kvm': 0, 'dsb': 0, 'hsb': 0,
           'ysb': 0, 'msb_stem': 0, 'msb_br': 0, 'moon': 0, 'heaven': 0, 'generals': 0,
           'pan': 0, 'yq': 0, 'bifa': 0, 'csc': 0}
    cs_skip = 0   # 「临墓」判定差异：本引擎按标准长生表（santeb 表庚/乙/丁/己错位，见 liuren_paipan.py 注释）
    msb_stem_skip = 0
    wanzi_skip = 0   # 晚子时窗口：santeb 用换日后日期+23.x 时比较节气（伪影），跳过节气类字段
    details = []
    for s, o in zip(samples, outs):
        r = lp.paipan_zhuanpan(s['y'], s['m'], s['d'], s['hour'], s['minute'], 0,
                               jingdu=s['lng'])
        fp = r['four_pillars']
        in_wanzi = bool(s['lng'] is not None and r['solar'] and r['solar'].get('wan_zi'))
        if in_wanzi:
            wanzi_skip += 1
        diffs = []
        # 日/时柱
        if [fp['dg'], fp['dz']] != list(o['dsb']):
            bad['dsb'] += 1
            diffs.append(f"日柱 {lp.GAN[fp['dg']]}{lp.ZHI[fp['dz']]} vs {lp.GAN[o['dsb'][0]]}{lp.ZHI[o['dsb'][1]]}")
        if [fp['hg'], fp['hz']] != list(o['hsb']):
            bad['hsb'] += 1
            diffs.append(f"时柱 {lp.GAN[fp['hg']]}{lp.ZHI[fp['hz']]} vs {lp.GAN[o['hsb'][0]]}{lp.ZHI[o['hsb'][1]]}")
        # 年柱 / 月柱支 / 月将：晚子时窗口跳过（santeb 伪影，见 wanzi_skip 注释）
        if not in_wanzi:
            if [fp['yg'], fp['yz']] != list(o['ysb']):
                bad['ysb'] += 1
                diffs.append(f"年柱 {lp.GAN[fp['yg']]}{lp.ZHI[fp['yz']]} vs {lp.GAN[o['ysb'][0]]}{lp.ZHI[o['ysb'][1]]}")
            # 月柱：支严格；干仅在寅~亥月（santeb 子/丑月五虎遁 bug，见 test_liuren.py 注释）
            if fp['mz'] != o['msb'][1]:
                bad['msb_br'] += 1
                diffs.append(f"月支 {lp.ZHI[fp['mz']]} vs {lp.ZHI[o['msb'][1]]}")
            elif fp['mg'] != o['msb'][0]:
                if fp['mz'] in (0, 1):
                    msb_stem_skip += 1
                else:
                    bad['msb_stem'] += 1
            # 月将
            if r['yuejiang_zhi'] != o['moonBr']:
                bad['moon'] += 1
                diffs.append(f"月将 {lp.ZHI[r['yuejiang_zhi']]} vs {lp.ZHI[o['moonBr']]}")
                details.append((s, '; '.join(diffs)))
                continue   # 月将不同则天盘以下全不可比
        else:
            # 晚子时窗口：santeb 用换日后日期+23.x 时比较节气，可能跨过中气/节边界（伪影），
            # 天盘以下全部依赖月将，一并跳过；仅日/时柱（已在上方比较）可比
            continue
        # 天盘
        if [r['tianpan'][i] for i in range(12)] != [o['heavenMap'][str(i)] for i in range(12)]:
            bad['heaven'] += 1
        # 四课
        exp_lessons = [[u, l, k] for u, l, k in o['lessons']]
        got_lessons = [[l['u'], l['l'], {'上克下': 'u', '下贼上': 'd', None: None}[l['ke']]]
                       for l in r['lessons']]
        if got_lessons != exp_lessons:
            bad['lessons'] += 1
            diffs.append('四课不同')
        # 三传 / 宗门
        if r['san_chuan'] != list(o['san']):
            bad['san'] += 1
            diffs.append(f"三传 {' '.join(lp.ZHI[k] for k in r['san_chuan'])} vs {' '.join(lp.ZHI[k] for k in o['san'])}")
        if r['zongmen'] != o['zongmen']:
            bad['zongmen'] += 1
            diffs.append(f"宗门 {r['zongmen']} vs {o['zongmen']}")
        # 贵人 / 天将
        g = r['gui_ren']
        if [g['zhi'], g['earth'], g['shun']] != [o['grBr'], o['grEarth'], o['shun']]:
            bad['gr'] += 1
            diffs.append(f"贵人 {g} vs {o['grBr']},{o['grEarth']},{o['shun']}")
        if [r['jiang_pan'][i] for i in range(12)] != o['generals']:
            bad['generals'] += 1
            diffs.append('天将不同')
        # 空亡
        if r['kong_wang'] != list(o['kvm']):
            bad['kvm'] += 1
            diffs.append('空亡不同')
        # 判词/应期层（依赖以上全部，只在非晚子时窗口比）
        q1 = {'key': 'cai', 'l': '财运'}
        p1 = lr.panding(r, q1, None)
        y1 = lr.yingqi(r, q1, None)
        y2 = lr.yingqi(r, {'key': 'hun', 'l': '感情'}, None)
        MU = '·临墓（日干十二宫）'
        v_mine = p1['verdict'].replace(MU, '')
        v_node = o['pan1']['verdict'].replace(MU, '')
        if MU in p1['verdict'] or MU in o['pan1']['verdict']:
            cs_skip += 1
        h_mine = [h for h in p1['hard'] if not h.startswith('类神临墓')]
        h_node = [h for h in o['pan1']['hard'] if not h.startswith('类神临墓')]
        if (v_mine, p1['net'], h_mine, p1['items'][0]['v']) != \
           (v_node, o['pan1']['net'], h_node, o['pan1']['item0']):
            bad['pan'] += 1
            diffs.append(f"判词 {p1['verdict']} vs {o['pan1']['verdict']}")
        if (y1['win'], y1['speed'], y2['win'], y2['speed']) != \
           (o['yq1'][0], o['yq1'][1], o['yq2'][0], o['yq2'][1]):
            bad['yq'] += 1
            diffs.append(f"应期 {y1['win']}|{y1['speed']} vs {o['yq1'][0]}|{o['yq1'][1]}")
        # 毕法命中：只比 santeb 共享的 18 条（本引擎另有扩充条，不参与对比）
        SHARED = {2, 5, 6, 7, 8, 15, 16, 17, 18, 19, 20, 21, 22, 31, 32, 85}
        b_mine = sorted(SHARED & {h['n'] for h in lr.bifa_hits(r)})
        b_node = sorted(SHARED & set(o['bifa']))
        if b_mine != b_node:
            bad['bifa'] += 1
            diffs.append(f"毕法 {b_mine} vs {b_node}")
        # 类神三传（cai）
        c = lr.class_san_chuan(r, 'cai')
        c_mine = [c['chu'], c['zhang'], c['mo'], c['fb'], c['offKT']] if c else None
        if c_mine != o['csc']:
            bad['csc'] += 1
            diffs.append(f"类神三传 {c_mine} vs {o['csc']}")
        if diffs:
            details.append((s, '; '.join(diffs)))

    total = len(samples)
    print(f'样本 {total} 局（4380 全年 + 600 随机）')
    for k, v in bad.items():
        if v:
            print(f'  不一致[{k}]：{v} 局')
    print(f'  月干跳过（santeb 子/丑月五虎遁 bug，本引擎与 sxtwl 一致）：{msb_stem_skip} 局')
    if cs_skip:
        print(f'  「临墓」判定差异（本引擎按标准长生表，santeb 表错位）：{cs_skip} 局')
    if wanzi_skip:
        print(f'  晚子时窗口跳过节气类字段（santeb 伪影）：{wanzi_skip} 局')
    for s, d in details[:15]:
        print(f'    · {s["y"]}-{s["m"]:02d}-{s["d"]:02d} {s["hour"]:02d}:{s["minute"]:02d} lng={s["lng"]} → {d}')
    fails = sum(v for k, v in bad.items())
    print('回测结果：%s' % ('全部一致 ✓' if fails == 0 else f'{fails} 处不一致 ✗'))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
