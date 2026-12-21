# -*- coding: utf-8 -*-
"""
太乙神数排盘引擎（自研）
- 算法口径：太乙统宗（默认，method=0），可选太乙金镜(1)/太乙淘金歌(2)/太乙局(3)
- 排盘范围：年计(0)/月计(1)/日计(2)/时计(3)/分计(4)
- 算法基准：kintaiyi 0.2.3（github.com/kentang2017/kintaiyi），跨库回测见 test_taiyi.py
- 历法层：sxtwl（四柱/农历/节气），公历儒略日自算，不依赖 ephem/cn2an/numpy
- 本引擎只产出盘面定式；断法层见 SKILL.md

版本: 1.0.0（updated 2026-12-21）
变更: 初始归档；脚本自身版本与引用的上游基准版本（排盘库版本、回测断言数等）分开记录，不得混写。
"""
import datetime
import sxtwl

# ==================== 定式表（72 局定式，对齐基准库） ====================

TIAN_GAN = '甲乙丙丁戊己庚辛壬癸'
DI_ZHI = '子丑寅卯辰巳午未申酉戌亥'
# 十六神（宫位序）
SIXTEEN = '子丑艮寅卯辰巽巳午未坤申酉戌乾亥'
SIXTEEN_GOD = dict(zip(['地主', '陽德', '和德', '呂申', '高叢', '太陽', '大炅', '大神',
                        '大威', '天道', '大武', '武德', '太簇', '陰主', '陰德', '大義'], SIXTEEN))
GOD_CN = {v: k for k, v in SIXTEEN_GOD.items()}

# 太乙落宫（72 局，每局一卦宫名）
TAIYI_PAI = ('乾乾乾離離離艮艮艮震震震兌兌兌坤坤坤坎坎坎巽巽巽'
             '乾乾乾離離離艮艮艮震震震兌兌兌坤坤坤坎坎坎巽巽巽'
             '乾乾乾離離離艮艮艮震震震兌兌兌坤坤坤坎坎坎巽巽巽')

# 始击（72 局，每局一十六神位）
SF_LIST = ('坤戌亥丑寅辰巳坤酉乾丑寅辰午坤酉亥子艮辰巳未申戌亥艮卯巽未丑戌子艮卯巳午'
           '坤戌亥丑寅辰巳坤酉乾丑寅辰午坤酉亥子艮辰巳未申戌亥艮卯巽未丑戌子艮卯巳午')

# 文昌（阳遁 72 局 / 阴遁 72 局）
SKYEYES_YANG = ('申酉戌乾乾亥子丑艮寅卯辰巽巳午未坤坤' * 4)
SKYEYES_YIN = ('寅卯辰巽巽巳午未坤申酉戌乾亥子丑艮艮' * 4)

# 四神 / 天乙 / 地乙 / 直符（72 局）
FOUR_GOD = '乾乾乾離離離艮艮艮震震震中中中兌兌兌坤坤坤坎坎坎巽巽巽巳巳巳申申申寅寅寅'
SKY_YI = '兌兌兌坤坤坤坎坎坎巽巽巽巳巳巳申申申寅寅寅乾乾乾離離離艮艮艮震震震中中中'
EARTH_YI = '巽巽巽巳巳巳申申申寅寅寅乾乾乾離離離艮艮艮震震震中中中兌兌兌坤坤坤坎坎坎'
ZHI_FU = '中中中兌兌兌坤坤坤坎坎坎巽巽巽巳巳巳申申申寅寅寅乾乾乾離離離艮艮艮震震震'
# 臣基（72 局）
OFFICER_BASE = list('巳巳午午午未未未申申申酉酉酉戌戌戌亥亥亥子子子丑丑丑寅寅寅卯卯卯辰辰辰巳')

# 文昌处境（阳/阴 72 局文本，逗号分隔）
SKYEYES_SUMMARY = {
    '陽': ',始擊擊,,內迫,,,辰迫,,囚,,囚,,,,,,囚,囚,客挾,,,,,,,,囚,囚,始擊擊,,,始擊擊,始擊掩,始擊掩,,,,囚,辰迫,,客挾,客挾,囚,客挾,宮迫,,主挾，宮迫,辰迫,,,,主挾，辰迫,宮迫,宮迫,始擊掩,,,,客挾,,,,,,主挾,辰擊,,始擊掩,始擊擊,始擊擊,囚,始擊擊'.split(','),
    '陰': ',內辰迫,外辰迫,內辰擊,,,外宮迫,掩、辰迫,掩,掩、辰迫,掩、囚,內宮迫,內宮擊,,,掩、外辰迫,掩,掩,,關客,關客,關客,,外宮擊,,,外宮擊,,,,內宮擊,,關主,關客,,,外辰迫,掩,內辰迫,關客,內辰擊,,掩,內辰迫,內宮迫,掩,外宮迫,外宮迫,外宮擊,內宮擊,,內辰迫,外辰擊,掩,關主,,,外宮擊,掩,內宮擊,內宮迫,外宮擊,,內宮擊,,,,,,,,,'.split(','),
}

# 二十八宿与分野断事
SU = list('角亢氐房心尾箕斗牛女虛危室壁奎婁胃昴畢觜參井鬼柳星張翼軫')
SU_GONG = dict(zip('子丑艮寅卯辰巽巳午未坤申酉戌乾亥', '虛斗牛尾房亢角翼星鬼井參昴婁奎室'))
SU_DIST = {
    '角': '大人有憂，兵出。', '亢': '民有疾疫之災。', '氐': '內有叛臣，宮中防火。',
    '房': '人君將相有憂。', '心': '太子、諸王有憂。', '尾': '后宮有驚，后妃有災。',
    '箕': '兵起，士卒流亡。', '斗': '臣失爵祿，關縣門塞。', '牛': '糴貴，民飢餓，牲多死。',
    '女': '后妃疾病，憂大災。', '虛': '諸侯有憂，政平，令行赦宥。', '危': '歲多病，土工，兵起。',
    '室': '大人匿謀，歲不收。', '壁': '文章興，兵發。', '奎': '臣下為擊。',
    '婁': '山林寇盜，道路不通。', '胃': '五谷不發，有兵。', '昴': '胡人疾病，燕趙兵起。',
    '畢': '邊兵刑罰征伐。', '觜': '將教司馬急行。', '參': '宮室有移動事，將有憂。',
    '井': '川瀆滿溢，兵動。', '鬼': '后妃失勢，民多疾病。', '柳': '民飢荒，多流亡。',
    '星': '憂人災。', '張': '禮義多變異。', '翼': '陰陽失序，多雨水。', '軫': '有大喪死亡之事。',
}

