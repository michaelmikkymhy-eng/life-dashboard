# -*- coding: utf-8 -*-
"""奇门遁甲 转盘+时家 自研排盘引擎（历法层用 sxtwl，排盘算法纯自研）

验证基准：qimen-rs（时家拆补转盘、中五寄坤、天禽随芮）
约定：
  - 阴阳遁：冬至起阳遁、夏至起阴遁
  - 定局：默认拆补法（节气交接时刻为界，张志春《易学传真》明确提倡此口径）；
    method='zhirun' 用置闰法（超神接气，古籍传统口径），芒种/大雪超神>9 天置闰
  - 换日：默认 23:00 子初换日（zi_start）
  - 中五寄坤二，天禽随天芮

版本: 1.0.0（updated 2026-12-06）
变更: 初始归档；脚本自身版本与引用的上游基准版本（排盘库版本、回测断言数等）分开记录，不得混写。
"""
import sxtwl
import math

# ---------- 常量 ----------
GAN = '甲乙丙丁戊己庚辛壬癸'
ZHI = '子丑寅卯辰巳午未申酉戌亥'

# 洛书九宫固定符号（宫 1~9）
STAR_PALACE = {1: '天蓬', 2: '天芮', 3: '天冲', 4: '天辅', 5: '天禽',
               6: '天心', 7: '天柱', 8: '天任', 9: '天英'}
DOOR_PALACE = {1: '休', 2: '死', 3: '伤', 4: '杜', 6: '开', 7: '惊', 8: '生', 9: '景'}

# 空间顺时针宫序（阳遁天盘顺转用），8 宫不含中五
SHUN = [1, 8, 3, 4, 9, 2, 7, 6]
# 空间逆时针（阴遁）
NI = [1, 6, 7, 2, 9, 4, 3, 8]

# 九星 / 八门 在空间序（SHUN）上对应宫的排列顺序（中五除外）
STAR_ORDER = ['天蓬', '天任', '天冲', '天辅', '天英', '天芮', '天柱', '天心']  # 对应 SHUN
DOOR_ORDER = ['休', '生', '伤', '杜', '景', '死', '惊', '开']                     # 对应 SHUN

# 八神顺序
SHEN_ORDER = ['值符', '腾蛇', '太阴', '六合', '白虎', '玄武', '九地', '九天']
# 阴盘奇门阴遁八神顺序（王凤麟阴盘体系，与阳遁不同）
SHEN_ORDER_YINPAN_YIN = ['值符', '九天', '九地', '玄武', '白虎', '六合', '太阴', '腾蛇']

# 阴盘六壬组件：月将表（王凤麟阴盘程序 QiMen08 的 yuejiang 表）
# 索引 = 程序节气序（0小寒 1大寒 2立春 … 23冬至），值 = 地支序（子0…亥11）
YUEJIANG = [10, 11, 11, 0, 0, 1, 1, 2, 2, 3, 3, 4,
            4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10]

# 三奇六仪（地盘布盘顺序）
QY = ['戊', '己', '庚', '辛', '壬', '癸', '丁', '丙', '乙']

# 六甲遁干：旬首地支 -> 遁干
XUN_DUN = {0: '戊', 10: '己', 8: '庚', 6: '辛', 4: '壬', 2: '癸'}  # 子戌申午辰寅

# 节气局数表：jqIndex -> (阴阳遁[1阳0阴], 上元局, 中元局, 下元局)
# jqIndex: 0冬至 1小寒 2大寒 3立春 4雨水 5惊蛰 6春分 7清明 8谷雨 9立夏 10小满 11芒种
#          12夏至 13小暑 14大暑 15立秋 16处暑 17白露 18秋分 19寒露 20霜降 21立冬 22小雪 23大雪
JIEQI_JU = {
    0:  (1, 1, 7, 4),  1:  (1, 2, 8, 5),  2:  (1, 3, 9, 6),  3:  (1, 8, 5, 2),
    4:  (1, 9, 6, 3),  5:  (1, 1, 7, 4),  6:  (1, 3, 9, 6),  7:  (1, 4, 1, 7),
    8:  (1, 5, 2, 8),  9:  (1, 4, 1, 7),  10: (1, 5, 2, 8),  11: (1, 6, 3, 9),
    12: (0, 9, 3, 6),  13: (0, 8, 2, 5),  14: (0, 7, 1, 4),  15: (0, 2, 5, 8),
    16: (0, 1, 4, 7),  17: (0, 9, 3, 6),  18: (0, 7, 1, 4),  19: (0, 6, 9, 3),
    20: (0, 5, 8, 2),  21: (0, 6, 9, 3),  22: (0, 5, 8, 2),  23: (0, 4, 7, 1),
}

JQ_NAME = ['冬至', '小寒', '大寒', '立春', '雨水', '惊蛰', '春分', '清明',
           '谷雨', '立夏', '小满', '芒种', '夏至', '小暑', '大暑', '立秋',
           '处暑', '白露', '秋分', '寒露', '霜降', '立冬', '小雪', '大雪']

# 十二"节" jqIndex -> 月支地支索引（立春寅…小寒丑）
JIE_TO_ZHI = {3: 2, 5: 3, 7: 4, 9: 5, 11: 6, 13: 7, 15: 8, 17: 9, 19: 10, 21: 11, 23: 0, 1: 1}


# ---------- 历法层 ----------
def _gz(o):
    return o.tg, o.dz  # 天干0-9, 地支0-11


def lunar_ymd(year, month, day, hour=0, minute=0, day_boundary='zi_start'):
    """农历月/日（sxtwl）。day_boundary='zi_start' 时 23 点后按次日算农历
    （与刻家程序 QiMen08 的 23 点换日口径一致）"""
    import datetime
    d = datetime.date(year, month, day)
    if day_boundary == 'zi_start' and hour >= 23:
        d += datetime.timedelta(days=1)
    sd = sxtwl.fromSolar(d.year, d.month, d.day)
    return sd.getLunarMonth(), sd.getLunarDay()


def ke_gz(hour, minute, hour_gan):
    """刻干支（五鼠遁于刻）：一时辰 120 分钟分 12 刻，每刻 10 分钟。
    奇数小时（上时）刻序 0-5，偶数小时（下时）刻序 6-11。
    返回 (刻干序, 刻支序, 刻序0-11)。"""
    ke = minute // 10 + (6 if hour % 2 == 0 else 0)
    dun = hour_gan if hour_gan <= 4 else hour_gan - 5   # 五鼠遁序（甲己0 乙庚1 …）
    idx = dun * 12 + ke
    return idx % 10, idx % 12, ke


def four_pillars(year, month, day, hour, minute=0, second=0, day_boundary='zi_start'):
    """四柱：年柱按立春、月柱按十二"节"精确交接时刻切换（物理时刻），日/时柱 23 点换日"""
    import datetime
    cur_phys = (year, month, day, hour, minute, second)   # 物理时刻，不换日
    jq = _jieqi_list(year)

    # 年柱：当年立春交接时刻为界
    lichun_ts = None
    for ts, idx in jq:
        if idx == 3 and ts[0] == year:
            lichun_ts = ts
            break
    solar_year = year if (lichun_ts is not None and cur_phys >= lichun_ts) else year - 1
    year_idx = (solar_year - 4) % 60
    yg, yz = year_idx % 10, year_idx % 12

    # 月柱：十二节交接时刻为界
    cur_jie = 3
    for ts, idx in jq:
        if idx in JIE_TO_ZHI and ts <= cur_phys:
            cur_jie = idx
    yue_zhi = JIE_TO_ZHI[cur_jie]
    yue_gan = (2 + (yg % 5) * 2 + (yue_zhi - 2) % 12) % 10

    # 日柱、时柱：23 点换日
    use_day = datetime.date(year, month, day)
    if day_boundary == 'zi_start' and hour >= 23:
        use_day += datetime.timedelta(days=1)
    d = sxtwl.fromSolar(use_day.year, use_day.month, use_day.day)
    dg, dz = _gz(d.getDayGZ())
    hour_zhi = (hour + 1) // 2 % 12
    hour_gan = ((dg % 5) * 2 + hour_zhi) % 10
    return (yg, yz), (yue_gan, yue_zhi), (dg, dz), (hour_gan, hour_zhi)


# ---------- 建除十二星（张志春《奇门与择吉》：择吉黄黑道参照因素） ----------
JIANCHU_NAMES = ['建', '除', '满', '平', '定', '执', '破', '危', '成', '收', '开', '闭']
JIANCHU_DAO = {1, 4, 5, 7, 8, 10}   # 除、危、定、执、成、开 = 黄道；建满平收闭破 = 黑道
JIANCHU_YI = {
    '建': '宜出行', '除': '宜疗病', '满': '宜修仓', '平': '诸事平常',
    '定': '宜冠带', '执': '宜捕捉', '破': '宜拆除疗病，忌喜庆', '危': '宜安床',
    '成': '宜开张成事', '收': '宜嫁娶收纳', '开': '宜开张动工', '闭': '宜安葬',
}


def _jie_month_zhi_by_date(year, month, day):
    """建除用月建支：以交节「日期」整天为界（张志春《奇门与择吉》口径：
    交节日整天算新月建——2004-05-05 立夏日整天按巳月，5 月 5 日甲申为平日）。"""
    import datetime
    cur = datetime.date(year, month, day)
    zhi = JIE_TO_ZHI[3]   # 默认立春后寅月
    for ts, idx in _jieqi_list(year):
        if idx in JIE_TO_ZHI and datetime.date(ts[0], ts[1], ts[2]) <= cur:
            zhi = JIE_TO_ZHI[idx]
    return zhi


def jianchu(year, month, day, fp):
    """建除十二星：月建支（交节日整天为界）与日支推黄黑道日。
    歌诀：建满平收黑，除危定执黄，成开皆可用，闭破不吉祥。
    返回 (星名, 道名)。fp 为 four_pillars 返回的干支字符串 dict（取日支）。"""
    if not fp:
        return None, None
    mz = _jie_month_zhi_by_date(year, month, day)
    dz = ZHI.index(fp['day'][1])
    name = JIANCHU_NAMES[(dz - mz) % 12]
    return name, '黄道' if (dz - mz) % 12 in JIANCHU_DAO else '黑道'


def _jieqi_list(year):
    """返回 [(timestamp_tuple, jqIndex)] 排序，覆盖 year-1~year+1 三年节气。

    sxtwl.getJieQiByYear 以立春为界返回（首尾各含一个立春），相邻两年有重复条目，需去重。
    """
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


def _cur_jieqi(year, month, day, hour, minute, second):
    """当前时刻所在的节气 jqIndex（节气交接时刻为界，即拆补边界）"""
    cur = (year, month, day, hour, minute, second)
    lst = _jieqi_list(year)
    jq = lst[0][1]
    for ts, idx in lst:
        if ts <= cur:
            jq = idx
        else:
            break
    return jq


def _yuan(dg_idx):
    """日柱干支定上中下元：子午卯酉=上 寅申巳亥=中 辰戌丑未=下"""
    tg, dz = dg_idx
    # 符头：甲己为符头干，向前归到本旬甲(前半旬)或己(后半旬)
    if tg < 5:  # 甲~戊，符头是本旬甲
        head_dz = (dz - tg) % 12
    else:       # 己~癸，符头是本旬己
        head_dz = (dz - (tg - 5)) % 12
    if head_dz in (0, 6, 3, 9):       # 子午卯酉
        return '上'
    elif head_dz in (2, 8, 5, 11):    # 寅申巳亥
        return '中'
    else:                             # 辰戌丑未
        return '下'


# ---------- 置闰法（超神接气）定局 ----------
_SHANGYUAN_FU = ('甲子', '己卯', '甲午', '己酉')  # 上元符头（子午卯酉），每 15 天一个


def _fu_nearest(date, direction=-1):
    """找 date 之前(direction=-1, 含当天)或之后(direction=1)最近的上元符头日"""
    import datetime
    for i in range(15):
        dd = date + datetime.timedelta(days=direction * i)
        g = sxtwl.fromSolar(dd.year, dd.month, dd.day)
        tg, tz = _gz(g.getDayGZ())
        if GAN[tg] + ZHI[tz] in _SHANGYUAN_FU:
            return dd
    raise ValueError('15 天内未找到上元符头')


def _zhirun_fu_map(year):
    """置闰历：从 year-1 冬至起连续为上元符头分配节气。

    规则：每节气 15 天（3 个符头），连续排；芒种/大雪若超神>9 天则置闰（该节气 30 天）。
    返回 [(jqIndex, 上元符头date, 是否置闰)]，覆盖 year-1 冬至至 year+1 冬至。
    """
    import datetime
    jqs = _jieqi_list(year)
    start = None
    for i, (ts, idx) in enumerate(jqs):
        if idx == 0 and ts[0] == year - 1:
            start = i
            break
    if start is None:
        raise ValueError('未找到 %d 年冬至' % (year - 1))
    dz_ts = jqs[start][0]
    dz_date = datetime.date(dz_ts[0], dz_ts[1], dz_ts[2])
    # 锚定冬至上元符头：交节前最近；若超神>9（前一年大雪已置闰）则冬至接气，用交节后最近
    fu = _fu_nearest(dz_date, -1)
    if (dz_date - fu).days > 9:
        fu = _fu_nearest(dz_date, 1)
    rows = []
    for ts, idx in jqs[start:start + 26]:
        jq_date = datetime.date(ts[0], ts[1], ts[2])
        chaoshen = (jq_date - fu).days
        zhilun = (idx in (11, 23)) and chaoshen > 9  # 芒种(阳遁)/大雪(阴遁)超神>9 置闰
        rows.append((idx, fu, zhilun))
        fu += datetime.timedelta(days=30 if zhilun else 15)
    return rows


def _zhirun_dingju(dg, dz, year, month, day, hour, day_boundary='zi_start'):
    """置闰法定局：返回 (dun, ju, yuan, jqIndex)。dg/dz 为换日后的日柱索引。"""
    import datetime
    use_day = datetime.date(year, month, day)
    if day_boundary == 'zi_start' and hour >= 23:
        use_day += datetime.timedelta(days=1)
    # 符头日、元
    if dg < 5:
        head_dz = (dz - dg) % 12
    else:
        head_dz = (dz - (dg - 5)) % 12
    back = (dz - head_dz) % 12
    fu_date = use_day - datetime.timedelta(days=back)
    yuan = '上' if head_dz in (0, 6, 3, 9) else ('中' if head_dz in (2, 8, 5, 11) else '下')
    # 符头日落在哪个节气（置闰历）
    for y in (year, year - 1):
        jq_idx = None
        for idx, fu, zhilun in _zhirun_fu_map(y):
            span = 30 if zhilun else 15
            if fu <= fu_date < fu + datetime.timedelta(days=span):
                jq_idx = idx
                break
        if jq_idx is not None:
            break
    if jq_idx is None:
        raise ValueError('置闰历未覆盖 %s' % fu_date)
    dun, shang, zhong, xia = JIEQI_JU[jq_idx]
    ju = {'上': shang, '中': zhong, '下': xia}[yuan]
    return dun, ju, yuan, jq_idx


# ---------- 排盘层 ----------
def _earth_stems(dun, ju):
    """地盘三奇六仪：阳遁洛书递增、阴遁递减，戊起局数宫"""
    earth = {}
    for i, gan in enumerate(QY):
        if dun == 1:  # 阳
            gong = ((ju - 1) + i) % 9 + 1
        else:         # 阴
            gong = ((ju - 1) - i) % 9 + 1
        earth[gong] = gan
    return earth


def _fu_gong(earth, dun_gan):
    """旬首遁干所在地盘宫"""
    for gong, gan in earth.items():
        if gan == dun_gan:
            return gong
    raise ValueError('遁干不在地盘')


def paipan(year, month, day, hour, minute=0, second=0, day_boundary='zi_start',
           method='chaibu', ji5='kun2'):
    """method：'chaibu' 拆补时家（默认）| 'zhirun' 置闰时家 | 'yinpan' 阴盘时家 |
    'kejia' 阴盘刻家（一时辰12刻、每刻10分钟，刻干支参与定局/旬首/空亡/马星/值符值使）。
    ji5：中五寄宫规则。'kun2'=一律寄坤二（默认）；'shenbian'=终身局变神（阳遁寄艮八）。
    阴盘/刻家体系（王凤麟）中五固定寄坤二、天禽随天芮。
    """
    is_yinpan = method in ('yinpan', 'kejia')
    (yg, yz), (mg, mz), (dg, dz), (hg, hz) = four_pillars(year, month, day, hour, minute, second, day_boundary)

    # 刻干支（五鼠遁于刻）：刻家体系替代时干支参与旬首/空亡/马星/值符值使
    if method == 'kejia':
        kg, kz, ke_idx = ke_gz(hour, minute, hg)
        ke_str = f"{GAN[kg]}{ZHI[kz]}"
    else:
        kg, kz, ke_idx, ke_str = hg, hz, None, None

    # 1. 定局
    if method == 'chaibu':
        jq = _cur_jieqi(year, month, day, hour, minute, second)
        dun, shang, zhong, xia = JIEQI_JU[jq]
        yuan = _yuan((dg, dz))
        ju = {'上': shang, '中': zhong, '下': xia}[yuan]
        yuejiang = None
    elif method == 'zhirun':
        dun, ju, yuan, jq = _zhirun_dingju(dg, dz, year, month, day, hour, day_boundary)
        yuejiang = None
    elif is_yinpan:
        # 阴盘定局：年支序+农历月+农历日+时支序 之和 %9 余0取9（刻家再加刻支序）
        lM, lD = lunar_ymd(year, month, day, hour, minute, day_boundary)
        jq = _cur_jieqi(year, month, day, hour, minute, second)
        dun = JIEQI_JU[jq][0]
        s = (yz + 1) + lM + lD + (hz + 1)
        if method == 'kejia':
            s += kz + 1
        ju = s % 9 or 9
        yuan = ''
        # 六壬组件：月将（程序节气序：0小寒…23冬至）
        yuejiang = YUEJIANG[(jq - 1) % 24]
    else:
        raise ValueError("method 只支持 'chaibu'/'zhirun'/'yinpan'/'kejia'")

    # 2. 地盘
    earth = _earth_stems(dun, ju)

    # 3. 旬首遁干、值符值使（阴盘/刻家固定寄坤二；刻家按刻干支定旬首）
    ji = 2 if is_yinpan else (8 if (ji5 == 'shenbian' and dun == 1) else 2)
    xun_dz = (kz - kg) % 12 if method == 'kejia' else (hz - hg) % 12
    dun_gan = XUN_DUN[xun_dz]        # 遁干
    fu_gong_raw = _fu_gong(earth, dun_gan)
    fu_star_raw = STAR_PALACE[fu_gong_raw]
    fu_door_raw = DOOR_PALACE.get(fu_gong_raw)
    if fu_gong_raw == 5:             # 中五：天禽随天任用生门（寄艮八）或随天芮用死门（寄坤二）
        fu_star, fu_door, fu_gong = '天禽', ('生' if ji == 8 else '死'), ji
    else:
        fu_star, fu_door, fu_gong = fu_star_raw, fu_door_raw, fu_gong_raw

    # 4. 时干宫（甲还原遁干，中五寄宫；刻家用刻干）
    shigan = GAN[kg if method == 'kejia' else hg]
    if shigan == '甲':
        shigan = dun_gan
    shigan_gong_raw = _fu_gong(earth, shigan)
    shigan_gong = ji if shigan_gong_raw == 5 else shigan_gong_raw

    order = SHUN if dun == 1 else NI   # 空间序（天盘转动用）
    shigan_pos = order.index(shigan_gong)
    fu_pos = order.index(fu_gong)
    offset = shigan_pos - fu_pos

    # 5. 天盘九星（整体旋转，宫映射）
    star = {}
    for pos, gong in enumerate(order):
        src_pos = (pos - offset) % 8
        star[gong] = STAR_PALACE[order[src_pos]]

    # 6. 天盘干（九干转盘，中五干寄寄宫随宫）
    heaven = {}
    center_stem = earth[5]
    for pos, gong in enumerate(order):
        src_pos = (pos - offset) % 8
        heaven[gong] = earth[order[src_pos]]
    ji_target = order[(order.index(ji) + offset) % 8]
    heaven[ji_target] = heaven.get(ji_target, '') + center_stem

    # 7. 八门：值使门数步用洛书序（刻家用刻干序），整体旋转用空间序（宫映射）
    luoshu = [1, 2, 3, 4, 5, 6, 7, 8, 9] if dun == 1 else [1, 9, 8, 7, 6, 5, 4, 3, 2]
    step_gan = kg if method == 'kejia' else hg
    target = luoshu[(luoshu.index(fu_gong_raw) + step_gan) % 9]
    target = ji if target == 5 else target
    door_offset = order.index(target) - order.index(fu_gong)
    door = {}
    for pos, gong in enumerate(order):
        src_pos = (pos - door_offset) % 8
        door[gong] = DOOR_PALACE[order[src_pos]]

    # 8. 八神（值符落时干宫；阴盘体系阴阳遁均按 SHUN 空间序转，
    #    阴盘阴遁用专用八神序，其余情况用 SHEN_ORDER）
    deity = {}
    if is_yinpan:
        shen_seq = SHEN_ORDER if dun == 1 else SHEN_ORDER_YINPAN_YIN
        base = SHUN.index(shigan_gong)
        for j, shen in enumerate(shen_seq):
            deity[SHUN[(base + j) % 8]] = shen
    else:
        for j, shen in enumerate(SHEN_ORDER):
            pos = (shigan_pos + j) % 8
            deity[order[pos]] = shen

    # 9. 暗干（阴盘特有：地盘干按「时干宫-值使落宫」偏移再转，中五干预并入寄宫）
    angan = None
    if is_yinpan:
        earth2 = dict(earth)
        earth2[ji] = (earth2.get(ji) or '') + (earth2.pop(5, None) or '')
        an_offset = (SHUN.index(shigan_gong) - SHUN.index(target)) % 8
        angan = {}
        for pos, gong in enumerate(SHUN):
            angan[gong] = earth2[SHUN[(pos + an_offset) % 8]]
        # 暗干伏吟修正：宫1 天地暗三盘同干时按程序规则重排（QiMen08 特例分支）
        if angan.get(1) == heaven.get(1) and angan.get(1) == earth2.get(1):
            base_gan = angan[2]
            idx38 = 10
            for i, q in enumerate(QY, 1):
                if base_gan == q:
                    idx38 = i
                    break
            d25 = (idx38 - 4) if dun == 1 else (idx38 + 4)
            angan = {}
            for gong in range(1, 10):
                n28 = (d25 + gong - 1) if dun == 1 else (d25 - gong + 1)
                n28 = n28 % 9 or 9
                angan[gong] = QY[n28 - 1]

    # 组装九宫盘
    palaces = []
    for gong in range(1, 10):
        palaces.append({
            'number': gong,
            'earth_stem': earth.get(gong),
            'heaven_stem': heaven.get(gong),
            'an_stem': (angan or {}).get(gong),
            'star': star.get(gong),
            'door': door.get(gong),
            'deity': deity.get(gong),
        })

    r = {
        'four_pillars': {'year': GAN[yg] + ZHI[yz], 'month': GAN[mg] + ZHI[mz],
                         'day': GAN[dg] + ZHI[dz], 'hour': GAN[hg] + ZHI[hz]},
        'dun': '阳' if dun == 1 else '阴',
        'ju': ju,
        'yuan': yuan,
        'jieqi': JQ_NAME[jq],
        'method': {'chaibu': '拆补', 'zhirun': '置闰', 'yinpan': '阴盘', 'kejia': '刻家'}[method],
        'xun_dun': dun_gan,
        'ji5_gong': ji,
        'fu_star': fu_star, 'fu_door': fu_door, 'fu_gong': fu_gong,
        'fu_gong_actual': shigan_gong, 'fu_door_actual_gong': target,
        'palaces': palaces,
    }
    if is_yinpan:
        r['angan'] = angan
        r['lunar'] = f"{lM}月{lD}日"
        r['yuejiang'] = yuejiang
        r['tianmen'] = [(yuejiang + i - (kz % 12 if method == 'kejia' else hz)) % 12
                        for i in range(12)]
    if method == 'kejia':
        r['four_pillars']['ke'] = ke_str
        r['ke'] = {'gz': ke_str, 'xu': ke_idx, 'zhi': ZHI[kz]}
    return r


