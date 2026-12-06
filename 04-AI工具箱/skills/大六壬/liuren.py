# -*- coding: utf-8 -*-
"""大六壬一键断卦：排盘 → 事类识别 → 类神取用 → 课象陈述 → 应期 → 课体格
断法层算法基准：santeb/daliuren（MIT，479 断言；判词层 2026-11-03 起只出「课象陈述」不出成败判语，
经 105 课人工标注检验，成败判词命中 42.3% 与抛硬币无显著差别 —— 判断权交还人）。
理论依据：_大六壬/断法理论整理.md（毕法赋 100 条 / 课经 / 分类断法 / 神煞 / 应期三派）。
"""
import sys

import liuren_paipan as lp

GAN, ZHI = lp.GAN, lp.ZHI
ELEM, ELEM_S, KE, SHENG = lp.ELEM, lp.ELEM_S, lp.KE, lp.SHENG
MOD = lambda n, m: n % m

# ---------- 事类 ----------
QTYPES = {
    'cai': {'kw': ['财', '钱', '财运', '收入', '奖金', '投资', '股票', '生意', '买卖', '盈利', '工资', '加薪', '基金', '理财', '债务', '借钱', '贷款'], 'l': '财运'},
    'guan': {'kw': ['工作', '升职', '晋升', '事业', '求职', '跳槽', '面试', '辞职', '上司', '老板', '同事', '职场', '事业运', '前途', '贵人相助', '靠山'], 'l': '事业'},
    'hun': {'kw': ['婚', '感情', '恋爱', '对象', '分手', '复合', '婚姻', '姻缘', '异性缘', '暧昧', '争吵', '和好', '挽回'], 'l': '感情'},
    'bing': {'kw': ['病', '健康', '身体', '医院', '手术', '怀孕', '生育', '体质', '不舒服', '调理'], 'l': '健康'},
    'song': {'kw': ['讼', '官司', '诉讼', '纠纷', '法律', '起诉', '调解', '仲裁', '判决', '审判', '法官'], 'l': '诉讼'},
    'shi': {'kw': ['失物', '丢失', '遗失', '找东西', '钥匙', '证件', '钱包', '手机', '东西', '掉了'], 'l': '失物'},
    'chu': {'kw': ['出行', '出门', '远行', '旅行', '旅游', '出差', '飞机', '火车', '搬家', '迁居', '动身', '回程', '回去', '赶路', '坐车', '开车', '路途', '路程', '上路', '启程', '要不要走'], 'l': '出行'},
    'xue': {'kw': ['考试', '学习', '升学', '学业', '答辩', '考研', '留学', '考学', '成绩'], 'l': '学业'},
    'tao': {'kw': ['桃花', '异性', '追求', '表白', '暗恋', '脱单', '相亲', '介绍对象'], 'l': '桃花'},
    'gui': {'kw': ['贵人', '助力', '帮忙', '帮助', '提携', '扶持', '靠山', '有无人帮', '有没有人', '能否遇到', '能不能遇到'], 'l': '人际关系'},
}


def detect_q(q):
    if not q or not q.strip():
        return None
    best, bs = None, 0
    for k, v in QTYPES.items():
        sc = sum(1 for kw in v['kw'] if kw in q)
        if sc > bs:
            bs, best = sc, {'key': k, 'l': v['l']}
    return best if bs >= 1 else None


def norm_q(q):
    if not q:
        return None
    if isinstance(q, str):
        return detect_q(q)
    if q.get('key'):
        return q
    if q.get('l'):
        for k, v in QTYPES.items():
            if v['l'] == q['l']:
                return {'key': k, 'l': q['l']}
    return None


# ---------- 常量表 ----------
JIANGS_SCORE = {'贵人': 3, '青龙': 3, '六合': 2, '太阴': 2, '太常': 1, '天后': 1,
                '朱雀': 0, '螣蛇': -1, '勾陈': -1, '玄武': -2, '天空': -2, '白虎': -3}
WX_SCORE = {'旺': 2.0, '相': 1.2, '休': 0.2, '囚': -0.9, '死': -1.8}
XI_MAP = {'木': '火', '火': '土', '土': '金', '金': '水', '水': '木'}
HE6 = {0: 1, 1: 0, 2: 11, 3: 10, 4: 9, 5: 8, 6: 7, 7: 6, 8: 5, 9: 4, 10: 3, 11: 2}
LQ_NAME = {'印': '印绶', '比': '比肩', '食': '食伤', '财': '妻财', '官': '官鬼'}
WX_BR = {'木': [2, 3], '火': [5, 6], '土': [1, 4, 7, 10], '金': [8, 9], '水': [11, 0]}
LS_ZHU = {'cai': '青龙', 'guan': '青龙', 'hun': '六合', 'bing': '白虎', 'song': '勾陈',
          'shi': '玄武', 'chu': '青龙', 'xue': '朱雀', 'tao': '六合', 'gui': '贵人'}
LS_SHA = {'cai': ['lu'], 'guan': ['lu'], 'chu': ['yima'], 'tao': ['taohua'], 'gui': ['de'], 'bing': ['lodge']}
LS_GANREL = {'生': 0.8, '被生': 0.2, '克': -1.0, '被克': 0.3, '比': 0.2, '无关': 0}
LS_HEAD = {'cai': '所占·求财', 'guan': '所占·官禄', 'hun': '所占·婚姻', 'tao': '所占·缘分',
           'bing': '所占·疾病', 'chu': '所占·出行', 'song': '所占·词讼', 'xue': '所占·学业',
           'shi': '所占·失物', 'gui': '所占·求贵', 'other': '所占·未定事类'}
