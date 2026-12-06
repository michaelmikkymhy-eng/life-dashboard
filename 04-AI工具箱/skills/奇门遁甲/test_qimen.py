# -*- coding: utf-8 -*-
"""奇门引擎回归测试（零依赖，直接 python test_qimen.py 运行）

基准来源：
  - 拆补法：张志春《神奇之门》体系现代案例（14 个六项全对）+ qimen-rs 交叉验证
  - 置闰法：豆丁《超神接气》文档经典置闰实例（1898 大雪、1959 芒种，9/9 通过）
  - 历法：sxtwl 节气交接 + 23点/0点换日口径
运行：python test_qimen.py
"""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
import qimen_paipan as qp

PASS = 0
FAIL = 0
FAILED = []


def check(name, got, exp):
    global PASS, FAIL
    if got == exp:
        PASS += 1
    else:
        FAIL += 1
        FAILED.append(f"{name}: 期望 {exp!r}，实际 {got!r}")


def dingju(r):
    return f"{r['dun']}遁{r['ju']}局 {r['jieqi']}{r['yuan']}元"


def fu_men(r):
    """值符星落宫、值使门落宫"""
    fg = next(p['number'] for p in r['palaces'] if p['deity'] == '值符')
    sg = next(p['number'] for p in r['palaces'] if p['door'] == r['fu_door'])
    return r['fu_star'], fg, r['fu_door'], sg


def four(r):
    f = r['four_pillars']
    return f"{f['year']} {f['month']} {f['day']} {f['hour']}"


# ---------- A. 拆补法：现代官方案例 ----------
print("A. 拆补法官方案例")
r = qp.paipan(1996, 11, 4, 8)
check("A1 1996-11-04 四柱", four(r), "丙子 戊戌 乙巳 庚辰")
check("A1 定局", dingju(r), "阴遁2局 霜降下元")
check("A1 值符值使", fu_men(r), ('天蓬', 9, '休', 4))
check("A1 日空", qp.analyze(r)['day_kong_gong'], [3, 8])
check("A1 时空", qp.analyze(r)['hour_kong_gong'], [2, 7])

r = qp.paipan(2003, 10, 29, 11)
check("A2 2003-10-29 定局", dingju(r), "阴遁2局 霜降下元")
check("A2 值符值使", fu_men(r), ('天蓬', 7, '休', 2))

r = qp.paipan(2002, 10, 5, 7)
check("A3 2002-10-05 四柱", four(r), "壬午 己酉 丙午 壬辰")
check("A3 定局", dingju(r), "阴遁4局 秋分下元")
check("A3 值符值使", (r['fu_star'], r['fu_door']), ('天芮', '死'))

r = qp.paipan(1997, 6, 5, 17)
check("A4 1997-06-05 定局", dingju(r), "阳遁8局 小满下元")
check("A4 值符值使", fu_men(r), ('天辅', 2, '杜', 2))

r = qp.paipan(1984, 5, 18, 17)
check("A5 1984-05-18 拆补定局", dingju(r), "阳遁4局 立夏上元")
check("A5 值符值使", fu_men(r), ('天任', 2, '生', 4))

# 夏至交节边界（2001-06-21 16:12 交夏至）
r = qp.paipan(2001, 6, 21, 15)
check("A6 夏至前15时(拆补)", dingju(r), "阳遁3局 芒种中元")
r = qp.paipan(2001, 6, 21, 17)
check("A7 夏至后17时(拆补)", dingju(r), "阴遁3局 夏至中元")

# ---------- B. 置闰法：官方案例 + 置闰黄金标准 ----------
print("B. 置闰法案例")
r = qp.paipan(1984, 5, 18, 17, method='zhirun')
check("B1 1984-05-18 置闰定局", dingju(r), "阳遁5局 小满上元")
check("B1 值符值使", fu_men(r), ('天英', 6, '景', 2))

r = qp.paipan(2001, 9, 1, 18, method='zhirun')
check("B2 2001-09-01 置闰定局", dingju(r), "阴遁9局 白露上元")
check("B2 值符值使", (r['fu_star'], r['fu_door']), ('天禽', '死'))

# 置闰法与拆补法在夏至交节日一致（符头对齐）
r = qp.paipan(2001, 6, 21, 17, method='zhirun')
check("B3 2001-06-21 置闰=拆补", dingju(r), "阴遁3局 夏至中元")