def _render_text(r):
    """人类可读的九宫盘文本"""
    lines = []
    lines.append(f"四柱：{r['four_pillars']['year']}年 {r['four_pillars']['month']}月 "
                 f"{r['four_pillars']['day']}日 {r['four_pillars']['hour']}时"
                 + (f" 刻{r['four_pillars']['ke']}" if 'ke' in r['four_pillars'] else ""))
    if r['method'] in ('阴盘', '刻家'):
        lines.append(f"定局：{r['dun']}遁 {r['ju']}局（{r['method']}法，{r['jieqi']}）")
    else:
        lines.append(f"定局：{r['dun']}遁 {r['ju']}局（{r['yuan']}元，{r['jieqi']}，{r['method']}法）")
    lines.append(f"值符 {r['fu_star']} 落{r['fu_gong_actual']}宫（本宫{r['fu_gong']}） · "
                 f"值使 {r['fu_door']} 落{r['fu_door_actual_gong']}宫")
    lines.append("-" * 40)
    for p in r['palaces']:
        an = f" 暗={p['an_stem']}" if p.get('an_stem') else ""
        lines.append(f"宫{p['number']} 地={p['earth_stem']} 天={p['heaven_stem']}{an} "
                     f"星={p['star']} 门={p['door']} 神={p['deity']}")
    return '\n'.join(lines)


# ---------- 断法层：定式常量 ----------
_WX_SHENG = {'木': '火', '火': '土', '土': '金', '金': '水', '水': '木'}  # 生
_WX_KE = {'木': '土', '土': '水', '水': '火', '火': '金', '金': '木'}     # 克

GONG_WX = {1: '水', 2: '土', 3: '木', 4: '木', 5: '土', 6: '金', 7: '金', 8: '土', 9: '火'}
DOOR_WX = {'休': '水', '生': '土', '伤': '木', '杜': '木', '景': '火', '死': '土', '惊': '金', '开': '金'}
STAR_WX = {'天蓬': '水', '天芮': '土', '天冲': '木', '天辅': '木', '天禽': '土',
           '天心': '金', '天柱': '金', '天任': '土', '天英': '火'}
ZHI_WX = {'子': '水', '丑': '土', '寅': '木', '卯': '木', '辰': '土', '巳': '火',
          '午': '火', '未': '土', '申': '金', '酉': '金', '戌': '土', '亥': '水'}
ZHI_GONG = {'子': 1, '丑': 8, '寅': 8, '卯': 3, '辰': 4, '巳': 4, '午': 9, '未': 2, '申': 2, '酉': 7, '戌': 6, '亥': 6}
OPPOSITE = {1: 9, 9: 1, 2: 8, 8: 2, 3: 7, 7: 3, 4: 6, 6: 4, 5: 5}

# 天盘干入墓宫（三奇六仪入墓，按天干阴阳十二长生之墓）
GAN_MU = {'乙': 6, '丙': 6, '丁': 8, '戊': 6, '己': 8, '庚': 8, '辛': 4, '壬': 4, '癸': 2}
# 天干十二长生起始（长生地支索引；阳干顺行、阴干逆行，土随火：戊同丙、己同丁）
GAN_CHANGSHENG = {'甲': 11, '乙': 6, '丙': 2, '丁': 9, '戊': 2, '己': 9, '庚': 5, '辛': 0, '壬': 8, '癸': 3}
# 宫支本气（四正宫取本支，四维宫取长生位支寅申巳亥：巽巳/坤申/乾亥/艮寅）
# 用于天干落宫十二长生（张志春：丁落7宫为长生、乙落4宫为沐浴）
GONG_ZHI = {1: '子', 2: '申', 3: '卯', 4: '巳', 6: '亥', 7: '酉', 8: '寅', 9: '午'}
# 六仪击刑（天盘六仪落宫，宫支与旬首地支相刑）
JI_XING = {'戊': 3, '己': 2, '庚': 8, '辛': 9, '壬': 4, '癸': 4}

# 十干克应（天盘干 + 地盘干 -> 断语），81 条
GAN_KE_YING = {
    '乙乙': '日奇伏吟，不宜见上层领导贵人，求名求利及进取不利',
    '乙丙': '奇仪顺遂，吉星迁官进职，遇凶星夫妻离别',
    '乙丁': '奇仪相佐，文书吉，百事可为',
    '乙戊': '阴害阳门，利阴不利阳；门吉尚可谋为，门凶门迫破财伤人',
    '乙己': '日奇入墓，被土埋没；门凶事必凶，门吉有救，得开门为地遁',
    '乙庚': '日奇被刑，争讼财产，夫妻怀私',
    '乙辛': '青龙逃走，奴仆拐带，六畜皆伤，主凶',
    '乙壬': '日奇入地，尊卑悖乱，官灾是非',
    '乙癸': '日奇入地网，宜退不宜进，躲灾避难为吉',
    '丙乙': '日月并行，公私皆吉',
    '丙丙': '月奇悖师，文书逼迫，破耗遗失',
    '丙丁': '星奇朱雀，贵人文书吉利，常人平静安乐；逢三吉门为天遁',
    '丙戊': '飞鸟跌穴，谋为百事吉',
    '丙己': '火悖入刑，囚人刑杖，文书不行；逢吉门得吉，逢凶门得凶',
    '丙庚': '荧入太白，门户破败，盗贼耗失',
    '丙辛': '月奇相合，谋事能成，测病不凶',
    '丙壬': '火入天网，为客不利，是非颇多',
    '丙癸': '月奇地网，凡事暗昧，阴人小人害事，招来灾祸',
    '丁乙': '玉女生奇，人遁吉格，贵人加官进禄，常人婚姻财喜',
    '丁丙': '星随月转，贵人越级高升，常人乐极生悲',
    '丁丁': '星奇伏吟，文书证件即至，喜事从心，万事如意',
    '丁戊': '青龙转光，官人升迁，常人威昌',
    '丁己': '火入勾陈，奸私仇怨，事因女人',
    '丁庚': '星奇受阻，文书阻隔消息不通；行人必归',
    '丁辛': '朱雀入狱，罪人释囚，官人失位',
    '丁壬': '奇仪相合，凡事有成，贵人相助，讼狱公平',
    '丁癸': '朱雀投江，文书口舌俱消，音信沉溺',
    '戊乙': '青龙合会，吉事更吉，凶事更凶',
    '戊丙': '青龙返首，动作大吉；若逢迫墓击刑，吉事成凶',
    '戊丁': '青龙耀明，谒贵求名吉利；值墓迫招是非',
    '戊戊': '伏吟，凡事闭塞阻滞，静守为吉',
    '戊己': '贵人入狱，公私皆不利',
    '戊庚': '值符飞宫，吉事不吉，凶事更凶',
    '戊辛': '青龙折足，吉门生助尚可谋为，逢凶门招灾失财足疾',
    '戊壬': '青龙入天牢，凡阴阳事皆不利',
    '戊癸': '青龙华盖，逢吉门吉格诸事有成，逢凶门事多乖戾',
    '己乙': '地户逢星，宜遁迹隐形，宜退不宜进',
    '己丙': '火悖地户，阳人冤冤相害，阴人淫污',
    '己丁': '朱雀入墓，文书词讼，先曲后直',
    '己戊': '犬遇青龙，门吉谋望遂意，门凶枉费心机',
    '己己': '地户逢鬼，病者必死，百事不遂',
    '己庚': '刑格返名，词讼先动不利后动利',
    '己辛': '游魂入墓，大人鬼魅，小人遭殃',
    '己壬': '地网高张，狡童佚女，奸情伤杀',
    '己癸': '地刑玄武，男女疾病垂危，词讼囚狱',
    '庚乙': '太白逢星，退吉进凶，谋为不利',
    '庚丙': '太白入荧，占贼必来，为客进利，为主破财',
    '庚丁': '亭亭之格，因私匿起官司，门吉有救，门凶事凶',
    '庚戊': '值符伏宫，谋为百事皆凶',
    '庚己': '刑格，官司被重刑',
    '庚庚': '太白同宫，官灾横祸，兄弟雷攻',
    '庚辛': '白虎干格，远行不利，诸事有灾殃',
    '庚壬': '小格，远走迷失道路，男女音信皆阻',
    '庚癸': '大格，行人不至，官讼不息，生产母子俱伤',
    '辛乙': '白虎猖狂，人亡家败，远行多殃，车船多伤',
    '辛丙': '干合悖师，占雨无占晴旱，占事必因财致讼',
    '辛丁': '狱神得奇，经商获倍利，囚人逢赦',
    '辛戊': '困龙被伤，官司破败屈抑，守分吉妄动祸',
    '辛己': '入狱自刑，奴仆背主，讼难伸',
    '辛庚': '天狱自刑，主客相残，刀刃相接；逊让退步稍可，强进血溅衣衫',
    '辛辛': '伏吟天庭，公废私就，讼狱自罹罪名',
    '辛壬': '凶蛇入狱，两男争女，讼狱不息，先动失理',
    '辛癸': '天牢华盖，日月失明，误入天网，动止乖张',
    '壬乙': '小蛇得势，女子温柔，男子嗟呀，占孕生子',
    '壬丙': '水蛇入火，官灾刑禁，络绎不绝',
    '壬丁': '干合蛇刑，文书牵连，男吉女凶',
    '壬戊': '小蛇化龙，男人发达，产婴顺遂',
    '壬己': '反吟蛇刑，大祸将至，顺手可吉，词讼理屈',
    '壬庚': '太白擒蛇，刑狱公平，立剖邪正',
    '壬辛': '腾蛇相缠，外人缠绕，内事索索，动荡不安',
    '壬壬': '天狱自刑，外人缠绕，内事索索，吉门吉星庶免蹉跎',
    '壬癸': '幼女奸淫，家有丑声，门吉星凶反祸相仍',
    '癸乙': '华盖逢星，贵人禄位，常人平安',
    '癸丙': '华盖悖格，贵贱逢之皆不利',
    '癸丁': '腾蛇夭矫，文书官司，火焚莫逃',
    '癸戊': '天乙会合，财喜婚姻，吉人助合；门凶迫制官非',
    '癸己': '华盖地户，音信皆阻，躲灾避难为吉',
    '癸庚': '太白入网，凡事无成，吉事成空；以暴争讼，自罹罪责',
    '癸辛': '网盖天牢，占病占讼，死罪莫逃',
    '癸壬': '复见腾蛇，嫁娶重婚，后嫁无子，不保年华',
    '癸癸': '天网四张，行人失伴，病讼皆伤',
}

# 吉凶格局：天盘干+地盘干 -> (格局名, 吉凶, 断语)
PATTERNS = {
    '戊丙': ('青龙返首', '吉', '百事大吉，求谋顺利，贵人得助'),
    '丙戊': ('飞鸟跌穴', '吉', '百事大吉，谋为顺遂'),
    '乙辛': ('青龙逃走', '凶', '主逃窜失脱，奴仆拐带，六畜损伤'),
    '辛乙': ('白虎猖狂', '凶', '主血光凶灾，人亡家败，远行有殃'),
    '丁癸': ('朱雀投江', '凶', '主口舌是非，文书失落，音信沉溺'),
    '癸丁': ('腾蛇夭矫', '凶', '主惊恐怪异，官司文书，火焚之灾'),
    '丙庚': ('荧入太白', '凶', '主门户破败，盗贼耗失，破财'),
    '庚丙': ('太白入荧', '凶', '主贼盗来侵，为主破财，为客得利'),
    '庚戊': ('值符伏宫', '凶', '百事不利，谋为皆阻'),
    '戊庚': ('值符飞宫', '凶', '吉事成凶，凶事更凶'),
    '庚己': ('刑格', '凶', '主刑狱官司，重刑加身'),
    '庚壬': ('小格', '凶', '远走迷失，音信难通'),
    '庚癸': ('大格', '凶', '行人不至，官讼不息，生产母子俱伤'),
    '癸癸': ('天网四张', '凶', '行人失伴，病讼皆伤，动止乖张'),
}

# 术语别名对照：张志春两书对同一克应/格局命名不一，引擎以《开悟之门》（后期成熟体系）主名为准，
# 此处固化《神奇之门》别名与出处，供口径统一
GAN_KE_ALIAS = {
    '庚戊': '值符伏宫（《开悟之门》主，引擎沿用）＝天乙伏宫（《神奇之门》别名）',
    '戊庚': '两书一致：值符飞宫（别名飞宫格）',
    '壬壬': '天狱自刑（《开悟之门》主，引擎沿用）＝蛇入地罗（《神奇之门》别名）',
    '辛庚': '天狱自刑（《开悟之门》主，引擎沿用）＝白虎出力（《神奇之门》别名）',
    '辛癸': '两书一致：天牢华盖（《开悟之门》别名虎投地网）',
    '庚壬': '两书一致：小格（别名上格、移荡格）',
    '庚癸': '两书一致：大格（行人章误作“移荡格”系笔误）',
}

# 八卦万物类象（张志春《神奇之门》体系，供取象断事）
GUA_XIANG = {
    1: {'gua': '坎', 'wx': '水', 'direction': '北', 'person': '中男、盗贼、酒色之徒',
        'body': '耳、肾、膀胱、血', 'matter': '水、险陷、盗、酒、鱼、流动、暗昧、江湖',
        'place': '江河湖海、井、浴室、酒店、地下室'},
    2: {'gua': '坤', 'wx': '土', 'direction': '西南', 'person': '母、老妇、农夫、众人',
        'body': '腹、脾、胃、肉', 'matter': '地、田、土、柔顺、安静、生育、房产、大众',
        'place': '田野、平地、乡村、仓库、农舍'},
    3: {'gua': '震', 'wx': '木', 'direction': '东', 'person': '长男、军人、警察、武人',
        'body': '足、肝、胆、发', 'matter': '雷、动、震、惊、车、怒、武勇、竞争、树木',
        'place': '山林、闹市、大路、工厂、震响之地'},
    4: {'gua': '巽', 'wx': '木', 'direction': '东南', 'person': '长女、僧道、商人',
        'body': '股、胆、气、风疾', 'matter': '风、入、进退、绳直、长、高、利市三倍、香、草木',
        'place': '草木茂盛处、花园、寺庙、交易市场'},
    5: {'gua': '中', 'wx': '土', 'direction': '中央', 'person': '中枢、统领之人',
        'body': '脾胃', 'matter': '中央、中和、统摄、枢纽', 'place': '中央之地、枢纽'},
    6: {'gua': '乾', 'wx': '金', 'direction': '西北', 'person': '父、君、官、领导、长者、贵人',
        'body': '首、骨、肺、大肠', 'matter': '天、金玉、权威、刚健、马、圆、权利、金钱、君',
        'place': '政府机关、首都、高处、金属建筑、繁华都市'},
    7: {'gua': '兑', 'wx': '金', 'direction': '西', 'person': '少女、妾、娼、口舌之人、歌妓',
        'body': '口、肺、齿、舌', 'matter': '泽、悦、口舌、毁折、缺、金属、少女、歌唱',
        'place': '沼泽、水边、缺池、废井、酒店、歌厅'},
    8: {'gua': '艮', 'wx': '土', 'direction': '东北', 'person': '少男、山中人、隐士',
        'body': '手、指、脾、胃、背、鼻', 'matter': '山、止、阻隔、门、径、石、寺观、狗、守、房产',
        'place': '山、丘陵、坟地、高台、门阙、寺观'},
    9: {'gua': '离', 'wx': '火', 'direction': '南', 'person': '中女、文人、眼目之人、漂亮之人',
        'body': '目、心、血、上焦', 'matter': '火、丽、明、文书、电、日、甲胄、美丽、血光',
        'place': '干燥之地、炉灶、书房、阳台、电厂'},
}

# 九星人事类象（张志春《神奇之门》：开门/官星所临九星定人品；财星定得财）
STAR_RENSHI = {
    '天蓬': '大恶、胆大冒险、盗贼性质', '天芮': '贪毒、疾病、学员',
    '天冲': '风厉、雷厉风行、武勇', '天辅': '文雅、文教、辅助',
    '天禽': '忠厚、中正、统摄', '天心': '正直、医者、谋划',
    '天柱': '奸诈、口舌、毁折', '天任': '慈祥、稳重、担当',
    '天英': '昏烈、漂亮、文明',
}

# 八神人事类象
SHEN_XIANG = {
    '值符': '贵人、领导、主事、最高主宰', '腾蛇': '缠绕、虚惊、变化、梦',
    '太阴': '策划、暗助、阴私、小人', '六合': '中介、婚姻、合伙、和合',
    '白虎': '伤病、血光、道路、武职', '玄武': '盗贼、欺诈、暗昧、暧昧',
    '九地': '沉稳、迟缓、隐藏、田土', '九天': '高远、显扬、行动、远行',
}

# 天气类象：九星/八门/八神主天时
STAR_WEATHER = {'天英': '晴、火、烈日', '天辅': '风、晴', '天柱': '雨、霜雪',
                '天蓬': '雨、水', '天冲': '雷、风', '天心': '晴、冬霜雪',
                '天芮': '阴、湿', '天任': '阴、雾', '天禽': '阴晴不定'}