SRC = {
    'kong': '〔卷三·疾病章「须防虎鬼驾马恶，死墓绝空最为凶」；求财章「财逢空墓最为难」〕',
    'dsj': '〔卷三·疾病章「死墓绝空最为凶」——原书四项并列，非独重空亡〕',
    'notIn': '〔卷三·求财章「闭口昴星皆不成，网罗任信空费力」；出行章「逼迫令人难进退」〕',
    'wx': '〔《玉成歌》「休囚传用总无成」；卷三·疾病章「全然脱败身衰羸」〕',
    'rel': '〔通说，非原句：卷三无「类神克日为恶神」之文，此为后世断法通名〕',
    'jiang': '〔通说，非原句；本页天将分值为自定〕',
    'pos': '〔自定：入初 1.0／入中 0.6／入末 0.8〕',
    'band': '〔自定：三态带宽 ±1.2〕',
}
LEISHEN = {
    'cai': {'liu': '妻财', 'jiang': ['青龙', '太常', '六合'], 'taboo': ['玄武', '天空'],
            'src': '卷三·求财章「贵坐生合求财吉，财逢空墓最为难」「玄武防失内争畏，龙生值喜徐徐收」',
            'note': '以妻财爻（日干所克者）为正类神；青龙、太常为财帛之神，六合主交易合伙。玄武主盗损暗昧，天空主虚浮落空。'},
    'guan': {'liu': '官鬼', 'jiang': ['青龙', '贵人', '太常'], 'taboo': ['天空', '玄武', '白虎'],
             'src': '卷三·仕宦章「欲问前程有与无，日辰虚实定荣枯」「鬼曜逢虎号催官，禄神临支当替役」',
             'note': '以官鬼爻（克日干者）为正类神；青龙主升迁、贵人主提携、太常主印绶俸禄。天空主失职落空，玄武主暗昧，白虎主压力刑伤。'},
    'hun': {'liu': '妻财', 'liuM': '妻财', 'liuF': '官鬼', 'jiang': ['六合', '天后', '青龙'], 'taboo': ['玄武', '天空', '白虎'],
            'src': '卷三·婚姻章「夫卜妻姻成不成，财居旬后总无情；女推夫婿将何断，鬼坐天中同此祥」「末传合处验成期」',
            'note': '男占妻取妻财、女占夫取官鬼（两套类神，不可混用）。六合为媒合、天后为妻位、青龙主喜庆。玄武主暧昧不明，天空主虚，白虎主刚猛。'},
    'bing': {'liu': '官鬼', 'jiang': ['青龙', '贵人'], 'taboo': ['天空', '螣蛇'],
             'src': '卷三·疾病章「病症之源寻虎鬼，沉疴之际看生龙」「福德（子孙爻）加临名解厄，贵医年命病全安」',
             'note': '以白虎乘官鬼（虎鬼）为病源、青龙（龙乘生气）为生机；子孙爻解厄，贵人主良医。螣蛇主惊疑怪异，天空主虚。'},
    'song': {'liu': '官鬼', 'jiang': ['贵人', '太阴'], 'taboo': ['白虎', '玄武', '勾陈'],
             'src': '卷三·占讼章「占讼日辰分主客，课传官鬼断输赢」「子孙制鬼患有救，父母化官祸无伤」',
             'note': '古法以官鬼爻定输赢；勾陈主争讼纠缠，朱雀主口舌词讼；贵人主官方得力，太阴主暗中化解。白虎主刑伤，玄武主暗证不明。'},
    'shi': {'liu': '', 'jiang': ['六合'], 'taboo': ['玄武', '天空'],
            'src': '卷三·贼盗章「卜赃失得凭财断」「玄武来方看所伫，地支临处知贼去」',
            'note': '玄武为贼盗、主失物；六合主物可寻；天空主散失。另看支上神与玄武所临之方，以定物之所在。'},
    'chu': {'liu': '', 'jiang': ['青龙', '六合'], 'taboo': ['白虎', '螣蛇', '玄武'],
            'src': '卷三·出行章「出行先看天干踪」「更忌驿马居天中，劝君不必似萍踪」',
            'note': '以日马（驿马）为正类神，兼看天上日干所临之地；青龙主路途顺畅，六合主同行得助。白虎主险阻，螣蛇主惊扰，玄武主途中失盗。'},
    'xue': {'liu': '父母', 'jiang': ['朱雀', '青龙', '贵人'], 'taboo': ['天空', '螣蛇'],
            'src': '卷三·选举「帘幕贵逢黄榜策，魁罡将遇青云客」「墓神覆日文理差，罗网缠身书旨晦」',
            'note': '朱雀为文书之神，父母爻（生我者）为印绶功名；青龙主喜庆，贵人主提携。天空主落第落空，螣蛇主临场惊乱。'},
    'tao': {'liu': '', 'jiang': ['六合', '天后', '太阴'], 'taboo': ['天空', '玄武'],
            'src': '卷三·婚姻章「四课无遥婚必舛」「狡童佚女奸淫许」',
            'note': '桃花（日支三合局之沐浴位）为正类神；六合主媒合，天后主姻缘，太阴主私情暗恋。天空主落空，玄武主暧昧不明。'},
    'gui': {'liu': '', 'jiang': ['贵人', '青龙', '太阴'], 'taboo': ['玄武', '天空'],
            'src': '卷三·趋谒章「干谒之利三六合，彼我两仪欲相洽」「引从告谒往必晤，任信寻访必难谐」',
            'note': '以天乙贵人为主类神；青龙主得力相助，太阴主暗中扶助。玄武主小人暗算，天空主虚言无实。'},
}