# 十天干岁始击落宫预测（按年干 + 始击五行）
TENGAN_SHIJI = {
    ('甲', '乙'): {
        '金': '西戎兵起，東百敗亡。', '水': '北狄兵起，算和則冬有和親歲稔大熟。',
        '木': '東夷兵起，船車爭興，歲豐。',
        '火': '南蠻變動，夏旱大熱，民流亡、疾病，所臨分野，有失暑兵，若太乙在丙丁下者，其城必有大旱之變及異兵、火災。',
        '土': '中宮兵動，如與太乙格迫掩者，主臣下謀上，亦主廢將輔及土工興作。'},
    ('丙', '丁'): {
        '水': '東北兵起息，大水民流亡。', '土': '東京兵起后中宮。',
        '木': '春又東京周人有和親之事。', '金': '西戎有兵，金銀貴，重臣被誅。',
        '火': '正南蠻兵動，大旱，民飢病，兵革。'},
    ('戊', '己'): {
        '木': '東夷兵動。', '火': '南方有兵及蝗，生米大貴，大旱，民流移。',
        '土': '主中宮憂，土工興，山崩地動。', '金': '西戎兵起，與北狄交爭。',
        '水': '主征北狄，大臣誅，夏旱，冬大雨雪。'},
    ('庚', '辛'): {
        '木': '東夷兵起，民流移，及西戎兵動。', '火': '南蠻兵動，中國火災，必有掩捕襲奪之事，歲旱，金銀貴。',
        '土': '中國兵興，民豐，粟貴，夏大水。', '金': '西戎兵動。', '水': '北狄兵起。'},
    ('壬', '癸'): {
        '木': '東夷兵疲。', '火': '南蠻多災，夏旱，赤地千里，秋冬大水，冬霜雪。',
        '土': '中國有兵。', '金': '西戎獻寶，大豐，民和。', '水': '西北兵侵，冬大寒，霜雪殺物。'},
}

# 主算/客算/定算的十六神定数（亥起）
GONG2 = dict(zip('亥子丑艮寅卯辰巽巳午未坤申酉戌乾', [8, 8, 3, 3, 4, 4, 9, 9, 2, 2, 7, 7, 6, 6, 1, 1]))
# 洛书宫序（主客算顺数用）
NUM = [8, 3, 4, 9, 2, 7, 6, 1]
# 间辰与四维（算数分支判定用）
JC = list('丑寅辰巳未申戌亥')
JC1 = list('巽艮坤乾')
TYJC = [1, 3, 7, 9]
# 宫数 -> 卦宫名
NUM2GONG = dict(zip(range(1, 10), '乾午艮卯中酉坤子巽'))
GONG_LIST = list('子丑艮寅卯辰巽巳午未坤申酉戌乾亥')

# 三才数表
NUMDICT = {1: '雜陰', 2: '純陰', 3: '純陽', 4: '雜陽', 6: '純陰', 7: '雜陰', 8: '雜陽', 9: '純陽',
           11: '陰中重陽', 12: '下和', 13: '雜重陽', 14: '上和', 16: '下和', 17: '陰中重陽',
           18: '上和', 19: '雜重陽', 22: '純陰', 23: '次和', 24: '雜重陰', 26: '純陰', 27: '下和',
           28: '雜重陰', 29: '次和', 31: '雜重陽', 32: '次和', 33: '純陽', 34: '下和', 37: '雜重陽',
           38: '下和', 39: '純陽'}

# 纪元
EPOCHDICT = dict(zip([
    ('甲子', '甲午', '乙丑', '乙未', '丙寅', '丙申', '丁卯', '丁酉', '戊辰', '戊戌'),
    ('己巳', '己亥', '庚午', '庚子', '辛未', '辛丑', '壬申', '壬寅', '癸酉', '癸卯'),
    ('甲戌', '甲辰', '乙亥', '乙巳', '丙子', '丙午', '丁丑', '丁未', '戊寅', '戊申'),
    ('己卯', '己酉', '庚辰', '庚戌', '辛巳', '辛亥', '壬午', '壬子', '癸未', '癸丑'),
    ('甲申', '甲寅', '乙酉', '乙卯', '丙戌', '丙辰', '丁亥', '丁巳', '戊子', '戊午'),
    ('己丑', '己未', '庚寅', '庚申', '辛卯', '辛酉', '壬辰', '壬戌', '癸巳', '癸亥')], '一二三四五六'))
JIYUAN_DICT = dict(zip([
    ('甲子', '甲午', '乙丑', '乙未', '丙寅', '丙申', '丁卯', '丁酉', '戊辰', '戊戌', '己巳', '己亥'),
    ('庚午', '庚子', '辛未', '辛丑', '壬申', '壬寅', '癸酉', '癸卯', '甲戌', '甲辰', '乙亥', '乙巳'),
    ('丙子', '丙午', '丁丑', '丁未', '戊寅', '戊申', '己卯', '己酉', '庚辰', '庚戌', '辛巳', '辛亥'),
    ('壬午', '壬子', '癸未', '癸丑', '甲申', '甲寅', '乙酉', '乙卯', '丙戌', '丙辰', '丁亥', '丁巳'),
    ('戊子', '戊午', '己丑', '己未', '庚寅', '庚申', '辛卯', '辛酉', '壬辰', '壬戌', '癸巳', '癸亥')],
    '甲子,丙子,戊子,庚子,壬子'.split(',')))

