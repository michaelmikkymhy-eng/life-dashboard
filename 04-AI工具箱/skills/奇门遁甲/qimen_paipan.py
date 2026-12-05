# -*- coding: utf-8 -*-
"""奇门遁甲 转盘+时家 自研排盘引擎（历法层用 sxtwl，排盘算法纯自研）

验证基准：qimen-rs（时家拆补转盘、中五寄坤、天禽随芮）
约定：
  - 阴阳遁：冬至起阳遁、夏至起阴遁
  - 定局：默认拆补法（节气交接时刻为界）；method='zhirun' 用置闰法（超神接气，
    古籍与张志春《神奇之门》早期实例口径），芒种/大雪超神>9 天置闰
  - 换日：默认 23:00 子初换日（zi_start）
  - 中五寄坤二，天禽随天芮
"""
import sxtwl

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


def paipan(year, month, day, hour, minute=0, second=0, day_boundary='zi_start', method='chaibu'):
    (yg, yz), (mg, mz), (dg, dz), (hg, hz) = four_pillars(year, month, day, hour, minute, second, day_boundary)

    # 1. 定局（拆补法默认，可选置闰法）
    if method == 'chaibu':
        jq = _cur_jieqi(year, month, day, hour, minute, second)
        dun, shang, zhong, xia = JIEQI_JU[jq]
        yuan = _yuan((dg, dz))
        ju = {'上': shang, '中': zhong, '下': xia}[yuan]
    elif method == 'zhirun':
        dun, ju, yuan, jq = _zhirun_dingju(dg, dz, year, month, day, hour, day_boundary)
    else:
        raise ValueError("method 只支持 'chaibu'（拆补）或 'zhirun'（置闰）")

    # 2. 地盘
    earth = _earth_stems(dun, ju)

    # 3. 旬首遁干、值符值使（中五寄坤二）
    xun_dz = (hz - hg) % 12          # 旬首地支
    dun_gan = XUN_DUN[xun_dz]        # 遁干
    fu_gong_raw = _fu_gong(earth, dun_gan)
    fu_star_raw = STAR_PALACE[fu_gong_raw]
    fu_door_raw = DOOR_PALACE.get(fu_gong_raw)
    if fu_gong_raw == 5:             # 中五寄坤二：天禽随天芮、死门
        fu_star, fu_door, fu_gong = '天禽', '死', 2
    else:
        fu_star, fu_door, fu_gong = fu_star_raw, fu_door_raw, fu_gong_raw

    # 4. 时干宫（甲还原遁干，中五寄坤二）
    shigan = GAN[hg]
    if shigan == '甲':
        shigan = dun_gan
    shigan_gong_raw = _fu_gong(earth, shigan)
    shigan_gong = 2 if shigan_gong_raw == 5 else shigan_gong_raw

    order = SHUN if dun == 1 else NI   # 空间序（天盘转动用）
    shigan_pos = order.index(shigan_gong)
    fu_pos = order.index(fu_gong)
    offset = shigan_pos - fu_pos

    # 5. 天盘九星（整体旋转，宫映射）
    star = {}
    for pos, gong in enumerate(order):
        src_pos = (pos - offset) % 8
        star[gong] = STAR_PALACE[order[src_pos]]

    # 6. 天盘干（九干转盘，中五壬寄坤二随坤二宫）
    heaven = {}
    center_stem = earth[5]
    for pos, gong in enumerate(order):
        src_pos = (pos - offset) % 8
        heaven[gong] = earth[order[src_pos]]
    kun_target = order[(order.index(2) + offset) % 8]
    heaven[kun_target] = heaven.get(kun_target, '') + center_stem

    # 7. 八门：值使门数步用洛书序，整体旋转用空间序（宫映射）
    luoshu = [1, 2, 3, 4, 5, 6, 7, 8, 9] if dun == 1 else [1, 9, 8, 7, 6, 5, 4, 3, 2]
    target = luoshu[(luoshu.index(fu_gong_raw) + hg) % 9]
    target = 2 if target == 5 else target
    door_offset = order.index(target) - order.index(fu_gong)
    door = {}
    for pos, gong in enumerate(order):
        src_pos = (pos - door_offset) % 8
        door[gong] = DOOR_PALACE[order[src_pos]]

    # 8. 八神（值符落天盘值符星宫）
    deity = {}
    for j, shen in enumerate(SHEN_ORDER):
        pos = (shigan_pos + j) % 8
        deity[order[pos]] = shen

    # 组装九宫盘
    palaces = []
    for gong in range(1, 10):
        palaces.append({
            'number': gong,
            'earth_stem': earth.get(gong),
            'heaven_stem': heaven.get(gong),
            'star': star.get(gong),
            'door': door.get(gong),
            'deity': deity.get(gong),
        })

    return {
        'four_pillars': {'year': GAN[yg] + ZHI[yz], 'month': GAN[mg] + ZHI[mz],
                         'day': GAN[dg] + ZHI[dz], 'hour': GAN[hg] + ZHI[hz]},
        'dun': '阳' if dun == 1 else '阴',
        'ju': ju,
        'yuan': yuan,
        'jieqi': JQ_NAME[jq],
        'method': {'chaibu': '拆补', 'zhirun': '置闰'}[method],
        'xun_dun': dun_gan,
        'fu_star': fu_star, 'fu_door': fu_door, 'fu_gong': fu_gong,
        'fu_gong_actual': shigan_gong, 'fu_door_actual_gong': target,
        'palaces': palaces,
    }