# ---------- 基础关系 ----------
def wx_state(br, jian_br):
    be, me = ELEM[br], ELEM[jian_br]
    if be == me:
        return '旺'
    if be == XI_MAP[me]:
        return '相'
    if be == SHENG[me]:
        return '休'
    if be == KE[me]:
        return '死'
    return '囚'


def wx_rel(a, b):
    """以 a 为主语：生=a生b，被生=b生a，克=a克b，被克=b克a"""
    if a == b:
        return '比'
    if SHENG[b] == a:
        return '生'
    if SHENG[a] == b:
        return '被生'
    if KE[a] == b:
        return '克'
    if KE[b] == a:
        return '被克'
    return '无关'


def liuqin5(ge, de):
    if ge == de:
        return '比'
    if SHENG[de] == ge:
        return '印'
    if KE[de] == ge:
        return '财'
    if SHENG[ge] == de:
        return '食'
    return '官'


def liu_wx(day_e, liu):
    if liu == '妻财':
        return KE[day_e]
    if liu == '官鬼':
        return next((k for k in KE if KE[k] == day_e), '')
    if liu == '子孙':
        return XI_MAP[day_e]
    if liu == '父母':
        return SHENG[day_e]
    return day_e


def rel_phrase(rel):
    return {'生': '生日干（古谓爱神）', '克': '克日干（古谓恶神）', '被生': '日干生之（耗泄）',
            '被克': '日干克之（我可制者为财）', '比': '与日干比和', '无关': '与日干无涉'}[rel]


def chuan_rel(rel):
    return {'生': '生日干', '克': '克日干', '被生': '日干生之', '被克': '日干克之',
            '比': '与日干比和', '无关': '与日干无涉'}[rel]


def wx_rel_note(a, b):
    rr = wx_rel(a, b)
    return {'生': '类神生本命（本命得生）', '克': '类神克本命（本命受克）',
            '被生': '本命生类神，求得之而有所耗', '被克': '本命克类神，我所求者反受我制',
            '比': '类神与本命比和', '无关': '类神与本命五行无涉'}[rr]


# ---------- 类神 ----------
def jiang_br(r, name):
    chuan = r['san_chuan']
    out = [b for b in chuan if r['jiang_pan'][b] == name]
    if out:
        return out
    return [i for i in range(12) if r['jiang_pan'][i] == name]


def leishen_br(r, qtype, gender=None):
    qtype = norm_q(qtype)
    none = {'brs': [], 'zhu': '', 'sha': [], 'liu': '', 'wx': ''}
    if not qtype or qtype['key'] not in LEISHEN:
        return none
    day_e = r['day_elem']
    L = LEISHEN[qtype['key']]
    out = []
    liu_sel = L['liu']
    if 'liuF' in L:
        liu_sel = L['liuF'] if gender == 'f' else L['liuM']
    if liu_sel:
        for b in WX_BR.get(liu_wx(day_e, liu_sel), []):
            if b not in out:
                out.append(b)
    zhu = LS_ZHU.get(qtype['key'], '')
    if zhu:
        for b in jiang_br(r, zhu):
            if b not in out:
                out.append(b)
    sha_br = []
    for sh in LS_SHA.get(qtype['key'], []):
        b = {'lu': r['lu_shen'], 'yima': r['yima'], 'taohua': r['taohua'],
             'de': r['de_shen'], 'lodge': r['day_lodge']}[sh]
        if b >= 0:
            sha_br.append(b)
            if b not in out:
                out.append(b)
    return {'brs': out, 'zhu': zhu, 'sha': sha_br, 'liu': liu_sel,
            'wx': liu_wx(day_e, liu_sel) if liu_sel else ''}


def leishen_score(r, qtype, nm=None):
    qtype = norm_q(qtype)
    empty = {'score': 0, 'brs': [], 'inC': [], 'detail': [], 'kong': False, 'zhu': ''}
    if not qtype or qtype['key'] not in LEISHEN:
        return empty
    ls = leishen_br(r, qtype, nm and nm.get('sex'))
    if not ls['brs']:
        return empty
    kv = r['kong_wang']
    jian = r['four_pillars']['mz']
    day_e = r['day_elem']
    chuan = r['san_chuan']
    in_c = [b for b in ls['brs'] if b in chuan]
    use = in_c if in_c else ls['brs']
    ssum, detail, any_kong = 0, [], False
    for b in use:
        s, pos = 0, chuan.index(b) if b in chuan else -1
        if in_c:
            s += [1.6, 0.8, 1.2][pos]
        kong = b in kv
        if kong:
            s -= 4.5
            any_kong = True
        d = {'br': b, 'pos': pos, 'kong': kong}
        d['wx'] = wx_state(b, jian)
        s += WX_SCORE[d['wx']] * 1.2
        d['jiang'] = r['jiang_pan'][b]
        s += JIANGS_SCORE[d['jiang']] * 0.8
        d['ganRel'] = wx_rel(ELEM[b], day_e)
        s += LS_GANREL[d['ganRel']]
        d['v'] = round(s, 3)
        detail.append(d)
        ssum += s
    score = ssum / len(use)
    if not in_c:
        score -= 1.2
    return {'score': round(score, 3), 'brs': ls['brs'], 'inC': in_c,
            'detail': detail, 'kong': any_kong, 'zhu': ls['zhu']}


def br_kong(r, br):
    return br in r['kong_wang']