DOOR_WEATHER = {'景': '晴', '开': '雷', '伤': '雷', '休': '云雨', '生': '风',
                '杜': '电', '惊': '虹', '死': '阴晦'}
SHEN_WEATHER = {'值符': '日月', '九天': '晴空爽气', '九地': '阴晴苦寒', '六合': '和风丽日',
                '白虎': '疾风暴雨', '玄武': '密云细雨', '太阴': '霜雪阴云', '腾蛇': '雷电虹霓'}

# 专项断法取用神速查表（张志春体系，供 SKILL 与渲染引用）
ZHUANXIANG_YONGSHEN = {
    '疾病': '天芮=病星；天心=西医/医生，乙奇=中医/药；日干=病人；死门/伤门/惊门/杜门/景门兼看部位与轻重',
    '婚姻': '天盘乙=女方/妻，天盘庚=男方/夫；六合=媒人/婚姻；丙=男第三者，丁=女第三者；已婚以日干相合之干为配偶',
    '胎产': '坤宫=产室，天芮=产母，天盘临坤之星=胎儿；时干=子；值符=产母，六合/值使=胎儿',
    '考试': '天辅=考试院；值符=主考官；值使=副考官；丁=文章，景门=试卷；日干=考生；年干=录取学校',
    '工作': '开门=文职/单位，杜门=武职/单位；年干=上级，值符=顶头上司，月干=同事，日干=本人，时干=下级',
    '诉讼': '值符=原告，天乙=被告(值符落宫地盘之星)；开门=法院/法官，景门=起诉书，惊门=律师，六合=证人证据，丁=传票',
    '寻人': '时干=行人(父母问子女)；年干=老人，月干=同辈；六合=起始走失方向，值符/值使=中途落脚点，用神年命=最终所在；杜门=潜逃躲藏方向',
    '失物': '日干=失主，时干=失物；玄武=盗贼；庚=阻隔',
    '刑事': '玄武=偷窃/轻经济犯罪，天蓬=抢劫杀人/重大贪污，辛=罪人；六合=逃犯，杜门=藏匿方向；死门=无名尸首；伤门/白虎/庚/值使门=公安捕盗（张志春《神奇之门》刑事案件章）',
    '天气': '天英=晴，天柱/天蓬=雨，天辅=风，天冲=雷，冬季天心/天柱=雪；九天=晴，九地=阴，玄武=雨，白虎=风',
    '竞技': '值符=裁判；地盘日干=主队，天盘日干=客队（张志春实例评析口径；《神奇之门》早期口径为地盘时干主/天盘时干客）；庚=器械，辛=金牌，景门=技术指导',
    '军事': '值符落宫=主方，六庚落宫=客方；景门=军事情报；开门=官长/计划，值符=上级；攻城庚=攻者天禽=守者，守城天禽=守者天蓬庚=攻者（张志春《神奇之门》军事章）',
    '阳宅': '生门=住宅，值符=房主/新宅，值使=旧宅，日干=本人；开门=门面店铺；时干=风水/所测之宅，戊=阳宅，辛=骸骨冲煞（张志春高级班笔记：风水章）',
    '阴宅': '死门=墓地/地皮/地气，值符=事主/新坟，日干=本人；己=坟墓，辛=骸骨/小路冲煞；地盘值符=阴宅坐向',
    '商战': '开门=企业/店铺；时干=员工/产品/竞争对手/谈判对手；景门=计划/方案；戊=资金；生门=利润；日干=当事人；月干=同行；庚=仇人/威胁（杜新会《奇门与商战》口径）',
    '合作': '日干=我方，时干=对方；六合=中介/经纪人；生门=利益',
    '官非': '惊门=口舌官非，值符=官府，庚=阻隔/灾',
    '股市': '日干=股民，时干=股市/大盘/股票；戊=资本，生门=利润/股市；值符/景门=行情，值使=涨跌幅度/板块；年干=政府/政策面（张志春《奇门与股市》）',
    '求财': '日干=求测人，时干=财/货；戊=资本，生门=利润；值符=货主/债主，值使=购货人/借贷人；六合=经纪人；月干=同行',
    '出行': '日干=出行人，时干=所去之事/地；生门=道路；所往之方宫位论吉凶',
    '人生': '日干=本人，年干=父母，月干=兄弟姐妹/同事，时干=子女/下级；乙丁=妻妾，庚丙=夫君；九星=天时，八门=人事，九宫=地理（张志春《神奇之门》人生机遇章，出生时间起局）',
    '择吉': '时干=用事之时/日，日干=当事人，年干=太岁；生门=阳宅/坐山，死门=阴宅坟地；白虎/腾蛇/玄武=三凶神（张志春高级班笔记：择吉章）',
}

# 用神匹配表：关键词 -> (类别名, 主用神列表, 辅用神列表)
# 用神取值：日干/时干/值符/值使/八门名/九星名/八神名/单个天干（天盘干）/"坤宫"/"地盘时干"/"天乙"等
# 口径：张志春《神奇之门》《开悟之门》分类预测用神
YONGSHEN = [
    (('疾病', '健康', '身体', '病情', '看病', '医院', '求医', '病', '昏迷', '昏', '手术', '住院', '癌', '伤灾'),
     '疾病', ('天芮',), ('日干', '天心', '乙')),
    (('婚姻', '感情', '恋爱', '相亲', '复合', '离婚', '夫妻', '对象', '婚'),
     '婚姻', ('乙', '庚'), ('六合', '日干', '时干', '丙', '丁')),
    (('胎产', '怀孕', '生育', '生子', '分娩', '胎儿', '产妇', '产期'),
     '胎产', ('天芮',), ('日干', '时干', '坤宫', '值符', '六合')),
    (('考试', '学业', '考学', '升学', '成绩', '录取', '求学', '拜师', '高考', '中考'),
     '考试', ('天辅',), ('值符', '值使', '景门', '丁', '日干', '年干')),
    (('工作', '求职', '升职', '调动', '官运', '仕途', '就业', '跳槽', '晋升', '转业', '退役', '面试', '工作',
      '分配', '入职', '应聘', '招聘', '岗位', '选人'),
     '工作', ('开门',), ('值符', '日干', '年干', '月干', '杜门')),
    (('诉讼', '官司', '法律', '仲裁', '起诉', '打官司', '法院', '审判'),
     '诉讼', ('值符',), ('天乙', '开门', '景门', '惊门', '六合', '丁')),
    (('寻人', '找人', '行人', '走失', '失踪', '离家'),
     '寻人', ('行人',), ('日干', '六合', '值使', '年干')),
    (('刑事', '盗窃', '偷盗', '被盗', '被偷', '遭窃', '抢劫', '杀人', '破案', '案犯', '凶手', '罪犯', '绑架', '强奸'),
     '刑事', ('玄武', '天蓬'), ('辛', '伤门', '白虎', '庚', '值使', '杜门', '死门', '六合')),
    (('失物', '寻物', '丢失', '不见了', '找回', '丢'),
     '失物', ('时干',), ('日干', '玄武', '戊')),
    (('天气', '天气', '下雨', '晴', '预报', '气象', '阴晴'),
     '天气', ('天英', '天柱', '天蓬'), ('天辅', '天冲', '值符', '九天', '九地')),
    (('竞技', '比赛', '竞赛', '胜负', '输赢', '体育', '球赛', '对弈', '申奥', '竞选', '投票', '评选', '竞标', '角逐'),
     '竞技', ('地盘日干',), ('日干', '值符', '庚', '辛', '景门')),
    (('军事', '战争', '打仗', '军事', '战事', '开战', '战局', '战役', '敌军', '攻城', '守城', '作战'),
     '军事', ('值符',), ('庚', '景门', '开门', '天禽', '天蓬')),
    # 择吉类须在阳宅/阴宅之前：'择日动土造坟'含'坟'但问的是日子吉凶，应归择吉
    (('择吉', '择吉', '择日', '选日子', '吉日', '吉时', '黄道', '选时'),
     '择吉', ('时干',), ('日干', '年干', '生门', '死门')),
    # 阴宅行在阳宅之前：'阴宅风水'含'风水'但应归阴宅（坟/墓/祖坟等词优先）
    (('阴宅', '坟', '墓地', '祖坟', '下葬', '阴宅', '坟地'),
     '阴宅', ('死门',), ('值符', '日干', '时干', '己', '辛')),
    (('阳宅', '房子', '住宅', '买房', '租房', '家宅', '阳宅', '风水', '宅基地', '宅基', '看风水', '相地'),
     '阳宅', ('生门',), ('值符', '日干', '时干', '戊', '死门')),
    # 商战类在合作类之前：'谈判'归商战（时干=谈判对手），'合作/合伙/签约'仍归合作
    (('商战', '企业经营', '经营', '经商', '商战', '竞争', '谈判', '对手', '企业', '公司', '产品'),
     '商战', ('开门',), ('日干', '时干', '景门', '戊', '生门', '月干', '庚')),
    (('合作', '合伙', '签约', '合同', '中介', '经纪', '合作'),
     '合作', ('六合',), ('日干', '时干', '生门')),
    (('官非', '是非', '口舌', '纠纷', '争议'),
     '官非', ('惊门',), ('值符', '庚')),
    # 股市行在求财之前：'炒股'等词含'投资/买卖'意味但应按股市取用
    (('股市', '股票', '炒股', '股市', '大盘', '行情', '涨停', '个股', 'K线', '股指', '股民', '持仓', '建仓', '减仓'),
     '股市', ('时干',), ('日干', '生门', '戊', '值符', '景门', '值使', '年干')),
    (('求财', '求财', '财运', '赚钱', '生意', '投资', '买卖', '利润', '进财', '收款',
      '开店', '交易', '借贷', '讨债', '放贷', '贷款', '借钱', '开业', '效益', '经营',
      '商城', '商场', '办厂', '建厂', '合资', '租赁', '承包', '招商', '引资', '店铺'),
     '求财', ('生门', '戊'), ('日干', '时干', '值符', '值使', '六合', '开门')),
    (('出行', '出行', '旅游', '出差', '迁移', '搬家', '远行', '出国'),
     '出行', ('日干',), ('时干', '生门')),
    (('人生', '人生机遇', '终身', '先天素质', '一生命运', '天赋', '命运'),
     '人生', ('日干',), ('年干', '月干', '时干', '乙', '丁', '庚', '丙', '生门')),
    (('综合', '运势', '吉凶', '运气', '整体', '占', '测'),
     '综合', ('日干',), ('值符',)),
]


def _xun_kong_gong(tg, tz):
    """某柱（干支索引）的旬空宫集合"""
    xun = (tz - tg) % 12
    k1, k2 = (xun - 2) % 12, (xun - 1) % 12
    return {ZHI_GONG[ZHI[k1]], ZHI_GONG[ZHI[k2]]}


def analyze(r):
    """断法定式：在排盘结果上机械判定盘上标签（不涉及主观解读）"""
    fp = r['four_pillars']
    day_g, day_z = GAN.index(fp['day'][0]), ZHI.index(fp['day'][1])
    hour_g, hour_z = GAN.index(fp['hour'][0]), ZHI.index(fp['hour'][1])
    month_zhi = fp['month'][1]

    day_kong = _xun_kong_gong(day_g, day_z)
    hour_kong = _xun_kong_gong(hour_g, hour_z)

    fu_star, fu_door, fu_gong = r['fu_star'], r['fu_door'], r['fu_gong']
    fu_actual = r['fu_gong_actual']          # 值符实际落宫（时干宫）
    fu_door_actual = r['fu_door_actual_gong']  # 值使实际落宫
    star_home = next(g for g, s in STAR_PALACE.items() if s == fu_star)
    star_home = r.get('ji5_gong', 2) if star_home == 5 else star_home  # 天禽寄寄宫（默认坤二）
    door_home = next(g for g, d in DOOR_PALACE.items() if d == fu_door)

    center = next(p['earth_stem'] for p in r['palaces'] if p['number'] == 5)
    palaces = []
    patterns = []
    for p in r['palaces']:
        n = p['number']
        e = p['earth_stem']
        h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
        door, star = p['door'], p['star']
        tag = {}
        if e and h:
            key = h + e
            if key in GAN_KE_YING:
                tag['ke_ying'] = f'{key}：{GAN_KE_YING[key]}'
            if key in PATTERNS:
                name, jx, text = PATTERNS[key]
                patterns.append({'name': name, 'ji_xiong': jx, 'gong': n, 'text': text})
        if p['heaven_stem'] and len(p['heaven_stem']) > 1:
            tag['ji_wang'] = f'中五{center}寄此宫（天盘干含{center}）'
        if door and DOOR_WX.get(door) and n in GONG_WX:
            if _WX_KE[DOOR_WX[door]] == GONG_WX[n]:
                tag['men_po'] = f'{door}门（{DOOR_WX[door]}）克{n}宫（{GONG_WX[n]}），门迫'
        if h and h in GAN_MU and GAN_MU[h] == n:
            ws = _gan_wang_shuai(h, ZHI.index(month_zhi))
            if ws == '休囚':
                tag['ru_mu'] = f'{h}入墓于{n}宫（月令休囚，真墓）'
            else:
                tag['ru_ku'] = f'{h}入库于{n}宫（月令旺相，暂困可冲）'
        if h and h in JI_XING and JI_XING[h] == n:
            tag['ji_xing'] = f'{h}落{n}宫击刑'
        if n in hour_kong:
            tag['kong_wang'] = '时干空亡'
        elif n in day_kong:
            tag['kong_wang'] = '日干空亡'
        if h in ('乙', '丙', '丁') and door == fu_door:
            tag['de_shi'] = f'{h}奇临值使门，三奇得使'
        if e == '丁' and door == fu_door:
            tag['yu_nv'] = '玉女守门'
        palaces.append({'number': n, 'tags': tag})

    zhen = []
    if fu_actual == star_home:
        zhen.append('星伏吟')
    if fu_actual == OPPOSITE[star_home]:
        zhen.append('星反吟')
    if fu_door_actual == door_home:
        zhen.append('门伏吟')
    if fu_door_actual == OPPOSITE[door_home]:
        zhen.append('门反吟')

    fs_wx, fd_wx = STAR_WX[fu_star], DOOR_WX[fu_door]
    if fs_wx == fd_wx:
        fu_rel = f'值符{fu_star}({fs_wx})与值使{fu_door}门({fd_wx})比和'
    elif _WX_SHENG[fs_wx] == fd_wx:
        fu_rel = f'值符{fu_star}({fs_wx})生值使{fu_door}门({fd_wx})，吉'
    elif _WX_KE[fs_wx] == fd_wx:
        fu_rel = f'值符{fu_star}({fs_wx})克值使{fu_door}门({fd_wx})，凶'
    elif _WX_SHENG[fd_wx] == fs_wx:
        fu_rel = f'值使{fu_door}门({fd_wx})生值符{fu_star}({fs_wx})，吉'
    else:
        fu_rel = f'值使{fu_door}门({fd_wx})克值符{fu_star}({fs_wx})，凶'

    return {
        'month_zhi': month_zhi,
        'month_wx': ZHI_WX[month_zhi],
        'day_kong_gong': sorted(day_kong),
        'hour_kong_gong': sorted(hour_kong),
        'fu_star_home': star_home,
        'fu_door_home': door_home,
        'fu_relation': fu_rel,
        'zhen': zhen,
        'patterns': patterns,
        'special': _special_patterns(r),
        'palaces': palaces,
    }


GAN_WX_MAP = {'甲': '木', '乙': '木', '丙': '火', '丁': '火', '戊': '土',
              '己': '土', '庚': '金', '辛': '金', '壬': '水', '癸': '水'}
GAN_YANG = set('甲丙戊庚壬')   # 阳干
SAN_JI_MEN = ('开', '休', '生')


def _special_patterns(r):
    """特殊吉凶格局（九遁/三诈五假/升殿禄位/天显时/五不遇时/悖格/奇格/三奇受制/时干入墓/年月日时格）"""
    fp = r['four_pillars']
    day_g, hour_g = fp['day'][0], fp['hour'][0]
    fu_door = r['fu_door']
    xun_dun = r['xun_dun']          # 旬首遁干（值符对应六甲）
    sp = []

    def add(name, jx, gong, text):
        sp.append({'name': name, 'ji_xiong': jx, 'gong': gong, 'text': text})

    # 逐宫判定复合格局
    for p in r['palaces']:
        n = p['number']
        e = p['earth_stem']
        h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
        door, star, deity = p['door'], p['star'], p['deity']
        if not h:
            continue
        san_ji = h in ('乙', '丙', '丁')
        # 九遁
        if h == '丙' and e == '丁' and door == '生':
            add('天遁', '吉', n, '丙+丁临生门，百事生旺，谋为吉利')
        if h == '乙' and e == '己' and door == '开':
            add('地遁', '吉', n, '乙+己临开门，安营扎寨、修造谋事，吉')
        if h == '丁' and e == '乙' and door == '休' and deity == '太阴':
            add('人遁', '吉', n, '丁+乙临休门乘太阴，百事谋为大吉')
        if h == '乙' and n == 4 and door in SAN_JI_MEN:
            add('风遁', '吉', n, '乙奇落巽得三吉门，宜行垒、火攻')
        if h == '乙' and e == '辛' and door in SAN_JI_MEN:
            add('云遁', '吉', n, '乙+辛得三吉门，宜求雨、云游、掩袭')
        if (h == '乙' and n == 1 or h == '乙' and e == '癸') and door in SAN_JI_MEN:
            add('龙遁', '吉', n, '乙奇临水得三吉门，宜水战、修桥穿井')
        if (h == '乙' and e == '辛' and n == 8 and door in ('休', '生')) or (h == '庚' and n == 7 and door == '开'):
            add('虎遁', '吉', n, '乙辛入艮或庚入兑逢开，宜设伏、射猎')
        if h == '丙' and door == '生' and deity == '九天':
            add('神遁', '吉', n, '丙+生门乘九天，宜祭祀、点将、远征')
        if h == '丁' and door in ('杜', '开') and deity == '九地':
            add('鬼遁', '吉', n, '丁奇临杜/开门乘九地，宜设伏、禳灾')
        # 三奇贵人升殿 / 奇游禄位
        if h == '乙' and n == 3:
            add('三奇升殿', '吉', n, '乙奇到震3宫，日出扶桑，贵人升殿')
        if h == '丙' and n == 9:
            add('三奇升殿', '吉', n, '丙奇到离9宫，月照端门，贵人升殿')
        if h == '丁' and n == 7:
            add('三奇升殿', '吉', n, '丁奇到兑7宫，星见西方，贵人升殿')
        if h == '乙' and n == 3:
            add('奇游禄位', '吉', n, '乙奇到震3宫临禄地')
        if h == '丙' and n == 4:
            add('奇游禄位', '吉', n, '丙奇到巽4宫临禄地')
        if h == '丁' and n == 9:
            add('奇游禄位', '吉', n, '丁奇到离9宫临禄地')
        # 三诈五假
        if door in SAN_JI_MEN and san_ji:
            if deity == '太阴':
                add('真诈', '吉', n, '三吉门合三奇乘太阴，嫁娶远行求财百事吉')
            elif deity == '六合':
                add('休诈', '吉', n, '三吉门合三奇乘六合，谋事得助')
            elif deity == '九地':
                add('重诈', '吉', n, '三吉门合三奇乘九地，宜深藏固守')
        if door == '景' and san_ji and deity == '九天':
            add('天假', '吉', n, '景门合三奇乘九天，宜争讼、见贵、上书')
        if door == '杜' and h in ('丁', '己', '癸') and deity == '九地':
            add('地假', '吉', n, '杜门合丁己癸乘九地，宜潜藏、躲灾')
        if door == '惊' and h == '壬' and deity == '九天':
            add('人假', '吉', n, '惊门合壬乘九天，宜捕逃')
        if door == '伤' and h in ('丁', '己', '癸') and deity == '九地':
            add('神假', '吉', n, '伤门合丁己癸乘九地，宜索债、交易')
        if door == '死' and h in ('丁', '己', '癸') and deity == '九地':
            add('鬼假', '吉', n, '死门合丁己癸乘九地，宜超度、破土')
        # 欢怡：三奇临六甲值符之宫（值符实际落宫）
        if san_ji and n == r['fu_gong_actual']:
            add('欢怡', '吉', n, '三奇临值符宫，谋为有利')
        # 奇仪相合
        he = {'乙': '庚', '庚': '乙', '丙': '辛', '辛': '丙', '丁': '壬', '壬': '丁',
              '戊': '癸', '癸': '戊'}
        if e and he.get(h) == e:
            add('奇仪相合', '吉', n, f'{h}+{e}相合，主和解、了结、平局')
        # 门宫和义（张志春《开悟之门》纠正：门生宫为“和”，宫生门为“义”）
        if door and GONG_WX.get(n) and DOOR_WX.get(door):
            if _WX_SHENG[DOOR_WX[door]] == GONG_WX[n]:
                add('门宫和', '吉', n, f'{door}门，门生宫为和')
            elif _WX_SHENG[GONG_WX[n]] == DOOR_WX[door]:
                add('门宫义', '吉', n, f'{door}门，宫生门为义')
        # 悖格：丙加值符 / 值符加丙
        if (h == '丙' and e == xun_dun) or (h == xun_dun and e == '丙'):
            add('悖格', '凶', n, '丙与值符相犯，防过激生乱，得三吉门可解')
        # 奇格：庚加三奇
        if h == '庚' and e in ('乙', '丙', '丁'):
            nm = {'乙': '合格', '丙': '贼格', '丁': '破格'}[e]
            add('奇格', '凶', n, f'庚+{e}为{nm}，用神受阻')
        # 三奇受制
        if h in ('丙', '丁') and n == 1:
            add('三奇受制', '凶', n, f'{h}奇落坎1宫，火受水制，吉减')
        if h == '乙' and n in (6, 7):
            add('三奇受制', '凶', n, '乙奇落乾兑，木受金制，吉减')
        # 时干入墓
        if h == hour_g and n == GAN_MU.get(hour_g):
            add('时干入墓', '凶', n, f'时干{hour_g}入墓于{n}宫，事情难成')
        # 年月日时格：庚加各干
        for gname, g in (('年', fp['year'][0]), ('月', fp['month'][0]), ('日', day_g), ('时', hour_g)):
            if h == '庚' and e == g:
                add(f'{gname}格', '凶', n, f'庚加{gname}干，用神受阻')

    # 天显时格（六甲之时）
    if hour_g == '甲':
        add('天显时格', '吉', r['fu_gong'], '六甲之时，虽伏吟尚可行动，谋事可成')

    # 五不遇时（时干克日干，同阴阳）
    if GAN_WX_MAP[hour_g] and GAN_WX_MAP[day_g]:
        hw, dw = GAN_WX_MAP[hour_g], GAN_WX_MAP[day_g]
        if _WX_KE[hw] == dw and (hour_g in GAN_YANG) == (day_g in GAN_YANG):
            add('五不遇时', '凶', 0, f'时干{hour_g}克日干{day_g}，用时大凶，避开为妙')

    return sp