# 1898 年大雪置闰（豆丁《超神接气》实例）
check("B4 1898-12-07", dingju(qp.paipan(1898, 12, 7, 12, method='zhirun')), "阴遁1局 大雪下元")
check("B5 1898-12-12 闰上元", dingju(qp.paipan(1898, 12, 12, 12, method='zhirun')), "阴遁4局 大雪上元")
check("B6 1898-12-22 闰下元", dingju(qp.paipan(1898, 12, 22, 12, method='zhirun')), "阴遁1局 大雪下元")
check("B7 1898-12-27 冬至接气", dingju(qp.paipan(1898, 12, 27, 12, method='zhirun')), "阳遁1局 冬至上元")

# 1959 年芒种置闰
check("B8 1959-06-06", dingju(qp.paipan(1959, 6, 6, 12, method='zhirun')), "阳遁9局 芒种下元")
check("B9 1959-06-21 闰下元", dingju(qp.paipan(1959, 6, 21, 12, method='zhirun')), "阳遁9局 芒种下元")
check("B10 1959-06-26 夏至接气", dingju(qp.paipan(1959, 6, 26, 12, method='zhirun')), "阴遁9局 夏至上元")

# ---------- C. 历法边界 ----------
print("C. 历法边界")
r = qp.paipan(2024, 12, 26, 23, 30)
check("C1 23点换日(zi_start)", four(r), "甲辰 丙子 乙丑 丙子")
r = qp.paipan(2024, 12, 26, 23, 30, day_boundary='midnight')
check("C2 0点换日(midnight)", four(r), "甲辰 丙子 甲子 甲子")

# ---------- D. 断法层锚点 ----------
print("D. 断法层锚点")
a = qp.analyze(qp.paipan(1996, 11, 4, 8))
pats = {pt['name']: pt['gong'] for pt in a['patterns']}
check("D1 刑格在1宫", pats.get('刑格'), 1)
g1 = next(p for p in a['palaces'] if p['number'] == 1)
check("D2 庚己克应", g1['tags']['ke_ying'], "庚己：刑格，官司被重刑")

# 案例B断语断言（2001-09-01 置闰盘，11 条断语曾全部自洽）
r = qp.paipan(2001, 9, 1, 18, method='zhirun')
idx = {p['number']: p for p in r['palaces']}
g_ding = next(g for g, p in idx.items() if p['heaven_stem'] and p['heaven_stem'][0] == '丁')
check("D3 丁落7宫", g_ding, 7)
check("D4 丁下临庚", idx[g_ding]['earth_stem'], '庚')
check("D5 丁乘六合", idx[g_ding]['deity'], '六合')
check("D6 丁临开门", idx[g_ding]['door'], '开')
g_sheng = next(g for g, p in idx.items() if p['door'] == '生')
check("D7 生门落1宫", g_sheng, 1)

# ---------- E. 断卦层：用神匹配 + duangua ----------
print("E. 断卦层")
check("E1 求财用神", qp.match_yongshen('求财')[0], '求财')
check("E2 婚姻用神", qp.match_yongshen('婚姻')[0], '婚姻')
check("E3 默认用神", qp.match_yongshen('随便问一下')[0], '综合')

d = qp.duangua(2001, 9, 1, 18, '投资买地', method='zhirun')
zs = {s['yongshen']: s['gong'] for s in d['zhu_states']}
check("E4 生门落1宫", zs.get('生门'), 1)
check("E5 戊落1宫", zs.get('戊'), 1)
ding_tian = next(s['gong'] for s in d['fu_states'] if s['desc'].startswith('日干丁（天盘'))
check("E6 日干丁(天盘)落7宫", ding_tian, 7)
check("E7 judge结构", 'overall' in d['judge'] and 'score' in d['judge'], True)
check("E8 yingqi结构", isinstance(d['yingqi'], list), True)

# ---------- F. 特殊格局 ----------
print("F. 特殊格局")
# 1996-11-04 08:00 阴遁2局：时柱庚辰，庚金克日干乙木（阳克阴不成立），不应有五不遇时
a = qp.analyze(qp.paipan(1996, 11, 4, 8))
sp_names = [pt['name'] for pt in a['special']]
check("F1 无五不遇时(阴阳异)", '五不遇时' in sp_names, False)