# ---------- 课体格 ----------
KT_SANHE = [(11, 3, 7, '曲直'), (2, 6, 10, '炎上'), (8, 0, 4, '润下'), (5, 9, 1, '从革')]
KT_TU = [1, 4, 7, 10]


def keti(r):
    c, z, m = r['san_chuan']
    out = []
    if c == z == m:
        out.append({'name': '三传归一', 'note': '三传相同，事无变化，从头至尾一致；主专一，亦主无转机'})
    if c != z != m and c != m:
        for gp in KT_SANHE:
            if c in gp and z in gp and m in gp:
                out.append({'name': gp[3], 'note': '三传会成%s局' % gp[3]})
                break
        if c in KT_TU and z in KT_TU and m in KT_TU:
            out.append({'name': '稼穑', 'note': '三传皆土，主迟滞厚重，宜静守、利田宅'})
    if c != z or z != m:
        if z == (c + 1) % 12 and m == (z + 1) % 12:
            out.append({'name': '进茹', 'note': '三传顺连，事渐进，宜进取'})
        elif z == (c + 11) % 12 and m == (z + 11) % 12:
            out.append({'name': '退茹', 'note': '三传逆连，事渐退，宜守不宜进'})
        elif z == (c + 2) % 12 and m == (z + 2) % 12:
            out.append({'name': '顺间', 'note': '三传隔位顺行，事有隔阻而终进'})
        elif z == (c + 10) % 12 and m == (z + 10) % 12:
            out.append({'name': '逆间', 'note': '三传隔位逆行，事多反复'})
    if r['is_fu_yin']:
        out.append({'name': '伏吟', 'note': '月将临占时，主静，宜守不宜动'})
    if r['is_fan_yin']:
        out.append({'name': '反吟', 'note': '月将与占时相冲，主反复，去而复来'})
    return out


GE_SCOPE = {'木': 11, '火': 2, '金': 5, '水': 8, '土': 8}
GE_XUN_SHOU = [0, 10, 8, 6, 4, 2]
GE_XUN_WEI = [9, 7, 5, 3, 1, 11]


def keti_ge(r):
    out = []
    L = r['lessons']
    if len(L) < 4 or r['san_chuan'][0] is None:
        return out
    c, z, m = r['san_chuan']
    d_l, d_b = r['day_lodge'], r['day_br']
    s_gan, s_zhi = L[0]['u'], L[2]['u']
    e_gan, e_zhi = r['day_elem'], ELEM[d_b]
    has = {k['name'] for k in keti(r)}

    def add(n, note):
        if n in has:
            return
        has.add(n)
        out.append({'name': n, 'note': note})

    zm, mt = r['zongmen'], r['method_note']
    if zm == '贼克法':
        if '元首' in mt:
            add('元首', '四课一上克下，取克神发用。尊制卑，名正言顺，事出自然。')
        elif '重审' in mt:
            add('重审', '四课一下贼上，取贼神发用。卑犯尊，谋定后动，事多反复。')
    elif zm == '比用法':
        add('知一', '克贼并见，取与日干阴阳相比者发用，又名比用。事有两可，择其同类而从。')
    elif zm.startswith('涉害法'):
        if '见机' in mt:
            add('涉害·见机', '涉害深浅相等，取地盘四孟上神发用。事有多端而先机已露。')
        elif '察微' in mt:
            add('涉害·察微', '孟上无可取，取四仲上神发用。事隐而微，宜细察其几。')
        else:
            add('涉害·复等', '俱在孟位，取四课先见者发用。两雄相争，先者为得。')
    elif zm == '遥克法':
        if '弹射' in mt:
            add('弹射', '四课无克，取日干遥克课上神者发用。我力能及，事在掌握。')
        else:
            add('蒿矢', '四课无克，取课上神遥克日干者发用。力弱如矢之遥，事远而缓。')
    elif zm == '昴星法':
        if '虎视' in mt:
            add('昴星·虎视', '无克无遥，刚日取地盘酉上神发用。事无端绪，主张目而待。')
        else:
            add('昴星·冬蛇掩目', '无克无遥，柔日取天盘酉下神发用。事晦未明，宜蛰伏。')
    elif zm == '别责法':
        add('别责', '四课不全，取日干合神之上神发用。事有缺，须借力他方。')
    elif zm == '八专法':
        add('八专', '干支同位，四课止二课，阴阳不分。事专一，亦主偏执。')
    elif zm == '反吟法' and '井栏' in mt:
        add('井栏', '反吟无克，以日支驿马发用，中传支上、末传干上。天地翻覆而事有定所。')

    if c == 5 and z == 10 and m == 3:
        add('铸印', '三传巳戌卯：巳为炉、戌为印、卯为模范。主成器受印，利文书、官爵、迁转。')
    if c == 10 and z == 5 and m == 0:
        add('斫轮', '三传戌巳子：金木相斫而轮未成器。主虚名、多斫削，宜改业。')
    if c != z and z != m and c != m:
        SI, MG = [0, 3, 6, 9], [2, 8, 5, 11]
        if c in SI and z in SI and m in SI:
            add('三交', '三传皆四仲（子午卯酉），交加互见。主交关、交易、牵连不断。')
        if c in MG and z in MG and m in MG:
            add('玄胎', '三传俱孟（寅申巳亥），如胎之始萌。主新事初起、孕育未成。')

    if d_l != d_b:
        if s_gan == d_b and KE[e_gan] == e_zhi:
            add('赘婿', '支加干而干克支，如赘婿入宅。主寄人篱下、根基不固。')
        if s_gan == d_b and KE[e_zhi] == e_gan:
            add('上门乱首', '支加干而支克干，卑凌尊、下犯上。主家门不宁、仆妾生事。')
        if s_zhi == d_l:
            add('乱首', '干加支，自取其乱。主自招是非、舍己就人。')
    xun = r['idx60'] // 10
    if s_gan == GE_XUN_WEI[xun] and s_zhi == GE_XUN_SHOU[xun]:
        add('周遍', '干上旬尾、支上旬首，一旬周遍。主事在一旬内周而复始、循环不绝。')
    cs = GE_SCOPE.get(e_gan)
    if cs is not None and r['tianpan'][cs] == 4:
        add('天狱', '天罡加日干长生之位，名天狱。主囚系、争讼、进退不由己。')
    up = dn = 0
    for i, lo_ in enumerate(L):
        lo = e_gan if i == 0 else ELEM[lo_['l']]
        hi = ELEM[lo_['u']]
        if KE[hi] == lo:
            up += 1
        if KE[lo] == hi:
            dn += 1
    if up == 4:
        add('无禄', '四课皆上克下，上不容下。主失位、无俸、事不由己。')
    if dn == 4:
        add('绝嗣', '四课皆下贼上，下强而上无援。主孤立、嗣续艰难。')
    return out