JIEQI_NAMES = '冬至小寒大寒立春雨水驚蟄春分清明穀雨立夏小滿芒種夏至小暑大暑立秋處暑白露秋分寒露霜降立冬小雪大雪'.replace('驚', '惊').replace('穀', '谷')
JIEQI_NAMES = '冬至 小寒 大寒 立春 雨水 惊蛰 春分 清明 谷雨 立夏 小满 芒种 夏至 小暑 大暑 立秋 处暑 白露 秋分 寒露 霜降 立冬 小雪 大雪'.split()

# 值年卦（64 卦，序号起 1）
GUA = dict(zip(range(1, 65), '乾䷀,坤䷁,屯䷂,蒙䷃,需䷄,訟䷅,師䷆,比䷇,小畜䷈,履䷉,泰䷊,否䷋,同人䷌,大有䷍,謙䷎,豫䷏,隨䷐,蠱䷑,臨䷒,觀䷓,噬嗑䷔,賁䷕,剝䷖,復䷗,无妄䷘,大畜䷙,頤䷚,大過䷛,坎䷜,離䷝,咸䷞,恆䷟,遯䷠,大壯䷡,晉䷢,明夷䷣,家人䷤,睽䷥,蹇䷦,解䷧,損䷨,益䷩,夬䷪,姤䷫,萃䷬,升䷭,困䷮,井䷯,革䷰,鼎䷱,震䷲,艮䷳,漸䷴,歸妹䷵,豐䷶,旅䷷,巽䷸,兌䷹,渙䷺,節䷻,中孚䷼,小過䷽,既濟䷾,未濟䷿'.split(',')))

# 积年基数（0=太乙统宗 1=太乙金镜 2=太乙淘金歌 3=太乙局）
METHOD_BASE = {0: 10153917, 1: 1936557, 2: 10154193, 3: 10153917}
METHOD_NAME = {0: '太乙統宗', 1: '太乙金鏡', 2: '太乙淘金歌', 3: '太乙局'}
JI_NAME = {0: '年計', 1: '月計', 2: '日計', 3: '時計', 4: '分計'}

# ==================== 工具函数 ====================

def _jd(dt):
    """公历 datetime -> 儒略日（Fliegel-Van Flandern）"""
    y, m = dt.year, dt.month
    d = dt.day + (dt.hour + dt.minute / 60.0 + dt.second / 3600.0) / 24.0
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5


def _new_list(olist, o):
    """从元素 o 起重新起头"""
    a = olist.index(o)
    return olist[a:] + olist[:a]


def _multi_key_get(d, k):
    for keys, v in d.items():
        if k in keys:
            return v
    return None


def ganzhi(solar):
    """sxtwl Day -> [年柱, 月柱, 日柱, 时柱]（时柱按 solar 自带 hour 无法给，需传入；此函数返回年月日柱）"""
    tg, dz = TIAN_GAN, DI_ZHI
    return ('{}{}'.format(tg[solar.getYearGZ().tg], dz[solar.getYearGZ().dz]),
            '{}{}'.format(tg[solar.getMonthGZ().tg], dz[solar.getMonthGZ().dz]),
            '{}{}'.format(tg[solar.getDayGZ().tg], dz[solar.getDayGZ().dz]))


def _gz_wuxing(zhi):
    """地支/卦宫 -> 五行"""
    wu = {
        '甲': '木', '乙': '木', '寅': '木', '卯': '木', '震': '木', '巽': '木',
        '丙': '火', '丁': '火', '巳': '火', '午': '火', '离': '火',
        '壬': '水', '癸': '水', '亥': '水', '子': '水', '坎': '水',
        '庚': '金', '辛': '金', '申': '金', '酉': '金', '乾': '金', '兌': '金',
        '戊': '土', '己': '土', '丑': '土', '辰': '土', '未': '土', '戌': '土', '艮': '土', '坤': '土', '中': '土',
    }
    return wu.get(zhi, None)


_WX_RELATION = {('火', '水'): '尅我', ('水', '火'): '我尅', ('火', '火'): '比和',
                ('金', '火'): '尅我', ('火', '金'): '我尅', ('金', '金'): '比和',
                ('木', '金'): '尅我', ('金', '木'): '我尅', ('木', '木'): '比和',
                ('水', '木'): '生我', ('木', '水'): '我生', ('水', '水'): '比和',
                ('木', '火'): '我生', ('火', '木'): '生我', ('土', '木'): '尅我',
                ('木', '土'): '我尅', ('土', '土'): '比和', ('土', '金'): '我生',
                ('金', '土'): '生我', ('土', '水'): '尅我', ('水', '土'): '我尅',
                ('火', '土'): '我生', ('土', '火'): '生我', ('水', '金'): '我生',
                ('金', '水'): '生我'}


def _wx_relation(z1, z2):
    return _WX_RELATION.get((_gz_wuxing(z1), _gz_wuxing(z2)), None)


def _nayin_wuxing(gz):
    """纳音五行（60 甲子表）"""
    nayin = ['金', '金', '火', '火', '木', '木', '水', '水', '土', '土'] * 6
    jiazi_list = ['{}{}'.format(TIAN_GAN[i % 10], DI_ZHI[i % 12]) for i in range(60)]
    return nayin[jiazi_list.index(gz)]


def prev_jieqi(dt):
    """最近的前一个节气（名称与儒略日），冬至索引 0"""
    jd_now = _jd(dt)
    best = None
    for y in (dt.year - 1, dt.year):
        for info in sxtwl.getJieQiByYear(y):
            if info.jd <= jd_now:
                if best is None or info.jd > best[0]:
                    best = (info.jd, JIEQI_NAMES[info.jqIndex])
    return best  # (jd, 名)