def _render_analysis(r, a):
    """断法定式的可读文本"""
    lines = ['【断法定式】']
    lines.append(f"月令：{a['month_zhi']}月（{a['month_wx']}）")
    lines.append(f"旬空：日干空 {a['day_kong_gong']} 宫 · 时干空 {a['hour_kong_gong']} 宫")
    lines.append(f"值符值使：{a['fu_relation']}")
    if a['zhen']:
        lines.append('盘局：' + '、'.join(a['zhen']))
    if a['patterns']:
        lines.append('格局：')
        for pt in a['patterns']:
            lines.append(f"  [{pt['ji_xiong']}] {pt['name']}（{pt['gong']}宫）：{pt['text']}")
    if a.get('special'):
        lines.append('特殊格局：')
        for pt in a['special']:
            lines.append(f"  [{pt['ji_xiong']}] {pt['name']}（{pt['gong']}宫）：{pt['text']}")
    lines.append('逐宫标签：')
    for p in a['palaces']:
        if p['tags']:
            lines.append(f"  宫{p['number']}：" + '；'.join(p['tags'].values()))
    return '\n'.join(lines)


# ---------- 断卦层：用神匹配 + 综合断卦 ----------
DOORS = ('休', '生', '伤', '杜', '景', '死', '惊', '开')
STARS = ('天蓬', '天芮', '天冲', '天辅', '天禽', '天心', '天柱', '天任', '天英')
SHENS = ('值符', '腾蛇', '太阴', '六合', '白虎', '玄武', '九地', '九天')


def match_yongshen(question):
    """按问题关键词匹配用神，返回 (类别名, 主用神列表, 辅用神列表)"""
    for kws, cat, zhu, fu in YONGSHEN:
        if any(k in question for k in kws):
            return cat, list(zhu), list(fu)
    # 默认：综合运势（日干+值符）
    return '综合', ['日干'], ['值符']


# 方位 -> 洛书宫（先匹配复合方位再单字方位）
DIRECTION_GONG = [('东南', 4), ('西南', 2), ('东北', 8), ('西北', 6),
                  ('北', 1), ('南', 9), ('东', 3), ('西', 7)]


def _direction_gong(text):
    """从问题文本解析所往方位，返回洛书宫号或 None"""
    for w, g in DIRECTION_GONG:
        if w in text:
            return g
    return None


# 中国主要城市坐标（经度, 纬度），城市中心近似值，误差 <0.2°，
# 对 45° 一档的八方位分类无影响。
CITY_COORD = {
    '北京': (116.4, 39.9), '天津': (117.2, 39.1), '上海': (121.5, 31.2),
    '重庆': (106.5, 29.6), '石家庄': (114.5, 38.0), '太原': (112.5, 37.9),
    '呼和浩特': (111.7, 40.8), '沈阳': (123.4, 41.8), '大连': (121.6, 38.9),
    '长春': (125.3, 43.9), '哈尔滨': (126.6, 45.8), '南京': (118.8, 32.1),
    '苏州': (120.6, 31.3), '杭州': (120.2, 30.3), '宁波': (121.5, 29.9),
    '合肥': (117.3, 31.9), '福州': (119.3, 26.1), '厦门': (118.1, 24.5),
    '南昌': (115.9, 28.7), '济南': (117.0, 36.7), '青岛': (120.4, 36.1),
    '郑州': (113.6, 34.7), '武汉': (114.3, 30.6), '长沙': (113.0, 28.2),
    '广州': (113.3, 23.1), '深圳': (114.1, 22.5), '东莞': (113.7, 23.0),
    '佛山': (113.1, 23.0), '珠海': (113.6, 22.3), '南宁': (108.3, 22.8),
    '海口': (110.3, 20.0), '成都': (104.1, 30.7), '贵阳': (106.6, 26.6),
    '昆明': (102.7, 25.0), '拉萨': (91.1, 29.6), '西安': (108.9, 34.3),
    '兰州': (103.8, 36.1), '西宁': (101.8, 36.6), '银川': (106.3, 38.5),
    '乌鲁木齐': (87.6, 43.8), '香港': (114.2, 22.3), '澳门': (113.5, 22.2),
    '台北': (121.5, 25.0),
}


def _city_coord(name):
    """城市名 → 坐标，容错去「市」后缀"""
    if not name:
        return None
    if name in CITY_COORD:
        return CITY_COORD[name]
    if name.endswith('市') and name[:-1] in CITY_COORD:
        return CITY_COORD[name[:-1]]
    return None


def city_to_fangwei(origin, dest):
    """从出发城市到目的城市的方位，归到八方位（北/东北/东/东南/南/西南/西/西北）。
    纯地理计算（经纬度 → 方位角），与奇门断卦解耦，作为独立前置工具：
    先算出方位词，再喂给断卦（duangua 的问题文本里带方位词即可被 _direction_gong 识别）。
    出发/目的城市不在表内、或同城时返回 None。"""
    o = _city_coord(origin)
    d = _city_coord(dest)
    if o is None or d is None:
        return None
    lon1, lat1 = o
    lon2, lat2 = d
    mid = math.radians((lat1 + lat2) / 2.0)
    x = (lon2 - lon1) * math.cos(mid)   # 东西分量（东正西负）
    y = lat2 - lat1                      # 南北分量（北正南负）
    if abs(x) < 1e-9 and abs(y) < 1e-9:
        return None                       # 同城，无方向
    deg = math.degrees(math.atan2(x, y)) % 360
    if deg < 22.5 or deg >= 337.5:
        return '北'
    if deg < 67.5:
        return '东北'
    if deg < 112.5:
        return '东'
    if deg < 157.5:
        return '东南'
    if deg < 202.5:
        return '南'
    if deg < 247.5:
        return '西南'
    if deg < 292.5:
        return '西'
    return '西北'


def _xunren_yongshen(question):
    """寻人六亲取用（张志春《神奇之门》行人走失章）：
    问同辈（兄弟姐妹朋友）→月干；问父母长辈→年干；默认问子女小辈→时干。"""
    for k in ('兄弟', '姐妹', '朋友', '同学', '同事', '弟', '妹', '哥', '姐', '表弟', '表妹', '弟媳'):
        if k in question:
            return '月干'
    for k in ('父母', '父', '母', '爸', '妈', '老人', '长辈', '爷爷', '奶奶', '外公', '外婆', '姥'):
        if k in question:
            return '年干'
    return '时干'


def _tianyi_gong(r):
    """天乙（值符落宫之地盘星）所落宫，官司诉讼中代表被告"""
    g_fu = r['fu_gong_actual']
    di_star = STAR_PALACE[g_fu]
    for p in r['palaces']:
        if p['star'] == di_star:
            return p['number']
    return g_fu


def _find_gong(r, ys):
    """查找用神 ys 的落宫。返回 [(宫号, 说明), ...]"""
    out = []
    fp = r['four_pillars']
    if ys == '日干':
        dg = fp['day'][0]
        if dg == '甲':
            dg = XUN_DUN[ZHI.index(fp['day'][1])]   # 六甲日：日干甲遁于旬首遁干
        for p in r['palaces']:
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            if h == dg:
                out.append((p['number'], f'日干{dg}（天盘，现状）'))
        for p in r['palaces']:
            if p['earth_stem'] == dg:
                out.append((p['number'], f'日干{dg}（地盘，根基）'))
    elif ys == '时干':
        sg = fp['hour'][0]
        if sg == '甲':
            sg = XUN_DUN[ZHI.index(fp['hour'][1])]   # 六甲时：时干甲遁于旬首遁干
        for p in r['palaces']:
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            if h == sg:
                out.append((p['number'], f'时干{sg}（所问之事）'))
    elif ys == '地盘时干':
        sg = fp['hour'][0]
        if sg == '甲':
            sg = XUN_DUN[ZHI.index(fp['hour'][1])]
        for p in r['palaces']:
            if p['earth_stem'] == sg:
                out.append((p['number'], f'地盘时干{sg}（主方/主队）'))
    elif ys == '地盘日干':
        dg = fp['day'][0]
        if dg == '甲':
            dg = XUN_DUN[ZHI.index(fp['day'][1])]
        for p in r['palaces']:
            if p['earth_stem'] == dg:
                out.append((p['number'], f'地盘日干{dg}（主队/主方，张志春实例评析口径）'))
    elif ys == '行人':
        # 寻人六亲取用：父母问子女→时干、子女问长辈→年干、问同辈→月干
        return _find_gong(r, r.get('xunren_ys', '时干'))
    elif ys == '年干':
        yg = fp['year'][0]
        for p in r['palaces']:
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            if h == yg:
                out.append((p['number'], f'年干{yg}（上级/长辈/太岁）'))
    elif ys == '月干':
        mg = fp['month'][0]
        for p in r['palaces']:
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            if h == mg:
                out.append((p['number'], f'月干{mg}（同事/同辈）'))
    elif ys == '年命':
        nm = r.get('nianming_gan')
        if nm:
            for p in r['palaces']:
                h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
                if h == nm:
                    out.append((p['number'], f'年命{nm}（天盘，本命）'))
            for p in r['palaces']:
                if p['earth_stem'] == nm:
                    out.append((p['number'], f'年命{nm}（地盘，根基）'))
    elif ys == '天乙':
        out.append((_tianyi_gong(r), '天乙（值符落宫地盘之星，被告）'))
    elif ys == '所往方':
        g = r.get('direction_gong')
        if g:
            out.append((g, f'所往之方（{GUA_XIANG[g]["direction"]}）'))
    elif ys == '值使':
        for p in r['palaces']:
            if p['door'] == r['fu_door']:
                out.append((p['number'], f'值使{r["fu_door"]}门'))
    elif ys == '值符':
        for p in r['palaces']:
            if p['deity'] == '值符':
                out.append((p['number'], '值符（最高主宰）'))
    elif ys in DOORS or (ys.endswith('门') and ys[:-1] in DOORS):
        door = ys if ys in DOORS else ys[:-1]
        for p in r['palaces']:
            if p['door'] == door:
                out.append((p['number'], f'{door}门'))
    elif ys in STARS:
        for p in r['palaces']:
            if p['star'] == ys:
                out.append((p['number'], ys))
    elif ys in SHENS:
        for p in r['palaces']:
            if p['deity'] == ys:
                out.append((p['number'], ys))
    elif ys in '甲乙丙丁戊己庚辛壬癸':
        for p in r['palaces']:
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            if h == ys:
                out.append((p['number'], f'天盘{ys}'))
    elif ys == '坤宫':
        out.append((2, '坤宫'))
    elif ys.endswith('宫') and ys[:-1].isdigit():
        out.append((int(ys[:-1]), ys))
    return out


def _ys_gong(r, ys):
    """用神 ys 的唯一落宫号（天盘干/星/门/神/天乙等），取第一个；无则 None"""
    gs = _find_gong(r, ys)
    return gs[0][0] if gs else None


def _ys_gan(r, ys):
    """用神为天干时取其干名（日干甲还原遁干），非干类用神返回 None。
    供 wang/shuai 操作符按十二长生断天干旺衰（张志春：日干旺衰用寄生十二宫）。"""
    fp = r['four_pillars']
    if ys == '日干':
        dg = fp['day'][0]
        if dg == '甲':
            dg = XUN_DUN[ZHI.index(fp['day'][1])]   # 六甲日：日干甲遁于旬首遁干
        return dg
    if ys == '年干':
        return fp['year'][0]
    if ys == '月干':
        return fp['month'][0]
    if ys == '时干':
        return fp['hour'][0]
    if ys == '年命':
        return r.get('nianming_gan')
    if ys in GAN:
        return ys
    return None


def _gong_rel(g1, g2):
    """g1 对 g2 的五行关系：生/克/比和/被生/被克"""
    if g1 is None or g2 is None or g1 not in GONG_WX or g2 not in GONG_WX:
        return None
    w1, w2 = GONG_WX[g1], GONG_WX[g2]
    if w1 == w2:
        return '比和'
    if _WX_SHENG[w1] == w2:
        return '生'
    if _WX_KE[w1] == w2:
        return '克'
    if _WX_SHENG[w2] == w1:
        return '被生'
    return '被克'


def _wx_rel(wx1, wx2):
    """两个五行之间的生克关系：生/克/比和/被生/被克"""
    if wx1 == wx2:
        return '比和'
    if _WX_SHENG[wx1] == wx2:
        return '生'
    if _WX_KE[wx1] == wx2:
        return '克'
    if _WX_SHENG[wx2] == wx1:
        return '被生'
    return '被克'


def _kun_tianpan_star(r):
    """坤二宫天盘星（胎产中代表胎儿）"""
    for p in r['palaces']:
        if p['number'] == 2:
            return p['star']
    return None


def _yima_gong(r):
    """驿马落宫（按时支三合局：申子辰马寅、寅午戌马申、巳酉丑马亥、亥卯未马巳。
    张志春《开悟之门》：以求测时辰地支定马星，日、月、年支的马星奇门中一般不用）"""
    zhi = r['four_pillars']['hour'][1]  # 时支字符（r['four_pillars']['hour'] 为干支字符串）
    if zhi in '申子辰':
        ma = '寅'
    elif zhi in '寅午戌':
        ma = '申'
    elif zhi in '巳酉丑':
        ma = '亥'
    else:                                # 亥卯未
        ma = '巳'
    return ZHI_GONG[ma]


def duangua(year, month, day, hour, question, minute=0, second=0,
            day_boundary='zi_start', method='chaibu', nianming=None):
    """时间 + 问题 → 结构化断卦事实包（盘面+定式+用神落宫+应期提示）。

    nianming：求测人出生年（公历），用于「年命」用神；缺省则用日干近似本命。
    """
    category, zhu, fu = match_yongshen(question)
    # 人生（终身）预测：中五变神寄宫（阳遁寄艮八、阴遁寄坤二；《奇门与四柱》）
    r = paipan(year, month, day, hour, minute, second, day_boundary, method,
               ji5='shenbian' if category == '人生' else 'kun2')
    # 年命：出生年年干（以立春为界），存入 r 供 _find_gong 取「年命」用神
    if nianming is not None:
        r['nianming_gan'] = GAN[(nianming - 4) % 10]
        r['nianming_year'] = nianming
    # 所往之方：从问题文本解析方位，供出行/寻人等方向断法
    _dg = _direction_gong(question)
    if _dg is not None:
        r['direction_gong'] = _dg
    a = analyze(r)
    r['jianchu'] = jianchu(year, month, day, r['four_pillars'])
    if category == '寻人':
        r['xunren_ys'] = _xunren_yongshen(question)
    if nianming is not None and category in ('工作', '考试', '婚姻', '寻人', '诉讼', '择吉'):
        # 张志春：婚姻/工作/考试/寻人兼看年命；择吉最根本要与当事人年命相合（年命不冲太岁月建日辰）
        zhu = list(zhu)
        if '年命' not in zhu:
            zhu.append('年命')

    idx = {p['number']: p for p in r['palaces']}

    def ys_state(ys):
        """用神落宫及其状态摘要"""
        res = []
        for gong, desc in _find_gong(r, ys):
            p = idx[gong]
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            tags = a['palaces'][gong - 1]['tags'] if gong != 5 else {}
            gua = GUA_XIANG[gong]
            ke_ying = ''
            if h and p['earth_stem'] and (h + p['earth_stem']) in GAN_KE_YING:
                ke_ying = GAN_KE_YING[h + p['earth_stem']]
            res.append({
                'yongshen': ys, 'desc': desc, 'gong': gong,
                'gua': gua['gua'], 'wx': gua['wx'], 'direction': gua['direction'],
                'star': p['star'], 'door': p['door'], 'deity': p['deity'],
                'earth_stem': p['earth_stem'], 'heaven_stem': h,
                'ke_ying': ke_ying, 'tags': tags,
            })
        return res

    zhu_states = [s for ys in zhu for s in ys_state(ys)]
    fu_states = [s for ys in fu for s in ys_state(ys)]

    # 应期提示
    yingqi = _yingqi_hints(r, a, zhu_states, category)

    result = {
        'question': question, 'category': category,
        'time': f"{year}年{month}月{day}日{hour}时{minute}分{second}秒",
        'zhu_yongshen': zhu, 'fu_yongshen': fu,
        'zhu_states': zhu_states, 'fu_states': fu_states,
        'yingqi': yingqi,
        'r': r, 'a': a,
    }
    result['judge'] = _auto_judge(result)
    result['zhuanxiang'] = _zhuanxiang_duanfa(result)
    return result


def _yingqi_hints(r, a, zhu_states, category=''):
    """应期提示（空亡出冲、入墓冲墓、门迫制解、伏吟冲/反吟合、内外盘远近、庚格三法）"""
    hints = []
    day_kong = set(a['day_kong_gong'])
    hour_kong = set(a['hour_kong_gong'])
    for s in zhu_states:
        g = s['gong']
        if g in hour_kong or g in day_kong:
            hints.append(f'用神{s["yongshen"]}落{g}宫逢空亡，以出空（空亡地支到日/月）或冲空为应期')
        if s['heaven_stem'] and GAN_MU.get(s['heaven_stem']) == g:
            ws = _gan_wang_shuai(s['heaven_stem'], ZHI.index(a['month_zhi']))
            if ws == '休囚':
                hints.append(f'用神{s["yongshen"]}天盘干{s["heaven_stem"]}入墓于{g}宫，以冲墓之日为应期')
            else:
                hints.append(f'用神{s["yongshen"]}天盘干{s["heaven_stem"]}入库于{g}宫，以冲库之日为应期')
        if s['tags'].get('men_po'):
            hints.append(f'用神{s["yongshen"]}落{g}宫门迫，以制解、得生扶之时为应期')
        if g in _nei_palaces(r['dun']):
            hints.append(f'用神{s["yongshen"]}落内盘{g}宫，主近、主速（日时应期）')
        else:
            hints.append(f'用神{s["yongshen"]}落外盘{g}宫，主远、主迟（月年应期）')
    if a['zhen']:
        for z in a['zhen']:
            if '伏吟' in z:
                hints.append(f'{z}：静极而动，以冲为应期')
            elif '反吟' in z:
                hints.append(f'{z}：动极而止，以合为应期')
    # 破获/找寻/阻止类：庚格三法（张志春《开悟之门》：空亡不为格、乙庚合不为格）
    if category in ('刑事', '寻人', '失物'):
        hints += _gengge_yingqi_hints(r, a)
    return hints