# ---------- 课象陈述（判词层，不出成败判语） ----------
def kexiang_summary(out, b0, lq0, pos, in_c, j0, wx0, rel0, kong0, cs0):
    RP = {'生': '生日干', '克': '克日干', '被生': '日干生之', '被克': '日干克之',
          '比': '与日干比和', '无关': '与日干无涉'}
    kx = ['%s（%s·%s）' % (ZHI[b0], ELEM[b0], LQ_NAME[lq0])]
    kx.append(('入' + ['初传', '中传', '末传'][pos]) if in_c else '不入三传')
    kx.append(wx0 + '于月令')
    if rel0 in RP:
        kx.append(RP[rel0])
    if j0:
        kx.append(j0 + '加临')
    if kong0:
        kx.append('落旬空')
    if cs0 == '墓':
        kx.append('临墓（日干十二宫）')
    return (out['head'] or '') + '　' + '·'.join(kx)


def panding(r, qtype, nm=None):
    qtype = norm_q(qtype)
    key = qtype['key'] if qtype else 'other'
    head = LS_HEAD.get(key, LS_HEAD['other'])
    out = {'key': key, 'q': qtype and qtype['l'], 'head': head, 'ok': None,
           'verdict': '', 'lines': [], 'items': [], 'note': '', 'leishen': None}
    ls = leishen_score(r, qtype, nm)
    out['leishen'] = ls
    if not ls['brs']:
        out['verdict'] = '类神未定'
        out['lines'].append('本案未取到明确类神（所占为「%s」）。六壬以类神为断事主线——主线不立，则无从定判，此非「凶」，是「不可断」。' % (qtype and qtype['l'] or '未定事类'))
        out['note'] = '请确认所占之事属于何类。类神表为通说整理，未尽之处宜另参课经。'
        return out
    jian = r['four_pillars']['mz']
    chuan = r['san_chuan']
    day_br = r['day_br']
    day_e = r['day_elem']
    b0 = ls['inC'][0] if ls['inC'] else ls['brs'][0]
    wx0 = wx_state(b0, jian)
    j0 = r['jiang_pan'][b0]
    rel0 = wx_rel(ELEM[b0], day_e)
    lq0 = liuqin5(ELEM[b0], day_e)
    pos = chuan.index(b0) if b0 in chuan else -1
    kong0 = br_kong(r, b0)
    out['kong'] = kong0

    hard, soft, net = [], [], 0
    cs0 = r['chang_sheng'].get(ZHI[b0], '')
    if kong0:
        hard.append('类神落旬空')
    if cs0 == '墓':
        hard.append('类神临墓（日干十二宫·%s为%s之墓，古谓入库）' % (ZHI[b0], GAN[r['four_pillars']['dg']]))
    if ls['inC'] and wx0 == '死':
        hard.append('类神入传而值死于月令')
    LW = {'旺': 1.0, '相': 0.8, '休': -0.3, '囚': -0.6, '死': -1.0}
    LR = {'生': 1.0, '被生': 0.2, '克': -1.5, '被克': 0.6, '比': 0.2, '无关': 0}
    if ls['inC']:
        lv = [1.0, 0.6, 0.8][pos]
        net += lv
        soft.append(['入初传', '入中传', '入末传'][pos] + (' +' if lv > 0 else ' ') + str(lv))
    else:
        net -= 1.0
        soft.append('不入三传 -1.0')
    net += LW.get(wx0, 0)
    soft.append(wx0 + '于月令 ' + str(LW.get(wx0, 0)))
    net += LR.get(rel0, 0)
    soft.append(rel_phrase(rel0) + ' ' + str(LR.get(rel0, 0)))
    jv = JIANGS_SCORE.get(j0, 0) * 0.5
    net += jv
    if jv:
        soft.append((j0 or '无将') + (' +' if jv > 0 else ' ') + str(jv))
    out['net'] = round(net, 2)
    out['soft'] = soft
    out['hard'] = hard

    if hard:
        out['ok'] = False
    elif net >= 1.2:
        out['ok'] = True
    elif net <= -1.2:
        out['ok'] = False
    else:
        out['ok'] = None
    out['verdict'] = kexiang_summary(out, b0, lq0, pos, len(ls['inC']) > 0, j0, wx0, rel0, kong0, cs0)

    L0 = LEISHEN[key] or {}
    out['lines'].append('%s（%s·%s）为「%s」之类神，%s%s，%s于月令，%s。%s' % (
        ZHI[b0], ELEM[b0], LQ_NAME[lq0], qtype and qtype['l'] or '本案',
        ('入' + ['初传', '中传', '末传'][pos]) if ls['inC'] else '不入三传',
        ('，' + j0 + '加临') if j0 else '', wx0, rel_phrase(rel0),
        ('〔' + L0.get('src', '') + '〕') if L0.get('src') else ''))
    out['items'].append({'k': '类神', 'v': '%s（%s·%s）' % (ZHI[b0], ELEM[b0], LQ_NAME[lq0]),
                          'note': (('入' + ['初传', '中传', '末传'][pos]) if ls['inC'] else '不入三传')
                                  + ('·' + j0 if j0 else '') + '·' + wx0 + '·' + rel_phrase(rel0)})
    sx = []
    if kong0:
        sx.append('空')
    if cs0 == '墓':
        sx.append('墓')
    out['items'].append({'k': '死墓绝空', 'v': '·'.join(sx) if sx else '不犯',
                          'note': '四项中可机械判者两项：' + ('犯 ' + '、'.join(sx) if sx else '皆不犯')
                                  + '。「死」每月令一义、「绝」无干净判据，两项登记不收' + SRC['dsj']})
    reasons = []
    if cs0 == '墓':
        reasons.append('类神%s入%s之墓（日干十二宫），事入墓则难出、财入墓则难求，此为「死墓绝空」四项中之墓 %s'
                       % (ZHI[b0], GAN[r['four_pillars']['dg']], SRC['dsj']))
    if kong0:
        reasons.append('类神%s落旬空，古谓「事虚」「不足」，多以不实论；（按：历来亦有「出空填实」一说，两派并存，本页不判其应验）%s'
                       % (ZHI[b0], SRC['kong']))
    elif ls['kong'] and len(ls['brs']) > 1:
        reasons.append('另有候选类神落空（本次取用之%s未空），其力稍减——多支并存时，取未空者为断' % ZHI[b0])
    if not ls['inC']:
        reasons.append('三传不见类神，事无主线——古谓无发动之由 ' + SRC['notIn'])
    if wx0 == '死':
        reasons.append('类神值死于月令，' + ('且已入传，《玉成歌》所谓「休囚传用总无成」，古谓纵有其象而力不足'
                       if ls['inC'] else '然未入传，古谓其无力之影响亦随之减弱') + ' ' + SRC['wx'])
    elif wx0 in ('囚', '休'):
        reasons.append('类神休囚，力弱而缓——古谓纵成亦迟，当待旺相 ' + SRC['wx'])
    if JIANGS_SCORE.get(j0, 0) < 0:
        tjd = {'贵人': '天将之首，统御诸神。古谓主尊长、官贵、庇佑。',
               '螣蛇': '古谓主虚惊、怪异、惊恐变化。', '朱雀': '古谓主文书、口舌、信息言语。',
               '六合': '古谓主和合、婚姻、交易合作。', '勾陈': '古谓主争斗、诉讼、迟滞牵绊。',
               '青龙': '古谓主财禄、喜庆、进益。', '天空': '古谓主虚诈、空亡、漂渺无根。',
               '白虎': '古谓主刚猛、血光、威权孝服。', '太常': '古谓主宴饮、祭祀、馈赠常事。',
               '玄武': '古谓主盗贼、隐私、暗中之事。', '太阴': '古谓主阴私、隐藏、女性之事。',
               '天后': '古谓主恩泽、庇护、婚姻柔顺。'}[j0]
        reasons.append('%s压类神——%s，古谓阻滞之象 %s' % (j0, tjd, SRC['jiang']))
    if rel0 == '克':
        reasons.append('类神克日干，古谓「恶神」（术语）——古法于此存戒心 ' + SRC['rel'])
    if JIANGS_SCORE.get(j0, 0) > 0 and ls['inC'] and wx0 in ('旺', '相'):
        reasons.append('吉将乘旺、类神入传——古谓正格（术语） ' + SRC['jiang'])
    for ri_ in reasons:
        out['lines'].append(ri_ + '。')

    rc, rm = wx_rel(ELEM[chuan[0]], day_e), wx_rel(ELEM[chuan[2]], day_e)
    if rc == '克' and rm in ('生', '比'):
        s2 = '初传%s克日干而末传%s生日干——古谓先难后易' % (ZHI[chuan[0]], ZHI[chuan[2]])
    elif rc in ('生', '比') and rm == '克':
        s2 = '初传%s生日干而末传%s克日干——古谓先易后难' % (ZHI[chuan[0]], ZHI[chuan[2]])
    elif rc == '克' and rm == '克':
        s2 = '初末皆克日干，古谓首尾受制'
    elif rc == '生' and rm == '生':
        s2 = '初末皆生日干，古谓首尾相生'
    else:
        s2 = '三传%s→%s→%s，初%s，末%s，走向平平，未见显要转折' % (
            ZHI[chuan[0]], ZHI[chuan[1]], ZHI[chuan[2]], chuan_rel(rc), chuan_rel(rm))
    out['lines'].append(s2 + '。')
    out['items'].append({'k': '三传', 'v': '%s→%s→%s' % tuple(ZHI[k] for k in chuan), 'note': s2})

    kt = keti_ge(r)
    if kt:
        kn = [k['name'] for k in kt]
        out['lines'].append('课体见%s：%s' % ('、'.join(kn), kt[0]['note']))   # note 自带句号
        out['items'].append({'k': '课体', 'v': '、'.join(kn), 'note': kt[0]['note']})

    if nm and nm.get('benBr') is not None:
        nm_txt = '占者本命%s，%s；行年%s%s。%s。' % (
            ZHI[nm['benBr']], '本命入三传，事与己身相关' if nm['benInChuan'] else '本命不入三传',
            ZHI[nm['xingBr']], '入三传，事应在当年' if nm['xingInChuan'] else '未入三传',
            wx_rel_note(ELEM[b0], ELEM[nm['benBr']]))
        out['lines'].append(nm_txt)
        out['items'].append({'k': '年命', 'v': '本命%s·行年%s' % (ZHI[nm['benBr']], ZHI[nm['xingBr']]),
                              'note': ('本命入传' if nm['benInChuan'] else '本命不入传')
                                      + '·' + ('行年入传' if nm['xingInChuan'] else '行年未入传')})
    out['note'] = ('判据来源：各行末尾〔〕内为出典（《大六壬指南》卷三会纂为主，《玉成歌》《六壬说约》为旁证）。'
                   '仅三项无文献支撑，已标〔自定〕：%s、%s、天将吉凶分值。' % (SRC['pos'], SRC['band']))
    return out


