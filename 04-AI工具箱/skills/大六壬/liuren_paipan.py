# -*- coding: utf-8 -*-
"""大六壬排盘引擎（自研，双模式）

  - method='zhuanpan'：转盘大六壬（四课三传九宗门，算法基准 santeb/daliuren MIT 开源，479 断言）
  - method='yinpan'：阴盘大六壬（王凤麟体系：干支三传+时运命+翻宫，基准《道家大六壬》教材实例）

历法层用 sxtwl（寿星天文历）。换日：23 点子初换日（与奇门引擎一致口径）。

版本: 1.0.0（updated 2026-12-06）
变更: 初始归档；脚本自身版本与引用的上游基准版本（排盘库版本、回测断言数等）分开记录，不得混写。
"""
import datetime
import math
import sxtwl

# ---------- 常量 ----------
GAN = '甲乙丙丁戊己庚辛壬癸'
ZHI = '子丑寅卯辰巳午未申酉戌亥'

# 十二神将（转盘与阴盘同序）：贵人、螣蛇、朱雀、六合、勾陈、青龙、天空、白虎、太常、玄武、太阴、天后
JIANG = ['贵人', '螣蛇', '朱雀', '六合', '勾陈', '青龙', '天空', '白虎', '太常', '玄武', '太阴', '天后']

# 贵人歌：十干 -> (昼贵支序, 夜贵支序)
# 甲戊庚牛羊、乙己鼠猴乡、丙丁猪鸡位、壬癸蛇兔藏、六辛逢马虎
GUI_REN = {
    '甲': (1, 7), '戊': (1, 7), '庚': (1, 7),   # 丑/未
    '乙': (0, 8), '己': (0, 8),                 # 子/申
    '丙': (11, 9), '丁': (11, 9),               # 亥/酉
    '壬': (5, 3), '癸': (5, 3),                 # 巳/卯
    '辛': (6, 2),                               # 午/寅
}

# 天干寄宫（六壬式：甲寅 乙辰 丙戊巳 丁己未 庚申 辛戌 壬亥 癸丑）
GAN_GONG = {'甲': 2, '乙': 4, '丙': 5, '丁': 7, '戊': 5,
            '己': 7, '庚': 8, '辛': 10, '壬': 11, '癸': 1}

# 中气 -> 月将支（雨水后亥将…大寒后子将）
# 中气序（sxtwl 节气序 0冬至 1小寒 2大寒 3立春 4雨水 5惊蛰 6春分 7清明 8谷雨 9立夏 10小满 11芒种
#         12夏至 13小暑 14大暑 15立秋 16处暑 17白露 18秋分 19寒露 20霜降 21立冬 22小雪 23大雪）
ZHONGQI_YUEJIANG = {
    4: 11,    # 雨水 -> 亥
    6: 10,    # 春分 -> 戌
    8: 9,     # 谷雨 -> 酉
    10: 8,    # 小满 -> 申
    12: 7,    # 夏至 -> 未
    14: 6,    # 大暑 -> 午
    16: 5,    # 处暑 -> 巳
    18: 4,    # 秋分 -> 辰
    20: 3,    # 霜降 -> 卯
    22: 2,    # 小雪 -> 寅
    0: 1,     # 冬至 -> 丑
    2: 0,     # 大寒 -> 子
}

# 六旬空亡：旬首支序 -> (空亡支1, 空亡支2)
XUN_KONG = {0: (10, 11), 2: (0, 1), 4: (2, 3), 6: (4, 5), 8: (6, 7), 10: (8, 9)}
# 旬首支 -> 旬序（甲子0 … 甲寅5）
XUN_ORDER = {0: 0, 10: 1, 8: 2, 6: 3, 4: 4, 2: 5}

# 地支刑（寅刑巳 巳刑申 申刑寅；丑刑戌 戌刑未 未刑丑；子刑卯 卯刑子；辰午酉亥自刑）
XING = {2: 5, 5: 8, 8: 2, 1: 10, 10: 7, 7: 1, 0: 3, 3: 0}
ZI_XING = {4, 6, 9, 11}   # 辰午酉亥自刑


# ---------- 历法层 ----------
def four_pillars(year, month, day, hour, minute=0, second=0):
    """四柱（年柱立春界、月柱十二节界、日/时柱 23 点换日），返回干支序"""
    cur = (year, month, day, hour, minute, second)
    jq = _jieqi_list(year)
    lichun = next((ts for ts, idx in jq if idx == 3 and ts[0] == year), None)
    solar_year = year if (lichun is not None and cur >= lichun) else year - 1
    y_idx = (solar_year - 4) % 60
    yg, yz = y_idx % 10, y_idx % 12

    # 月柱：十二节交接时刻为界
    JIE2ZHI = {3: 2, 5: 3, 7: 4, 9: 5, 11: 6, 13: 7, 15: 8, 17: 9, 19: 10, 21: 11, 23: 0, 1: 1}
    cur_jie = 3
    for ts, idx in jq:
        if idx in JIE2ZHI and ts <= cur:
            cur_jie = idx
    mz = JIE2ZHI[cur_jie]
    mg = (2 + (yg % 5) * 2 + (mz - 2) % 12) % 10

    # 日/时柱：23 点换日
    d = datetime.date(year, month, day)
    if hour >= 23:
        d += datetime.timedelta(days=1)
    sd = sxtwl.fromSolar(d.year, d.month, d.day)
    dg, dz = sd.getDayGZ().tg, sd.getDayGZ().dz
    hz = (hour + 1) // 2 % 12
    hg = ((dg % 5) * 2 + hz) % 10
    return (yg, yz), (mg, mz), (dg, dz), (hg, hz)


def _jieqi_list(year):
    """节气时刻列表 [(物理时刻元组, 节气序)]，覆盖 year-1~year+1，去重排序。
    sxtwl.getJieQiByYear 以立春为界返回（相邻两年有重复条目，需去重）。"""
    lst = []
    seen = set()
    for y in (year - 1, year, year + 1):
        for item in sxtwl.getJieQiByYear(y):
            t = sxtwl.JD2DD(item.jd)
            ts = (int(t.Y), int(t.M), int(t.D), int(t.h), int(t.m), int(t.s))
            key = (ts, item.jqIndex)
            if key not in seen:
                seen.add(key)
                lst.append(key)
    lst.sort()
    return lst