# 三奇升殿：丁到7宫（案例B置闰盘丁落7宫）
a2 = qp.analyze(qp.paipan(2001, 9, 1, 18, method='zhirun'))
sp2 = {pt['name']: pt['gong'] for pt in a2['special']}
check("F2 丁奇升殿在7宫", sp2.get('三奇升殿'), 7)

# ---------- G. 专项断法 ----------
print("G. 专项断法")
# 求财用神精确匹配
check("G1 投资用神", qp.match_yongshen('投资')[0], '求财')
check("G2 打官司用神", qp.match_yongshen('打官司')[0], '诉讼')
check("G3 找工作用神", qp.match_yongshen('找工作')[0], '工作')
check("G4 比赛用神", qp.match_yongshen('比赛')[0], '竞技')
check("G5 下雨用神", qp.match_yongshen('下雨')[0], '天气')

# 专项断法结构：duangua 应含 zhuanxiang 且含取用神指引 + 结论
dm = qp.duangua(2024, 5, 18, 17, '婚姻')
zx = dm['zhuanxiang']
check("G6 专项断法结构", ('yongshen_guide' in zx and 'conclusions' in zx and 'info' in zx), True)
hit = {c['say'] for c in zx['conclusions'] if c['hit']}
# 乙落7宫(兑金) 庚落4宫(巽木)：金克木 → 乙庚相克，婚事难成
check("G7 乙庚相克触发", any('乙庚相克' in s for s in hit), True)

# 疾病：天芮为病星主用神；天心/乙为医药辅用神
dz = qp.match_yongshen('身体')
check("G8 疾病主用神天芮", dz[1][0], '天芮')
check("G9 疾病辅含天心乙", '天心' in dz[2] and '乙' in dz[2], True)

# 取用神速查表覆盖 13 类专项
check("G10 专项用神表", len(qp.ZHUANXIANG_YONGSHEN) >= 13, True)

# 年命用神（张志春：婚姻/工作/考试/寻人兼看年命）
check("G11 年命干计算", qp.GAN[(1973 - 4) % 10], '癸')
dn = qp.duangua(1996, 11, 4, 8, '母测子毕业分配', nianming=1973)
nm_gong = next((s['gong'] for s in dn['zhu_states'] if s['desc'].startswith('年命癸（天盘')), None)
check("G12 年命癸天盘落4宫", nm_gong, 4)
check("G13 年命入主用神", '年命' in dn['zhu_yongshen'], True)

# 求财细分
check("G14 开店细分", qp._qiucai_subtype('开店做生意'), '开店')
check("G15 借贷细分", qp._qiucai_subtype('向银行贷款'), '借贷')
check("G16 讨债细分", qp._qiucai_subtype('讨债'), '讨债')
d_loan = qp.duangua(2024, 12, 26, 3, '向银行贷款')
check("G17 借贷细分入info", any('借贷' in i for i in d_loan['zhuanxiang']['info']), True)

# 方向类断法
check("G18 南方->9宫", qp._direction_gong('去南方出差'), 9)
check("G19 东南->4宫", qp._direction_gong('东南方向'), 4)
check("G20 西北->6宫", qp._direction_gong('往西北走'), 6)
d_trip = qp.duangua(2024, 12, 26, 3, '去南方出差')
check("G21 出行方向入info", any('南' in i for i in d_trip['zhuanxiang']['info']), True)

# 胎产：坤宫天盘星(胎儿)与天芮(母)生克；驿马（《开悟之门》：按时支三合局，酉时→马在亥6宫）
dt = qp.duangua(2024, 5, 18, 17, '怀孕生产')
check("G22 胎产母胎比和", any('母胎比和' in c['say'] for c in dt['zhuanxiang']['primary']), True)
check("G23 驿马(酉时->亥6宫)", qp._yima_gong(qp.paipan(2024, 5, 18, 17)), 6)