# ---------- 应期 ----------
def yingqi(r, qtype, nm=None):
    out = {'win': '', 'speed': '', 'items': [], 'lines': [], 'note': ''}
    ls = leishen_score(r, qtype, nm)
    chuan = r['san_chuan']
    day_br = r['day_br']
    jian = r['four_pillars']['mz']
    b0 = ls['inC'][0] if ls['inC'] else (ls['brs'][0] if ls['brs'] else chuan[0])
    wx0 = wx_state(b0, jian)
    fast = wx0 in ('旺', '相')

    if br_kong(r, b0):
        out['win'] = '无定期'
        out['speed'] = '虚'
        out['lines'].append('类神落旬空。历来「空亡多应虚空，少应填实」，本页不取「出空即应」一说——空则事体不实，强指一日反成虚妄。')
        out['items'].append({'k': '应期', 'v': '无定期', 'note': '类神空亡，事体不实'})
        out['note'] = '此为一派之说：另派主张「出旬填实即应」。本页择前者，故不给日期。'
        return out

    pos = chuan.index(b0) if b0 in chuan else -1
    spd = '速' if fast else '迟'
    if not ls['inC']:
        where, spd = '类神不入三传，无应之基', '迟'
    elif pos == 0:
        where = '类神在于初传，事之发动已见'
    elif pos == 1:
        where, spd = '类神见于中传，应期稍后', '迟'
    else:
        where, spd = '类神见于末传，应期在后', '迟'

    win, src = '', ''
    yb = r['four_pillars']['yz']
    if chuan[0] == yb:
        win, src = '应在本年之内', '太岁发用（《六壬金铰剪》克应）'
    elif chuan[0] == jian:
        win, src = '应在本月之内', '月建发用'
    elif chuan[0] == r['yuejiang_zhi']:
        win, src = '应在日躔之内（本月节令中）', '月将发用'
    elif chuan[0] == (r['kong_wang'][0] + 2) % 12:
        win, src = '应在本旬之内', '旬首发用'
    elif chuan[0] == day_br:
        win, src = '应在本日', '当日支发用'
    elif chuan[0] == r['four_pillars']['hz']:
        win, src = '应在当时（目下）', '真时发用'
    if not win:
        st = (chuan[0] - day_br) % 12
        s4 = [ZHI[(day_br + si) % 12] for si in range(1, 5)]
        if 1 <= st <= 4:
            win = '应在第%d日之后（本日支%s顺推四位为%s，发用%s居其第%d位）' % (st, ZHI[day_br], '、'.join(s4), ZHI[chuan[0]], st)
        else:
            win = '本日支%s顺推四位为%s，发用%s不在其内 —— 不当以日推，远则应于年月' % (ZHI[day_br], '、'.join(s4), ZHI[chuan[0]])
        src = '发见岁月旬时者，以本日地支顺推四位（四位已由引擎算定）'
    if r['is_fu_yin']:
        win += '；伏吟主静，宜取类神之冲（%s）日为动日' % ZHI[(b0 + 6) % 12]
    if r['is_fan_yin']:
        win += '；反吟主反复，宜取类神之合（%s）日为定日' % ZHI[HE6[b0]]
    out['win'] = win
    out['speed'] = spd
    out['lines'].append(where + '；' + win + '。' + ('（' + src + '）' if src else ''))
    out['lines'].append('迟速以类神落传之位为准，故判「%s」；「旺相速、休囚迟」为另一说，本案类神%s于月令——两说未必同向，本页取前者。' % (spd, wx0))
    if qtype and qtype.get('key') == 'hun':
        mo_h = HE6[chuan[2]]
        out['lines'].append('婚姻章另有专法：「末传合处验成期」——本课末传%s，其合在%s，专占婚姻者可先取此日为成期。〔卷三·婚姻章〕此与本页「类神为主」的通用口径并存，非一概替换。' % (ZHI[chuan[2]], ZHI[mo_h]))
        out['items'].append({'k': '专法·末传合处', 'v': ZHI[mo_h], 'note': '婚姻章专法：末传%s之合' % ZHI[chuan[2]]})
    out['items'].append({'k': '应期', 'v': win, 'note': src or '类神方位'})
    out['items'].append({'k': '迟速', 'v': spd, 'note': '类神%s于月令' % wx0})
    out['note'] = '应期三种古法并存，本页取「类神为主、初传为辅」一派；末传只在吉凶已萌时方用。窗口分级（年/月/日躔/旬/日/时）与卷三行人章「更详年月节旬候，日辰正时鳞次透」相合。'
    return out