def _gengge_yingqi_hints(r, a):
    """庚格应期提示（《开悟之门》三类庚格）：
    ①天盘庚临年月日时干（年格年内/月格月内/日格当日/时格时辰内）
    ②无格且日干为用神：阴日看庚上之干、阳日看庚下之干
    ③无格且时干为用神：时干临阴星看庚上之干、临阳星看庚下之干
    排除：庚格宫逢空亡不为格；庚宫含乙（乙庚合贪合忘克）不为格"""
    hints = []
    fp = r['four_pillars']
    idx = {p['number']: p for p in r['palaces']}
    gg = _ys_gong(r, '庚')
    if gg is None or gg == 5:
        return hints
    p = idx.get(gg)
    if p is None:
        return hints
    hs, es = p['heaven_stem'] or '', p['earth_stem'] or ''
    # 庚上之干=地盘庚宫的天盘干；庚下之干=天盘庚宫的地盘干
    geng_shang = geng_xia = None
    for q in r['palaces']:
        if '庚' in (q['earth_stem'] or ''):
            geng_shang = (q['heaven_stem'] or '')[0] if q['heaven_stem'] else None
        if '庚' in (q['heaven_stem'] or ''):
            geng_xia = (q['earth_stem'] or '')[0] if q['earth_stem'] else None
    if gg in set(a['hour_kong_gong']):
        hints.append(f'庚落{gg}宫逢时旬空亡，空亡不为格，庚格不成立')
        return hints
    if '乙' in hs or '乙' in es:
        hints.append(f'庚落{gg}宫与乙同宫（乙庚合贪合忘克），庚格不成立')
        return hints
    tags = []
    for ti, name, unit in ((fp['year'][0], '年格', '年内'), (fp['month'][0], '月格', '月内'),
                           (fp['day'][0], '日格', '当日'), (fp['hour'][0], '时格', '时辰内')):
        if ti in hs or ti in es:
            tags.append(f'{name}（{unit}为应期）')
    if tags:
        hints.append('庚格成立：' + '、'.join(tags) +
                     '——主可破获/可寻回；若内外盘主远慢，按远近改断月日，并另参庚上下之干定具体月日')
        return hints
    # 无四柱庚格：按用神给两种参法
    day_gan = fp['day'][0]
    if day_gan in GAN_YANG:
        d_say = f'阳日看庚下之干：庚下临{geng_xia or "无"}'
    else:
        d_say = f'阴日看庚上之干：庚上临{geng_shang or "无"}'
    sg = _ys_gong(r, '时干')
    if sg is not None and sg != 5:
        star = idx[sg]['star']
        if star in ('天蓬', '天任', '天冲', '天辅', '天禽'):
            s_say = f'时干临{star}（阳星）看庚下之干：庚下临{geng_xia or "无"}'
        else:
            s_say = f'时干临{star}（阴星）看庚上之干：庚上临{geng_shang or "无"}'
    else:
        s_say = '时干不落宫，按时干临星阴阳参庚格'
    hints.append(f'无四柱庚格，日干为用神者：{d_say}')
    hints.append(f'无四柱庚格，时干为用神者：{s_say}')
    return hints


def _wang_state(gua_wx, month_wx):
    """宫五行相对月令的旺相休囚死（返回单字状态）"""
    if gua_wx == month_wx:
        return '旺'
    if _WX_SHENG[month_wx] == gua_wx:
        return '相'
    if _WX_SHENG[gua_wx] == month_wx:
        return '休'
    if _WX_KE[gua_wx] == month_wx:
        return '囚'
    if _WX_KE[month_wx] == gua_wx:
        return '死'
    return '平'


def _star_wang_fei(star_wx, gong_wx):
    """九星旺相休囚废（以落宫为主，兼看月令；张志春《开悟之门》）：
    我生之宫=旺，与我同行=相，我克之宫=休，生我之宫=废，克我之宫=囚。
    口诀：与我同行即为相，我生之月诚为旺，废于父母休于财，囚于鬼兮真不妄。"""
    if star_wx == gong_wx:
        return '相'
    if _WX_SHENG[star_wx] == gong_wx:   # 星生宫（我生）= 旺
        return '旺'
    if _WX_KE[star_wx] == gong_wx:      # 星克宫（我克）= 休
        return '休'
    if _WX_SHENG[gong_wx] == star_wx:   # 宫生星（生我）= 废
        return '废'
    if _WX_KE[gong_wx] == star_wx:      # 宫克星（克我）= 囚
        return '囚'
    return '平'


def _gan_wang_shuai(gan, zhi_idx):
    """天干 gan 在月令地支（索引 zhi_idx）的旺衰（阳顺阴逆十二长生）：
    长生~帝旺(0-4)=旺相，衰~绝(5-9)=休囚，胎养(10-11)=中平。
    用于区分「入墓/入库」：休囚落墓宫为真入墓，旺相落墓宫为入库（暂困可冲）。"""
    if gan not in GAN_CHANGSHENG:
        return None
    start = GAN_CHANGSHENG[gan]
    pos = (zhi_idx - start) % 12 if gan in GAN_YANG else (start - zhi_idx) % 12
    if pos <= 4:
        return '旺相'
    if pos <= 9:
        return '休囚'
    return '中平'


def _gan_gong_changsheng(gan, gong):
    """天干落宫支的十二长生旺衰（张志春《奇门与四柱》：得地利看天盘干落宫生旺死绝，
    如丁落7宫（酉）为长生、乙落4宫（巳）为沐浴）。"""
    zhi = GONG_ZHI.get(gong)
    if zhi is None:
        return None
    return _gan_wang_shuai(gan, ZHI.index(zhi))


def _deji(r, a, ys):
    """用神 ys 落宫是否得吉门/三奇/吉格（供专项断法用）"""
    g = _ys_gong(r, ys)
    if g is None or g == 5:
        return False
    idx = {p['number']: p for p in r['palaces']}
    p = idx.get(g)
    if p is None:
        return False
    h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
    if p['door'] in SAN_JI_MEN:
        return True
    if h in ('乙', '丙', '丁'):
        return True
    for pt in a['patterns']:
        if pt['gong'] == g and pt['ji_xiong'] == '吉':
            return True
    return False