def yuejiang(year, month, day, hour, minute, second):
    """月将：按中气交接时刻过宫（雨水后亥将…大寒后子将）"""
    jq = _jieqi_list(year)
    cur = (year, month, day, hour, minute, second)
    yj = ZHONGQI_YUEJIANG[2]   # 默认大寒后子将
    for ts, idx in jq:
        if idx in ZHONGQI_YUEJIANG and ts <= cur:
            yj = ZHONGQI_YUEJIANG[idx]
    return yj


def xun_shou(gz):
    """干支序 -> 旬首支序（甲子旬=0）"""
    g, z = gz % 10, gz % 12
    return (z - g) % 12


def kong_wang(gz):
    """干支序 -> 空亡两支序"""
    return XUN_KONG[xun_shou(gz)]


# ---------- 阴盘模式（王凤麟体系） ----------
def _tianpan(yj, sz):
    """天盘：月将加时支顺排。返回 tianpan[i]=地盘 i 上的天盘支序"""
    return {i: (yj + i - sz) % 12 for i in range(12)}


def _yongshen_ganzhi(r, yongshen=None):
    """用神干支：缺省取日柱"""
    if yongshen:
        g = GAN.index(yongshen[0])
        z = ZHI.index(yongshen[1])
        return g, z, (g, z)
    fp = r['four_pillars']
    return GAN.index(fp['day'][0]), ZHI.index(fp['day'][1]), (fp['dg'], fp['dz'])


def paipan_yinpan(year, month, day, hour, minute=0, second=0,
                  yongshen=None, ming_zhi=None, day_night='auto'):
    """阴盘大六壬（王凤麟）：定月将/用神/空亡/贵人 -> 天地盘 -> 天干盘 -> 干三传/支三传 -> 时运命"""
    fp = four_pillars(year, month, day, hour, minute, second)
    (yg, yz), (mg, mz), (dg, dz), (hg, hz) = fp
    yj = yuejiang(year, month, day, hour, minute, second)
    tp = _tianpan(yj, hz)

    # 用神
    ys_g, ys_z = (GAN.index(yongshen[0]), ZHI.index(yongshen[1])) if yongshen else (dg, dz)

    # 空亡（用神干支所在旬）
    idx60 = XUN_ORDER[(ys_z - ys_g) % 12] * 10 + ys_g
    kw = kong_wang(idx60)

    # 贵人 + 十二神将
    if day_night == 'auto':
        day_night = 'day' if 6 <= hour < 18 else 'night'
    gui = GUI_REN[GAN[ys_g]][0 if day_night == 'day' else 1]
    gui_gong = next(i for i in range(12) if tp[i] == gui)
    shun = gui_gong in (0, 1, 2, 3, 4, 11)   # 地盘亥子丑寅卯辰（左半圈）顺排
    jiang_pan = {}
    for k, name in enumerate(JIANG):
        pos = (gui_gong + k) % 12 if shun else (gui_gong - k) % 12
        jiang_pan[pos] = name

    # 天干盘：用神干加在用神支的天盘位上，十天干顺排十二宫（末两位重复甲乙=空亡位）
    ys_tp_gong = tp[ys_z]           # 用神支的天盘落宫（写用神干）
    gan_pan = {}
    for i in range(12):
        gan_pan[(ys_tp_gong + i) % 12] = GAN[(ys_g + i) % 10]

    # 干三传 / 支三传（伏吟：月将==时支，用刑；自刑先冲后刑）
    fu_yin = (yj == hz)

    def san_chuan(start_zhi):
        """三传（初/中/末）：非伏吟逐级上天盘；伏吟初传=本宫，再刑/冲两步（自刑先冲后刑）"""
        out = []
        if fu_yin:
            out.append(ZHI[start_zhi])          # 初传=本宫（伏吟上神即本身）
            nxt = XING.get(start_zhi)           # 中传=刑
            if nxt is None:                     # 自刑：先取冲，再取冲支所刑
                nxt = (start_zhi + 6) % 12
            out.append(ZHI[nxt])
            nxt2 = XING.get(nxt)
            if nxt2 is None:
                nxt2 = (nxt + 6) % 12
            out.append(ZHI[nxt2])
        else:
            cur = start_zhi
            for _ in range(3):
                cur = tp[cur]
                out.append(ZHI[cur])
        return out

    gan_chuan = [GAN[ys_g]] + san_chuan(GAN_GONG[GAN[ys_g]])
    zhi_chuan = [ZHI[ys_z]] + san_chuan(ys_z)

    # 时运命
    ming = ming_zhi if ming_zhi is not None else ZHI[dz]   # 缺省以日支近似属相

    return {
        'four_pillars': {'year': GAN[yg] + ZHI[yz], 'month': GAN[mg] + ZHI[mz],
                         'day': GAN[dg] + ZHI[dz], 'hour': GAN[hg] + ZHI[hz],
                         'yg': yg, 'yz': yz, 'mg': mg, 'mz': mz, 'dg': dg, 'dz': dz,
                         'hg': hg, 'hz': hz},
        'method': '阴盘',
        'yuejiang': ZHI[yj], 'yuejiang_zhi': yj,
        'yongshen': GAN[ys_g] + ZHI[ys_z],
        'kong_wang': [ZHI[k] for k in kw],
        'gui_ren': (ZHI[gui], day_night, '顺' if shun else '逆'),
        'tianpan': {ZHI[i]: ZHI[tp[i]] for i in range(12)},
        'jiang_pan': {ZHI[i]: jiang_pan[i] for i in range(12)},
        'gan_pan': {ZHI[i]: gan_pan[i] for i in range(12)},
        'gan_chuan': gan_chuan, 'zhi_chuan': zhi_chuan,
        'fu_yin': fu_yin,
        'shi_yun_ming': {'时': ZHI[hz], '运': ZHI[yj], '命': ming},
    }