# ---------- 年命 ----------
def nianming(r, by, bm=1, bd=1, sex='男', year=None):
    """本命/行年。行年：男一岁起寅顺行、女一岁起申逆行（主流说；分歧见 santeb 注释）"""
    if not r or not by:
        return None
    female = (sex == '女')
    # 本命支 = 生年支（立春分界）
    jq = lp._jieqi_list(by)
    lichun = next((ts for ts, idx in jq if idx == 3 and ts[0] == by), None)
    cur = (by, bm, bd, 12, 0, 0)
    sy = by if (lichun is not None and cur >= lichun) else by - 1
    ben = (sy - 4) % 12
    cur_y = year if year else r['four_pillars'].get('_year', 2026)
    xu = max(cur_y - by + 1, 1)
    xing = (9 - xu) % 12 if female else (xu + 1) % 12
    hm = r['tianpan']
    kv = r['kong_wang']
    g = r['jiang_pan_earth']   # 地盘位 → 天将
    day_e = r['day_elem']
    chuan = r['san_chuan']
    return {'by': by, 'sex': '女' if female else '男', 'xuSui': xu,
            'benBr': ben, 'xingBr': xing,
            'benShang': hm[ben], 'benJiang': g[ben],
            'xingShang': hm[xing], 'xingJiang': g[xing],
            'benInChuan': ben in chuan, 'xingInChuan': xing in chuan,
            'benKong': ben in kv, 'xingKong': xing in kv,
            'benWxRel': wx_rel(ELEM[ben], day_e),
            'benLq': liuqin5(ELEM[ben], day_e)}