# 专项断法规则：类别 -> [(条件元组, 吉凶, 断语), ...]
# 条件元组类型（由 _eval_cond 解释）：
#   ('rel', A, B, rel)     用神A落宫对用神B落宫的关系 == rel（生/克/比和/被生/被克）
#   ('chong', A, B)        两用神落宫对冲
#   ('same', A, B)         两用神同宫
#   ('kong', A)            用神A落宫空亡
#   ('mu', A)              用神A（天干）入墓
#   ('nei', A) / ('wai', A) 用神落内盘/外盘
#   ('nei2', A, B)         两用神同落内盘
#   ('wang', A) / ('shuai', A)  用神落宫旺相 / 休囚死
#   ('deji', A)            用神落宫得吉门/三奇/吉格
#   ('zhen', kind)         盘局含 kind（伏吟/反吟/星伏吟/门伏吟等）
#   ('dilin', A, B)        用神A落宫地盘干 == B（天盘A+地盘B克应，如乙+丙）
#   ('kong_zhen', A, kind) 用神A落宫空亡 且 盘局含 kind（反吟/伏吟）
ZHUANXIANG_RULES = {
    '婚姻': [
        (('rel', '乙', '庚', '生'), '吉', '乙庚相生，情投意合，婚姻可成、夫妻和顺'),
        (('rel', '乙', '庚', '比和'), '吉', '乙庚比和，志趣相投，婚姻和谐'),
        (('rel', '乙', '庚', '克'), '凶', '乙庚相克，婚事难成，或夫妻关系紧张'),
        (('chong', '乙', '庚'), '凶', '乙庚落宫对冲，两人背道而驰，婚姻难成'),
        (('same', '乙', '庚'), '吉', '乙庚同宫，两人同心，情投意合'),
        (('rel', '六合', '乙', '生'), '平', '六合生乙，媒人/缘分偏向女方'),
        (('rel', '六合', '庚', '生'), '平', '六合生庚，媒人/缘分偏向男方'),
        (('kong', '乙'), '凶', '乙奇（女方）落宫空亡，女方心意不实或缘分落空'),
        (('kong', '庚'), '凶', '庚（男方）落宫空亡，男方心意不实或缘分落空'),
        (('kong', '六合'), '凶', '六合（婚姻宫）空亡，婚姻虚而不实、难成'),
        (('dilin', '乙', '丙'), '凶', '女方（乙）地盘临丙（男第三者），有男插足/外遇；临凶星则夫妻反目离别'),
        (('dilin', '丙', '乙'), '凶', '丙+乙，女方有外遇或男人乘虚而入'),
        (('dilin', '庚', '丁'), '凶', '男方（庚）地盘临丁（女第三者），一脚踏两船/有外遇'),
        (('dilin', '丁', '庚'), '凶', '丁+庚，男方品行不端、一脚踏两船'),
        (('dilin', '乙', '辛'), '凶', '乙+辛青龙逃走，女方看不上男方，女方提出分手/离婚'),
        (('dilin', '辛', '乙'), '凶', '辛+乙白虎猖狂，男方主动提出分手/离婚'),
        (('dilin', '辛', '壬'), '凶', '辛+壬，一脚踏两只船'),
        (('dilin', '壬', '辛'), '凶', '壬+辛，难以摆脱婚姻缠绕、进退两难'),
        (('dilin', '丁', '乙'), '凶', '丁+乙，易离婚或妻亡另娶'),
    ],
    '疾病': [
        (('wang', '天芮'), '凶', '病星天芮旺相，病势较重'),
        (('shuai', '天芮'), '吉', '病星天芮休囚，病势较轻、易愈'),
        (('rel', '日干', '天芮', '克'), '吉', '人（日干）克病（天芮），有望好转康复'),
        (('rel', '天芮', '日干', '克'), '凶', '病（天芮）克人（日干），病情凶险加重'),
        (('rel', '日干', '时干', '克'), '吉', '人（日干）克病（时干），有望好转康复'),
        (('rel', '时干', '日干', '克'), '凶', '病（时干）克人（日干），病情凶险加重'),
        (('rel', '天心', '天芮', '克'), '吉', '医生/西药（天心）克病（天芮），药到病除'),
        (('rel', '乙', '天芮', '克'), '吉', '中医药（乙奇）克病（天芮），药能对症'),
        (('rel', '天心', '天芮', '生'), '凶', '医生/药（天心）生扶病星，医不对症、难愈'),
        (('kong_zhen', '天芮', '反吟'), '吉', '病星落空逢反吟（新病/急性病），新病逢空者生，虚症易好'),
        (('kong_zhen', '天芮', '伏吟'), '凶', '病星落空逢伏吟（久病/慢性病），久病逢空者死，病情凶险'),
        (('kong', '天芮'), '平', '病星落空，主病虚；新病逢空易愈，久病逢空则凶'),
        (('deji', '天芮'), '吉', '病星得吉门吉格，病势转轻、有救'),
        (('dilin', '死门', '庚'), '凶', '死门临庚，疑似癌症/重症（张志春：死门临庚多为癌）'),
        (('at', '天芮', 3), '吉', '病星天芮落震3宫，病可自愈、不药而愈'),
        (('at', '天芮', 4), '吉', '病星天芮落巽4宫，病可自愈、不药而愈'),
    ],
    '求财': [
        (('rel', '生门', '日干', '生'), '吉', '生门（利润）生身（日干），得财顺利'),
        (('rel', '生门', '日干', '比和'), '吉', '生门与日干比和，得财'),
        (('rel', '日干', '生门', '生'), '平', '日干生生门，须经努力方能获利'),
        (('rel', '生门', '日干', '克'), '凶', '生门克身，破财、财来伤人'),
        (('kong', '生门'), '凶', '生门（利润）空亡，无利润或利润减半'),
        (('kong', '戊'), '凶', '戊（资本）空亡，资本虚、无财可赚'),
        (('wang', '生门'), '吉', '财星旺相，得财丰厚'),
        (('shuai', '生门'), '凶', '财星休囚，财薄利微'),
        (('deji', '生门'), '吉', '生门得奇得吉格，得利较大'),
        (('nei2', '生门', '戊'), '吉', '戊与生门同落内盘，得财近而速'),
    ],
    '考试': [
        (('rel', '天辅', '日干', '生'), '吉', '考试院（天辅）生考生（日干），能考入理想学校'),
        (('rel', '值符', '日干', '生'), '吉', '主考官（值符）生考生，得录取'),
        (('rel', '日干', '天辅', '克'), '吉', '考生克考试院，凭实力也能考入较好学校'),
        (('rel', '天辅', '日干', '克'), '凶', '考试院克考生，考不上'),
        (('rel', '天辅', '年命', '生'), '吉', '考试院（天辅）生年命（本命），能录取'),
        (('wang', '日干'), '吉', '考生落宫旺相，自身条件好'),
        (('wang', '年命'), '吉', '年命（本命）旺相，自身条件好'),
        (('kong', '日干'), '凶', '考生落宫空亡，考试落空、难录取'),
        (('wang', '丁'), '吉', '丁奇（文章）旺相，答题水平高'),
        (('wang', '景门'), '吉', '景门（试卷）旺相，答卷状态好'),
    ],
    '工作': [
        (('rel', '开门', '日干', '生'), '吉', '开门（单位/官位）生身，求职得官顺利'),
        (('rel', '日干', '开门', '克'), '平', '日干克开门，经努力也能得到工作或官职'),
        (('rel', '开门', '日干', '克'), '凶', '开门克身，得不到官职或工作'),
        (('rel', '值符', '日干', '克'), '凶', '顶头上司（值符）克身，上司不喜'),
        (('rel', '年干', '日干', '克'), '凶', '上级领导（年干）克身，上级不喜'),
        (('rel', '值符', '年命', '生'), '吉', '顶头上司（值符）生年命（本命），上司赏识、晋升有望'),
        (('wang', '年命'), '吉', '年命（本命）旺相，自身条件好、得天时'),
        (('kong', '开门'), '凶', '开门（官位）空亡，必革职或不得位'),
        (('mu', '日干'), '凶', '自身（日干）入墓，降罚或招罪戾'),
    ],
    '诉讼': [
        (('rel', '值符', '天乙', '克'), '吉', '原告（值符）克被告（天乙），原告胜诉'),
        (('rel', '天乙', '值符', '克'), '凶', '被告（天乙）克原告（值符），被告胜诉'),
        (('rel', '值符', '天乙', '生'), '平', '原告生被告，原告主动求和，可和解'),
        (('rel', '值符', '天乙', '被生'), '平', '被告生原告，被告主动求和，可和解'),
        (('rel', '值符', '天乙', '比和'), '平', '原告被告比和，双方可和解'),
        (('rel', '开门', '值符', '生'), '平', '法官（开门）生原告，法官偏向原告'),
        (('rel', '开门', '天乙', '生'), '平', '法官（开门）生被告，法官偏向被告'),
        (('kong', '开门'), '平', '开门（法院）空亡，不予审理'),
        (('wang', '景门'), '吉', '景门（诉状）旺相，起诉书易被受理'),
        (('chong', '开门', '景门'), '凶', '景门（起诉书）被开门（法院）冲克，不予受理'),
        (('kong', '六合'), '凶', '六合（证人证据）空亡，证据不足或没有证人'),
        (('zhen', '门伏吟'), '平', '开门伏吟，一时难有结果、审理时间较长'),
        (('zhen', '门反吟'), '平', '开门反吟，需更换法官审理'),
    ],
    '寻人': [
        (('rel', '行人', '日干', '生'), '吉', '行人（用神）生身（日干），人自归或可寻回'),
        (('rel', '行人', '日干', '克'), '凶', '行人克身，人难归、不愿回'),
        (('nei', '行人'), '平', '行人落内盘，走失不远、近处'),
        (('wai', '行人'), '平', '行人落外盘，走失较远、远处'),
        (('kong_zhen', '行人', '反吟'), '吉', '行人落空逢反吟，冲空即回，人自归或易找回'),
        (('kong_zhen', '行人', '伏吟'), '平', '行人落空逢伏吟，走不远尚在附近；走失日久则难回'),
        (('kong', '行人'), '平', '行人落空，主对冲方向，出空/冲空为应期'),
        (('mu', '行人'), '凶', '行人（用神）入墓，处境困顿、凶险'),
        # 反直觉（张志春案例集）：行人临吉门反而不思归难找，临凶门反而易归
        (('men', '行人', '开'), '凶', '行人临开门，安居不思归、难找'),
        (('men', '行人', '休'), '凶', '行人临休门，安居不思归、难找'),
        (('men', '行人', '生'), '平', '行人临生门，能找到；但生门未必主平安，须看生门宫格局（受制或临凶格仍主凶）'),
        (('men', '行人', '杜'), '凶', '行人临杜门，隐匿不思归、难找'),
        (('men', '行人', '伤'), '吉', '行人临伤门，不安于外、易归易找'),
        (('men', '行人', '景'), '吉', '行人临景门，不安于外、易归易找'),
        (('men', '行人', '死'), '吉', '行人临死门，不安于外、易归易找'),
        (('men', '行人', '惊'), '吉', '行人临惊门，不安于外、易归易找'),
    ],
    '失物': [
        (('same', '日干', '时干'), '吉', '日干时干同宫，物未丢失，可以找到'),
        (('rel', '时干', '日干', '生'), '吉', '失物（时干）生身（日干），能找回'),
        (('zhen', '反吟'), '吉', '大局反吟，失物能找回'),
        (('zhen', '伏吟'), '凶', '大局伏吟，失物难寻回'),
        (('kong_zhen', '时干', '反吟'), '吉', '失物落空逢反吟，冲空即回，能找回'),
        (('kong', '时干'), '凶', '失物落宫空亡，难找回'),
        (('mu', '时干'), '凶', '失物（时干）入墓，难寻'),
        (('nei', '时干'), '平', '失物落内盘，丢在近处/家中'),
        (('wai', '时干'), '平', '失物落外盘，丢在远处'),
        # 刑侦分级（张志春案例集）：玄武=偷窃轻罪，天蓬=抢劫重罪
        (('shen', '时干', '玄武'), '凶', '失物临玄武，被人偷窃'),
        (('star', '时干', '天蓬'), '凶', '失物临天蓬，被盗且属抢劫/恶性案件'),
    ],
    '刑事': [
        # —— 罪犯（玄武=偷窃轻罪，天蓬=抢劫重罪，辛=罪人）——
        (('wang', '玄武'), '凶', '玄武旺相，窃贼青壮年、作案得手'),
        (('dilin', '玄武', '庚'), '凶', '贼临庚，老奸巨猾的重大案犯，或持金属凶器'),
        (('dilin', '玄武', '辛'), '凶', '贼临辛，惯犯或曾被劳教关押'),
        (('dilin', '玄武', '壬'), '凶', '贼临壬，在逃罪犯'),
        (('dilin', '玄武', '癸'), '凶', '贼临癸，在逃罪犯'),
        # —— 作案工具 ——
        (('men', '玄武', '伤'), '平', '贼临伤门，作案用车'),
        (('men', '玄武', '景'), '平', '贼临景门，使用枪枝火器，或系文书文字工作者'),
        # —— 本地外地 ——
        (('nei', '玄武'), '平', '贼落内盘，本地或单位内部人所为'),
        (('wai', '玄武'), '平', '贼落外盘，外地或流窜犯所为'),
        (('zhen', '伏吟'), '凶', '星门伏吟：疑为本地内部人所为，且案难破'),
        (('zhen', '反吟'), '吉', '星门反吟：疑为外地流窜犯，案能破或再次作案时可破'),
        # —— 破案（公安=伤门/白虎/庚/值使门）——
        (('rel', '伤门', '玄武', '克'), '吉', '公安（伤门）克贼，案能破'),
        (('rel', '庚', '玄武', '克'), '吉', '公安（庚）克贼，案能破'),
        (('rel', '白虎', '玄武', '克'), '吉', '公安（白虎）克贼，案能破'),
        (('genglin', '年干'), '吉', '庚临年干（年格），年内可破'),
        (('genglin', '月干'), '吉', '庚临月干（月格），月内可破'),
        (('genglin', '日干'), '吉', '庚临日干（日格），当日可破'),
        (('genglin', '时干'), '吉', '庚临时干（时格），短时间内可破'),
        (('gengge', 2), '吉', '同局出现两个庚格，案必破且时间短'),
        # —— 尸首与自首 ——
        (('dilin', '死门', '戊'), '凶', '死门临戊（无名尸首），可能为财被杀'),
        (('dilin', '死门', '壬'), '凶', '死门加壬，讼人自讼'),
        (('at', '壬', 2), '平', '壬临坤宫，凶犯可能自首'),
    ],
    '人生': [
        (('wang', '日干'), '吉', '日干旺相得奇，先天素质好、富且贵'),
        (('shuai', '日干'), '凶', '日干死囚墓绝，贫贱多难'),
        (('rel', '值符', '日干', '生'), '吉', '值符星（照命之星）生日干，吉星照命（《奇门与四柱》）'),
        (('rel', '值符', '日干', '克'), '凶', '值符星克日干，凶星压命'),
        (('rel', '值使', '日干', '生'), '吉', '值使门生日干，吉门照命'),
        (('rel', '值使', '日干', '克'), '凶', '值使门克日干，凶门压命'),
        (('at', '庚', 6), '凶', '太白（庚）入乾宫，父母早年沦没'),
        (('at', '庚', 2), '凶', '太白（庚）入坤宫，母亲英年早逝（《开悟之门》古文详解）'),
        (('same', '庚', '月干'), '凶', '庚临月干宫位，手足竟是仇敌（兄弟疏远反目）'),
        (('same', '时干', '庚'), '凶', '时干逢庚，主无子或子女缘薄（邓通无儿）'),
        (('same', '乙', '庚'), '凶', '乙庚同宫成刑格，妻室常病或早亡（庄生嗟叹）'),
        (('kong', '生门'), '凶', '生门（产业）空亡逢冲陷，背祖离乡或家业难守'),
        (('same', '生门', '庚'), '凶', '生门临庚（阻隔之神），产业受阻、背祖离乡之象'),
        (('deji', '生门'), '吉', '生门（产业）得三奇，家业兴隆'),
        (('nei2', '生门', '日干'), '吉', '身生俱在内盘，安享祖业仆马之福'),
        (('nei', '生门'), '平', '生门（产业）落内盘，产业根基在内'),
        (('wai', '生门'), '平', '生门（产业）落外盘，产业在外、宜外出求财'),
        (('nei', '日干'), '平', '自身落内盘，安守本土之命'),
        (('wai', '日干'), '平', '自身落外盘，远方创业之人'),
        (('kong', '日干'), '凶', '日干落空亡（孤），少年无依或人生虚空（未布局先看孤虚）'),
        (('kong', '时干'), '凶', '时干落空亡，老后孤独或所谋落空'),
        (('rel', '天辅', '日干', '生'), '吉', '天辅（文昌）生日干，学历高、有文才'),
        (('rel', '日干', '天辅', '克'), '凶', '日干克天辅，学历不高或排斥知识分子'),
        (('rel', '天芮', '日干', '生'), '平', '死门天芮生日干，身体不太好但日干旺则无大碍'),
        (('star', '日干', '天辅'), '平', '日干临天辅（文昌星），利文教科卫事业，旺相得奇为文明翰苑'),
        (('star', '日干', '天冲'), '平', '日干临天冲，利军警武职，旺相得奇仪威镇边疆'),
        (('star', '日干', '天禽'), '平', '日干临天禽（大吉之星），旺相得奇门可为百官元首、一把手'),
        (('star', '日干', '天英'), '平', '日干临天英，利文化科技演艺，旺相得吉格为鼎元之才'),
        (('star', '日干', '天柱'), '平', '日干临天柱，利言官谏职（纪检监察/律师/外交），有气者舌辩当世'),
        (('star', '日干', '天心'), '平', '日干临天心，利医药卫生职业，得地者为国柱之才'),
        (('star', '日干', '天任'), '平', '日干临天任（左辅），利农林水利职业，得地者田土仆马之福'),
        (('star', '日干', '天芮'), '凶', '日干临天芮（病星），休囚无妨，旺相得地恐为奸贪霸道之人'),
        (('star', '日干', '天蓬'), '凶', '日干临天蓬（大盗之星），休囚无妨，旺相得地胆大妄为'),
        (('men', '日干', '开'), '平', '日干临开门，宜文职仕途（开门有奇应是文职）'),
        (('men', '日干', '伤'), '平', '日干临伤门，宜武职军警（伤门得令定系虎臣）'),
        (('men', '日干', '生'), '平', '日干临生门，利经商求财（生门得奇石崇富足）'),
        (('men', '日干', '景'), '平', '日干临景门，利文化事业（景门合局丹青文明）'),
        (('men', '日干', '惊'), '平', '日干临惊门，宜口才职业（律师/教师/外交，惊门入式好辩之人）'),
        (('men', '日干', '休'), '平', '日干临休门，宜礼宾服务职（休门合奇礼宾首长）'),
        (('men', '日干', '杜'), '平', '日干临杜门，宜保密军警技术职（杜门得地保密军警）'),
        (('men', '日干', '死'), '平', '日干临死门，宜司法刑狱职（死门得奇职在司刑）'),
    ],
    '天气': [
        # 天气五分法（占雨/雪/雷/风/河水）已迁移至 _weather_duanfa，此处不再用通用规则
    ],
    '竞技': [
        (('rel', '地盘日干', '日干', '克'), '吉', '主队（地盘日干）克客队（天盘日干），主队胜（张志春实例评析口径：比赛以日干为用神）'),
        (('rel', '日干', '地盘日干', '克'), '凶', '客队（天盘日干）克主队（地盘日干），客队胜（张志春实例评析口径：比赛以日干为用神）'),
        (('rel', '地盘时干', '时干', '克'), '平', '参看时干口径（《神奇之门》原口径）：主队（地盘时干）克客队，主队占优'),
        (('rel', '时干', '地盘时干', '克'), '平', '参看时干口径（《神奇之门》原口径）：客队克主队，客队占优'),
        (('zhen', '伏吟'), '平', '大局伏吟，主队占优'),
        (('zhen', '反吟'), '平', '大局反吟，客队占优'),
    ],
    '军事': [
        (('rel', '值符', '庚', '克'), '吉', '主方（值符）克客方（庚），主胜'),
        (('rel', '庚', '值符', '克'), '凶', '客方（庚）克主方（值符），客胜'),
        (('rel', '值符', '庚', '生'), '平', '主客相生，可能讲和'),
        (('wang', '庚'), '凶', '客方（庚）旺相，敌方势强'),
        (('shuai', '庚'), '吉', '客方（庚）休囚，敌方势弱'),
        (('dilin', '庚', '丙'), '凶', '庚加丙（白入荧），贼必来'),
        (('dilin', '丙', '庚'), '吉', '丙加庚（荧入白），贼必去'),
        (('nei', '庚'), '凶', '庚（敌人）落内盘，敌人必来或入境不去'),
        (('wai', '庚'), '吉', '庚（敌人）落外盘，敌人不来或将去'),
        (('shen', '庚', '九天'), '凶', '敌人乘九天，大张声势、鸣鼓而进'),
        (('shen', '庚', '九地'), '平', '敌人乘九地，偃旗息鼓而来'),
        (('wang', '景门'), '吉', '景门（情报）旺相，信息属实'),
        (('deji', '景门'), '吉', '景门（情报）得奇，实信'),
        (('kong', '景门'), '凶', '景门（情报）空亡休囚，谣言'),
        (('rel', '值符', '开门', '生'), '吉', '值符（上级）生开门（计划/官长），计划部署得当'),
        (('rel', '庚', '开门', '克'), '凶', '庚（敌人）克开门（计划/官长），计划部署不当、损失惨重'),
    ],
    '合作': [
        (('rel', '时干', '日干', '生'), '吉', '对方（时干）生我方（日干），对我有利'),
        (('rel', '日干', '时干', '生'), '平', '我方生对方，对他方有利'),
        (('rel', '日干', '时干', '比和'), '平', '双方比和，公平合作'),
        (('rel', '时干', '日干', '克'), '凶', '对方克我方，对我不利'),
        (('kong', '六合'), '凶', '六合（中介/合作）空亡，合作难成或有诈'),
    ],
    '商战': [
        # —— 企业状况（开门=企业/店铺）——
        (('wang', '开门'), '吉', '企业（开门）旺相，经营状况好、规模大'),
        (('deji', '开门'), '吉', '企业（开门）得奇得吉格，效益好'),
        (('kong', '开门'), '凶', '企业（开门）空亡，停产或半停产'),
        (('mu', '开门'), '凶', '企业（开门）入墓，经营困顿、无作为'),
        (('rel', '开门', '日干', '生'), '吉', '企业（开门）生身，单位离不开本人、岗位稳固'),
        (('rel', '开门', '日干', '克'), '凶', '企业（开门）克身，单位不想要当事人'),
        (('rel', '日干', '开门', '克'), '平', '日干克开门，本人不愿在单位干'),
        # —— 计划（景门=计划/方案/策略）——
        (('kong', '景门'), '凶', '景门（计划）空亡，没有计划或制度缺失'),
        (('rel', '景门', '日干', '生'), '吉', '计划（景门）生身，计划能实施落实'),
        (('rel', '日干', '景门', '克'), '平', '日干克景门，计划经努力也能落实'),
        (('rel', '景门', '日干', '克'), '凶', '计划（景门）克身或格局凶，计划落实不了'),
        (('shen', '景门', '玄武'), '凶', '计划乘玄武，计划虚假不实、胡编乱造'),
        (('shen', '景门', '白虎'), '凶', '计划乘白虎，计划漏洞多'),
        (('shen', '景门', '九地'), '平', '计划乘九地，计划实施慢、内容陈旧'),
        # —— 资金（戊=资本）——
        (('wang', '戊'), '吉', '戊（资金）旺相，资金充足'),
        (('shuai', '戊'), '凶', '戊（资金）休囚，资金少'),
        (('kong', '戊'), '凶', '戊（资金）空亡，没有资金'),
        (('mu', '戊'), '凶', '戊（资金）入墓，资金被困、暂时短缺'),
        # —— 利润（生门）——
        (('rel', '生门', '日干', '生'), '吉', '生门（利润）生身，赚钱'),
        (('rel', '日干', '生门', '生'), '平', '日干生生门，经努力才能获利'),
        (('rel', '生门', '日干', '克'), '凶', '生门（利润）克身，破财、财来伤人'),
        (('kong', '生门'), '凶', '生门（利润）空亡，无利润或利润减半'),
        # —— 竞争对手/谈判对手（时干）——
        (('rel', '时干', '日干', '生'), '吉', '对手（时干）生我方，对我有利、可和谈'),
        (('rel', '时干', '日干', '克'), '凶', '对手（时干）克我方，对我不利'),
        (('rel', '日干', '时干', '比和'), '平', '双方比和，可和平相处'),
        (('shen', '时干', '六合'), '平', '时干乘六合，对方是谈判高手'),
        (('shen', '时干', '腾蛇'), '凶', '时干乘腾蛇，对方诡诈、事情缠绕'),
        (('shen', '时干', '玄武'), '凶', '时干乘玄武，投机欺骗、搞小动作、有偷摸贪污'),
        (('shen', '时干', '白虎'), '凶', '时干乘白虎，直爽或猖狂、气势逼人'),
        (('shen', '时干', '九地'), '凶', '时干乘九地，动作迟缓、效率低、固执'),
        (('shen', '时干', '值符'), '吉', '时干乘值符，为人正派、组织性强、干劲足'),
        (('shen', '时干', '九天'), '平', '时干乘九天，外向、大张旗鼓开拓市场'),
        (('shen', '时干', '太阴'), '凶', '时干乘太阴，暗地里行事、爱算计'),
        # —— 对手逢门逢星（杜新会）——
        (('men', '时干', '伤'), '凶', '对手逢伤门，对手强、厉害、不让人'),
        (('men', '时干', '杜'), '平', '对手逢杜门，悄悄办事、悄悄竞争'),
        (('men', '时干', '景'), '平', '对手逢景门，策略型/战术型对手'),
        (('men', '时干', '开'), '平', '对手逢开门，好办事、易同意'),
        (('men', '时干', '休'), '平', '对手逢休门，主退让、愿意讲和'),
        (('men', '时干', '生'), '平', '对手逢生门，主赢利'),
        (('star', '时干', '天辅'), '平', '对方乘天辅，文雅有层次、好说话'),
        (('star', '时干', '天芮'), '凶', '对方乘天芮，不好办'),
        (('star', '时干', '天冲'), '吉', '员工/对方乘天冲，工作效率高'),
        (('star', '时干', '天柱'), '凶', '员工/对方乘天柱，易发生工伤事故'),
        (('men', '日干', '杜'), '平', '日干逢杜门，本人不愿（买/干）'),
        (('mu', '时干'), '凶', '产品（时干）入墓，变质积压、销售时机不到'),
        # —— 主客攻守（庚加丙/丙加庚）——
        (('dilin', '庚', '丙'), '吉', '庚加丙（白入荧）：利客不利主，宜积极进攻、主动出击'),
        (('dilin', '丙', '庚'), '凶', '丙加庚（荧入白）：利主不利客，宜消极退守'),
        # —— 买卖时机（伏吟/反吟）——
        (('zhen', '伏吟'), '平', '大局伏吟，利于买货进货（守方有利）'),
        (('zhen', '反吟'), '平', '大局反吟，利于卖货出手（攻方有利）'),
        # —— 威胁（庚=仇人）——
        (('nei', '庚'), '凶', '庚（仇人/威胁）落内盘，威胁临近、必来'),
        (('wai', '庚'), '平', '庚（仇人/威胁）落外盘，威胁不实、光喊不来'),
    ],
    '官非': [
        (('rel', '值符', '日干', '克'), '凶', '官府（值符）克身，官非不利、受罚'),
        (('rel', '日干', '值符', '克'), '凶', '自身克官府，逞强招祸'),
        (('kong', '惊门'), '凶', '惊门（口舌）空亡，虚惊一场、是非难成实'),
    ],
    '出行': [
        (('rel', '时干', '日干', '生'), '吉', '所去之地（时干）生身，出行顺利'),
        (('rel', '日干', '时干', '克'), '平', '自身克所去之地，可出行但需克服阻碍'),
        (('rel', '时干', '日干', '克'), '凶', '所去之地克身，出行不顺'),
        (('deji', '日干'), '吉', '出行人得吉门吉格，出行顺遂'),
        (('rel', '所往方', '日干', '生'), '吉', '所往之方生身，出行顺利'),
        (('rel', '所往方', '日干', '比和'), '吉', '所往之方与身比和，出行顺利'),
        (('rel', '日干', '所往方', '克'), '平', '自身克所往之方，可出行但需克服阻碍'),
        (('rel', '所往方', '日干', '克'), '凶', '所往之方克身，出行不顺、有险'),
    ],
    '胎产': [
        (('shen', '天芮', '白虎'), '吉', '产母（天芮）乘白虎（血光神），生产速'),
        (('zhen', '伏吟'), '平', '伏吟，子恋母腹，胎稳而产迟'),
        (('tai', '克'), '平', '母（天芮）克胎儿之星，主产速；主子稍弱，得旺相吉格则无碍'),
        (('tai', '被生'), '平', '胎儿之星生母（天芮），子恋母腹、产迟'),
        (('tai', '被克'), '凶', '胎儿之星克母（天芮），子克母、母有凶险'),
        (('tai', '比和'), '吉', '母胎比和，胎安产顺'),
    ],
    '阳宅': [
        (('rel', '生门', '日干', '生'), '吉', '宅（生门）生人（日干），居住顺利、家业兴'),
        (('rel', '生门', '日干', '克'), '凶', '宅克人，居住不利、耗损'),
        (('kong', '生门'), '凶', '宅（生门）空亡，房宅不实或难成'),
        (('deji', '生门'), '吉', '宅得三奇吉格，房屋风水好'),
        (('ma',), '平', '时干临驿马，宅气不安稳、有迁动之象'),
        (('dilin', '己', '辛'), '凶', '己加辛（游魂入墓），旧坟白骨、不良气场'),
        # 《奇门与风水》第四节：日干/年命与时干（风水总纲）生克定宜居
        (('rel', '时干', '日干', '生'), '吉', '风水（时干）生人（日干），适宜居住'),
        (('rel', '时干', '日干', '比和'), '吉', '时干与日干比和，适合居住'),
        (('rel', '时干', '日干', '克'), '凶', '风水（时干）克人（日干），不宜居住'),
        (('rel', '日干', '时干', '生'), '凶', '日干生时干，风水泄主人精力财力，不宜久住'),
        (('rel', '日干', '时干', '克'), '平', '日干克时干，日干旺相能克住可在一定时段居住；休囚墓绝克不住则不宜居住'),
        (('rel', '时干', '年命', '生'), '吉', '风水（时干）生年命，宜居'),
        (('rel', '时干', '年命', '克'), '凶', '风水（时干）克年命，不宜居住'),
        (('rel', '戊', '日干', '生'), '吉', '阳宅（戊）生人（日干），宜居'),
        (('rel', '戊', '日干', '克'), '凶', '阳宅（戊）克人，不宜居住'),
        (('rel', '值符', '日干', '生'), '吉', '新宅（值符）生人，宜居'),
        (('rel', '值使', '日干', '生'), '吉', '旧宅（值使）生人，宜居'),
        (('mu', '时干'), '凶', '风水（时干）入墓，凶地不吉'),
        (('shen', '时干', '腾蛇'), '凶', '风水（时干）临腾蛇，虚惊怪异不良气场'),
        (('shen', '时干', '白虎'), '凶', '风水（时干）临白虎，有形冲煞凶煞气场'),
        (('shen', '时干', '玄武'), '凶', '风水（时干）临玄武，暗昧不良气场'),
        (('shen', '死门', '太阴'), '凶', '地气（死门）临太阴，阴气重'),
        (('star', '死门', '天芮'), '凶', '地气（死门）临天芮病星，风水上有毛病'),
        (('men', '年命', '死'), '凶', '年命临死门，此地不宜安养居住'),
        (('zhen', '反吟'), '凶', '大局反吟，风水总不祥（《奇门与风水》）'),
        (('zhen', '伏吟'), '凶', '大局伏吟，风水总不祥（《奇门与风水》）'),
    ],
    '阴宅': [
        (('rel', '死门', '日干', '生'), '吉', '阴宅（死门）生人（日干），风水吉、荫庇后人'),
        (('rel', '死门', '日干', '克'), '凶', '阴宅克人，风水凶'),
        (('kong', '死门'), '凶', '坟地（死门）空亡，不吉'),
        (('ma',), '平', '时干临驿马，气场不安、有迁动之象'),
        (('dilin', '己', '辛'), '凶', '己加辛（游魂入墓），旧坟白骨、不良气场'),
        # 《奇门与风水》第四节
        (('rel', '时干', '日干', '生'), '吉', '风水（时干）生人（日干），宜为阴宅'),
        (('rel', '时干', '日干', '克'), '凶', '风水（时干）克人，不宜'),
        (('rel', '时干', '年命', '生'), '吉', '风水（时干）生年命，荫庇后人'),
        (('rel', '时干', '年命', '克'), '凶', '风水（时干）克年命，不利后人'),
        (('rel', '己', '日干', '生'), '吉', '坟墓（己）生人，荫庇后人'),
        (('rel', '己', '日干', '克'), '凶', '坟墓（己）克人，风水凶'),
        (('kong', '己'), '凶', '坟墓（己）空亡，不吉'),
        (('mu', '时干'), '凶', '风水（时干）入墓，凶地不吉'),
        (('shen', '时干', '腾蛇'), '凶', '风水（时干）临腾蛇，虚惊怪异不良气场'),
        (('shen', '时干', '白虎'), '凶', '风水（时干）临白虎，有形冲煞'),
        (('shen', '时干', '玄武'), '凶', '风水（时干）临玄武，暗昧不良气场'),
        (('shen', '死门', '太阴'), '凶', '地气（死门）临太阴，阴气重'),
        (('star', '死门', '天芮'), '凶', '地气（死门）临天芮病星，风水上有毛病'),
        (('men', '年命', '死'), '凶', '年命临死门，风水凶'),
        (('zhen', '反吟'), '凶', '大局反吟，风水总不祥（《奇门与风水》）'),
        (('zhen', '伏吟'), '凶', '大局伏吟，风水总不祥（《奇门与风水》）'),
    ],
    '股市': [
        # —— 股民与股市生克（张志春《奇门与股市》）——
        (('rel', '时干', '日干', '生'), '吉', '股市（时干）生股民（日干），可操作、有财运'),
        (('rel', '时干', '日干', '比和'), '吉', '股市与股民（时干日干）比和，可操作'),
        (('rel', '时干', '日干', '克'), '凶', '股市克股民，不宜操作、易亏'),
        (('rel', '日干', '时干', '克'), '平', '股民（日干）克股市（时干），旺相能克住可获财'),
        (('rel', '生门', '日干', '生'), '吉', '利润（生门）生日干，炒股有利润'),
        (('rel', '生门', '年命', '生'), '吉', '利润（生门）生年命，命中有炒股之财'),
        # —— 八门走势（临时干/值使）——
        (('men', '时干', '开'), '吉', '股市临开门，底部筑底阶段，可分批建仓逢低吸纳'),
        (('men', '时干', '休'), '吉', '股市临休门，选股建仓待涨时机'),
        (('men', '时干', '生'), '吉', '股市临生门，上涨阶段主力闯关，涨幅较大'),
        (('men', '时干', '伤'), '平', '股市临伤门，快速冲高普涨，防冲高回落，宜短线'),
        (('men', '时干', '杜'), '平', '股市临杜门，顶部特征显露，宜逢高减仓落袋为安'),
        (('men', '时干', '景'), '平', '股市临景门，最后出货机会，宜短线见好就收'),
        (('men', '时干', '死'), '凶', '股市临死门，行情低迷连续下跌，不宜买入宜观望'),
        (('men', '时干', '惊'), '凶', '股市临惊门，下跌中反弹诱多，宜观望或卖出'),
        (('men', '值使', '伤'), '平', '值使临伤门，宜短线操作'),
        (('men', '值使', '杜'), '平', '值使临杜门，宜短线操作'),
        (('men', '值使', '景'), '平', '值使临景门，宜短线操作'),
        (('men', '值使', '死'), '凶', '值使临死门，宜观望或卖出'),
        (('men', '值使', '惊'), '凶', '值使临惊门，宜观望或卖出'),
        # —— 八神 ——
        (('shen', '时干', '白虎'), '凶', '股市临白虎，主亏损下跌、危险信号'),
        (('shen', '时干', '九天'), '吉', '股市临九天，快速冲高上升，利出货短线'),
        (('shen', '时干', '六合'), '吉', '股市临六合，温和上升，主大盘股综合板块'),
        (('shen', '时干', '九地'), '平', '股市临九地，慢稳囤积宜中长线；若临死惊二门则下跌时间持续较长'),
        (('shen', '时干', '玄武'), '平', '股市临玄武，投机性波动，利于超短线操作'),
        (('shen', '时干', '腾蛇'), '凶', '股市临腾蛇，变化无常上下跳动，消息虚假不实'),
        (('shen', '时干', '太阴'), '平', '股市临太阴，落宫旺相合局主上升，休囚失局主下跌，主力暗地行事'),
        # —— 盘局 ——
        (('zhen', '门伏吟'), '凶', '八门伏吟，不宜买入，可酌情考虑卖出（天显时格且时干生日干可买，但涨得慢）'),
        (('zhen', '门反吟'), '平', '八门反吟，宜快进快出'),
        (('zhen', '反吟'), '平', '大局反吟，宜快进快出'),
        (('zhen', '伏吟'), '平', '大局伏吟，宜观望待机而动'),
    ],
    '择吉': [
        (('zhen', '星伏吟'), '凶', '九星伏吟，大局宜静不宜动，择吉用事（动土/出行/开业）不利'),
        (('chong', '时干', '日干'), '凶', '时干冲克日干，此日此时不利用事'),
        (('chong', '日干', '年干'), '凶', '日干冲太岁（年干），此日大凶不能用'),
        (('chong', '年命', '年干'), '凶', '当事人年命冲太岁，此日大凶不能用（高级班笔记例二十二）'),
        (('kong', '日干'), '凶', '日干落宫空亡，不利用事；若落宫旺相（假空）尚可用，休囚（真空）大凶'),
        (('kong', '时干'), '凶', '时干落宫空亡，用事不成；若落宫旺相（假空）尚可用，休囚（真空）大凶'),
        (('shen', '日干', '白虎'), '凶', '白虎乘日干，用事伤人'),
        (('shen', '日干', '腾蛇'), '凶', '腾蛇乘日干，用事生怪异虚惊'),
        (('shen', '日干', '玄武'), '凶', '玄武乘日干，用事有暗昧损耗'),
    ],
}