# ---------- H. 原书核对修正 ----------
print("H. 原书核对修正")
check("H1 庚壬克应=小格", qp.GAN_KE_YING['庚壬'], '小格，远走迷失道路，男女音信皆阻')
check("H2 癸丙克应=华盖悖格", qp.GAN_KE_YING['癸丙'], '华盖悖格，贵贱逢之皆不利')
check("H3 壬乙克应=男子嗟呀", qp.GAN_KE_YING['壬乙'], '小蛇得势，女子温柔，男子嗟呀，占孕生子')
check("H4 庚戊克应=值符伏宫", qp.GAN_KE_YING['庚戊'], '值符伏宫，谋为百事皆凶')
check("H5 乙丙克应含夫妻离别", qp.GAN_KE_YING['乙丙'], '奇仪顺遂，吉星迁官进职，遇凶星夫妻离别')
check("H6 寻人问子→时干", qp._xunren_yongshen('我儿子走失了'), '时干')
check("H7 寻人问长辈→年干", qp._xunren_yongshen('我父亲走失了'), '年干')
check("H8 寻人问同辈→月干", qp._xunren_yongshen('我弟弟走失了'), '月干')
check("H9 寻人主用神=行人", qp.duangua(2024, 12, 26, 3, '父亲走失了')['zhu_yongshen'], ['行人'])
# 婚姻插足者（原书婚姻例2：2001-04-06 申时 阳遁1局，乙地盘临丙）
dm = qp.duangua(2001, 4, 6, 16, '婚姻')
hits = {c['say'] for c in dm['zhuanxiang']['conclusions'] if c['hit']}
check("H10 乙地盘临丙插足", any('地盘临丙' in s for s in hits), True)

# ---------- I. 九星旺相休囚废（《开悟之门》落宫为主） ----------
print("I. 九星旺相休囚废")
check("I1 天蓬(水)落坎1(水)=相", qp._star_wang_fei('水', '水'), '相')
check("I2 天蓬(水)落震3(木)=旺", qp._star_wang_fei('水', '木'), '旺')
check("I3 天蓬(水)落离9(火)=休", qp._star_wang_fei('水', '火'), '休')
check("I4 天蓬(水)落乾6(金)=废", qp._star_wang_fei('水', '金'), '废')
check("I5 天蓬(水)落坤2(土)=囚", qp._star_wang_fei('水', '土'), '囚')

# ---------- J. 术语后期主名 + 入墓/入库 ----------
print("J. 术语后期主名 + 入墓/入库")
check("J1 庚戊=值符伏宫", qp.GAN_KE_YING['庚戊'], '值符伏宫，谋为百事皆凶')
check("J2 辛庚=天狱自刑", qp.GAN_KE_YING['辛庚'].startswith('天狱自刑'), True)
check("J3 壬壬=天狱自刑", qp.GAN_KE_YING['壬壬'].startswith('天狱自刑'), True)
check("J4 乙奇入墓=6宫(戌墓)", qp.GAN_MU['乙'], 6)
check("J5 乙(阴木)月令卯=旺相", qp._gan_wang_shuai('乙', 3), '旺相')
check("J6 乙(阴木)月令酉=休囚", qp._gan_wang_shuai('乙', 9), '休囚')
check("J7 甲(阳木)月令午=休囚", qp._gan_wang_shuai('甲', 6), '休囚')
check("J8 庚(阳金)月令巳=旺相", qp._gan_wang_shuai('庚', 5), '旺相')

# ---------- K. 天气五分法 ----------
print("K. 天气五分法")
# 书《神奇之门》例4：2004-06-07 午时，天柱值符乘壬落坎1宫，主大雨、雷阵雨
r = qp.paipan(2004, 6, 7, 12)
w = qp._weather_duanfa(r, qp.analyze(r))
yu = [x['say'] for x in w if x['hit'] and x['jx'] == '雨']
check("K1 天柱乘壬游1宫主有雨", any('主有雨' in s for s in yu), True)
check("K2 临壬主大雨", any('主大雨' in s for s in yu), True)
check("K3 临伤门主雷阵雨", any('雷阵雨' in s for s in yu), True)
dw = qp.duangua(2004, 6, 7, 12, '天气')
cats = {c['jx'] for c in dw['zhuanxiang']['conclusions']}
check("K4 天气含雨雪风类结论", {'雨', '雪', '风'} <= cats, True)
# 地域修正：从问题文本解析方位（书：南方雨偏大、北方雨偏小）
d_south = qp.duangua(2004, 6, 7, 12, '南方会下雨吗')
reg_s = [c['say'] for c in d_south['zhuanxiang']['conclusions'] if c['hit'] and c['jx'] == '地域']
check("K5 南方地域修正雨量偏大", any('雨量偏大' in s for s in reg_s), True)
d_north = qp.duangua(2004, 6, 7, 12, '北方会下雨吗')
reg_n = [c['say'] for c in d_north['zhuanxiang']['conclusions'] if c['hit'] and c['jx'] == '地域']
check("K6 北方地域修正雨量偏小", any('雨量偏小' in s for s in reg_n), True)