def _render_text(r):
    """人类可读的九宫盘文本"""
    lines = []
    lines.append(f"四柱：{r['four_pillars']['year']}年 {r['four_pillars']['month']}月 "
                 f"{r['four_pillars']['day']}日 {r['four_pillars']['hour']}时")
    lines.append(f"定局：{r['dun']}遁 {r['ju']}局（{r['yuan']}元，{r['jieqi']}，{r['method']}法）")
    lines.append(f"值符 {r['fu_star']} 落{r['fu_gong_actual']}宫（本宫{r['fu_gong']}） · "
                 f"值使 {r['fu_door']} 落{r['fu_door_actual_gong']}宫")
    lines.append("-" * 40)
    for p in r['palaces']:
        lines.append(f"宫{p['number']} 地={p['earth_stem']} 天={p['heaven_stem']} "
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

# 天盘干入墓宫（三奇六仪入墓）
GAN_MU = {'乙': 2, '丙': 6, '丁': 8, '戊': 6, '己': 8, '庚': 8, '辛': 4, '壬': 4, '癸': 2}
# 六仪击刑（天盘六仪落宫，宫支与旬首地支相刑）
JI_XING = {'戊': 3, '己': 2, '庚': 8, '辛': 9, '壬': 4, '癸': 4}

# 十干克应（天盘干 + 地盘干 -> 断语），81 条
GAN_KE_YING = {
    '乙乙': '日奇伏吟，不宜见上层领导贵人，求名求利及进取不利',
    '乙丙': '奇仪顺遂，吉星加临可谋事，多顺利',
    '乙丁': '奇仪相佐，文书吉，百事可为',
    '乙戊': '阴害阳门，利阴不利阳；门吉尚可谋为，门凶门迫破财伤人',
    '乙己': '日奇入墓，被土埋没；门凶事必凶，门吉有救，得开门为地遁',
    '乙庚': '日奇被刑，争讼财产，夫妻怀私',
    '乙辛': '青龙逃走，奴仆拐带，六畜皆伤，主凶',
    '乙壬': '日奇入天罗，尊卑悖乱，官讼是非，有人谋害',
    '乙癸': '日奇入地网，宜退不宜进，躲灾避难为吉',
    '丙乙': '日月并行，公私皆吉',
    '丙丙': '月奇悖师，文书逼迫，破耗遗失',
    '丙丁': '星奇朱雀，贵人文书吉利，常人平静安乐；逢三吉门为天遁',
    '丙戊': '飞鸟跌穴，谋为百事吉',
    '丙己': '火悖入刑，囚人刑杖，文书不行；逢吉门得吉，逢凶门得凶',
    '丙庚': '荧入太白，门户破败，盗贼耗失',
    '丙辛': '月奇相合，谋事能成，测病不凶',
    '丙壬': '火入天罗，为客不利，是非颇多',
    '丙癸': '月奇地网，凡事暗昧，阴人小人害事，招来灾祸',
    '丁乙': '玉女奇生，贵人加官晋爵，常人婚姻财帛有喜',
    '丁丙': '星随月转，贵人越级高升，常人乐极生悲',
    '丁丁': '星奇伏吟，文书证件即至，喜事从心，万事如意',
    '丁戊': '青龙转光，官人升迁，常人威昌',
    '丁己': '火入勾陈，奸私仇怨，事因女人',
    '丁庚': '星奇受阻，文书阻隔消息不通；行人必归',
    '丁辛': '朱雀入狱，罪人释囚，官人失位',
    '丁壬': '奇仪相合，凡事有成，贵人相助，讼狱公平',
    '丁癸': '朱雀投江，文书口舌俱消，音信沉溺',
    '戊乙': '青龙和会，门吉事吉，门凶事凶',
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
    '己庚': '刑格返名，词讼先动者不利',
    '己辛': '游魂入墓，大人鬼魅，小人遭殃',
    '己壬': '地网高张，狡童佚女，奸情伤杀',
    '己癸': '地刑玄武，男女疾病垂危，词讼囚狱',
    '庚乙': '太白逢星，退吉进凶',
    '庚丙': '太白入荧，占贼必来，为客进利，为主破财',
    '庚丁': '亭亭之格，因私暱起官司，门吉有救',
    '庚戊': '值符伏宫，百事不可谋为，凶',
    '庚己': '官府刑格，官司是非，因官讼判刑',
    '庚庚': '太白同宫战格，官灾横祸，兄弟雷攻',
    '庚辛': '白虎干格，远行不利，诸事有灾殃',
    '庚壬': '上格，远行迷失道路，音信难通',
    '庚癸': '大格，行人不至，官讼不息，生产母子俱伤',
    '辛乙': '白虎猖狂，人亡家败，远行多殃，车船多伤',
    '辛丙': '干合悖师，占雨无占晴旱，占事必因财致讼',
    '辛丁': '狱神得奇，经商获倍利，囚人逢赦',
    '辛戊': '困龙被伤，官司破败屈抑，守分吉妄动祸',
    '辛己': '入狱自刑，奴仆背主，讼难伸',
    '辛庚': '白虎出力，主客相残，刀刃相接；逊让退步稍可，强进血溅衣衫',
    '辛辛': '伏吟天庭，公废私就，讼狱自罹罪名',
    '辛壬': '凶蛇入狱，两男争女，讼狱不息，先动失理',
    '辛癸': '天牢华盖，日月失明，误入天网，动止乖张',
    '壬乙': '小蛇得势，女人柔顺，男人发达，占孕生子',
    '壬丙': '水蛇入火，官灾刑禁，络绎不绝',
    '壬丁': '干合蛇刑，文书牵连，男吉女凶',
    '壬戊': '小蛇化龙，男人发达，产婴顺遂',
    '壬己': '反吟蛇刑，官司败诉，大祸将至，顺守可吉，妄动必凶',
    '壬庚': '太白擒蛇，刑狱公平，立剖邪正',
    '壬辛': '腾蛇相缠，纵得吉门亦不能安，被人欺瞒',
    '壬壬': '蛇入地罗，外人缠绕，内事索索，吉门吉星庶免蹉跎',
    '壬癸': '幼女奸淫，家有丑声，门吉星凶反祸相仍',
    '癸乙': '华盖逢星，贵人禄位，常人平安',
    '癸丙': '华盖悖师，贵贱逢之，上人见喜',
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
    '庚戊': ('伏宫格', '凶', '百事不利，谋为皆阻'),
    '戊庚': ('飞宫格', '凶', '吉事成凶，凶事更凶'),
    '庚己': ('刑格', '凶', '主刑狱官司，重刑加身'),
    '庚壬': ('上格', '凶', '远行迷失，音信难通'),
    '庚癸': ('大格', '凶', '行人不至，官讼不息，生产母子俱伤'),
    '癸癸': ('天网四张', '凶', '行人失伴，病讼皆伤，动止乖张'),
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

# 用神匹配表：关键词 -> (类别名, 主用神列表, 辅用神列表)
# 用神取值：日干/时干/值符/值使/八门名/九星名/八神名/单个天干（天盘干）/"坤宫"等
YONGSHEN = [
    (('求财', '财运', '赚钱', '生意', '投资', '买卖', '利润', '进财', '收款', '买', '购'),
     '求财', ('生门', '戊'), ('日干', '时干', '值符')),
    (('事业', '工作', '求职', '升职', '调动', '官运', '仕途', '就业', '跳槽'),
     '事业', ('开门',), ('值符', '日干')),
    (('婚姻', '结婚', '感情', '恋爱', '婚', '相亲', '复合'),
     '婚姻', ('乙', '庚'), ('六合', '日干', '时干')),
    (('考试', '学业', '考学', '升学', '面试', '职称', '成绩', '录取'),
     '考试', ('天辅',), ('值符', '景门', '丁')),
    (('疾病', '健康', '病', '身体', '病情', '看病'),
     '疾病', ('天芮',), ('日干', '天心', '乙')),
    (('诉讼', '官司', '法律', '仲裁', '起诉', '打官司'),
     '诉讼', ('值符',), ('庚', '开门', '惊门')),
    (('出行', '旅游', '出差', '迁移', '搬家', '远行'),
     '出行', ('日干',), ('时干', '生门')),
    (('失物', '寻物', '丢失', '不见了', '找回'),
     '失物', ('时干',), ('日干', '玄武', '戊')),
    (('胎产', '怀孕', '生育', '生子', '生产'),
     '胎产', ('天芮',), ('日干', '坤宫')),
    (('阳宅', '房子', '住宅', '买房', '租房', '宅'),
     '阳宅', ('生门',), ('值符', '日干')),
    (('阴宅', '坟', '墓地', '祖坟', '下葬'),
     '阴宅', ('死门',), ('值符', '日干')),
    (('天气', '下雨', '晴', '天气', '预报'),
     '天气', ('天英',), ('天蓬', '天柱')),
    (('合作', '合伙', '签约', '谈判', '交易', '合同'),
     '合作', ('六合',), ('日干', '时干', '生门')),
    (('官非', '是非', '口舌', '纠纷', '争议'),
     '官非', ('惊门',), ('值符', '庚')),
    (('寻人', '找人', '行人', '走失', '失踪'),
     '寻人', ('时干',), ('日干', '值使')),
    (('综合', '运势', '吉凶', '运气', '整体'),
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
    star_home = 2 if star_home == 5 else star_home  # 天禽寄坤二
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
            tag['ru_mu'] = f'{h}入墓于{n}宫'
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
        # 门宫和义
        if door and GONG_WX.get(n) and DOOR_WX.get(door):
            if _WX_SHENG[GONG_WX[n]] == DOOR_WX[door]:
                add('门宫和', '吉', n, f'{door}门，宫生门为和')
            elif _WX_SHENG[DOOR_WX[door]] == GONG_WX[n]:
                add('门宫义', '吉', n, f'{door}门，门生宫为义')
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


def _find_gong(r, ys):
    """查找用神 ys 的落宫。返回 [(宫号, 说明), ...]"""
    out = []
    fp = r['four_pillars']
    if ys == '日干':
        dg = fp['day'][0]
        for p in r['palaces']:
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            if h == dg:
                out.append((p['number'], f'日干{dg}（天盘，现状）'))
        for p in r['palaces']:
            if p['earth_stem'] == dg:
                out.append((p['number'], f'日干{dg}（地盘，根基）'))
    elif ys == '时干':
        sg = fp['hour'][0]
        for p in r['palaces']:
            h = (p['heaven_stem'] or '')[0] if p['heaven_stem'] else None
            if h == sg:
                out.append((p['number'], f'时干{sg}（所问之事）'))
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


def duangua(year, month, day, hour, question, minute=0, second=0,
            day_boundary='zi_start', method='chaibu'):
    """时间 + 问题 → 结构化断卦事实包（盘面+定式+用神落宫+应期提示）"""
    r = paipan(year, month, day, hour, minute, second, day_boundary, method)
    a = analyze(r)
    category, zhu, fu = match_yongshen(question)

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
    yingqi = _yingqi_hints(r, a, zhu_states)

    result = {
        'question': question, 'category': category,
        'time': f"{year}年{month}月{day}日{hour}时{minute}分{second}秒",
        'zhu_yongshen': zhu, 'fu_yongshen': fu,
        'zhu_states': zhu_states, 'fu_states': fu_states,
        'yingqi': yingqi,
        'r': r, 'a': a,
    }
    result['judge'] = _auto_judge(result)
    return result


def _yingqi_hints(r, a, zhu_states):
    """应期提示（空亡出冲、入墓冲墓、门迫制解、伏吟冲/反吟合、内盘外盘远近）"""
    hints = []
    day_kong = set(a['day_kong_gong'])
    hour_kong = set(a['hour_kong_gong'])
    for s in zhu_states:
        g = s['gong']
        if g in hour_kong or g in day_kong:
            hints.append(f'用神{s["yongshen"]}落{g}宫逢空亡，以出空（空亡地支到日/月）或冲空为应期')
        if s['heaven_stem'] and GAN_MU.get(s['heaven_stem']) == g:
            hints.append(f'用神{s["yongshen"]}天盘干{s["heaven_stem"]}入墓于{g}宫，以冲墓之日为应期')
        if s['tags'].get('men_po'):
            hints.append(f'用神{s["yongshen"]}落{g}宫门迫，以制解、得生扶之时为应期')
        if g in (1, 2, 3, 4):
            hints.append(f'用神{s["yongshen"]}落内盘{g}宫，主近、主速（日时应期）')
        elif g in (6, 7, 8, 9):
            hints.append(f'用神{s["yongshen"]}落外盘{g}宫，主远、主迟（月年应期）')
    if a['zhen']:
        for z in a['zhen']:
            if '伏吟' in z:
                hints.append(f'{z}：静极而动，以冲为应期')
            elif '反吟' in z:
                hints.append(f'{z}：动极而止，以合为应期')
    return hints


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

    ap = argparse.ArgumentParser(description='奇门遁甲排盘（转盘 + 时家；拆补/置闰 定局）')
    ap.add_argument('pos', nargs='*', type=int, help='位置参数：年 月 日 时 [分] [秒]')
    ap.add_argument('--year', type=int, help='年')
    ap.add_argument('--month', type=int, help='月')
    ap.add_argument('--day', type=int, help='日')
    ap.add_argument('--hour', type=int, help='时（0-23）')
    ap.add_argument('--minute', type=int, default=0, help='分')
    ap.add_argument('--second', type=int, default=0, help='秒')
    ap.add_argument('--boundary', choices=['zi_start', 'midnight'], default='zi_start',
                    help='换日规则：zi_start=23点子初换日（默认），midnight=0点换日')
    ap.add_argument('--method', choices=['chaibu', 'zhirun'], default='chaibu',
                    help='定局法：chaibu=拆补（默认），zhirun=置闰（超神接气，古籍及《神奇之门》早期实例用）')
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