# 择吉细分（高级班笔记第五讲）：造葬看死门（坟地），阳宅看生门（坐山）；裸词'动土/庆典'不归子类
ZEJI_SUB_KEYWORDS = [
    ('造葬', ('坟', '葬', '墓', '下葬', '阴宅', '祖坟', '骸骨')),
    ('阳宅', ('宅', '房子', '房', '搬家', '搬迁', '入宅', '入住', '建房', '盖房', '置业')),
]

ZEJI_SUB_RULES = {
    '造葬': [
        (('kong', '死门'), '凶', '坟地（死门）空亡，造葬择吉不利'),
        (('xingke', '死门'), '凶', '死门宫天盘星克地盘本星，造葬天地两盘相克不吉'),
    ],
    '阳宅': [
        (('chong', '生门', '日干'), '凶', '生门冲克日干，阳宅择吉不利'),
        (('kong', '生门'), '凶', '坐山（生门）空亡，地理择吉不成'),
    ],
}

# 求财细分（张志春：交易/投资/买货/卖货/房地产/开店/合伙/借贷/放贷/讨债）
QIUCai_SUB_KEYWORDS = [
    ('讨债', ('讨债', '要账', '催款', '追债')),
    ('放贷', ('放贷', '放款', '放债')),
    ('借贷', ('借钱', '贷款', '借款', '借贷', '融资')),
    ('合伙', ('合伙', '合资', '合办')),
    ('开店', ('开店', '店铺', '门面', '商铺', '商店', '商城', '商场', '开业', '门市')),
    ('房地产', ('房地产', '买地', '卖地', '地皮', '置业', '炒房')),
    ('卖货', ('卖货', '出货', '销售', '推销', '甩卖')),
    ('买货', ('买货', '进货', '采购', '订货')),
    ('投资', ('投资', '参股', '入股')),
    ('交易', ('交易', '买卖', '购买', '出售', '成交')),
]

QIUCai_SUB_RULES = {
    '交易': [
        (('rel', '日干', '时干', '生'), '平', '日干（买主）生时干（卖主/货），利卖方'),
        (('rel', '时干', '日干', '生'), '吉', '时干生日干，利买方（我）'),
        (('rel', '日干', '时干', '克'), '平', '日干克时干，买主（我）不愿要'),
        (('rel', '时干', '日干', '克'), '平', '时干克日干，卖主不愿卖'),
        (('same', '日干', '时干'), '吉', '日干时干比和，公平交易、可成交'),
        (('kong', '时干'), '凶', '时干（对方/货）空亡，交易不成'),
        (('kong', '日干'), '凶', '日干（我）空亡，交易不成'),
        (('rel', '六合', '日干', '生'), '平', '六合（经纪人）生日干，经纪人偏向买主'),
        (('rel', '六合', '时干', '生'), '平', '六合生时干，经纪人偏向卖主'),
        (('kong', '六合'), '凶', '六合（经纪人）空亡，必有奸诈欺瞒之事'),
    ],
    '投资': [
        (('rel', '生门', '戊', '生'), '吉', '生门（利息）生戊（资本），获倍利'),
        (('rel', '生门', '戊', '比和'), '吉', '生门与戊比和，得中利'),
        (('rel', '生门', '戊', '克'), '凶', '生门克戊且逢凶格，必赔本'),
        (('rel', '戊', '生门', '生'), '平', '戊（资本）生生门，添资仍可获利'),
        (('kong', '生门'), '凶', '生门空亡，无利润'),
    ],
    '买货': [
        (('wang', '时干'), '吉', '时干（货）旺相得吉，货的质量好'),
        (('rel', '时干', '日干', '生'), '吉', '货（时干）生身（日干），好货孬货终有利'),
        (('rel', '时干', '日干', '克'), '凶', '货克身，或货空亡墓绝，无利'),
        (('kong', '时干'), '凶', '货（时干）空亡，无货或货不实'),
    ],
    '卖货': [
        (('rel', '值使', '值符', '生'), '吉', '值使（买方）生值符（卖方），可卖出'),
        (('rel', '值使', '值符', '比和'), '吉', '值符值使比和，可卖出'),
        (('rel', '值符', '值使', '生'), '平', '值符生值使，卖不出'),
        (('rel', '值符', '值使', '克'), '平', '值符克值使，卖不出'),
        (('rel', '时干', '生门', '生'), '吉', '货（时干）生利润（生门），可获利'),
        (('rel', '时干', '日干', '克'), '凶', '货克身（日干），必赔本'),
    ],
    '房地产': [
        (('rel', '生门', '值符', '生'), '吉', '宅（生门）生值符（买主），买后发达'),
        (('rel', '死门', '值符', '生'), '吉', '地（死门）生值符，买地有利'),
        (('rel', '生门', '值符', '克'), '凶', '宅克值符（买主），买后破败'),
        (('rel', '死门', '值符', '克'), '凶', '地克值符，买地不利'),
        (('deji', '生门'), '吉', '宅得三奇吉格，房宅好'),
    ],
    '开店': [
        (('rel', '开门', '日干', '生'), '吉', '开门（店铺）生身（日干），开店大吉大利'),
        (('rel', '开门', '日干', '克'), '凶', '开门（店铺）克身，开店破财'),
        (('kong', '开门'), '凶', '开门（店铺）空亡，开不成或停产'),
        (('deji', '开门'), '吉', '店铺得奇得吉格，生意兴隆'),
    ],
    '合伙': [
        (('rel', '时干', '日干', '生'), '吉', '对方（时干）生我方（日干），对我有利'),
        (('rel', '日干', '时干', '生'), '平', '我方生对方，对他方有利'),
        (('rel', '日干', '时干', '比和'), '平', '双方比和，公平合伙'),
        (('rel', '时干', '日干', '克'), '凶', '对方克我方，对我不利'),
        (('rel', '日干', '时干', '克'), '平', '我方克对方，对他不利'),
    ],
    '借贷': [
        (('rel', '值符', '值使', '生'), '吉', '值符（银行/物主）生值使（借贷人），可借到'),
        (('rel', '值使', '值符', '克'), '吉', '值使克值符，可借到'),
        (('rel', '值符', '值使', '克'), '凶', '值符克值使，借不到'),
        (('rel', '值使', '值符', '生'), '凶', '值使生值符，借不到'),
        (('kong', '值符'), '凶', '值符（物主/银行）空亡，借贷不成'),
        (('kong', '值使'), '凶', '值使（借贷人）空亡，借贷不成'),
    ],
    '放贷': [
        (('rel', '值符', '天乙', '克'), '吉', '值符（银行）克天乙（借贷人），本息可还'),
        (('rel', '天乙', '值符', '生'), '吉', '天乙生值符，本息全还'),
        (('rel', '值符', '天乙', '生'), '凶', '值符生天乙，放款有去无回'),
    ],
    '讨债': [
        (('rel', '伤门', '天乙', '克'), '平', '伤门（讨债人）克天乙（欠债人），实心去讨'),
        (('rel', '伤门', '值符', '生'), '吉', '伤门生值符且克天乙，能讨回'),
        (('rel', '伤门', '天乙', '生'), '凶', '伤门生天乙、克值符，讨不回'),
        (('rel', '天乙', '值符', '生'), '吉', '天乙（欠债人）生值符（债主），本息可还'),
    ],
}


def _qiucai_subtype(question):
    """求财细分识别：返回子项名或 None"""
    for name, kws in QIUCai_SUB_KEYWORDS:
        if any(k in question for k in kws):
            return name
    return None


def _zeji_subtype(question):
    """择吉细分识别：造葬（死门/坟地）或阳宅（生门/坐山），裸词不归子类"""
    for name, kws in ZEJI_SUB_KEYWORDS:
        if any(k in question for k in kws):
            return name
    return None


def _nei_palaces(dun):
    """张志春内外盘：阳遁内盘 1/8/3/4（左半圈）、外盘 9/2/7/6；阴遁相反"""
    return {1, 8, 3, 4} if dun == '阳' else {9, 2, 7, 6}


def _eval_cond(r, a, cond):
    """解释专项断法条件元组，返回布尔"""
    t = cond[0]
    if t == 'rel':
        _, x, y, want = cond
        return _gong_rel(_ys_gong(r, x), _ys_gong(r, y)) == want
    if t == 'chong':
        _, x, y = cond
        gx, gy = _ys_gong(r, x), _ys_gong(r, y)
        return gx is not None and gy is not None and OPPOSITE.get(gx) == gy
    if t == 'same':
        _, x, y = cond
        gx, gy = _ys_gong(r, x), _ys_gong(r, y)
        return gx is not None and gx == gy
    if t == 'shen':
        _, x, name = cond
        g = _ys_gong(r, x)
        if g is None or g == 5:
            return False
        idx = {p['number']: p for p in r['palaces']}
        p = idx.get(g)
        return p is not None and p['deity'] == name
    if t == 'men':
        _, x, name = cond
        g = _ys_gong(r, x)
        if g is None or g == 5:
            return False
        idx = {p['number']: p for p in r['palaces']}
        p = idx.get(g)
        return p is not None and p['door'] == name
    if t == 'star':
        _, x, name = cond
        g = _ys_gong(r, x)
        if g is None or g == 5:
            return False
        idx = {p['number']: p for p in r['palaces']}
        p = idx.get(g)
        return p is not None and p['star'] == name
    if t == 'dilin':
        _, x, y = cond
        g = _ys_gong(r, x)
        if g is None or g == 5:
            return False
        idx = {p['number']: p for p in r['palaces']}
        p = idx.get(g)
        return p is not None and p['earth_stem'] == y
    if t == 'xingke':
        # 造葬择吉：用神落宫天盘星五行克该宫地盘本星五行（书：天柱落震宫克地盘天冲）
        g = _ys_gong(r, cond[1])
        if g is None or g == 5:
            return False
        idx = {p['number']: p for p in r['palaces']}
        p = idx.get(g)
        if p is None:
            return False
        di_star = STAR_PALACE.get(g)
        return di_star is not None and _wx_rel(STAR_WX[p['star']], STAR_WX[di_star]) == '克'
    if t == 'kong':
        g = _ys_gong(r, cond[1])
        return g in set(a['day_kong_gong']) or g in set(a['hour_kong_gong'])
    if t == 'kong_zhen':
        _, ys, kind = cond
        g = _ys_gong(r, ys)
        if g is None:
            return False
        return (g in set(a['day_kong_gong']) or g in set(a['hour_kong_gong'])) and any(kind in z for z in a['zhen'])
    if t == 'mu':
        g = _ys_gong(r, cond[1])
        if g is None:
            return False
        idx = {p['number']: p for p in r['palaces']}
        p = idx.get(g)
        h = (p['heaven_stem'] or '')[0] if p and p['heaven_stem'] else None
        if h is None or GAN_MU.get(h) != g:
            return False
        # 区分入墓/入库：月令休囚才为真入墓，旺相为入库（暂困，不按墓断）
        return _gan_wang_shuai(h, ZHI.index(a['month_zhi'])) == '休囚'
    if t == 'genglin':
        # 庚临年月日时干：庚落宫的天盘干或地盘干为对应天干（张志春庚格口径）
        # 排除条件（《开悟之门》）：庚格宫逢时旬空亡不为格；庚宫含乙（乙庚合贪合忘克）不为格
        _, x = cond
        g = _ys_gong(r, '庚')
        fp = r.get('four_pillars')
        if g is None or g == 5 or not fp:
            return False
        if g in set(a['hour_kong_gong']):
            return False
        idx = {p['number']: p for p in r['palaces']}
        p = idx.get(g)
        if p is None or '乙' in (p['heaven_stem'] or '') or '乙' in (p['earth_stem'] or ''):
            return False
        idx_map = {'年干': fp['year'][0], '月干': fp['month'][0], '日干': fp['day'][0], '时干': fp['hour'][0]}
        tg = idx_map.get(x)
        if tg is None:
            return False
        target = tg
        return target in (p['heaven_stem'] or '') or target in (p['earth_stem'] or '')
    if t == 'gengge':
        # 庚格计数：庚落宫天盘/地盘干为年月日时干的个数（两庚格必破且快）
        # 排除条件同 genglin：空亡不为格、乙庚同宫不为格
        n = 0
        gg = _ys_gong(r, '庚')
        fp = r.get('four_pillars')
        if gg is not None and gg != 5 and fp:
            idx = {p['number']: p for p in r['palaces']}
            p = idx.get(gg)
            if p is not None:
                if gg in set(a['hour_kong_gong']):
                    return False
                if '乙' in (p['heaven_stem'] or '') or '乙' in (p['earth_stem'] or ''):
                    return False
                hs = p['heaven_stem'] or ''
                es = p['earth_stem'] or ''
                for ti in (fp['year'][0], fp['month'][0], fp['day'][0], fp['hour'][0]):
                    if ti in hs or ti in es:
                        n += 1
        return n >= cond[1]
    if t == 'nei':
        return _ys_gong(r, cond[1]) in _nei_palaces(r['dun'])
    if t == 'at':
        _, x, g = cond
        return _ys_gong(r, x) == g
    if t == 'wai':
        g = _ys_gong(r, cond[1])
        return g is not None and g not in _nei_palaces(r['dun'])
    if t == 'nei2':
        gx = _ys_gong(r, cond[1])
        gy = _ys_gong(r, cond[2])
        inner = _nei_palaces(r['dun'])
        return gx in inner and gy in inner
    if t == 'wang':
        x = cond[1]
        gan = _ys_gan(r, x)
        if gan:
            # 天干用神按落宫十二长生（张志春：丁落7宫为长生、乙落4宫为沐浴，得地利看落宫生旺死绝）
            g = _ys_gong(r, x)
            return g is not None and _gan_gong_changsheng(gan, g) == '旺相'
        g = _ys_gong(r, x)
        return g is not None and _wang_state(GONG_WX[g], a['month_wx']) in ('旺', '相')
    if t == 'shuai':
        x = cond[1]
        gan = _ys_gan(r, x)
        if gan:
            g = _ys_gong(r, x)
            return g is not None and _gan_gong_changsheng(gan, g) == '休囚'
        g = _ys_gong(r, x)
        return g is not None and _wang_state(GONG_WX[g], a['month_wx']) in ('休', '囚', '死')
    if t == 'deji':
        return _deji(r, a, cond[1])
    if t == 'zhen':
        return any(cond[1] in z for z in a['zhen'])
    if t == 'tai':
        # 胎产：天芮(母)五行 对 坤宫天盘星(胎儿)五行 的关系
        star = _kun_tianpan_star(r)
        if star is None:
            return False
        return _wx_rel(STAR_WX['天芮'], STAR_WX[star]) == cond[1]
    if t == 'ma':
        # 驿马：时干天盘落宫 == 驿马宫
        return _ys_gong(r, '时干') == _yima_gong(r)
    return False


def _cond_weight(cond):
    """条件权重：受制/落空(3) > 用神生克(2) > 旺衰得奇乘神(1)，用于消解矛盾结论"""
    t = cond[0]
    if t in ('kong', 'mu', 'zhen', 'kong_zhen', 'gengge'):
        return 3
    if t in ('rel', 'chong', 'same', 'shen', 'men', 'star', 'tai', 'dilin', 'xingke'):
        return 2
    return 1