def next_jieqi(dt):
    """下一个节气（含当天未交接者）——基准库 jq() 的口径"""
    jd_now = _jd(dt)
    best = None
    for y in (dt.year - 1, dt.year, dt.year + 1):
        for info in sxtwl.getJieQiByYear(y):
            if info.jd > jd_now:
                if best is None or info.jd < best[0]:
                    best = (info.jd, JIEQI_NAMES[info.jqIndex], info.jqIndex)
    return best  # (jd, 名, 索引)


def lunar_date(year, month, day):
    d = sxtwl.fromSolar(year, month, day)
    return {'年': d.getLunarYear(), '月': d.getLunarMonth(), '日': d.getLunarDay()}


# ==================== 积年 ====================

def accnum(ji_style, method, year, month, day, hour, minute=0):
    """太乙积年/积月/积日/积时/积分"""
    base = METHOD_BASE.get(method, 10153917)
    dt = datetime.datetime(year, month, day, hour, minute)
    lunar = lunar_date(year, month, day)
    ly, lm, ld = lunar['年'], lunar['月'], lunar['日']
    jd0_1900_0619 = _jd(datetime.datetime(1900, 6, 19, 0, 0))
    jd0_1900_1221 = _jd(datetime.datetime(1900, 12, 21, 0, 0))
    if ji_style == 0:  # 年计
        return base + ly if ly >= 0 else base + ly + 1
    if ji_style == 1:  # 月计
        accyear = base + ly - 1 if ly >= 0 else base + ly + 1
        return accyear * 12 + 2 + lm
    if ji_style == 2:  # 日计
        diff = int(_jd(datetime.datetime(year, month, day, hour, 0)) - jd0_1900_0619)
        if method == 0:
            return 708011105 + diff
        if method == 2:
            return 708011105 - 10153917 + base + diff
        if method == 1:
            return 708011105 - 185 + diff
        if method == 3:
            n1 = round((ly - 423) * (235 / 19), 0)
            n2 = round(n1 * 29.5306, 0)
            return int(n2 + ld)
    if ji_style == 3:  # 时计
        diff = int(_jd(datetime.datetime(year, month, day, hour, 0)) - jd0_1900_1221)
        if method in (0, 2, 3):
            accday = 708011105 + diff if method == 0 else 708011105 - 10153917 + base + diff
            acchr = ((accday - 1) * 12) + (hour + 1) // 2 + 1
        elif method == 1:
            accday = 708011105 - 10153917 + base + diff
            acchr = ((accday - 1) * 12) + (hour + 1) // 2 - 11
        if method == 3:  # 太乙局时计按旬首另算（对齐基准库 method=3 时计分支）
            # 基准库时计 method==3 走第一分支（同统宗）
            pass
        return acchr
    if ji_style == 4:  # 分计
        diff = int(_jd(datetime.datetime(year, month, day, hour, 0)) - jd0_1900_1221)
        return int(diff - 1) * 120 + (minute + 1) // 2 + 1
    return None


# ==================== 排盘 ====================

# ==================== 行爻编年（统宗卷十六「太乙統運入卦行爻編年」，604–1263 查表） ====================
# 每行：(起年, 止年, 卦, 爻, 限名, 之卦)。全部出自卷十六原文编年实例（22 条锚点，test_taiyi 校验）。
XINGYAO_TABLE = [
    (604, 639, '既濟', '初九', '建功立德之限', '蹇'),
    (640, 663, '既濟', '六二', '中道安平之限', '需'),
    (664, 699, '既濟', '九三', '內極災變之限', '屯'),
    (700, 723, '既濟', '六四', '積亂待治之限', '革'),
    (724, 759, '既濟', '九五', '中道安平之限', '明夷'),
    (760, 783, '既濟', '上六', '外極災變之限', '家人'),
    (784, 807, '未濟', '初九', '建功立德之限', '睽'),
    (808, 843, '未濟', '九二', '中道安平之限', '晉'),
    (844, 867, '未濟', '六三', '內極災變之限', '鼎'),
    (868, 903, '未濟', '九四', '積亂待治之限', '蒙'),
    (904, 927, '未濟', '六五', '中道安平之限', '訟'),
    (928, 963, '未濟', '上九', '外極災變之限', '解'),
    (964, 987, '艮', '初六', '建功立德之限', '賁'),
    (988, 1011, '艮', '六二', '中道安平之限', '蠱'),
    (1012, 1047, '艮', '九三', '內極災變之限', '剝'),
    (1048, 1071, '艮', '六四', '積亂待治之限', '旅'),
    (1072, 1095, '艮', '六五', '中道安平之限', '漸'),
    (1096, 1131, '艮', '上九', '外極災變之限', '謙'),
    (1132, 1167, '兌', '初九', '建功立德之限', '困'),
    (1168, 1203, '兌', '九二', '中道安平之限', '隨'),
    (1204, 1227, '兌', '六三', '內極災變之限', '夬'),
    (1228, 1263, '兌', '九四', '積亂待治之限', '節'),
]


def xingyao_biannian(year):
    """值卦行爻编年查表（公历年）。古籍编年止于兑九四限（1228–1263），超出范围如实说明、不作外推。"""
    for s, e, gua, yao, xian, zhi in XINGYAO_TABLE:
        if s <= year <= e:
            return {'卦': gua, '爻': yao, '限': xian, '之卦': zhi,
                    '已行年': year - s + 1, '限年': e - s + 1}
    return '超出古籍編年範圍（統宗卷十六編年止於兌九四限，公元 1263 年），不作行爻編年推斷'