# ---------- 转盘模式（四课三传九宗门，santeb/daliuren 口径） ----------
# 五行（下标=天干序/地支序）
ELEM = ['水', '土', '木', '木', '土', '火', '火', '土', '金', '金', '土', '水']   # 地支
ELEM_S = ['木', '木', '火', '火', '土', '土', '金', '金', '水', '水']             # 天干
KE = {'木': '土', '土': '水', '水': '火', '火': '金', '金': '木'}      # KE[X]=X 所克
SHENG = {'木': '水', '火': '木', '土': '火', '金': '土', '水': '金'}   # SHENG[X]=生 X 者
STEM_LODGE = [2, 4, 5, 7, 5, 7, 8, 10, 11, 1]   # 干寄宫（甲寅…癸丑）
LODGE_STEMS = {1: [9], 2: [0], 4: [1], 5: [2, 4], 7: [3, 5], 8: [6], 10: [7], 11: [8]}
GR_D = {0: 1, 4: 1, 6: 1, 1: 0, 5: 0, 2: 11, 3: 11, 8: 5, 9: 5, 7: 6}   # 昼贵支
GR_N = {0: 7, 4: 7, 6: 7, 1: 8, 5: 8, 2: 9, 3: 9, 8: 3, 9: 3, 7: 2}   # 夜贵支
HOUR_START = [0, 2, 4, 6, 8]                       # 五鼠遁
DE_LU = {0: 2, 1: 8, 2: 5, 3: 11, 4: 5, 5: 2, 6: 8, 7: 5, 8: 11, 9: 5}   # 德神
LU_BR = [2, 3, 5, 6, 5, 6, 8, 9, 11, 0]            # 禄神
CHANGSHENG_ORDER = {
    # ⚠️ 按标准理论修正（santeb 表对庚/乙/丁/己错位：其 test.js 断言 CS['庚'][0]===8 却注释「庚金长生在巳」
    #   8=申、5=巳，自相矛盾；乙应午(6) 表给申(8)、丁己应酉(9) 表给亥(11)）。本表：甲亥 丙戊寅 庚巳 壬申；
    #   乙午 丁己酉 辛子 癸卯，阳顺阴逆。
    '甲': [11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], '丙': [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 1],
    '戊': [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 1], '庚': [5, 6, 7, 8, 9, 10, 11, 0, 1, 2, 3, 4],
    '壬': [8, 9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7], '乙': [6, 5, 4, 3, 2, 1, 0, 11, 10, 9, 8, 7],
    '丁': [9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 11, 10], '己': [9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 11, 10],
    '辛': [0, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1], '癸': [3, 2, 1, 0, 11, 10, 9, 8, 7, 6, 5, 4]}
CS_NAMES = ['长生', '沐浴', '冠带', '临官', '帝旺', '衰', '病', '死', '墓', '绝', '胎', '养']
XING12 = {0: 3, 3: 0, 2: 5, 5: 8, 8: 2, 1: 10, 10: 7, 7: 1, 4: 4, 6: 6, 9: 9, 11: 11}
ZI_XING_SET = {4, 6, 9, 11}
CHONG12 = {i: (i + 6) % 12 for i in range(12)}
YIMA_MA = {0: 2, 4: 2, 8: 2, 2: 8, 6: 8, 10: 8, 9: 11, 1: 11, 5: 11, 11: 5, 3: 5, 7: 5}
MENG_SET = {2, 5, 8, 11}
ZHONG_SET = {0, 3, 6, 9}
HE_STEM = {0: 5, 1: 6, 2: 7, 3: 8, 4: 9, 5: 0, 6: 1, 7: 2, 8: 3, 9: 4}
TIANDE_BR = [5, 8, 7, 8, 11, 10, 11, 2, 1, 2, 5, 4]        # 下标=月建支
TIANDEHE_BR = [-1, 4, 11, -1, 7, 5, -1, 7, 5, -1, 10, 8]
YUEDE_STEM = [8, 6, 2, 0] * 3
YUEDE_LODGE = [11, 8, 5, 2] * 3
YUEDEHE_BR = [7, 4, 10, 7] * 3
TD_GAN = ['巽', '庚', '丁', '坤', '壬', '辛', '乾', '甲', '癸', '艮', '丙', '乙']
JI_OF = [3, 3, 0, 0, 0, 1, 1, 1, 2, 2, 2, 3]                # 月建支->季节
TIAN_SHE = [14, 30, 44, 0]                                  # 戊寅/甲午/戊申/甲子 六十甲子序
YUEYI = [2, 11, 8, 5] * 3                                   # 月驿
SUI = [('太岁', '主事于岁内，吉凶应在一年'), ('太阳', '凡事有喜无忧；又为赶煞，克干支大凶'),
       ('丧门', '主死丧，占病凶'), ('六合', '主会合，凡事有成无破'), ('官符', '主官非勾连'),
       ('小耗', '主破耗财物，又为岁宅'), ('岁破', '主破耗财物（大耗），又主半年事'),
       ('岁墓', '主坟墓病讼宅灾'), ('白虎', '主凶灾血光惊恐'), ('福德', '贵人难中有救'),
       ('吊客', '主吊送姻亲，初传见主骨肉灾'), ('病符', '主疾病，又主去年旧事')]
HUAGAI = {0: 4, 4: 4, 8: 4, 1: 1, 5: 1, 9: 1, 2: 10, 6: 10, 10: 10, 3: 7, 7: 7, 11: 7}
SIFU = {0: 8, 1: 8, 2: 11, 3: 11, 4: 2, 5: 2, 6: 5, 7: 5, 8: 4, 9: 4}   # 下标=岁干
XUN_SHA = [(1, '旬乙·盗神', '主盗贼'), (3, '旬丁', '须视六亲之动，动处有力（旧谓丁马）'),
           (5, '旬庚·响动', '官病忌'), (6, '旬辛·五亡', '五亡七煞，出逢盗贼，并空亡主走失'),
           (9, '旬癸·闭口', '主机关莫测，病不食人不言')]
HAI_PAIRS = [(0, 7, '子加未，官非口舌'), (7, 0, '未加子，阻塞有殃'), (1, 6, '丑加午，官病不睦'),
             (6, 1, '午加丑，不就不明'), (5, 2, '巳加寅，口舌疑阻'), (2, 5, '寅加巳，进滞退良'),
             (8, 11, '申加亥，先得后阻'), (11, 8, '亥加申，谋事不长'), (3, 4, '卯辰相加，虚诈争财有阻'),
             (9, 10, '酉戌两害，病凶阴小逃亡')]
CHONG_YI = ['子午，道路奔驰', '丑未，兄弟相持', '寅申，人鬼伤残',
            '卯酉，门户改易', '辰戌，奴婢离异', '巳亥，反复无实']
PO_PAIRS = {(0, 9), (9, 0), (3, 6), (6, 3), (1, 4), (4, 1),
            (10, 7), (7, 10), (2, 5), (5, 2), (5, 8), (8, 5)}