# ---------- 汇总渲染 ----------
def divine(year, month, day, hour, minute=0, second=0, q='', jingdu=None,
           method='zhuanpan', nm=None, yue_jiang=None):
    """排盘 + 断卦（转盘）。nm: nianming() 结果。返回渲染文本。"""
    r = lp.paipan_zhuanpan(year, month, day, hour, minute, second, jingdu=jingdu, yue_jiang=yue_jiang)
    r['four_pillars']['_year'] = year
    qtype = norm_q(q)
    lines = [lp._render_text(r)]
    lines.append('')
    lines.append('══ 课象（只陈述盘上可复核的事实，不作成败判断） ══')
    if qtype:
        pan = panding(r, qtype, nm)
        lines.append(pan['verdict'])
        lines.append('')
        for ln in pan['lines']:
            lines.append(ln)
        yq = yingqi(r, qtype, nm)
        lines.append('')
        lines.append('══ 应期 ══')
        for ln in yq['lines']:
            lines.append(ln)
    else:
        lines.append('未识别事类。请用「求财/事业/感情/健康/诉讼/失物/出行/学业/桃花/贵人」等词描述所问之事，'
                     '或直接给出问题文本，六壬以类神为断事主线，主线不立则无从定判。')
    lines.append('')
    lines.append('提示：本输出为排盘事实 + 古籍断法依据的陈述；吉凶趋势、具体行动请结合现实自行判断。'
                 '内容仅供文化研究与娱乐参考，不构成任何决策依据。')
    return '\n'.join(lines)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='大六壬一键断卦（转盘）')
    ap.add_argument('pos', nargs='*', help='年 月 日 时 [分] [秒] ["所问之事"]')
    ap.add_argument('--year', type=int); ap.add_argument('--month', type=int)
    ap.add_argument('--day', type=int); ap.add_argument('--hour', type=int)
    ap.add_argument('--minute', type=int, default=0); ap.add_argument('--second', type=int, default=0)
    ap.add_argument('--q', default='', help='所问之事')
    ap.add_argument('--jingdu', type=float, help='东经（真太阳时）')
    ap.add_argument('--city', help='城市名')
    ap.add_argument('--birth', type=int, help='出生年（年命）')
    ap.add_argument('--sex', choices=['男', '女'], default='男')
    ap.add_argument('--yuejiang', help='手动月将支（测试）')
    a = ap.parse_args()
    q_text = a.q
    if a.pos:
        if len(a.pos) < 4:
            sys.exit('位置参数至少需要 年 月 日 时')
        year, month, day, hour = int(a.pos[0]), int(a.pos[1]), int(a.pos[2]), int(a.pos[3])
        rest = a.pos[4:]
        minute = second = 0
        if rest:
            if rest[0].isdigit():
                minute = int(rest[0])
                rest = rest[1:]
                if rest and rest[0].isdigit():
                    second = int(rest[0])
                    rest = rest[1:]
            if rest:
                q_text = ' '.join(rest)
    else:
        if not all([a.year, a.month, a.day, a.hour is not None]):
            sys.exit('请提供 --year --month --day --hour（或位置参数）')
        year, month, day, hour, minute, second = a.year, a.month, a.day, a.hour, a.minute, a.second
    if a.city and a.jingdu is None:
        if a.city not in lp.CITIES:
            sys.exit('未知城市：%s（可用：%s）' % (a.city, '/'.join(lp.CITIES)))
        a.jingdu = lp.CITIES[a.city]
    nm = None
    r0 = lp.paipan_zhuanpan(year, month, day, hour, minute, second, jingdu=a.jingdu)
    r0['four_pillars']['_year'] = year
    if a.birth:
        nm = nianming(r0, a.birth, 1, 1, a.sex, year)
    print(divine(year, month, day, hour, minute, second, q_text, a.jingdu, 'zhuanpan', nm,
                 ZHI.index(a.yuejiang) if a.yuejiang else None))