def paipan(year, month, day, hour, minute=0, ji=0, method=0):
    """主排盘入口，返回盘面 dict（字段对齐基准库）"""
    dt = datetime.datetime(year, month, day, hour, minute)
    # 23 点子初换日：日柱/时柱按次日 0 点（对齐基准库口径）
    if hour == 23:
        dt2 = dt + datetime.timedelta(hours=1)
        solar = sxtwl.fromSolar(dt2.year, dt2.month, dt2.day)
        h_for_gz = dt2.hour
    else:
        solar = sxtwl.fromSolar(year, month, day)
        h_for_gz = hour
    tg, dz = TIAN_GAN, DI_ZHI
    y_gz = '{}{}'.format(tg[solar.getYearGZ().tg], dz[solar.getYearGZ().dz])
    m_gz = '{}{}'.format(tg[solar.getMonthGZ().tg], dz[solar.getMonthGZ().dz])
    d_gz = '{}{}'.format(tg[solar.getDayGZ().tg], dz[solar.getDayGZ().dz])
    h_gz = '{}{}'.format(tg[solar.getHourGZ(h_for_gz).tg], dz[solar.getHourGZ(h_for_gz).dz])
    gz4 = [y_gz, m_gz, d_gz, h_gz]
    lunar = lunar_date(year, month, day)

    acc = accnum(ji, method, year, month, day, hour, minute)

    # 太岁（按计式取年/月/日/时支；分计取分干支支——两分钟一干支，甲子起）
    if ji == 4:
        fen_idx = (hour * 60 + minute) // 2 % 60
        taishui = DI_ZHI[fen_idx % 12]
    else:
        taishui = gz4[{0: 0, 1: 1, 2: 2, 3: 3}.get(ji, 0)][1]

    # 局数
    k = acc % 72
    if k == 0:
        k = 72
    # 阴阳遁：年/月/日计恒阳遁；时/分计按节气
    if ji in (0, 1, 2):
        dun = '陽'
    else:
        pjq = prev_jieqi(dt)
        # 冬至起 12 节气=阳遁，夏至起 12 节气=阴遁
        yang_set = {'冬至', '小寒', '大寒', '立春', '雨水', '惊蛰', '春分', '清明', '谷雨', '立夏', '小满', '芒种'}
        dun = '陽' if (pjq and pjq[1] in yang_set) else '陰'
    li_tian = {1: '理天', 2: '理地', 0: '理人'}[k % 3] if k % 3 != 0 else '理人'

    # 太乙宫数（洛书 1-9，太乙不入中宫：阳遁 24 年一周，阴遁 24 年一周）
    def _ty():
        yang_seq = [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 6, 6, 6, 7, 7, 7, 8, 8, 8, 9, 9, 9] * 3
        yin_seq = [9, 9, 9, 8, 8, 8, 7, 7, 7, 6, 6, 6, 4, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1, 1] * 3
        return (yang_seq if dun == '陽' else yin_seq)[k - 1]

    ty_num = _ty()
    ty_gong = TAIYI_PAI[k - 1]

    def _skyeyes():
        tbl = SKYEYES_YANG if dun == '陽' else SKYEYES_YIN
        return tbl[k - 1]

    def _sf():
        return SF_LIST[k - 1]

    def _hegod():
        return dict(zip(DI_ZHI, _new_list(list(reversed(DI_ZHI)), '丑')))[taishui]

    def _jigod():
        return dict(zip(DI_ZHI, _new_list(list(reversed(DI_ZHI)), '寅')))[taishui]

    wc = _skyeyes()
    sj = _sf()
    hg = _hegod()
    jg = _jigod()

    # 定目
    def _se():
        start = _new_list(GONG_LIST, hg)
        n = len(start[:start.index(taishui) + 1])
        return _new_list(GONG_LIST, wc)[n - 1]

    dm = _se()

    # 主算/客算/定算（同构算法；ty==5 为防御性分支——古法太乙不入中宫，正常不触发）
    def _calc(eye, is_set=False):
        if ty_num == 5:
            return 0
        lnum = [8, 8, 3, 3, 4, 4, 9, 9, 2, 2, 7, 7, 6, 6, 1, 1]
        eye_num = dict(zip(_new_list(SIXTEEN, '亥'), lnum))[eye]
        eye_jc = 1 if eye in JC else 0
        ty_jc = 1 if ty_num in TYJC else 0
        eye_jc1 = 1 if eye in JC1 else 0
        order = _new_list(NUM, eye_num)
        if eye_jc == 1 and ty_jc != 1 and eye_jc1 != 1:
            if is_set and sum(order[:order.index(ty_num)]) == 0:
                return 1
            return sum(order[:order.index(ty_num)]) + 1
        if eye_jc != 1 and ty_jc != 1 and eye_jc1 == 1:
            return sum(order[:order.index(ty_num)])
        if eye_jc != 1 and ty_jc == 1 and eye_jc1 != 1:
            return sum(order[:order.index(ty_num)])
        if eye_jc == 1 and ty_jc == 1 and eye_jc1 != 1:
            return sum(order[:order.index(ty_num)]) + 1
        if eye_jc != 1 and ty_jc == 1 and eye_jc1 == 1:
            if is_set and sum(order[:order.index(ty_num)]) == 0:
                return 1
            return sum(order[:order.index(ty_num)])
        if eye_jc != 1 and ty_jc != 1 and eye_jc1 != 1:
            if is_set:
                return sum(order[:order.index(ty_num)])
            if ty_num != eye_num:
                return sum(order[:order.index(ty_num)])
            return ty_num
        return None

    home_cal = _calc(wc)
    away_cal = _calc(sj)
    set_cal = _calc(dm, is_set=True)

    def _general(cal, is_home=True):
        if cal == 1:
            return ty_num if is_home else 1
        if cal < 10:
            return cal
        if cal % 10 == 0:
            return 5
        for t in (10, 20, 30):
            if t < cal < t + 10:
                return cal - t

    home_gen = _general(home_cal, True)
    away_gen = _general(away_cal, False)
    set_gen = set_cal % 10 or 5
    home_vgen = home_gen * 3 % 10 or 5
    away_vgen = away_gen * 3 % 10 or 5
    set_vgen = set_gen * 3 % 10 or 5

    # 三基
    king_base = DI_ZHI[int((acc + 250) % 360 / 30)] if int((acc + 250) % 360 / 30) != 12 else None
    king_base = _new_list(DI_ZHI, '午')[int((acc + 250) % 360 / 30)]
    officer_base = (OFFICER_BASE * 2)[k - 1]
    ppl_base = _new_list(DI_ZHI, '申')[(k - 1) % 12]

    # 四神/天乙/地乙/直符（36 项循环 ×2）
    fgd = (FOUR_GOD * 2)[k - 1]
    sky_yi = (SKY_YI * 2)[k - 1]
    earth_yi = (EARTH_YI * 2)[k - 1]
    zhi_fu = (ZHI_FU * 2)[k - 1]

    # 飞符
    fly = int((acc % 360 % 36) / 3)
    fly_fu = _new_list(DI_ZHI, '辰')[fly - 1] if 1 <= fly <= 11 else '中'

    # 五福/帝符/太尊/飞鸟/三风五风八风/大游/小游
    wufu = {0: 5, 1: '乾', 2: '艮', 3: '巽', 4: '坤'}[int((acc + 250) % 225 / 45)]
    kf = acc % 20
    if kf > 16:
        kf -= 16
    king_fu = _new_list(GONG_LIST, '戌')[kf - 1] if 0 < kf <= 16 else '中'
    tj = acc % 4
    tai_jun = {0: '中', 1: '子', 2: '午', 3: '卯'}[tj]
    fb = acc % 9
    fly_bird = {0: 5, 1: 1, 2: 8, 3: 3, 4: 4, 5: 9, 6: 2, 7: 7, 8: 6}.get(fb, 5)
    f3 = acc % 9
    three_wind = {0: 5, 1: 7, 2: 2, 3: 6, 4: 1, 5: 5, 6: 9, 7: 4, 8: 8}.get(f3, 5)
    f5 = acc % 29
    if f5 > 10:
        f5 -= 9
    five_wind = {0: 5, 1: 1, 2: 3, 3: 5, 4: 7, 5: 9, 6: 2, 7: 4, 8: 6, 9: 8}.get(f5, 5)
    f8 = acc % 9
    eight_wind = {0: 5, 1: 2, 2: 3, 3: 5, 4: 6, 5: 7, 6: 8, 7: 9, 8: 1}.get(f8, 5)
    by = (acc + 34) % 388
    if by > 36:
        by = by // 36
    big_yo = {7: 1, 8: 2, 9: 3, 1: 4, 2: 5, 3: 6, 4: 7, 6: 8}.get(int(by), 5)
    sy = acc % 360
    if sy < 24:
        sy = sy % 3
    else:
        sy = sy % 24
        if sy > 3:
            sy = sy % 3
    small_yo = {1: 1, 2: 2, 3: 3, 4: 4, 6: 5, 7: 6, 8: 7, 9: 8}.get(int(sy), 5)

    # 阳九/百六
    ly2 = lunar['年']
    yj = (ly2 + 12607) % 4560 % 456 % 12
    yang_jiu = _new_list(DI_ZHI, '寅')[yj - 1] if yj != 0 else _new_list(DI_ZHI, '寅')[11]
    bl = (ly2 + 12607) % 4320 % 288 % 24
    if bl > 12:
        bl = (bl - 12) % 12
        bai_liu = _new_list(DI_ZHI, '卯')[bl - 1] if bl != 0 else '申'
    elif bl == 0:
        bai_liu = _new_list(DI_ZHI, '酉')[11]
    else:
        bai_liu = _new_list(DI_ZHI, '酉')[bl - 1]

    # 纪元
    def _jiyuan():
        if ji in (0, 1, 2):
            seg = acc % 360
            # 紀/元按古籍「紀法六十」「元法七十二」口径：第1紀=1..60，甲子元=1..72（seg=0 归上一周壬子元段，与 k 记 72 局自洽）
            n2 = 6 if seg == 0 else (seg + 59) // 60
            n1 = int(seg % 72 % 24 / 3)
            if n1 == 0:
                n1 = 1
            if n1 > 6:
                n1 -= 6
            yn = 5 if seg == 0 else (seg + 71) // 72
            yuan_zhi = ['甲子', '丙子', '戊子', '庚子', '壬子'][yn - 1]
            return '第{}紀第{}{}元'.format('一二三四五六'[n2 - 1], '一二三四五六'[n1 - 1], yuan_zhi)
        if ji == 3:
            ji_n = _multi_key_get(EPOCHDICT, d_gz)
            yuan = _multi_key_get(JIYUAN_DICT, h_gz)
            return '第{}紀{}元'.format(ji_n, yuan)
        if ji == 4:
            ji_n = _multi_key_get(EPOCHDICT, h_gz)
            yuan = _multi_key_get(JIYUAN_DICT, h_gz)
            return '第{}紀{}元'.format(ji_n, yuan)

    # 八门值事与分布
    acc8 = acc % 240
    if acc8 == 0:
        acc8 = 120
    door_idx = acc8 // 30
    if door_idx % 30 != 0:
        door_idx += 1
    elif door_idx == 0:
        door_idx = 1
    doors = '開休生傷杜景死驚'
    door_val = doors[door_idx - 1] if door_idx <= 8 else doors[door_idx % 8 - 1]
    door_order = _new_list([8, 3, 4, 9, 2, 7, 6, 1], ty_num) if ty_num != 5 else None
    door_dist = dict(zip(door_order, _new_list(doors, door_val))) if door_order else None
    taiyi_door = door_dist.get(ty_num) if door_dist else None

    # 值年卦/值日卦/值时卦
    yn = accnum(0, method, year, month, day, hour, minute) % 64 or 64
    year_gua = GUA[yn]
    dn = accnum(2, method, year, month, day, hour, minute) % 64 or 64
    day_gua = GUA[dn]
    hn = accnum(3, method, year, month, day, hour, minute) % 64 or 64
    hour_gua = GUA[hn]

    # 文昌处境
    skyeyes_des = SKYEYES_SUMMARY[dun][k - 1]

    # 三才数描述
    def _cal_des(n):
        tnum = []
        if n > 10 and n % 10 > 5:
            tnum.append('三才足數')
        if n < 10:
            tnum.append('無天，二曜虛蝕、五緯失度、慧孛飛流、霜雹為害')
        if n % 10 < 5:
            tnum.append('無地，有崩地震、川竭蝗蝻之象')
        if n % 10 == 0:
            tnum.append('無人，口舌妖言更相殘賊，疾疫、遷移、流亡')
        if n in NUMDICT:
            tnum.append(NUMDICT[n])
        return tnum

    # 五将发不发
    if skyeyes_des == '' and home_gen != 5 and away_gen != 5:
        wujiang = '五將發。'
    elif home_gen == 5:
        wujiang = '主將主參不出中門，杜塞無門。'
    elif away_gen == 5:
        wujiang = '客將客參不出中門，杜塞無門。'
    else:
        wujiang = (skyeyes_des + '。五將不發。')

    # 三门具不具
    if taiyi_door is None:
        sanmen = '太乙入中宮，八門不布。'
    elif taiyi_door in '休生開':
        sanmen = '三門不具。'
    else:
        sanmen = '三門具。'

    # 主客胜负
    if away_cal < home_cal and home_gen != 5:
        shengfu = '客以少筭臨多，主人勝也。'
    elif away_cal < home_cal and home_gen == 5:
        shengfu = '雖客以少筭臨多，惟主人不出中門，主客俱不利，和。'
    elif away_cal > home_cal and away_gen != 5:
        shengfu = '客以多筭臨少，主人敗也。'
    elif away_cal > home_cal and away_gen == 5:
        shengfu = '雖客以多筭臨少，惟客人不出中門，主客俱不利，和。'
    else:
        shengfu = '主客旗鼓相當。'

    # 主客相关（掩迫关囚等简断）
    wc_wx, sj_wx = _gz_wuxing(wc), _gz_wuxing(sj)
    hguan = _nayin_wuxing(h_gz)
    if hguan == wc_wx:
        guan = '主關'
    elif hguan == sj_wx:
        guan = '客關'
    else:
        guan = '關'
    rel = _wx_relation(wc, sj)
    if rel == '我尅' and ty_num == home_gen:
        zhuke = '主將囚，不利主'
    elif rel == '我尅' and ty_num != home_gen:
        zhuke = '主尅客，主勝'
    elif rel == '尅我':
        zhuke = guan + '得主人，客勝'
    elif rel in ('比和', '生我', '我生'):
        zhuke = guan + rel + '，和'
    else:
        zhuke = guan

    # 飞鸟助战
    if fly_bird == ty_num:
        fbwl = '太乙所在宮有風雲飛鳥等來衝格迫擊太乙者，大敗之兆。'
    elif fly_bird == GONG2.get(wc):
        fbwl = '從主目上去擊客，主勝'
    elif fly_bird == GONG2.get(sj):
        fbwl = '從客目上去擊主，客勝'
    elif fly_bird in (home_gen, home_vgen):
        fbwl = '飛鳥扶主人陣者，主人勝'
    elif fly_bird in (away_gen, away_vgen):
        fbwl = '飛鳥扶客人陣者，客人勝'
    else:
        fbwl = '飛鳥方向不明確，和'

    # 二十八宿值日（沿基准库口径：取「下一个节气」+ 前一年同名节气距离，360 度宿度循环）
    def _starhouse():
        numlist = [13, 9, 16, 5, 5, 17, 10, 24, 7, 11, 25, 18, 17, 10, 17, 13, 14, 11, 16, 1, 9, 30, 3, 14, 7, 19, 19, 18]
        gensulist = []
        for i in range(28):
            gensulist += [SU[i]] * numlist[i]
        jqsulist = [('斗', 9), ('斗', 24), ('女', 8), ('危', 2), ('室', 1), ('壁', 1), ('奎', 4), ('婁', 2), ('胃', 4), ('昴', 4), ('畢', 8), ('參', 6), ('井', 1), ('井', 27), ('柳', 8), ('張', 3), ('翼', 1), ('翼', 16), ('軫', 13), ('角', 9), ('房', 1), ('氐', 2), ('尾', 6), ('箕', 24)]
        njq = next_jieqi(dt)
        if njq is None:
            return None
        idx = njq[2]
        su_name, su_deg = jqsulist[idx]
        prev_jd = None
        for info in sxtwl.getJieQiByYear(year - 1):
            if info.jqIndex == idx:
                prev_jd = info.jd
        if prev_jd is None:
            return None
        distance = int(_jd(dt)) - int(prev_jd)
        n = gensulist.index(su_name) + su_deg + distance
        if n > 360:
            return _new_list(gensulist, su_name)[(n - 360) % 360]  # 基准库此处会越界，取模防御
        return gensulist[n]

    star = _starhouse()

    # 太岁禽星
    if lunar['月'] in (11, 12) and prev_jieqi(dt) and prev_jieqi(dt)[1] == '立春':
        yq = (year - 1 + 15) % 28
    else:
        yq = (year + 15) % 28
    year_chin = SU[yq - 1] if yq != 0 else SU[27]

    # 始击值宿
    def _sf_num():
        sf_z = GONG_LIST.index(sj) + 1
        sf_su = SU_GONG.get(sj)
        yc_num = SU.index(year_chin) + 1
        total = yc_num + sf_z
        if total > 28:
            a = _new_list(SU, sf_su)[27]
            return _new_list(SU, a)[total - 28 - 1]
        return _new_list(SU, sf_su)[total - 1]

    sf_su_val = _sf_num()

    # 十天干岁始击落宫预测
    nian_gan = gz4[0][0]
    tengan_yc = None
    for gans, d in TENGAN_SHIJI.items():
        if nian_gan in gans:
            tengan_yc = d.get(_gz_wuxing(sj))
            break

    return {
        '太乙計': JI_NAME[ji], '太乙公式類別': METHOD_NAME[method],
        '公曆': '{}-{}-{} {}:{}'.format(year, month, day, hour, minute),
        '干支': gz4, '農曆': lunar, '紀元': _jiyuan(), '太歲': taishui,
        '局式': {'文': '{}遁{}局'.format(dun, k), '數': k, '年': li_tian, '積年數': acc},
        '太乙落宮': ty_num, '太乙': ty_gong, '天乙': sky_yi, '地乙': earth_yi,
        '四神': fgd, '直符': zhi_fu, '文昌': wc, '文昌處境': skyeyes_des,
        '始擊': sj, '合神': hg, '計神': jg, '定目': dm,
        '主算': home_cal, '主算描述': _cal_des(home_cal), '主將': home_gen, '主參': home_vgen,
        '客算': away_cal, '客算描述': _cal_des(away_cal), '客將': away_gen, '客參': away_vgen,
        '定算': set_cal, '定算描述': _cal_des(set_cal), '定將': set_gen, '定參': set_vgen,
        '君基': king_base, '臣基': officer_base, '民基': ppl_base,
        '五福': wufu, '帝符': king_fu, '太尊': tai_jun, '飛鳥': fly_bird,
        '三風': three_wind, '五風': five_wind, '八風': eight_wind,
        '大游': big_yo, '小游': small_yo, '飛符': fly_fu,
        '陽九': yang_jiu, '百六': bai_liu,
        '八門值事': door_val, '八門分佈': door_dist, '太乙所臨門': taiyi_door,
        '值年卦': year_gua, '值日卦': day_gua, '值時卦': hour_gua,
        '二十八宿值日': star, '太歲二十八宿': year_chin, '太歲值宿斷事': SU_DIST.get(year_chin, ''),
        '始擊二十八宿': sf_su_val, '始擊值宿斷事': SU_DIST.get(sf_su_val, ''),
        '十天干歲始擊落宮預測': tengan_yc, '行爻編年': xingyao_biannian(year),
        '推五將發不發': wujiang, '推三門具不具': sanmen,
        '推主客相闗法': zhuke, '推多少以占勝負': shengfu, '推太乙風雲飛鳥助戰法': fbwl,
    }