XING_PAIRS = [(2, 5, '寅刑巳，官灾动阻事复起'), (5, 8, '巳刑申，仇将恩报事终成'),
              (8, 2, '申刑寅，人鬼相残各不宁'), (1, 10, '丑刑戌，尊伤卑贱忧因桎'),
              (10, 7, '戌刑未，少凌长上妻财畏'), (7, 1, '未刑丑，大小不利丧孝有'),
              (0, 3, '子刑卯，门户败淫尊卑扰'), (3, 0, '卯刑子，水路不通子不轨')]
TAOHUA = {0: 9, 4: 9, 8: 9, 2: 3, 6: 3, 10: 3, 9: 6, 1: 6, 5: 6, 11: 0, 3: 0, 7: 0}
JIESHA = {0: 5, 4: 5, 8: 5, 1: 2, 5: 2, 9: 2, 2: 11, 6: 11, 10: 11, 3: 8, 7: 8, 11: 8}

CITIES = {'北京': 116.41, '上海': 121.47, '天津': 117.20, '重庆': 106.55, '广州': 113.26,
          '深圳': 114.06, '成都': 104.07, '杭州': 120.15, '南京': 118.80, '武汉': 114.31,
          '西安': 108.94, '郑州': 113.63, '沈阳': 123.43, '哈尔滨': 126.53, '长春': 125.32,
          '济南': 117.00, '青岛': 120.38, '长沙': 112.94, '福州': 119.30, '厦门': 118.09,
          '昆明': 102.71, '贵阳': 106.63, '南宁': 108.37, '海口': 110.20, '兰州': 103.83,
          '西宁': 101.78, '银川': 106.23, '呼和浩特': 111.75, '太原': 112.55, '石家庄': 114.51,
          '合肥': 117.28, '南昌': 115.89, '乌鲁木齐': 87.62, '喀什': 75.99, '拉萨': 91.14,
          '香港': 114.17, '澳门': 113.55, '台北': 121.52}


# ---------- 真太阳时 ----------
def _day_of_year(y, m, d):
    return (datetime.date(y, m, d) - datetime.date(y, 1, 1)).days + 1


def _eq_of_time(y, m, d):
    """时差方程 Spencer(1971)，全年误差 < 0.5 分钟"""
    B = 2 * math.pi * (_day_of_year(y, m, d) - 1) / 365
    return 229.18 * (0.000075 + 0.001868 * math.cos(B) - 0.032077 * math.sin(B)
                     - 0.014615 * math.cos(2 * B) - 0.040849 * math.sin(2 * B))