# ---------- L. 城市→方位（地理前置工具） ----------
print("L. 城市→方位")
check("L1 杭州→北京=北", qp.city_to_fangwei('杭州', '北京'), '北')
check("L2 上海→成都=西", qp.city_to_fangwei('上海', '成都'), '西')
check("L3 北京→广州=南", qp.city_to_fangwei('北京', '广州'), '南')
check("L4 广州→哈尔滨=东北", qp.city_to_fangwei('广州', '哈尔滨'), '东北')
check("L5 去「市」后缀容错", qp.city_to_fangwei('杭州市', '北京市'), '北')
check("L6 未知城市返回None", qp.city_to_fangwei('杭州', '火星城'), None)

# ---------- M. 阴盘奇门 / 刻家奇门（黄金基准：王凤麟 QiMen08 程序黑盒输出） ----------
print("M. 阴盘/刻家奇门")
# 阴盘时家：2024-01-15 10:00 阳9局（程序 mode=1）
r = qp.paipan(2024, 1, 15, 10, method='yinpan')
check("M1 阴盘定局", (r['dun'], r['ju']), ('阳', 9))
check("M1 阴盘四柱", four(r), "癸卯 乙丑 戊寅 丁巳")
check("M1 阴盘值符值使", (r['fu_star'], r['fu_door']), ('天禽', '死'))
check("M1 阴盘八神", {p['number']: p['deity'] for p in r['palaces'] if p['deity']},
      {1: '腾蛇', 2: '九地', 3: '六合', 4: '白虎', 6: '值符', 7: '九天', 8: '太阴', 9: '玄武'})
check("M1 阴盘暗干", {p['number']: p['an_stem'] for p in r['palaces'] if p['an_stem']},
      {1: '丙', 2: '壬', 3: '己', 4: '乙', 6: '庚癸', 7: '戊', 8: '丁', 9: '辛'})
# 阴盘阴遁：2024-07-25 10:00 阴1局（程序 mode=1）
r = qp.paipan(2024, 7, 25, 10, method='yinpan')
check("M2 阴盘阴遁定局", (r['dun'], r['ju']), ('阴', 1))
check("M2 阴盘阴遁值符值使", (r['fu_star'], r['fu_door']), ('天英', '景'))
check("M2 阴盘阴遁八神", {p['number']: p['deity'] for p in r['palaces'] if p['deity']},
      {1: '九地', 2: '腾蛇', 3: '白虎', 4: '六合', 6: '九天', 7: '值符', 8: '玄武', 9: '太阴'})
# 刻家：2024-01-15 10:05 阳7局 刻丙午（程序 mode=2）
r = qp.paipan(2024, 1, 15, 10, 5, method='kejia')
check("M3 刻家定局", (r['dun'], r['ju']), ('阳', 7))
check("M3 刻干支", r['four_pillars']['ke'], '丙午')
check("M3 刻家旬首", r['xun_dun'], '壬')   # 甲辰旬（刻干支定旬首）
check("M3 刻家值符值使", (r['fu_star'], r['fu_door']), ('天芮', '死'))
# 刻家分钟级：09:05 刻庚子 阳1局；23:30 刻丁卯 阳9局（23点换日）
r = qp.paipan(2024, 1, 15, 9, 5, method='kejia')
check("M4 刻家09:05定局", (r['dun'], r['ju']), ('阳', 1))
check("M4 刻家09:05刻干支", r['four_pillars']['ke'], '庚子')
r = qp.paipan(2024, 1, 15, 23, 30, method='kejia')
check("M5 刻家23:30定局", (r['dun'], r['ju']), ('阳', 9))
check("M5 刻家23:30刻干支", r['four_pillars']['ke'], '丁卯')
check("M5 刻家23:30换日", r['four_pillars']['day'], '己卯')
check("M5 刻家23:30农历", r['lunar'], '12月6日')

# ---------- 汇总 ----------
print()
print(f"通过 {PASS}，失败 {FAIL}")
if FAILED:
    print("失败项：")
    for f in FAILED:
        print("  " + f)
    sys.exit(1)
print("全部通过")