def format_pan(d):
    """盘面格式化输出"""
    lines = []
    lines.append('太乙神数 {}｜{}｜公曆 {}｜四柱 {}｜農曆 {}月{}日'.format(
        d['太乙計'], d['太乙公式類別'], d['公曆'],
        ' '.join(d['干支'][:4]), d['農曆']['月'], d['農曆']['日']))
    lines.append('紀元：{}｜太歲：{}｜局式：{}｜積年：{}'.format(
        d['紀元'], d['太歲'], d['局式']['文'], d['局式']['積年數']))
    lines.append('太乙：{}宮（{}）｜文昌（天目）：{}｜始擊（客目）：{}｜合神：{}｜計神：{}｜定目：{}'.format(
        d['太乙落宮'], d['太乙'], d['文昌'], d['始擊'], d['合神'], d['計神'], d['定目']))
    lines.append('主算：{}（主將 {}，主參 {}）｜客算：{}（客將 {}，客參 {}）｜定算：{}（定將 {}，定參 {}）'.format(
        d['主算'], d['主將'], d['主參'], d['客算'], d['客將'], d['客參'], d['定算'], d['定將'], d['定參']))
    lines.append('主算：{}｜客算：{}｜定算：{}'.format(
        '；'.join(d['主算描述']) or '無', '；'.join(d['客算描述']) or '無', '；'.join(d['定算描述']) or '無'))
    lines.append('三基：君基 {}｜臣基 {}｜民基 {}｜五福 {}｜帝符 {}｜太尊 {}'.format(
        d['君基'], d['臣基'], d['民基'], d['五福'], d['帝符'], d['太尊']))
    lines.append('四神 {}｜天乙 {}｜地乙 {}｜直符 {}｜飛符 {}｜陽九 {}｜百六 {}'.format(
        d['四神'], d['天乙'], d['地乙'], d['直符'], d['飛符'], d['陽九'], d['百六']))
    lines.append('飛鳥 {}｜三風 {}｜五風 {}｜八風 {}｜大游 {}｜小游 {}'.format(
        d['飛鳥'], d['三風'], d['五風'], d['八風'], d['大游'], d['小游']))
    lines.append('八門值事：{}｜八門分佈：{}'.format(
        d['八門值事'], ' '.join('{}門={}'.format(g, m) for g, m in d['八門分佈'].items())))
    lines.append('值年卦 {}｜值日卦 {}｜值時卦 {}'.format(d['值年卦'], d['值日卦'], d['值時卦']))
    _bn = d['行爻編年']
    if isinstance(_bn, dict):
        lines.append('行爻編年：{}卦{}爻（{}，之卦 {}，限內第 {} 年/共 {} 年）'.format(
            _bn['卦'], _bn['爻'], _bn['限'], _bn['之卦'], _bn['已行年'], _bn['限年']))
    else:
        lines.append('行爻編年：{}'.format(_bn))
    lines.append('二十八宿值日：{}｜太歲二十八宿：{}｜始擊二十八宿：{}'.format(
        d['二十八宿值日'], d['太歲二十八宿'], d['始擊二十八宿']))
    lines.append('五將：{}｜三門：{}'.format(d['推五將發不發'], d['推三門具不具']))
    lines.append('主客：{}｜勝負：{}｜飛鳥助戰：{}'.format(
        d['推主客相闗法'], d['推多少以占勝負'], d['推太乙風雲飛鳥助戰法']))
    if d['十天干歲始擊落宮預測']:
        lines.append('歲占：{}'.format(d['十天干歲始擊落宮預測']))
    return '\n'.join(lines)


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description='太乙神数排盘')
    p.add_argument('year', type=int)
    p.add_argument('month', type=int)
    p.add_argument('day', type=int)
    p.add_argument('hour', type=int)
    p.add_argument('minute', type=int, nargs='?', default=0)
    p.add_argument('--ji', type=int, default=0, help='0年计 1月计 2日计 3时计 4分计')
    p.add_argument('--method', type=int, default=0, help='0统宗 1金镜 2淘金歌 3太乙局')
    a = p.parse_args()
    print(format_pan(paipan(a.year, a.month, a.day, a.hour, a.minute, a.ji, a.method)))