def true_solar(y, m, d, hour, minute, lng):
    """北京时间 -> 当地真太阳时。返回 (日柱用日期, 时辰支序 hb, 明细 dict)。
    真太阳时 = 北京时间 + (lng-120)*4 分 + EOT；晚子时(23:00+)属次日。"""
    eot = _eq_of_time(y, m, d)
    delta = (lng - 120) * 4 + eot
    total = hour * 60 + minute + delta
    off = int(math.floor(total / 1440.0))
    rem = total - off * 1440.0
    hb = int(((rem / 60.0 + 1) % 24) // 2)
    day_shift = off + (1 if rem >= 23 * 60 else 0)
    dd = datetime.date(y, m, d) + datetime.timedelta(days=day_shift)
    return dd, hb, {'lng': lng, 'eot': round(eot, 1), 'delta': round(delta),
                    'day_offset': day_shift, 'solar_hour': round(rem / 60.0, 4),
                    'wan_zi': rem >= 23 * 60}


# ---------- 转盘主计算 ----------
def paipan_zhuanpan(year, month, day, hour, minute=0, second=0,
                    jingdu=None, yue_jiang=None):
    """转盘大六壬：天地盘/四课/九宗门三传/贵人天将/神煞/空亡/六亲/旺衰/长生。
    jingdu：东经度数（真太阳时校正，缺省不校正）；yue_jiang：手动指定月将支序（0子…11亥）。"""
    # 真太阳时 / 时辰与换日
    solar = None
    if jingdu is not None:
        dd, hb, solar = true_solar(year, month, day, hour, minute, jingdu)
    else:
        hb = (hour + 1) // 2 % 12
        dd = datetime.date(year, month, day)
        if hour >= 23:
            dd += datetime.timedelta(days=1)

    # 四柱：年/月柱按物理输入时刻对节（sxtwl 精确交接时刻），日柱按换日后日期，时柱按 hb
    cur = (year, month, day, hour, minute, second)
    jq = _jieqi_list(year)
    lichun = next((ts for ts, idx in jq if idx == 3 and ts[0] == year), None)
    sy = year if (lichun is not None and cur >= lichun) else year - 1
    y_idx = (sy - 4) % 60
    yg, yz = y_idx % 10, y_idx % 12
    JIE2ZHI = {3: 2, 5: 3, 7: 4, 9: 5, 11: 6, 13: 7, 15: 8, 17: 9, 19: 10, 21: 11, 23: 0, 1: 1}
    cur_jie = 3
    for ts, idx in jq:
        if idx in JIE2ZHI and ts <= cur:
            cur_jie = idx
    mz = JIE2ZHI[cur_jie]
    mg = (2 + (yg % 5) * 2 + (mz - 2) % 12) % 10
    sd = sxtwl.fromSolar(dd.year, dd.month, dd.day)
    dg, dz = sd.getDayGZ().tg, sd.getDayGZ().dz
    hg = ((dg % 5) * 2 + hb) % 10

    moon = yue_jiang if yue_jiang is not None else yuejiang(year, month, day, hour, minute, second)

    # 天盘：月将加时。heaven[地盘位] = 天盘支，heaven[hb] == moon
    heaven = {}
    for i in range(12):
        heaven[(hb - moon + i) % 12] = i
    heaven_rev = {v: k for k, v in heaven.items()}

    day_lodge, day_br = STEM_LODGE[dg], dz
    gs, gs2 = heaven[day_lodge], heaven[heaven[day_lodge]]
    zs, zs2 = heaven[day_br], heaven[heaven[day_br]]
    lessons = [{'u': gs, 'l': day_lodge, 'name': '第一课·干'},
               {'u': gs2, 'l': gs, 'name': '第二课·干阴'},
               {'u': zs, 'l': day_br, 'name': '第三课·支'},
               {'u': zs2, 'l': zs, 'name': '第四课·支阴'}]
    for li, l in enumerate(lessons):
        eu = ELEM[l['u']]
        # 第一课下神为日干、第四课与第一课重复（支阴重复干课）时，均按日干五行判克
        dup = (li == 3 and l['l'] == day_lodge and l['u'] == lessons[0]['u'])
        el = ELEM_S[dg] if (li == 0 or dup) else ELEM[l['l']]
        if KE[eu] == el:
            l['ke'] = '上克下'
        elif KE[el] == eu:
            l['ke'] = '下贼上'
        else:
            l['ke'] = None

    # 涉害古法重数（仅作附注）
    def _pos_elems(p):
        lst = [ELEM[p]]
        st = LODGE_STEMS.get(p)
        if st:
            lst += [ELEM_S[s] for s in st]
        return lst

    def _ke_count(k):
        cnt, is_up = 0, k['ke'] == '上克下'
        p = (k['l'] + 1) % 12
        while p != k['u']:
            for es in _pos_elems(p):
                if (KE[ELEM[k['u']]] == es) if is_up else (KE[es] == ELEM[k['u']]):
                    cnt += 1
            p = (p + 1) % 12
        return cnt

    # ═══ 九宗门 ═══
    yang_day = (dg % 2 == 0)
    chu = zhang = mo = None
    zongmen = method_note = ''

    kes = [l for l in lessons if l['ke']]
    zei = [l for l in kes if l['ke'] == '下贼上']
    if zei:
        kes = zei   # 上下克并见，除上克不用，只就下贼上
    seen = set()
    kes = [l for l in kes if not ((l['u'], l['l']) in seen or seen.add((l['u'], l['l'])))]

    def first_of(lst):
        for q in lessons:
            if q in lst:
                return q
        return lst[0]

    def take_ke(lst):
        if len(lst) == 1:
            tag = '重审·一下贼上' if lst[0]['ke'] == '下贼上' else '元首·一上克下'
            return lst[0], '贼克法（' + tag + '）'
        matched = [x for x in lst if (x['u'] % 2 == 0) == yang_day]
        pool = matched or lst
        if len(pool) == 1:
            return pool[0], ('比用法（择与日干相比者）' if matched else '贼克法（俱不比，取先见者）')
        by_meng = [x for x in pool if x['l'] in MENG_SET]
        if by_meng:
            k = first_of(by_meng)
            sub = '见机格（取地盘四孟上神' if len(by_meng) == 1 else '复等格（孟位并列，取四课先见者'
            return k, '涉害法·%s；古法历归本家%d重）' % (sub, _ke_count(k))
        by_zhong = [x for x in pool if x['l'] in ZHONG_SET]
        if by_zhong:
            k = first_of(by_zhong)
            sub = '察微格（孟上无取，取四仲上神' if len(by_zhong) == 1 else '察微格·复等（仲位并列，取四课先见者'
            return k, '涉害法·%s；古法历归本家%d重）' % (sub, _ke_count(k))
        k = first_of(pool)
        return k, '涉害法（孟仲皆无取，取四课先见者；古法历归本家%d重）' % _ke_count(k)

    def set_by(c):
        nonlocal chu, zhang, mo
        chu = c
        zhang = heaven[c]
        mo = heaven[zhang]

    def set_xing(c):
        nonlocal chu, zhang, mo
        chu = c
        mid = XING12[c]
        if c in ZI_XING_SET:
            mid = lessons[2]['u'] if yang_day else lessons[0]['u']
        zhang = mid
        mo = CHONG12[mid] if mid in ZI_XING_SET else XING12[mid]

    uniq = set()
    for l in lessons:
        uniq.add((l['u'], l['l']))
    uniq_count = len(uniq)

    is_fu_yin = (moon == hb)
    is_fan_yin = ((moon - hb) % 12 == 6)

    pick = None
    if is_fu_yin:
        zongmen = '伏吟法'
        if kes:
            pick, m = take_ke(kes)
            set_xing(pick['u'])
            method_note = '伏吟法·有克（%s），中末递刑' % m
        else:
            c = lessons[0]['u'] if yang_day else lessons[2]['u']
            set_xing(c)
            method_note = '伏吟法·无克（%s），中末递刑' % ('刚日取干上神' if yang_day else '柔日取支上神')
    elif is_fan_yin:
        zongmen = '反吟法'
        if kes:
            pick, m = take_ke(kes)
            chu = pick['u']
            zhang = CHONG12[chu]
            mo = chu
            method_note = '反吟法·有克（%s），中末往来' % m
        else:
            chu = YIMA_MA[day_br]
            zhang = lessons[2]['u']
            mo = lessons[0]['u']
            method_note = '反吟法·无克（井栏格，日支驿马发用，中支末干）'
    elif kes:
        pick, m = take_ke(kes)
        zongmen = m.split('（')[0]   # 涉害保留见机/察微/复等子格（与 santeb 一致）
        method_note = m
        set_by(pick['u'])
    elif uniq_count <= 2:
        zongmen = '八专法'
        chu = (lessons[0]['u'] + 2) % 12 if yang_day else (lessons[3]['u'] - 2) % 12
        zhang = mo = lessons[0]['u']
        method_note = '八专法（%s发用，中末皆归干上）' % ('刚日干上顺行三位' if yang_day else '柔日支阴逆行三位')
    else:
        yao_shen = [l for l in lessons if KE[ELEM[l['u']]] == ELEM_S[dg]]
        yao_dan = [l for l in lessons if KE[ELEM_S[dg]] == ELEM[l['u']]]
        grp = yao_shen or yao_dan
        if grp:
            zongmen = '遥克法'
            ym = [x for x in grp if (x['u'] % 2 == 0) == yang_day]
            set_by((ym or grp)[0]['u'])
            method_note = '遥克法（%s）' % ('蒿矢·课上神遥克日干' if yao_shen else '弹射·日干遥克课上神')
        elif uniq_count == 3:
            zongmen = '别责法'
            chu = heaven[STEM_LODGE[HE_STEM[dg]]] if yang_day else (day_br + 4) % 12
            zhang = mo = lessons[0]['u']
            method_note = '别责法（%s，中末皆归干上）' % ('刚日取干合之上神' if yang_day else '柔日取支前三合')
        else:
            zongmen = '昴星法'
            if yang_day:
                chu, zhang, mo = heaven[9], lessons[2]['u'], lessons[0]['u']
                method_note = '昴星法（虎视格·酉宫上神，中支末干）'
            else:
                chu, zhang, mo = heaven_rev[9], lessons[0]['u'], lessons[2]['u']
                method_note = '昴星法（冬蛇掩目·酉下神，中干末支）'

    # ═══ 贵人 / 天将 ═══
    is_day = (3 <= hb <= 8)   # 卯~申为昼，酉~寅为夜
    gr_br = (GR_D[dg] if is_day else GR_N[dg])
    gr_earth = heaven_rev[gr_br]
    shun = (gr_earth >= 11 or gr_earth <= 4)
    generals = {}   # 键=天盘支
    for tj in range(12):
        generals[tj] = JIANG[((tj - gr_br) % 12) if shun else ((gr_br - tj) % 12)]

    # ═══ 空亡 ═══
    idx60 = XUN_ORDER[(dz - dg) % 12] * 10 + dg
    kv1 = (10 - 2 * (idx60 // 10)) % 12
    kv2 = (kv1 + 1) % 12

    # ═══ 神煞 ═══
    ss = []          # 命中神煞 [{n, d}]
    facts = []       # 常显事实（起例位置）

    def ss_hit(b):
        if b is None or b < 0:
            return None
        if b in (chu, zhang, mo):
            return '入传'
        if heaven[day_lodge] == b:
            return '临日干上'
        if heaven[day_br] == b:
            return '临日支上'
        return None

    # 天德 / 天德合 / 月德 / 月德合
    tian_de = TIANDE_BR[mz]
    facts.append('天德在%s（%s）' % (ZHI[tian_de], TD_GAN[mz]))
    facts.append('月德在%s' % ZHI[YUEDE_LODGE[mz]])
    if ss_hit(tian_de):
        ss.append({'n': '天德' + ss_hit(tian_de), 'd': '百福助佑之神，转凶为吉（卷五月煞章、干煞章）'})
    tdh = TIANDEHE_BR[mz]
    if ss_hit(tdh):
        ss.append({'n': '天德合' + ss_hit(tdh), 'd': '改祸成福（卷五月煞章「干神五合」）'})
    if YUEDE_STEM[mz] == dg:
        ss.append({'n': '月德临日干', 'd': '五行生气之神，改祸为福（卷五月煞章）'})
    if ss_hit(YUEDE_LODGE[mz]):
        ss.append({'n': '月德' + ss_hit(YUEDE_LODGE[mz]), 'd': '五行生气之神（卷五月煞章）'})
    if ss_hit(YUEDEHE_BR[mz]):
        ss.append({'n': '月德合' + ss_hit(YUEDEHE_BR[mz]), 'd': '改祸成福（卷五月煞章）'})

    # 天赦
    facts.append('天赦本季%s' % ['戊寅', '甲午', '戊申', '甲子'][JI_OF[mz]])
    if idx60 == TIAN_SHE[JI_OF[mz]]:
        ss.append({'n': '天赦值日', 'd': '灾散百事吉（卷五月煞章）'})

    # 月驿
    yue_yi = YUEYI[mz]
    facts.append('月驿在%s' % ZHI[yue_yi])
    if ss_hit(yue_yi):
        ss.append({'n': '月驿' + ss_hit(yue_yi), 'd': '主行动（卷五岁煞章）'})

    # 岁煞十二神（年支顺布）
    facts.append('太岁在%s' % ZHI[yz])
    for sk, (nm, dsc) in enumerate(SUI):
        sb = (yz + sk) % 12
        h = ss_hit(sb)
        if h:
            ss.append({'n': nm + h, 'd': dsc + '（卷五岁煞章）'})

    # 华盖 / 死符
    hua = HUAGAI[yz]
    facts.append('华盖在%s' % ZHI[hua])
    if ss_hit(hua):
        ss.append({'n': '华盖' + ss_hit(hua), 'd': '作事昏晦（卷五岁煞章；起例据《协纪辨方书》三合墓辰补）'})
    si = SIFU[yg]
    facts.append('死符在%s（克岁干孟位例）' % ZHI[si])
    if ss_hit(si):
        ss.append({'n': '死符' + ss_hit(si), 'd': '占病多凶（卷五岁煞章）'})

    # 旬煞
    xun0 = idx60 - idx60 % 10
    xun_f = []
    for xg, nm, dsc in XUN_SHA:
        xb = (xun0 + xg) % 12
        xun_f.append(nm.split('·')[0] + '在' + ZHI[xb])
        h = ss_hit(xb)
        if h:
            ss.append({'n': nm + h, 'd': dsc + '（卷五旬煞章）'})
    facts.append(' '.join(xun_f))

    # 羊刃 / 飞刃 / 支德
    ren, fei = (LU_BR[dg] + 1) % 12, (LU_BR[dg] + 7) % 12
    facts.append('羊刃在%s 飞刃在%s' % (ZHI[ren], ZHI[fei]))
    if ss_hit(ren):
        ss.append({'n': '羊刃' + ss_hit(ren), 'd': '静吉动凶，又主血光（卷五干煞章）'})
    if ss_hit(fei):
        ss.append({'n': '飞刃' + ss_hit(fei), 'd': '血光凶事（卷五干煞章）'})
    zhi_de = (day_br + 5) % 12
    facts.append('支德在%s' % ZHI[zhi_de])
    if ss_hit(zhi_de):
        ss.append({'n': '支德' + ss_hit(zhi_de), 'd': '解凶增吉（卷五干煞章）'})

    # 六害
    for a, b, txt in HAI_PAIRS:
        if b == day_br and heaven[day_br] == a:
            t1, t2 = txt.split('，')
            ss.append({'n': '六害·' + t1, 'd': t2 + '（卷五支煞章「穿心六害」）'})
            break

    # 支冲 / 支破 / 支刑 / 支鬼
    for nm, cu in (('初传', chu), ('中传', zhang), ('末传', mo)):
        cd = heaven_rev[cu]
        if (cu + 6) % 12 == cd:
            ss.append({'n': nm + ZHI[cu] + '坐冲位' + ZHI[cd],
                       'd': '对位冲散事良：' + CHONG_YI[min(cu, cd) % 6] + '（卷五支煞章）'})
        if (cu, cd) in PO_PAIRS:
            ss.append({'n': nm + ZHI[cu] + '坐破位' + ZHI[cd], 'd': '支破：人情暗中不顺，事多中败不完（卷五支煞章）'})
        xy = next((t for a, b, t in XING_PAIRS if a == cu and b == cd), None)
        if xy is None and cu == cd and cu in ZI_XING_SET:
            xy = '自刑，自逞其才妄自更'
        if xy:
            ss.append({'n': nm + ZHI[cu] + '坐刑位' + ZHI[cd], 'd': xy + '（卷五支煞章）'})
    if (heaven[day_br] + 6) % 12 == day_br:
        ss.append({'n': '支上神冲日支', 'd': '对位冲：' + CHONG_YI[day_br % 6] + '（卷五支煞章）'})
    if (heaven[day_br], day_br) in PO_PAIRS:
        ss.append({'n': '支上神破日支', 'd': '支破：宜散凶，不宜成吉（卷五支煞章）'})
    xy = next((t for a, b, t in XING_PAIRS if a == heaven[day_br] and b == day_br), None)
    if xy:
        ss.append({'n': '支上神刑日支', 'd': xy + '（卷五支煞章）'})
    ge = [gk for gk in range(12) if KE[ELEM[gk]] == ELEM[day_br] and gk % 2 == day_br % 2]
    for nm, cu in (('初传', chu), ('中传', zhang), ('末传', mo)):
        if cu in ge:
            ss.append({'n': nm + ZHI[cu] + '为支鬼', 'd': '明伤支鬼，宅中侵（卷五支煞章；日支之鬼在' + ''.join(ZHI[g] for g in ge) + '）'})
    if heaven[day_br] in ge:
        ss.append({'n': '支上神为支鬼', 'd': '明伤支鬼，宅中侵（卷五支煞章；日支之鬼在' + ''.join(ZHI[g] for g in ge) + '）'})

    # 驿马 / 桃花 / 劫杀 / 三合局
    yima = YIMA_MA[day_br]
    if yima in (chu, zhang, mo):
        ss.append({'n': '驿马入传', 'd': '主行动（卷五岁煞章「驿马主行动」；日支三合马例）'})
    taohua = TAOHUA[day_br]
    if taohua in (chu, zhang, mo):
        ss.append({'n': '桃花入传', 'd': '主感情、姻缘（卷五岁煞章列「地煞桃花」）'})
    jiesha = JIESHA[day_br]
    sanhe = None
    if day_br in (0, 4, 8):
        sanhe = {'n': '三合水局', 'd': '子辰申三合水，主流动、智谋（卷五干煞章）'}
    elif day_br in (2, 6, 10):
        sanhe = {'n': '三合火局', 'd': '寅午戌三合火，主礼义、光明（卷五干煞章）'}
    elif day_br in (3, 7, 11):
        sanhe = {'n': '三合木局', 'd': '亥卯未三合木，主生长、创造（卷五干煞章）'}
    else:
        sanhe = {'n': '三合金局', 'd': '巳酉丑三合金，主决断、肃杀（卷五干煞章）'}
    ss.append(sanhe)

    # ═══ 旺相休囚死 / 长生十二宫 / 六亲 ═══
    m_elem = ELEM[mz]

    def wx(b):
        be = ELEM[b]
        if be == m_elem:
            return '旺'
        xi = {'木': '火', '火': '土', '土': '金', '金': '水', '水': '木'}
        if be == xi[m_elem]:
            return '相'
        if be == SHENG[m_elem]:
            return '休'
        if be == KE[m_elem]:
            return '死'
        return '囚'

    cs_order = CHANGSHENG_ORDER[GAN[dg]]
    cs_map = {cs_order[i]: CS_NAMES[i] for i in range(12)}

    day_elem = ELEM_S[dg]
    day_is_yang = (dg % 2 == 0)
    liu_qin = {}
    for b in range(12):
        be = ELEM[b]
        same = (b % 2 == 0) == day_is_yang
        if be == day_elem:
            liu_qin[b] = '比肩' if same else '劫财'
        elif SHENG[day_elem] == be:
            liu_qin[b] = '偏印' if same else '正印'
        elif KE[day_elem] == be:
            liu_qin[b] = '偏财' if same else '正财'
        elif SHENG[be] == day_elem:
            liu_qin[b] = '食神' if same else '伤官'
        else:
            liu_qin[b] = '七杀' if same else '正官'

    return {
        'four_pillars': {'year': GAN[yg] + ZHI[yz], 'month': GAN[mg] + ZHI[mz],
                         'day': GAN[dg] + ZHI[dz], 'hour': GAN[hg] + ZHI[hb],
                         'yg': yg, 'yz': yz, 'mg': mg, 'mz': mz, 'dg': dg, 'dz': dz,
                         'hg': hg, 'hz': hb},
        'method': '转盘',
        'solar': solar,
        'yuejiang': ZHI[moon], 'yuejiang_zhi': moon,
        'tianpan': {i: heaven[i] for i in range(12)},
        'lessons': [{'u': l['u'], 'l': l['l'], 'ke': l['ke'], 'name': l['name']} for l in lessons],
        'san_chuan': [chu, zhang, mo],
        'zongmen': zongmen, 'method_note': method_note,
        'gui_ren': {'zhi': gr_br, 'day': is_day, 'shun': shun, 'earth': gr_earth},
        'jiang_pan': {i: generals[i] for i in range(12)},                     # 键=天盘支
        'jiang_pan_earth': {i: generals[heaven[i]] for i in range(12)},       # 键=地盘位
        'kong_wang': [kv1, kv2],
        'idx60': idx60, 'day_lodge': day_lodge, 'day_br': day_br,
        'de_shen': DE_LU[dg], 'lu_shen': LU_BR[dg],
        'yima': yima, 'taohua': taohua, 'jiesha': jiesha,
        'shen_sha': ss, 'ss_facts': facts,
        'liu_qin': {ZHI[b]: liu_qin[b] for b in range(12)},
        'wx': {ZHI[b]: wx(b) for b in range(12)},
        'chang_sheng': {ZHI[b]: cs_map[b] for b in range(12)},
        'day_elem': day_elem, 'yang_day': yang_day,
        'is_fu_yin': is_fu_yin, 'is_fan_yin': is_fan_yin,
    }


def paipan(year, month, day, hour, minute=0, second=0, method='zhuanpan', **kw):
    if method == 'yinpan':
        return paipan_yinpan(year, month, day, hour, minute, second,
                             yongshen=kw.get('yongshen'), ming_zhi=kw.get('ming_zhi'),
                             day_night=kw.get('day_night', 'auto'))
    return paipan_zhuanpan(year, month, day, hour, minute, second,
                           jingdu=kw.get('jingdu'), yue_jiang=kw.get('yue_jiang'))


def _render_text(r):
    lines = []
    fp = r['four_pillars']
    lines.append(f"四柱：{fp['year']}年 {fp['month']}月 {fp['day']}日 {fp['hour']}时")
    if r['method'] == '转盘':
        solar = r.get('solar')
        st = ''
        if solar:
            st = (f"（真太阳时：经度{solar['lng']}° 校正{solar['delta']:+d}分，日移{solar['day_offset']:+d}天）")
        lines.append(f"转盘六壬 · 月将{r['yuejiang']} · 空亡{' '.join(ZHI[k] for k in r['kong_wang'])}{st}")
        g = r['gui_ren']
        lines.append(f"贵人：{ZHI[g['zhi']]}（{'昼' if g['day'] else '夜'}贵，{'顺' if g['shun'] else '逆'}排，临地盘{ZHI[g['earth']]}）")
        for l in r['lessons']:
            lines.append(f"{l['name']}：{ZHI[l['u']]}加{ZHI[l['l']]}（{l['ke'] or '无克'}）")
        sc = r['san_chuan']
        lines.append(f"三传：{ZHI[sc[0]]} {ZHI[sc[1]]} {ZHI[sc[2]]}（{r['zongmen']}）")
        lines.append(f"取用：{r['method_note']}")
        jp = ' '.join(f"{z}:{r['jiang_pan_earth'][i]}" for i, z in enumerate(ZHI))
        lines.append(f"天将（地盘）：{jp}")
        if r['ss_facts']:
            lines.append(f"神煞起例：{'；'.join(r['ss_facts'])}")
        if r['shen_sha']:
            ss_txt = '；'.join("%s（%s）" % (s['n'], s['d']) for s in r['shen_sha'])
            lines.append(f"命中神煞：{ss_txt}")
        lines.append(f"日干{GAN[fp['dg']]}五行{r['day_elem']}，月令{ZHI[fp['mz']]}（{ELEM[fp['mz']]}）：日干为{r['wx'][ZHI[ELEM.index(r['day_elem'])]]}")
        cs_branch = next(b for b, v in r['chang_sheng'].items() if v == '长生')
        lines.append(f"长生：日干长生在{cs_branch}")
        sc6 = f"{ZHI[sc[0]]}={r['liu_qin'][ZHI[sc[0]]]} {ZHI[sc[1]]}={r['liu_qin'][ZHI[sc[1]]]} {ZHI[sc[2]]}={r['liu_qin'][ZHI[sc[2]]]}"
        lines.append(f"三传六亲：{sc6}")
        lines.append(f"德神{ZHI[r['de_shen']]} 禄神{ZHI[r['lu_shen']]} 驿马{ZHI[r['yima']]} 桃花{ZHI[r['taohua']]} 劫杀{ZHI[r['jiesha']]}")
    else:
        lines.append(f"阴盘六壬 · 月将{r['yuejiang']} · 用神{r['yongshen']} · 空亡{' '.join(r['kong_wang'])}")
        lines.append(f"贵人：{r['gui_ren'][0]}（{r['gui_ren'][1]}贵，{r['gui_ren'][2]}排）")
        tp = ' '.join(f"{z}:{r['tianpan'][z]}" for z in ZHI)
        lines.append(f"天盘（地支:天盘神）：{tp}")
        jp = ' '.join(f"{z}:{r['jiang_pan'][z]}" for z in ZHI)
        lines.append(f"神将：{jp}")
        gp = ' '.join(f"{z}:{r['gan_pan'][z]}" for z in ZHI)
        lines.append(f"天干盘：{gp}")
        lines.append(f"干三传：{'/'.join(r['gan_chuan'])}")
        lines.append(f"支三传：{'/'.join(r['zhi_chuan'])}")
        lines.append(f"时运命：时{r['shi_yun_ming']['时']} 运{r['shi_yun_ming']['运']} 命{r['shi_yun_ming']['命']}"
                     + ("（伏吟局）" if r['fu_yin'] else ""))
    return '\n'.join(lines)


if __name__ == '__main__':
    import argparse, json, sys
    ap = argparse.ArgumentParser(description='大六壬排盘（转盘/阴盘 双模式）')
    ap.add_argument('pos', nargs='*', type=int, help='位置参数：年 月 日 时 [分] [秒]')
    ap.add_argument('--year', type=int); ap.add_argument('--month', type=int)
    ap.add_argument('--day', type=int); ap.add_argument('--hour', type=int)
    ap.add_argument('--minute', type=int, default=0); ap.add_argument('--second', type=int, default=0)
    ap.add_argument('--method', choices=['zhuanpan', 'yinpan'], default='zhuanpan')
    ap.add_argument('--yongshen', help='用神干支（阴盘，默认日柱）')
    ap.add_argument('--ming', help='属相支（阴盘时运命的命）')
    ap.add_argument('--jingdu', type=float, help='东经度数（转盘真太阳时校正）')
    ap.add_argument('--city', help='城市名（查内置经度表，如 北京/乌鲁木齐）')
    ap.add_argument('--yuejiang', help='手动指定月将支（转盘测试用，如 戌）')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    if a.pos:
        if len(a.pos) < 4:
            sys.exit('位置参数至少需要 年 月 日 时 四个')
        year, month, day, hour = a.pos[:4]
        minute = a.pos[4] if len(a.pos) > 4 else 0
        second = a.pos[5] if len(a.pos) > 5 else 0
    else:
        if not all([a.year, a.month, a.day, a.hour is not None]):
            sys.exit('请提供 --year --month --day --hour（或位置参数）')
        year, month, day, hour, minute, second = a.year, a.month, a.day, a.hour, a.minute, a.second
    if a.city and a.jingdu is None:
        if a.city not in CITIES:
            sys.exit('未知城市：%s（可用：%s）' % (a.city, '/'.join(CITIES)))
        a.jingdu = CITIES[a.city]
    r = paipan(year, month, day, hour, minute, second, a.method,
               yongshen=a.yongshen, ming_zhi=ZHI.index(a.ming) if a.ming else None,
               jingdu=a.jingdu,
               yue_jiang=ZHI.index(a.yuejiang) if a.yuejiang else None)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(_render_text(r))