def _weather_duanfa(r, a):
    """天气五分法（张志春《神奇之门》天气章）：占雨（天柱=雨师/天蓬=水神）、
    占雪（天心/天柱）、占雷（天冲/伤门）、占风（天辅）、占河水（天蓬/休门）。
    返回与通用规则同构的 conclusions 列表。"""
    idx = {p['number']: p for p in r['palaces']}
    res = []

    def add(jx, say, hit, weight):
        res.append({'jx': jx, 'say': say, 'hit': hit, 'weight': weight})

    def gong(ys):
        return _ys_gong(r, ys)

    def tian(g):
        p = idx.get(g) if g is not None else None
        return (p['heaven_stem'] or '')[0] if p and p['heaven_stem'] else None

    def di(g):
        p = idx.get(g) if g is not None else None
        return (p['earth_stem'] or '')[0] if p and p['earth_stem'] else None

    def men(g):
        p = idx.get(g) if g is not None else None
        return p['door'] if p else None

    def shen(g):
        p = idx.get(g) if g is not None else None
        return p['deity'] if p else None

    # —— 占雨 ——
    # 冬季（亥子丑月）雪、其余季节雨——用于切分天柱在乾兑（6/7宫）的雨雪重叠
    winter = ZHI.index(a['month_zhi']) in (10, 0, 1)
    rain_ok = False
    for star in ('天柱', '天蓬'):
        g = gong(star)
        if g is None:
            continue
        tg = tian(g)
        if tg in ('壬', '癸') and g == 2:
            add('雨', f'{star}乘{tg}落坤2宫，密云不雨', True, 2)
        elif tg in ('壬', '癸') and g in (1, 3, 6, 7):
            if star == '天柱' and g in (6, 7) and winter:
                continue  # 天柱乘壬癸落乾兑，冬季归雪（见占雪）
            rain_ok = True
            add('雨', f'{star}乘{tg}游{g}宫，主有雨', True, 2)
            if tg == '壬':
                add('雨', '临壬，主大雨', True, 1)
            else:
                add('雨', '临癸，主小雨', True, 1)
            if g == 3:
                add('雨', f'{star}临震3宫，龙登雷门，主雷阵雨', True, 1)
            if men(g) == '伤':
                add('雨', f'{star}临伤门乘{tg}，主雷阵雨', True, 1)
            if shen(g) == '螣蛇':
                add('雨', f'{star}临螣蛇，主闪电', True, 1)
    if any('反吟' in z for z in a['zhen']):
        rain_ok = True
        add('雨', '大局反吟，主有雨且来得快、停得快', True, 2)
    if not rain_ok:
        add('雨', '天柱、天蓬均不乘壬癸，主无雨', True, 2)

    # —— 占雪 ——
    snow_ok = False
    for star in ('天心', '天柱'):
        g = gong(star)
        if g is None:
            continue
        tg = tian(g)
        if tg in ('壬', '癸') and g in (6, 7):
            if star == '天柱' and not winter:
                continue  # 天柱乘壬癸落乾兑，非冬季归雨（见占雨）
            snow_ok = True
            add('雪', f'{star}乘{tg}游{g}宫（乾兑），主雪', True, 2)
    if not snow_ok:
        add('雪', '天心、天柱不乘壬癸游乾兑，主无雪', True, 2)

    # —— 占雷 ——
    if r['fu_star'] == '天冲':
        sg = gong('伤')
        if sg in (4, 6) or (sg is not None and shen(sg) == '螣蛇'):
            add('雷', '天冲为值符，伤门落乾/巽或临螣蛇，主雷', True, 2)
        else:
            add('雷', '天冲为值符，但伤门不落乾巽、不临螣蛇，雷不明显', True, 1)

    # —— 占风 ——
    gf = gong('天辅')
    if gf is not None:
        direction = GUA_XIANG[gf]['direction']
        add('风', f'天辅落{gf}宫，主{direction}风', True, 2)
        tg, dg = tian(gf), di(gf)
        if tg == '辛' and dg == '乙':
            add('风', '天辅临辛+乙（虎猖狂），主大风', True, 1)
        if tg == '丙' and dg == '戊':
            add('风', '天辅临丙+戊（鸟跌穴），主无风', True, 1)
        if shen(gf) in ('螣蛇', '玄武'):
            add('风', '天辅乘螣蛇/玄武，风力时大时小', True, 1)

    # —— 占河水 ——
    for ys in ('天蓬', '休门'):
        g = gong(ys)
        if g is None:
            continue
        tg, dg = tian(g), di(g)
        if tg == '庚' or dg == '庚':
            if (tg in ('壬', '癸') or dg in ('壬', '癸')) and shen(g) == '螣蛇':
                add('河水', f'{ys}临庚格带壬癸乘螣蛇，主大洪水将至', True, 2)
            elif g in (2, 5, 8):
                add('河水', f'{ys}临庚格但落2/5/8宫，洪水立消或不涨', True, 1)
            else:
                add('河水', f'{ys}临庚格，河水发涨但不至于决堤', True, 2)

    # —— 地域修正（书：生活的区域不同，雨量程度不同；南方雨偏大、北方雨偏小）——
    dir_g = r.get('direction_gong')
    if dir_g is not None:
        if dir_g == 9:
            add('地域', '求测地偏南（离火、南方湿润），雨量偏大（书：癸雨在南方为中雨）', True, 1)
        elif dir_g == 1:
            add('地域', '求测地偏北（坎水、北方干燥），雨量偏小（书：癸雨在北方为小雨）', True, 1)
        else:
            add('地域', f'求测地方位{dir_g}宫（{GUA_XIANG[dir_g]["gua"]}），书里未给该方位的雨量修正规则，仅作方位参考', True, 1)

    return res


def _zhuanxiang_duanfa(d):
    """专项断法：按事项类别套用张志春分类断法规则，产出结构化结论"""
    r, a = d['r'], d['a']
    cat = d['category']
    rules = list(ZHUANXIANG_RULES.get(cat, []))
    subtype = None
    if cat == '求财':
        subtype = _qiucai_subtype(d['question'])
        if subtype:
            rules += QIUCai_SUB_RULES.get(subtype, [])
    if cat == '择吉':
        zsubtype = _zeji_subtype(d['question'])
        if zsubtype:
            rules += ZEJI_SUB_RULES.get(zsubtype, [])
    if cat == '天气':
        conclusions = _weather_duanfa(r, a)
    else:
        conclusions = []
        for cond, jx, say in rules:
            try:
                hit = _eval_cond(r, a, cond)
            except Exception:
                hit = False
            conclusions.append({'jx': jx, 'say': say, 'hit': hit, 'weight': _cond_weight(cond)})

    # 按权重拆分：决定性(weight>=2) 与 程度参考(weight==1)，避免「破财」与「财星旺相」并列矛盾
    hit = [c for c in conclusions if c['hit']]
    primary = [c for c in hit if c['weight'] >= 2]
    degree = [c for c in hit if c['weight'] < 2]

    # 自动取象信息（方向/部位/类象，确定性输出）
    info = []
    info.append('取用神：' + ZHUANXIANG_YONGSHEN.get(cat, '日干为主、值符为辅'))
    if subtype:
        info.append(f'求财细分：{subtype}（按张志春{subtype}断法）')
    if cat == '择吉':
        jc, dao = r.get('jianchu', (None, None))
        if jc:
            info.append(f'建除十二星：该日为{jc}日（{dao}），宜忌：{JIANCHU_YI[jc]}——仅作参照，主要看奇门局（《奇门与择吉》）')
    if cat == '疾病':
        g = _ys_gong(r, '天芮')
        if g is not None:
            info.append(f'病星天芮落{g}宫（{GUA_XIANG[g]["gua"]}），部位类象：{GUA_XIANG[g]["body"]}')
    if cat == '寻人':
        g = _ys_gong(r, '六合')
        if g is not None:
            info.append(f'六合落{g}宫，走失方向主{ GUA_XIANG[g]["direction"] }方')
        gd = _ys_gong(r, '杜门')
        if gd is not None:
            info.append(f'杜门落{gd}宫，若系潜逃，躲藏方向主{ GUA_XIANG[gd]["direction"] }方')
        if r.get('nianming_gan'):
            gm = _ys_gong(r, '年命')
            if gm is not None:
                info.append(f'年命（本命）落{gm}宫，最终落脚方向主{ GUA_XIANG[gm]["direction"] }方')
    if cat == '失物':
        g = _ys_gong(r, '时干')
        if g is not None:
            info.append(f'失物（时干）落{g}宫（{GUA_XIANG[g]["gua"]}），所在类象：{GUA_XIANG[g]["place"]}')
    if cat == '婚姻':
        gy = _ys_gong(r, '乙')
        gg = _ys_gong(r, '庚')
        if gy is not None:
            info.append(f'女方（乙）落{gy}宫（{GUA_XIANG[gy]["gua"]}），性情类象：{GUA_XIANG[gy]["person"]}')
        if gg is not None:
            info.append(f'男方（庚）落{gg}宫（{GUA_XIANG[gg]["gua"]}），性情类象：{GUA_XIANG[gg]["person"]}')
    if cat == '天气':
        parts = []
        for star, kw in (('天英', '晴'), ('天柱', '雨'), ('天蓬', '雨'), ('天辅', '风')):
            g = _ys_gong(r, star)
            if g is not None:
                st = _star_wang_fei(STAR_WX[star], GONG_WX[g])
                parts.append(f'{star}（{STAR_WEATHER[star]}）落{g}宫{st}')
        if parts:
            info.append('气象星落宫状态：' + '；'.join(parts))
    if cat == '竞技':
        gz = _ys_gong(r, '地盘日干')
        gk = _ys_gong(r, '日干')
        if gz is not None:
            info.append(f'主队（地盘日干）落{gz}宫（{GUA_XIANG[gz]["gua"]}）')
        if gk is not None:
            info.append(f'客队（天盘日干）落{gk}宫（{GUA_XIANG[gk]["gua"]}）')
        gz2 = _ys_gong(r, '地盘时干')
        gk2 = _ys_gong(r, '时干')
        if gz2 is not None and gk2 is not None:
            info.append(f'参考时干口径：主队落{gz2}宫、客队落{gk2}宫')
    if cat == '出行' and r.get('direction_gong'):
        g = r['direction_gong']
        info.append(f'所往之方：{GUA_XIANG[g]["direction"]}（{GUA_XIANG[g]["gua"]}）落{g}宫')
    if cat == '人生':
        # 大运八宫（《奇门与四柱》：八宫摹拟120岁，一宫15年，自生年支宫顺行，不分男女阴阳遁）
        idx = {p['number']: p for p in r['palaces']}
        year_zhi = r['four_pillars']['year'][1]
        start = ZHI_GONG.get(year_zhi)
        if start is not None:
            si = SHUN.index(start)
            segs = []
            for k in range(8):
                g = SHUN[(si + k) % 8]
                segs.append(f'{GUA_XIANG[g]["gua"]}{g}宫({k * 15 + 1}-{k * 15 + 15}岁,{idx[g]["door"]})')
            info.append('大运八宫（一宫15年，自生年支宫顺行，以八门为主）：' + ' → '.join(segs))
        # 事业发展有利方位（开休生三吉门落宫；落空取对冲宫）
        fangs = []
        for door_name in ('开', '休', '生'):
            gd = _ys_gong(r, door_name + '门')
            if gd is None:
                continue
            if gd in set(a['hour_kong_gong']):
                opp = OPPOSITE.get(gd)
                fangs.append(f'{door_name}门落{gd}宫逢空，取对冲{GUA_XIANG[opp]["direction"]}方')
            else:
                fangs.append(f'{door_name}门落{gd}宫，利{GUA_XIANG[gd]["direction"]}方')
        if fangs:
            info.append('事业发展有利方位（开休生三吉门）：' + '；'.join(fangs))
    return {'yongshen_guide': ZHUANXIANG_YONGSHEN.get(cat, ''),
            'conclusions': conclusions, 'primary': primary, 'degree': degree, 'info': info}


def _auto_judge(d):
    """基于用神落宫状态自动综合吉凶（规则化打分，供 AI 细化）"""
    r, a = d['r'], d['a']
    month_wx = a['month_wx']
    JI_MEN = ('开', '休', '生')
    XIONG_MEN = ('死', '惊', '伤')
    JI_STAR = ('天辅', '天禽', '天心', '天任')
    XIONG_STAR = ('天蓬', '天芮', '天柱', '天英')
    JI_SHEN = ('值符', '太阴', '六合')
    XIONG_SHEN = ('腾蛇', '白虎', '玄武')

    def wang_shuai(gua_wx):
        """宫五行相对月令的旺相休囚死"""
        if gua_wx == month_wx:
            return '旺', 2
        if _WX_SHENG[month_wx] == gua_wx:
            return '相', 1
        if _WX_SHENG[gua_wx] == month_wx:
            return '休', 0
        if _WX_KE[gua_wx] == month_wx:
            return '囚', -1
        if _WX_KE[month_wx] == gua_wx:
            return '死', -2
        return '平', 0

    total = 0
    favorable, unfavorable = [], []
    seen = set()

    for s in d['zhu_states']:
        key = (s['yongshen'], s['gong'])
        if key in seen:
            continue
        seen.add(key)
        g = s['gong']
        gua_wx = s['wx']
        ws, wscore = wang_shuai(gua_wx)
        total += wscore
        favorable.append(f'用神{s["yongshen"]}落{g}宫（{s["gua"]}/{gua_wx}），月令{month_wx}下为「{ws}」')

        if s['door'] in JI_MEN:
            total += 2
            favorable.append(f'{s["door"]}门为吉门，主通达/生机/和顺')
        elif s['door'] in XIONG_MEN:
            total -= 2
            unfavorable.append(f'{s["door"]}门为凶门，主阻滞/伤灾/惊恐')

        if s['star'] in JI_STAR:
            total += 1
        elif s['star'] in XIONG_STAR:
            total -= 1
            unfavorable.append(f'{s["star"]}星为凶星')

        if s['deity'] in JI_SHEN:
            total += 1
        elif s['deity'] in XIONG_SHEN:
            total -= 1
            unfavorable.append(f'{s["deity"]}神为凶神')

        if s['tags'].get('kong_wang'):
            total -= 2
            unfavorable.append(f'{s["yongshen"]}宫空亡，所测之事虚而不实、难成或落空')
        if s['tags'].get('ru_mu'):
            total -= 1
            unfavorable.append(f'{s["yongshen"]}入墓，力量受收藏，事多阻滞')
        if s['tags'].get('men_po'):
            total -= 1
            unfavorable.append(f'{s["yongshen"]}宫门迫，受制难成')
        if s['tags'].get('ji_xing'):
            total -= 1
            unfavorable.append(f'{s["yongshen"]}宫击刑，主刑伤反复')
        if s['tags'].get('de_shi'):
            total += 1
            favorable.append(f'{s["yongshen"]}三奇得使，谋事得助')
        if s['tags'].get('yu_nv'):
            total += 1
            favorable.append('玉女守门，婚喜文书吉')

    # 格局：主用神宫对应的吉凶格
    for pt in a['patterns']:
        if any(s['gong'] == pt['gong'] for s in d['zhu_states']):
            if pt['ji_xiong'] == '吉':
                total += 2
                favorable.append(f'{pt["name"]}（{pt["gong"]}宫）：{pt["text"]}')
            else:
                total -= 2
                unfavorable.append(f'{pt["name"]}（{pt["gong"]}宫）：{pt["text"]}')

    # 值符值使
    if '凶' in a['fu_relation']:
        total -= 1
        unfavorable.append(a['fu_relation'])

    # 伏吟反吟
    for z in a['zhen']:
        total -= 1
        unfavorable.append(z + '，主迟滞/反复')

    if total > 2:
        overall = '偏吉'
    elif total < -2:
        overall = '偏凶'
    else:
        overall = '平（吉凶参半，成败看用神细节）'

    return {'score': total, 'overall': overall,
            'favorable': favorable, 'unfavorable': unfavorable}


def _render_duangua(d):
    """渲染完整断卦报告文本"""
    r, a = d['r'], d['a']
    fp = r['four_pillars']
    lines = []
    lines.append('【起局信息】')
    lines.append(f"公历：{d['time']}")
    lines.append(f"四柱：{fp['year']}年 {fp['month']}月 {fp['day']}日 {fp['hour']}时")
    lines.append(f"定局：{r['dun']}遁 {r['ju']}局（{r['yuan']}元，{r['jieqi']}）")
    lines.append(f"值符 {r['fu_star']} 落{r['fu_gong_actual']}宫（本宫{r['fu_gong']}） · "
                 f"值使 {r['fu_door']} 落{r['fu_door_actual_gong']}宫")
    lines.append('')
    lines.append('【九宫盘】')
    for p in r['palaces']:
        lines.append(f"宫{p['number']} 地={p['earth_stem']} 天={p['heaven_stem']} "
                     f"星={p['star']} 门={p['door']} 神={p['deity']}")
    lines.append('')
    lines.append('【断法定式】')
    lines.append(f"月令：{a['month_zhi']}月（{a['month_wx']}）")
    lines.append(f"旬空：日干空 {a['day_kong_gong']} 宫 · 时干空 {a['hour_kong_gong']} 宫")
    lines.append(f"值符值使：{a['fu_relation']}")
    if a['zhen']:
        lines.append('盘局：' + '、'.join(a['zhen']))
    if a['patterns']:
        lines.append('格局：')
        for pt in a['patterns']:
            lines.append(f"  [{pt['ji_xiong']}] {pt['name']}（{pt['gong']}宫）：{pt['text']}")
    if a['special']:
        lines.append('特殊格局：')
        for pt in a['special']:
            lines.append(f"  [{pt['ji_xiong']}] {pt['name']}（{pt['gong']}宫）：{pt['text']}")
    lines.append('')
    lines.append('【用神分析】')
    lines.append(f"所占之事：{d['question']}（类别：{d['category']}）")
    lines.append(f"主用神：{'、'.join(d['zhu_yongshen'])}")
    lines.append(f"辅用神：{'、'.join(d['fu_yongshen'])}")
    for s in d['zhu_states']:
        lines.append(f"  ▸{s['desc']} → 落{s['gong']}宫（{s['gua']}/{s['wx']}/{s['direction']}）"
                     f" 星{s['star']} 门{s['door']} 神{s['deity']}")
        if s['ke_ying']:
            lines.append(f"    克应：{s['ke_ying']}")
        other_tags = {k: v for k, v in s['tags'].items() if k != 'ke_ying'}
        if other_tags:
            lines.append('    标签：' + '；'.join(other_tags.values()))
    for s in d['fu_states']:
        lines.append(f"  ·{s['desc']} → 落{s['gong']}宫（{s['gua']}/{s['wx']}）"
                     f" 星{s['star']} 门{s['door']} 神{s['deity']}")
        if s['ke_ying']:
            lines.append(f"    克应：{s['ke_ying']}")
        other_tags = {k: v for k, v in s['tags'].items() if k != 'ke_ying'}
        if other_tags:
            lines.append('    标签：' + '；'.join(other_tags.values()))
    lines.append('')
    lines.append('【应期提示】')
    if d['yingqi']:
        for h in d['yingqi']:
            lines.append(f"  · {h}")
    else:
        lines.append('  · 盘面无明显应期标志，以用神落宫旺衰与值符值使定远近')
    lines.append('')
    lines.append('【专项断法】')
    zx = d.get('zhuanxiang', {})
    if zx.get('info'):
        for i in zx['info']:
            lines.append(f"  · {i}")
    primary = zx.get('primary', [])
    degree = zx.get('degree', [])
    if primary:
        for c in primary:
            mark = {'吉': '✓', '凶': '✗', '平': '○', '晴': '☀', '雨': '☂', '风': '☁'}.get(c['jx'], '·')
            lines.append(f"  {mark}[{c['jx']}] {c['say']}")
    if degree:
        lines.append('  程度参考：')
        for c in degree:
            mark = {'吉': '✓', '凶': '✗', '平': '○', '晴': '☀', '雨': '☂', '风': '☁'}.get(c['jx'], '·')
            lines.append(f"    {mark}[{c['jx']}] {c['say']}")
    if not primary and not degree:
        lines.append('  · 本类事项盘面未见明确专项断法触发（生克关系不明显），以综合判断为准')
    lines.append('')
    j = d['judge']
    lines.append('【吉凶综合判断】')
    lines.append(f"总体倾向：{j['overall']}（综合得分 {j['score']:+d}）")
    if j['favorable']:
        lines.append('有利因素：')
        for f in j['favorable']:
            lines.append(f"  ✓ {f}")
    if j['unfavorable']:
        lines.append('不利因素：')
        for f in j['unfavorable']:
            lines.append(f"  ✗ {f}")
    lines.append('')
    lines.append('注：以上为规则化初步判断，供 AI 结合 SKILL.md 断法规则细化定性与建议。')
    return '\n'.join(lines)


if __name__ == '__main__':
    import argparse, json, sys

    ap = argparse.ArgumentParser(description='奇门遁甲排盘（转盘+时家拆补/置闰；阴盘/刻家）')
    ap.add_argument('pos', nargs='*', type=int, help='位置参数：年 月 日 时 [分] [秒]')
    ap.add_argument('--year', type=int, help='年')
    ap.add_argument('--month', type=int, help='月')
    ap.add_argument('--day', type=int, help='日')
    ap.add_argument('--hour', type=int, help='时（0-23）')
    ap.add_argument('--minute', type=int, default=0, help='分')
    ap.add_argument('--second', type=int, default=0, help='秒')
    ap.add_argument('--boundary', choices=['zi_start', 'midnight'], default='zi_start',
                    help='换日规则：zi_start=23点子初换日（默认），midnight=0点换日')
    ap.add_argument('--method', choices=['chaibu', 'zhirun', 'yinpan', 'kejia'], default='chaibu',
                    help='定局法：chaibu=拆补（默认），zhirun=置闰，yinpan=阴盘时家（王凤麟体系），'
                         'kejia=阴盘刻家（一时辰12刻每刻10分钟）')
    ap.add_argument('--json', action='store_true', help='输出 JSON')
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
        year, month, day, hour = a.year, a.month, a.day, a.hour
        minute, second = a.minute, a.second

    r = paipan(year, month, day, hour, minute, second, a.boundary, a.method)
    if a.json:
        out = dict(r)
        out['analysis'] = analyze(r)
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(_render_text(r))
        print()
        print(_render_analysis(r, analyze(r)))
