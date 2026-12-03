"""攻击类技能（category 0 物理 / 1 魔法）。

效果全部以代码定义，desc 不参与运行时；由规则算出的威力走 ``absolute_power``
覆盖。表内成员按"无连击 → 连击 → 物攻 → 魔攻 → id"排序，新增同类技能只加一行。
"""

from __future__ import annotations

from ... import buffs, skill_utils, traits, weather
from ... import marks
from ...data_loader import build_skill_map, load_typechart, skill_group_ids
from ...evolution import can_cute
from ..ops import (
    COUNTER_DEFENSE,
    COUNTER_STATUS,
    ENEMY,
    FIELD,
    GROWTH_ENERGY_COST,
    GROWTH_HIT_COUNT,
    GROWTH_POWER,
    LEAVE_ENEMY,
    LEAVE_SELF,
    AddMark,
    ApplyBuff,
    CanCute,
    ConvertBuffToMark,
    DispelBuffs,
    DispelMarks,
    DoubleBuffs,
    EnemySwitchedThisTurn,
    GainEnergy,
    Heal,
    IsCounter,
    KilledTarget,
    MarkAtLeast,
    LeaveField,
    LoseEnergy,
    LoseHp,
    Not,
    OpsSkill,
    Repeat,
    SkillGrowth,
    StealEnergy,
    SlotIn,
    UsedAttackSkillLastTurn,
    When,
    apply_effects,
    per_any_mark,
    per_missing_hp,
    per_stack,
    skill_by_id,
)
from ..registry import bind_skill, register

STAR_MARK = 7  # 星陨印记（负面）
LIGHT_ELEMENT = 4  # 光系
WING_ELEMENT = 12  # 翼系


# ==================== 家族声明与登记表 ====================


# ---------------- 纯攻击技能（无附加效果） ----------------
class PureAttack(OpsSkill):
    """纯攻击技能：无附加效果、无本次数值修正。

    固有 N 连击 = 基础 1 + hit_count_flat(N-1)，走 compute_hit_count 管线，
    buff/特性修正照常叠加。handler 仅用于 check() 核对 name/category 与数据一致。
    """

    def __init__(self, skill_id: int, name: str, category: int, hits: int = 1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.implemented = True


for _handler in (
    # 无连击 · 物攻
    PureAttack(7020370, "猛烈撞击", 0),
    PureAttack(7020380, "飞踢", 0),
    PureAttack(7020390, "扫尾", 0),
    PureAttack(7020870, "落星", 0),
    PureAttack(7020930, "压扁", 0),
    PureAttack(7020940, "践踏", 0),
    PureAttack(7030170, "荆棘爪", 0),
    PureAttack(7030180, "仙人掌刺击", 0),
    PureAttack(7030410, "飞叶", 0),
    PureAttack(7030470, "顶端优势", 0),
    PureAttack(7040150, "火焰冲锋", 0),
    PureAttack(7040320, "火云车", 0),
    PureAttack(7040370, "火焰箭", 0),
    PureAttack(7040390, "火焰切割", 0),
    PureAttack(7040410, "炎息", 0),
    PureAttack(7040420, "灼伤", 0),
    PureAttack(7050330, "泡沫", 0),
    PureAttack(7050360, "潮涌", 0),
    PureAttack(7050370, "水幕冲击", 0),
    PureAttack(7060100, "闪光冲击", 0),
    PureAttack(7060180, "光刃", 0),
    PureAttack(7060210, "折线冲击", 0),
    PureAttack(7060230, "透射", 0),
    PureAttack(7070100, "拆卸", 0),
    PureAttack(7080110, "扬沙", 0),
    PureAttack(7080120, "跺地", 0),
    PureAttack(7080180, "地震", 0),
    PureAttack(7080290, "落石", 0),
    PureAttack(7090230, "冰锥", 0),
    PureAttack(7090250, "冰爪", 0),
    PureAttack(7100120, "龙吼", 0),
    PureAttack(7100190, "龙爪", 0),
    PureAttack(7100220, "龙炮", 0),
    PureAttack(7100230, "隼鳞", 0),
    PureAttack(7110010, "导电撞击", 0),
    PureAttack(7110300, "球状闪电", 0),
    PureAttack(7110320, "离子火花", 0),
    PureAttack(7110330, "交叉闪电", 0),
    PureAttack(7120190, "溃烂触碰", 0),
    PureAttack(7120200, "毒沼", 0),
    PureAttack(7120260, "毒誓", 0),
    PureAttack(7130240, "蛰针", 0),
    PureAttack(7130260, "噬心", 0),
    PureAttack(7130270, "尾后针", 0),
    PureAttack(7140250, "影袭", 0),
    PureAttack(7140260, "一拳", 0),
    PureAttack(7150190, "鹰爪", 0),
    PureAttack(7150210, "风矢", 0),
    PureAttack(7150240, "俯冲猛击", 0),
    PureAttack(7160220, "鞭打", 0),
    PureAttack(7160240, "碰爪", 0),
    PureAttack(7160260, "爆米花爆破", 0),
    PureAttack(7170190, "诡刺", 0),
    PureAttack(7170200, "幻象", 0),
    PureAttack(7170290, "撞鬼", 0),
    PureAttack(7180080, "恶能量", 0),
    PureAttack(7180240, "迫害", 0),
    PureAttack(7180270, "诋毁", 0),
    PureAttack(7190210, "念力膨胀", 0),
    PureAttack(7190350, "粒子对撞", 0),
    PureAttack(7190360, "星云漩涡", 0),
    PureAttack(7190370, "双星", 0),
    # 无连击 · 魔攻
    PureAttack(7020410, "音爆", 1),
    PureAttack(7020880, "拍击", 1),
    PureAttack(7020890, "音波弹", 1),
    PureAttack(7020900, "许愿星", 1),
    PureAttack(7020910, "星星撞击", 1),
    PureAttack(7020950, "湮灭", 1),
    PureAttack(7020960, "打鼾", 1),
    PureAttack(7030430, "花香", 1),
    PureAttack(7030440, "棘突", 1),
    PureAttack(7030460, "叶绿光束", 1),
    PureAttack(7040160, "炎枪", 1),
    PureAttack(7040330, "爆裂飞弹", 1),
    PureAttack(7040340, "热气", 1),
    PureAttack(7040360, "火爪", 1),
    PureAttack(7050170, "水弹枪", 1),
    PureAttack(7050180, "气泡", 1),
    PureAttack(7050290, "水光冲击", 1),
    PureAttack(7050320, "水弹", 1),
    PureAttack(7050340, "肥皂泡", 1),
    PureAttack(7050380, "激流", 1),
    PureAttack(7060090, "闪光", 1),
    PureAttack(7060160, "光球", 1),
    PureAttack(7060190, "脉冲光线", 1),
    PureAttack(7060200, "虹光冲击", 1),
    PureAttack(7070130, "金属噪音", 1),
    PureAttack(7070330, "广播", 1),
    PureAttack(7080270, "泥浆", 1),
    PureAttack(7080280, "泥巴喷射", 1),
    PureAttack(7080300, "热砂", 1),
    PureAttack(7080310, "陨石", 1),
    PureAttack(7090240, "冷风", 1),
    PureAttack(7100210, "角击", 1),
    PureAttack(7110190, "触电", 1),
    PureAttack(7110290, "电流", 1),
    PureAttack(7110310, "磁干扰", 1),
    PureAttack(7120180, "毒泡泡", 1),
    PureAttack(7120210, "瘴气喷射", 1),
    PureAttack(7130280, "虫蛊", 1),
    PureAttack(7140210, "气波", 1),
    PureAttack(7140240, "贯手", 1),
    PureAttack(7150180, "鸣叫", 1),
    PureAttack(7150220, "回旋风暴", 1),
    PureAttack(7160130, "飞吻", 1),
    PureAttack(7160230, "魅惑", 1),
    PureAttack(7160350, "可爱", 1),
    PureAttack(7170160, "恐吓", 1),
    PureAttack(7170170, "幽灵爆发", 1),
    PureAttack(7170220, "灵媒", 1),
    PureAttack(7180250, "掠夺", 1),
    PureAttack(7180280, "栽赃", 1),
    PureAttack(7180460, "暴打", 1),
    PureAttack(7190390, "大爆炸", 1),
    # 连击 · 物攻
    PureAttack(7020480, "旋转突击", 0, hits=3),
    PureAttack(7030190, "刺藤", 0, hits=2),
    PureAttack(7030420, "种皮爆裂", 0, hits=2),
    PureAttack(7040190, "双响炮", 0, hits=2),
    PureAttack(7060170, "光之矛", 0, hits=3),
    PureAttack(7140230, "缠丝劲", 0, hits=2),
    PureAttack(7150050, "啄击", 0, hits=2),
    # 连击 · 魔攻
    PureAttack(7020500, "乱打", 1, hits=5),
    PureAttack(7020920, "能量炮", 1, hits=2),
    PureAttack(7040350, "流火", 1, hits=3),
    PureAttack(7050350, "水花四溅", 1, hits=4),
    PureAttack(7090260, "打雪仗", 1, hits=2),
    PureAttack(7130250, "虫刺", 1, hits=3),
    PureAttack(7170210, "午夜噪音", 1, hits=5),
    PureAttack(7180260, "黑手", 1, hits=2),
    PureAttack(7190380, "针状物", 1, hits=3),
):
    register(_handler)


# ---------------- 永久成长攻击 ----------------
class GrowthAttack(OpsSkill):
    """造成伤害 + 本技能永久成长（威力 / 连击 / 能耗）。

    成长经 ``SkillGrowth`` 写入 ``skill_state``，由 ``modify_power`` /
    ``modify_hit_count`` / ``modify_energy_cost`` 读出，同时参与伤害、显示与付费。
    trigger 决定成长时机：

    - ``after_use``：使用后立即成长；
    - ``round_end``：回合结束时成长，**只在本回合确实使用过本技能时成立**——
      聚能、换人、眩晕都不算使用；
    - ``round_end_any``：每个回合结束时都成长，与是否使用无关；
    - ``counter``：应对成功时成长，要求描述自带应对类别；没有类别的按特性式
      累计，见 ``EnergyEdge``。

    hits 为固有连击数。
    """

    def __init__(self, skill_id, name, category, field, delta,
                 trigger="after_use", hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.trigger = trigger
        self.implemented = True
        growth = (SkillGrowth(field=field, delta=delta),)
        if trigger == "counter":
            self.counter_target = COUNTER_STATUS
            self.counter_effects = growth
        elif trigger in ("round_end", "round_end_any"):
            self.round_end_effects = growth
        else:
            self.after_use_effects = growth

    def on_after_use(self, ctx):
        if self.trigger == "round_end":
            ctx.set_state("used_turn", ctx.state.turn)
        super().on_after_use(ctx)

    def on_round_end(self, ctx):
        if self.trigger == "round_end" and ctx.state_of("used_turn") != ctx.state.turn:
            return
        super().on_round_end(ctx)


for _handler in (
    # 无连击 · 物攻
    GrowthAttack(7020400, "迫近攻击", 0, GROWTH_POWER, 45),
    GrowthAttack(7020420, "冲撞", 0, GROWTH_ENERGY_COST, -1, trigger="round_end"),
    # 连击 · 物攻
    GrowthAttack(7020510, "乘胜追击", 0, GROWTH_HIT_COUNT, 1),
    GrowthAttack(7030450, "孢子爆散", 0, GROWTH_HIT_COUNT, 2, hits=2),
    GrowthAttack(7080170, "抛石", 0, GROWTH_ENERGY_COST, -5, trigger="round_end_any"),
):
    register(_handler)


# ---------------- 7020570 能量刃 ----------------
class EnergyEdge(OpsSkill):
    """自身每应对成功 1 次，本技能威力永久 +90。

    描述没有应对类别，故本技能不自带应对；成长按**精灵级**应对计数累计：每次
    回合末取与上次记录的差值 × 90，来源可以是任何技能或行动的应对成功。计数
    跨离场保留，与 ``BattlePet.counter_stats`` 同生命周期。
    """

    skill_id = 7020570
    name = "能量刃"
    category = 0
    implemented = True

    def on_round_end(self, ctx):
        seen = ctx.state_of("counter_seen", 0)
        total = ctx.actor.counter_stats["count"]
        if total <= seen:
            return
        SkillGrowth(field=GROWTH_POWER, delta=90 * (total - seen)).apply(ctx)
        ctx.set_state("counter_seen", total)


register(EnergyEdge())


# ---------------- 敌方换人奖励攻击 ----------------
class SwitchRewardAttack(OpsSkill):
    """若敌方本回合更换过精灵，追加威力或回能。

    判定复用 ``EnemySwitchedThisTurn``：换人先于行动结算（step 中 switch 先行），
    故敌方本回合主动换人在技能结算时即刻成立。
    """

    def __init__(self, skill_id, name, category, power_flat=0, energy=0, hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.power_on_switch = power_flat
        self.implemented = True
        if energy:
            self.hit_effects = (
                When(condition=EnemySwitchedThisTurn(),
                     effects=(GainEnergy(value=energy),)),
            )

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if self.power_on_switch and EnemySwitchedThisTurn().test(ctx):
            flat += self.power_on_switch
        return (percent, flat)


for _handler in (
    SwitchRewardAttack(7021010, "当头棒喝", 0, power_flat=100),
    SwitchRewardAttack(7030610, "针刺射击", 0, energy=7),
):
    register(_handler)


# ---------------- 命中附加减益攻击 ----------------
class HitDebuffAttack(OpsSkill):
    """命中后使敌方获得固定层数的减益。

    value 为 buff 层数（10%/层的属性类按层给：速度 -30 记 -3 层）；应对状态
    成功时可追加层数，并按倍率放大本次威力（增量折算见 P11）。层数钳制、免疫
    与获得广播统一走 ``ApplyBuff``。
    """

    def __init__(self, skill_id, name, category, buff_type, value,
                 counter_value=0, counter_power_mult=1.0, hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.implemented = True
        self.counter_mult = counter_power_mult
        self.hit_effects = (
            ApplyBuff(buff_type=buff_type, value=value, target=ENEMY),
        )
        if counter_value:
            self.counter_target = COUNTER_STATUS
            self.counter_effects = (
                ApplyBuff(buff_type=buff_type, value=counter_value, target=ENEMY),
            )

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.is_counter and self.counter_mult != 1.0:
            percent += (self.counter_mult - 1) * 100
        return (percent, flat)


for _handler in (
    HitDebuffAttack(7040630, "花火", 0, buffs.BuffType.BURN, 4),
    HitDebuffAttack(7080350, "震击", 0, buffs.BuffType.HIT_COUNT_FLAT, -3),
    HitDebuffAttack(7090120, "冰晶坠", 0, buffs.BuffType.ENERGY_COST, 1),
    HitDebuffAttack(7090270, "滚雪球", 0, buffs.BuffType.FREEZE, 2,
                    counter_value=2, counter_power_mult=2),
    HitDebuffAttack(7090280, "丢冰块", 0, buffs.BuffType.SPEED, -3),
    HitDebuffAttack(7110450, "通电", 0, buffs.BuffType.LIGHTNING, 1),
    HitDebuffAttack(7120060, "毒针", 0, buffs.BuffType.POISON, 1),
    HitDebuffAttack(7130300, "网缚", 0, buffs.BuffType.DEF, -3),
):
    register(_handler)


# ---------------- 天气加成攻击 ----------------
class WeatherAttack(OpsSkill):
    """指定天气下追加本次威力或能耗修正。

    天气在伤害计算与付费时实时读取，不是选择技能时的天气。power_percent 为
    威力百分比增量（"威力+50%" = 50），energy_delta 为能耗增量
    （"能耗-2" = -2）。
    """

    def __init__(self, skill_id, name, category, weather_id,
                 power_percent=0.0, power_flat=0.0, energy_delta=0, hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.weather_id = weather_id
        self.weather_power = power_percent
        self.weather_power_flat = power_flat
        self.weather_energy = energy_delta
        self.implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.weather == self.weather_id:
            percent += self.weather_power
            flat += self.weather_power_flat
        return (percent, flat)

    def modify_energy_cost(self, ctx):
        delta = super().modify_energy_cost(ctx)
        if ctx.weather == self.weather_id:
            delta += self.weather_energy
        return delta


for _handler in (
    WeatherAttack(7050490, "沉溺", 0, weather.RAIN, energy_delta=-2),
    WeatherAttack(7090460, "雪原狩猎", 0, weather.BLIZZARD, power_flat=50),
):
    register(_handler)


# ---------------- 先手加成攻击 ----------------
class FirstStrikeAttack(OpsSkill):
    """先于敌方行动时追加威力或连击。

    先手判定用排序期给出的 ``ctx.is_first``。forced_hits 非空时按"改为 N 连击"
    覆盖连击数，否则只加威力百分比。
    """

    def __init__(self, skill_id, name, category, power_percent=0.0,
                 forced_hits=None, hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.first_power = power_percent
        self.first_hits = forced_hits
        self.implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.is_first:
            percent += self.first_power
        return (percent, flat)

    def modify_hit_count(self, ctx):
        flat, percent, forced = super().modify_hit_count(ctx)
        if ctx.is_first and self.first_hits is not None:
            return (flat, percent, self.first_hits)
        return (flat, percent, forced)


for _handler in (
    FirstStrikeAttack(7150060, "扇风", 0, power_percent=50),
    FirstStrikeAttack(7150090, "疾风刺", 0, forced_hits=3),
):
    register(_handler)


# ---------------- 吸血攻击（应对时追加） ----------------
class LifestealStrike(OpsSkill):
    """造成伤害并吸血；应对状态成功时提高吸血或威力。

    lifesteal 为常驻吸血比例（0.5 = 50%）；counter_lifesteal 与
    counter_power_percent 只在应对成功时叠加。
    """

    def __init__(self, skill_id, name, category, lifesteal=0.0,
                 counter_lifesteal=0.0, counter_power_percent=0.0, hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.lifesteal = lifesteal
        self.counter_lifesteal = counter_lifesteal
        self.counter_power = counter_power_percent
        self.counter_target = COUNTER_STATUS
        self.implemented = True

    def modify_lifesteal(self, ctx):
        total = super().modify_lifesteal(ctx)
        if ctx.is_counter:
            total += self.counter_lifesteal
        return total

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.is_counter:
            percent += self.counter_power
        return (percent, flat)


for _handler in (
    LifestealStrike(7180100, "撕裂", 0, counter_lifesteal=1.0),
    LifestealStrike(7180120, "暗突袭", 0, lifesteal=0.5, counter_power_percent=100),
):
    register(_handler)


# ---------------- 中毒攻击（应对时改为高层的） ----------------
class PoisonBurst(OpsSkill):
    """造成物伤；命中使敌方获得中毒，应对状态成功时改为更高层数。

    "改为"表示两档互斥：应对成功时只给 counter_layers，不再叠加命中那档；
    应对奖励按 B46 在回合末结算，命中阶段因此用 ``When(Not(condition=IsCounter()))`` 拦掉。
    """

    def __init__(self, skill_id, name, category, layers, counter_layers, hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.counter_target = COUNTER_STATUS
        self.hit_effects = (
            When(condition=Not(condition=IsCounter()),
                 effects=(ApplyBuff(buff_type=buffs.BuffType.POISON,
                                    value=layers, target=ENEMY),)),
        )
        self.counter_effects = (
            ApplyBuff(buff_type=buffs.BuffType.POISON, value=counter_layers,
                      target=ENEMY),
        )
        self.implemented = True


register(PoisonBurst(7120090, "毒囊", 0, 2, 6))


# ---------------- 自损/自增益攻击 ----------------
class RecoilStrike(OpsSkill):
    """造成物伤；自己获得物攻减益，应对状态成功时改为等量增益。

    "改为"同毒囊：命中阶段只在非应对时施加减益，应对奖励在回合末给增益。
    """

    def __init__(self, skill_id, name, category, layers=5, hits=1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.counter_target = COUNTER_STATUS
        self.hit_effects = (
            When(condition=Not(condition=IsCounter()),
                 effects=(ApplyBuff(buff_type=buffs.BuffType.ATK, value=-layers),)),
        )
        self.counter_effects = (
            ApplyBuff(buff_type=buffs.BuffType.ATK, value=layers),
        )
        self.implemented = True


register(RecoilStrike(7180290, "跌落", 0, 5))


# ---------------- 条件与资源类攻击 ----------------
FIRE_ELEMENT = 2
CUTE_ELEMENT = 13


def _both_prev_element(ctx, element: int) -> bool:
    """双方上场精灵上回合都使用过指定属性的技能。"""
    target = ctx.target
    return (ctx.actor.prev_skill_element == element
            and target is not None and target.prev_skill_element == element)


class LastStatusPower(OpsSkill):
    """造成物伤；若上回合使用过状态技能，本次威力 +55。"""

    skill_id = 7020430
    name = "见招拆招"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.actor.prev_skill_category == "status":
            flat += 55
        return (percent, flat)


register(LastStatusPower())


class CuteEchoEnergy(OpsSkill):
    """造成物伤；若上回合双方都使用过萌系技能，回复 7 能量。"""

    skill_id = 7030620
    name = "麦芒"
    category = 0
    implemented = True

    def on_hit(self, ctx):
        if _both_prev_element(ctx, CUTE_ELEMENT):
            GainEnergy(value=7).apply(ctx)


register(CuteEchoEnergy())


class FireGrowth(OpsSkill):
    """每使用 1 次其他火系技能，本技能威力永久翻倍。

    威力 = 基础威力 × 2^n，走绝对覆盖（D6）。自身不计入，次数取整场使用记录。
    """

    skill_id = 7040250
    name = "山火"
    category = 0
    implemented = True

    def absolute_power(self, ctx):
        skill_map = build_skill_map()
        uses = sum(
            n for sid, n in ctx.actor.used_skill_counts.items()
            if sid != self.skill_id and sid in skill_map
            and skill_map[sid]["element"] == FIRE_ELEMENT
        )
        return 15 * (2 ** uses)


register(FireGrowth())


class WarmSun(OpsSkill):
    """造成物伤；每使用 1 次其他火系技能威力永久 +60，使用本技能后重置。"""

    skill_id = 7040690
    name = "暖阳"
    category = 0
    implemented = True

    def _other_fire_uses(self, ctx) -> int:
        skill_map = build_skill_map()
        return sum(
            n for sid, n in ctx.actor.used_skill_counts.items()
            if sid != self.skill_id and sid in skill_map
            and skill_map[sid]["element"] == FIRE_ELEMENT
        )

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        base = ctx.state_of("fire_seen", 0)
        flat += 60 * max(0, self._other_fire_uses(ctx) - base)
        return (percent, flat)

    def on_after_use(self, ctx):
        ctx.set_state("fire_seen", self._other_fire_uses(ctx))


register(WarmSun())


class WaveStack(OpsSkill):
    """造成物伤，3 连击；本技能能耗每 -1，威力 +10。"""

    skill_id = 7050480
    name = "叠浪"
    category = 0
    hit_count_flat = 2
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        actual = skill_utils.true_energy_cost(
            ctx.state, ctx.actor, ctx.skill, skill_index=ctx.skill_index)
        reduction = max(0, ctx.skill.energy_cost - actual)
        flat += 10 * reduction
        return (percent, flat)


register(WaveStack())


class GrindingWheel(OpsSkill):
    """每受到 1 次被抵抗的技能攻击，本技能能耗永久 -1。

    "抵抗"按属性克制倍率 < 1 判定（受击广播带本次来招）。
    """

    skill_id = 7070300
    name = "绞轮"
    category = 0
    implemented = True

    def on_take_damage(self, ctx):
        incoming = ctx.extra.get("incoming_skill")
        if incoming is None:
            return
        from ...typechart import type_multiplier

        if type_multiplier(incoming.element, ctx.actor.attributes, load_typechart()) < 1:
            SkillGrowth(field=GROWTH_ENERGY_COST, delta=-1).apply(ctx)


register(GrindingWheel())


class Tractor(OpsSkill):
    """造成物伤；位于 1 号位时先手 +1，传动 1。"""

    skill_id = 7070340
    name = "拖拉机"
    category = 0
    drive = 1
    implemented = True

    def modify_priority(self, ctx):
        return super().modify_priority(ctx) + (1 if SlotIn(slots=(1,)).test(ctx) else 0)


register(Tractor())


class StoneLock(OpsSkill):
    """造成物伤；敌方获得 3 层禁足（每回合结束减 1 层）。"""

    skill_id = 7080150
    name = "石锁"
    category = 0
    implemented = True
    hit_effects = (ApplyBuff(buff_type=buffs.BuffType.LOCK, value=3, target=ENEMY),)


register(StoneLock())


class GroundSink(OpsSkill):
    """造成物伤；自己物防 +70%；应对状态时威力翻倍且物防再 +70%。"""

    skill_id = 7080330
    name = "地陷"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True
    hit_effects = (ApplyBuff(buff_type=buffs.BuffType.DEF, value=7),)
    counter_effects = (ApplyBuff(buff_type=buffs.BuffType.DEF, value=7),)

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.is_counter:
            percent += 100
        return (percent, flat)


register(GroundSink())


class ChargedBreath(OpsSkill):
    """蓄力；造成物伤，应对状态时本次威力翻倍。"""

    skill_id = 7100130
    name = "吹炎"
    category = 0
    windup = True
    counter_target = COUNTER_STATUS
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.is_counter:
            percent += 100
        return (percent, flat)


register(ChargedBreath())


class WingBlade(OpsSkill):
    """造成物伤；驱散敌方所有印记，应对状态时改为偷取。"""

    skill_id = 7130290
    name = "翅刃"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True
    hit_effects = (
        When(condition=Not(condition=IsCounter()),
             effects=(DispelMarks(count=None, target=ENEMY),)),
    )
    counter_effects = (DispelMarks(count=None, steal=True, target=ENEMY),)


register(WingBlade())


class MoonlightChorus(OpsSkill):
    """造成物伤，1 连击；双方全部精灵每有 1 层萌化，本次连击 +1。"""

    skill_id = 7160280
    name = "月光合奏"
    category = 0
    implemented = True

    def modify_hit_count(self, ctx):
        flat, percent, forced = super().modify_hit_count(ctx)
        total = sum(
            buffs.get_buff_value(pet, buffs.BuffType.CUTE)
            for team in ctx.state.teams.values() for pet in team
        )
        return (flat + total, percent, forced)


register(MoonlightChorus())


class GiftOpen(OpsSkill):
    """造成物伤；若敌方有萌化，本次威力 +100。"""

    skill_id = 7160330
    name = "拆礼物"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.target is not None and buffs.get_buff_value(ctx.target, buffs.BuffType.CUTE) > 0:
            flat += 100
        return (percent, flat)


register(GiftOpen())


class ShadowSteal(OpsSkill):
    """造成物伤；若上回合双方都使用过火系技能，偷取敌方 3 能量。"""

    skill_id = 7170350
    name = "掠影"
    category = 0
    implemented = True

    def on_hit(self, ctx):
        if _both_prev_element(ctx, FIRE_ELEMENT):
            StealEnergy(value=3).apply(ctx)


register(ShadowSteal())


class OtherShore(OpsSkill):
    """造成物伤；自己每失去 10% 生命，本技能能耗 -1。"""

    skill_id = 7180150
    name = "彼岸之手"
    category = 0
    implemented = True

    def modify_energy_cost(self, ctx):
        return super().modify_energy_cost(ctx) - per_missing_hp(1, step=0.1)(ctx)


register(OtherShore())


class SpacePressure(OpsSkill):
    """造成物伤；敌方获得 1 层星陨印记。"""

    skill_id = 7190220
    name = "空间压迫"
    category = 0
    implemented = True
    hit_effects = (AddMark(mark_id=STAR_MARK, stacks=1, target=ENEMY),)


register(SpacePressure())


class Accretion(OpsSkill):
    """造成物伤；敌方每有 1 层印记，本次威力 +20。"""

    skill_id = 7190440
    name = "天体吸积"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        return (percent, flat + per_any_mark(20, ENEMY)(ctx))


register(Accretion())


class Eclipse(OpsSkill):
    """造成物伤；若敌方生命低于 50%，本技能能耗 -3。"""

    skill_id = 7190470
    name = "月蚀"
    category = 0
    implemented = True

    def modify_energy_cost(self, ctx):
        delta = super().modify_energy_cost(ctx)
        target = ctx.target
        if target is not None and target.hp * 2 < target.max_hp:
            delta -= 3
        return delta


register(Eclipse())


class QuantumFlux(OpsSkill):
    """造成物伤；若敌方没有星陨印记，则使其获得 3 层。"""

    skill_id = 7190500
    name = "量子涨落"
    category = 0
    implemented = True
    hit_effects = (
        When(condition=Not(condition=MarkAtLeast(mark_id=STAR_MARK, value=1, target=ENEMY)),
             effects=(AddMark(mark_id=STAR_MARK, stacks=3, target=ENEMY),)),
    )


register(QuantumFlux())


# ---------------- 7060270 色散 ----------------
class DispersionAttack(OpsSkill):
    """魔法攻击；目标为混血精灵时威力 +50%。

    混血判定使用目标的血脉：血脉不在目标自身属性中即算混血；
    双属性中包含血脉属性时不算混血，首领血脉同样属于混血血脉。
    """

    skill_id = 7060270
    name = "色散"
    category = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        target = ctx.target
        if target is not None and target.bloodline is not None:
            if target.bloodline not in target.attributes:
                percent += 50
        return (percent, flat)


register(DispersionAttack())


# ---------------- 7110230 落雷 ----------------
class ThunderStrike(OpsSkill):
    """魔法攻击；每次入场后本技能威力永久 +40。"""

    skill_id = 7110230
    name = "落雷"
    category = 1
    implemented = True

    def on_entry(self, ctx):
        ctx.add_state("entry_power", 40)

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        return (percent, flat + int(ctx.state_of("entry_power", 0) or 0))


register(ThunderStrike())


# ---------------- 攻击后自己回复能量 ----------------
class GainEnergyAttack(OpsSkill):
    """命中后自己回复固定能量，数值由构造参数给出。"""

    def __init__(self, skill_id: int, name: str, category: int, gain: int = 1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_effects = (GainEnergy(value=gain),)
        self.implemented = True


for _handler in (
    # 物攻
    GainEnergyAttack(7020360, "抓挠", 0),
    GainEnergyAttack(7030160, "种子弹", 0),
    GainEnergyAttack(7030200, "藤绞", 0, gain=5),
    GainEnergyAttack(7040170, "火苗", 0),
    GainEnergyAttack(7140050, "寸拳", 0),
    GainEnergyAttack(7180070, "魔爪", 0),
    GainEnergyAttack(7190250, "偷师", 0),
    # 魔攻
    GainEnergyAttack(7050160, "甩水", 1),
    GainEnergyAttack(7090100, "风吹雪", 1),
    GainEnergyAttack(7130140, "虫网", 1),
    GainEnergyAttack(7170090, "鬼火", 1),
):
    register(_handler)


# ---------------- 攻击 + 吸血 ----------------
class LifestealAttack(OpsSkill):
    """吸血类。

    吸血走统一查询（``query_lifesteal``）：按本次**实际造成伤害**的比例回复
    生命，经 traits.query_heal 的治疗修正与上限处理。
    """

    def __init__(self, skill_id: int, name: str, category: int, lifesteal: float = 1.0):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.lifesteal = lifesteal
        self.implemented = True


for _handler in (
    # 无连击 · 物攻
    LifestealAttack(7180090, "蝙蝠", 0),
    # 无连击 · 魔攻
    LifestealAttack(7030340, "汲取", 1),
):
    register(_handler)


# ---------------- 应对状态：本次威力变为N倍 ----------------
class CounterPowerUp(OpsSkill):
    """ "应对状态：本次技能威力变为N倍"类。

    应对效果作用于**本次行动自身**，是 B46 延迟结算的例外——经 modify_power 在
    伤害计算时即时生效（ctx.is_counter 由排序期判定），不走 STAGE_COUNTER 的
    回合末登记。倍数按增量语义折算（P11："变为N倍" = +(N-1)×100%）。
    """

    def __init__(
        self, skill_id: int, name: str, category: int, mult: float, swift: bool = False
    ):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.counter_target = COUNTER_STATUS
        self.implemented = True
        self.mult = mult
        self.swift = swift

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.is_counter:
            percent += (self.mult - 1) * 100
        return (percent, flat)


for _handler in (
    # 物攻
    CounterPowerUp(7020490, "偷袭", 0, 3),
    CounterPowerUp(7040180, "闪燃", 0, 4),
    CounterPowerUp(7140080, "无影脚", 0, 2),
    CounterPowerUp(7140120, "技巧打击", 0, 10),
    CounterPowerUp(7140220, "爆冲", 0, 5),
    CounterPowerUp(7150110, "龙卷风", 0, 1.5, swift=True),
    # 魔攻
    CounterPowerUp(7020450, "突袭", 1, 3),
):
    register(_handler)


# ---------------- 使用后本技能能耗永久增减 ----------------
class AfterUseEnergyGrowthAttack(OpsSkill):
    """ "每次使用后，本技能能耗永久±N"类。

    成长经 SkillGrowth(GROWTH_ENERGY_COST, delta) 写入 skill_state，能耗查询 /
    支付 / 显示同走 true_energy_cost，最后统一钳制到 0（B22）。
    """

    def __init__(self, skill_id: int, name: str, category: int, delta: int):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.implemented = True
        self.after_use_effects = (SkillGrowth(field=GROWTH_ENERGY_COST, delta=delta),)


for _handler in (
    # 物攻
    AfterUseEnergyGrowthAttack(7020540, "重击", 0, 1),
    # 魔攻
    AfterUseEnergyGrowthAttack(7050190, "水炮", 1, -1),
):
    register(_handler)


# ---------------- 击败触发攻击技能 ----------------
class KillRewardAttack(OpsSkill):
    """ "击败敌方，X"类。

    击败判定读命中登记时的快照（伤害结算后对方 hp≤0，B32 延迟到回合末结算也不
    失真）；效果经 KilledTarget 条件门；目标需要"被击败的那只"的效果（中毒转化
    等）经 ctx.extra["hit_target"] 锚定。hits 为固有连击数。
    """

    def __init__(
        self,
        skill_id: int,
        name: str,
        category: int,
        hits: int = 1,
        on_kill: tuple = (),
    ):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.implemented = True
        self.hit_effects = (When(condition=KilledTarget(), effects=tuple(on_kill)),)


def _double_current_power(ctx) -> int:
    """威力永久翻倍：SkillGrowth 的增量 = 当前总威力（桩值+已累计成长）。"""
    return (ctx.skill.power or 0) + int(ctx.state_of(GROWTH_POWER, 0) or 0)


for _handler in (
    # 无连击 · 物攻
    KillRewardAttack(7020590, "吞噬", 0, on_kill=(GainEnergy(value=6),)),
    KillRewardAttack(
        7040210, "流星火雨", 0, on_kill=(SkillGrowth(field=GROWTH_POWER, delta=85),)
    ),
    # 无连击 · 魔攻
    KillRewardAttack(
        7040620,
        "阳火增辉",
        1,
        on_kill=(SkillGrowth(field=GROWTH_POWER, delta=_double_current_power),),
    ),
    KillRewardAttack(
        7120110,
        "感染病",
        1,
        on_kill=(ConvertBuffToMark(buff_type=buffs.BuffType.POISON, mark_id=4),),
    ),
    KillRewardAttack(
        7190230,
        "坍缩",
        1,
        on_kill=(ApplyBuff(buff_type=buffs.BuffType.SPATK, value=7),),
    ),
    # 连击 · 物攻
    KillRewardAttack(
        7180340,
        "趁火打劫",
        0,
        hits=2,
        on_kill=(SkillGrowth(field=GROWTH_HIT_COUNT, delta=2),),
    ),
):
    register(_handler)


# ---------------- 攻击+自己立即脱离 ----------------
class AttackAndLeave(OpsSkill):
    """ "自己脱离"类：伤害照常结算，命中时登记脱离（LeaveField 是
    deferrable=False 的登记类效果，B32 例外）并立即按 B16 流程执行——用后立即
    脱离、回合中暂停换人，新精灵本回合即上场面对后续行动。无存活替补时脱离
    不生效。
    """

    def __init__(self, skill_id: int, name: str, category: int, hits: int = 1):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.implemented = True
        self.hit_effects = (LeaveField(mode=LEAVE_SELF),)


for _handler in (
    # 无连击 · 物攻
    AttackAndLeave(7060290, "闪光弹", 0),
    # 无连击 · 魔攻
    AttackAndLeave(7040240, "高温回火", 1),
    # 连击 · 物攻
    AttackAndLeave(7110220, "闪击折返", 0, hits=2),
):
    register(_handler)


# ---------------- 应对状态后本技能永久降能耗 ----------------
class CounterStatusEnergyReductionAttack(OpsSkill):
    """应对状态成功后本技能能耗永久降低。

    成长经 ``SkillGrowth`` 写入 skill_state，能耗查询、支付与显示走同一管线。
    """

    def __init__(self, skill_id: int, name: str, category: int, reduction: int):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.counter_target = COUNTER_STATUS
        self.implemented = True
        self.counter_effects = (
            SkillGrowth(field=GROWTH_ENERGY_COST, delta=-reduction),
        )


# 物攻
register(CounterStatusEnergyReductionAttack(7050200, "水刃", 0, 3))
# 魔攻
register(CounterStatusEnergyReductionAttack(7050210, "天洪", 1, 6))


# ---------------- 槽位加成攻击技能（机械传动族） ----------------
class SlotBonusAttack(OpsSkill):
    """ "位于M号位时威力+K，传动D"类。

    槽位按使用时位置判定（复用 SlotIn 条件，1-based）；传动重排每回合改变槽位，
    加成随之变化。威力加成走 modify_power 条件增量，伤害与显示威力都计入。
    """

    def __init__(
        self,
        skill_id: int,
        name: str,
        category: int,
        hits: int = 1,
        drive: int = 0,
        slots: tuple = (),
        power_flat: int = 0,
        slot_hit_count_flat: int = 0,
        slot_energy_cost_delta: int = 0,
    ):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.drive = drive
        self.slot_power_flat = power_flat
        self.slot_hit_count_flat = slot_hit_count_flat
        self.slot_energy_cost_delta = slot_energy_cost_delta
        self._slot_cond = SlotIn(slots=tuple(slots))
        self.implemented = True

    def _in_slot(self, ctx):
        return self._slot_cond.test(ctx)

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if self.slot_power_flat and self._in_slot(ctx):
            flat += self.slot_power_flat
        return (percent, flat)

    def modify_hit_count(self, ctx):
        fixed, percent, forced = super().modify_hit_count(ctx)
        if self.slot_hit_count_flat and self._in_slot(ctx):
            fixed += self.slot_hit_count_flat
        return (fixed, percent, forced)

    def modify_energy_cost(self, ctx):
        delta = super().modify_energy_cost(ctx)
        if self.slot_energy_cost_delta and self._in_slot(ctx):
            delta += self.slot_energy_cost_delta
        return delta


for _handler in (
    # 无连击 · 物攻
    SlotBonusAttack(7070010, "械斗", 0, drive=1, slots=(1,), power_flat=60),
    SlotBonusAttack(7070040, "钢铁洪流", 0, drive=2, slots=(1,), power_flat=90),
    SlotBonusAttack(
        7070150, "齿轮切开", 0, drive=1, slots=(1, 3), slot_energy_cost_delta=-2
    ),
    # 无连击 · 魔攻
    SlotBonusAttack(7070110, "离子震荡", 1, drive=1, slots=(3,), power_flat=40),
    SlotBonusAttack(7070140, "磁暴", 1, drive=1, slots=(1, 3), power_flat=30),
    # 连击 · 物攻
    SlotBonusAttack(
        7070120, "传感器", 0, hits=2, drive=1, slots=(1, 3), slot_hit_count_flat=1
    ),
):
    register(_handler)


# ---------------- 应对状态：额外打断被应对技能 ----------------
class CounterStatusInterruptAttack(OpsSkill):
    """ "应对状态：额外打断被应对技能"类。

    打断是**静态属性**（``counter_interrupt``，SPEC B19）：应对判定成功时立即
    作废被应对方本次的技能/聚能行动，不走 B46 回合末从句（那时对方技能已结算
    过）。能耗按"取消即未支付"处理，不额外发能量；打断蓄力技能的**释放段**
    （费用已在蓄力回合付过）不返还能量且蓄力状态保留。**蓄力不是状态行动**
    （SPEC B33），对方"开始蓄力"不会被本类技能应对。
    """

    def __init__(self, skill_id: int, name: str, category: int):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.counter_target = COUNTER_STATUS
        self.counter_interrupt = True
        self.implemented = True


for _handler in (
    # 无连击 · 物攻
    CounterStatusInterruptAttack(7080130, "地刺", 0),
    CounterStatusInterruptAttack(7140090, "斩断", 0),
    # 无连击 · 魔攻
    CounterStatusInterruptAttack(7020520, "阻断", 1),
):
    register(_handler)


# ---------------- 入场后首次行动的能耗迸发 ----------------
class FirstActionBurstAttack(OpsSkill):
    """攻击技能：入场后的首次行动中获得指定的迸发效果。"""

    def __init__(
        self,
        skill_id: int,
        name: str,
        category: int,
        *,
        energy_cost_reduction: int = 0,
    ):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.energy_cost_reduction = energy_cost_reduction
        self.implemented = True

    def modify_energy_cost(self, ctx):
        delta = super().modify_energy_cost(ctx)
        if not ctx.actor.has_acted_since_entry:
            delta -= self.energy_cost_reduction
        return delta


# 无连击 · 魔攻
register(FirstActionBurstAttack(7110200, "超导", 1, energy_cost_reduction=2))


# ---------------- "获得萌化：X"族攻击 ----------------
class CuteAttack(OpsSkill):
    """ "自己获得萌化：X"类。

    前置条件是**能获得萌化**（存在前一进化阶段）：不能萌化时威力加成、附加效果
    与萌化一律不给。萌化在技能结算之后施加（STAGE_HIT 登记、回合末结算，B32），
    本次伤害按退化前形态结算。bonus_effects 与萌化同门（When+CanCute 条件门）。
    """

    def __init__(
        self,
        skill_id: int,
        name: str,
        category: int,
        hits: int = 1,
        power_on_cute: int = 0,
        bonus_effects: tuple = (),
    ):
        self.skill_id = skill_id
        self.name = name
        self.category = category
        self.hit_count_flat = hits - 1
        self.implemented = True
        self.power_on_cute = power_on_cute
        self.hit_effects = (
            When(
                condition=CanCute(),
                effects=(
                    tuple(bonus_effects)
                    + (ApplyBuff(buff_type=buffs.BuffType.CUTE, value=1),)
                ),
            ),
        )

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if self.power_on_cute and buffs.can_gain_buff(
            ctx.actor, buffs.BuffType.CUTE, 1
        ):
            flat += self.power_on_cute
        return (percent, flat)


for _handler in (
    # 无连击 · 物攻
    CuteAttack(7160140, "超级糖果", 0, power_on_cute=60),
    # 连击 · 魔攻
    CuteAttack(
        7160250,
        "撒娇",
        1,
        hits=3,
        bonus_effects=(
            ApplyBuff(
                buff_type=buffs.BuffType.SKILL_POWER_FLAT,
                value=10,
                duration=buffs.DurationKind.PERMANENT,
            ),
        ),
    ),
):
    register(_handler)


# ==================== 独立技能（同一排序键） ====================


# ---------------- 无连击 · 物攻 ----------------


# 7020530 穿膛
class PiercingShot(OpsSkill):
    """若敌方能量不高于 2，本次技能威力变为 5 倍。

    能量在**使用技能时**实时读取（伤害计算时），选择技能时的能量不作数；
    "5 倍"按增量语义折算为 +400%（P11）。
    """

    skill_id = 7020530
    name = "穿膛"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.target is not None and ctx.target.energy <= 2:
            percent += 400.0
        return (percent, flat)


register(PiercingShot())


# 7020970 先发制人
class Preemptive(OpsSkill):
    """先手+1。

    先手是技能侧静态增量（priority_delta），参与行动排序：应对强制先手之下、
    有效速度之上（B10）——先手值高者先动，相等才比速度。
    """

    skill_id = 7020970
    name = "先发制人"
    category = 0
    priority_delta = 1
    implemented = True


register(Preemptive())


# 7020980 天旋地转
class Whirlwind(OpsSkill):
    """先手+1，迸发：本次技能威力+30。

    迸发 = 入场后首次行动生效：``has_acted_since_entry`` 为 False 时威力 +30
    （modify_power 固定值增量，伤害与显示威力同计入）。
    """

    skill_id = 7020980
    name = "天旋地转"
    category = 0
    priority_delta = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if not ctx.actor.has_acted_since_entry:
            flat += 30
        return (percent, flat)


register(Whirlwind())


# 7021020 后发制人
class AfterStrike(OpsSkill):
    """先手-1。

    先手是技能侧静态增量（priority_delta），参与行动排序：应对强制先手之下、
    有效速度之上（B10）——先手值低者后动，相等才比速度。
    """

    skill_id = 7021020
    name = "后发制人"
    category = 0
    priority_delta = -1
    implemented = True


register(AfterStrike())


# 7030480 筛管奔流
class SieveSurge(OpsSkill):
    """自己生命大于80%时，本次技能威力+75。

    "大于80%"按整数比较（hp×5 > max_hp×4，恰好 80% 不加）。
    """

    skill_id = 7030480
    name = "筛管奔流"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.actor.hp * 5 > ctx.actor.max_hp * 4:
            flat += 75
        return (percent, flat)


register(SieveSurge())


# 7040200 吹火
class FireBreath(OpsSkill):
    """每次使用后，本技能威力永久+20。

    成长经 SkillGrowth(GROWTH_POWER, +20) 写入 skill_state，威力查询 / 伤害 /
    显示同走 query_power，与威力 buff/特性增量叠加。
    """

    skill_id = 7040200
    name = "吹火"
    category = 0
    implemented = True
    after_use_effects = (SkillGrowth(field=GROWTH_POWER, delta=20),)


register(FireBreath())


# ---------------- 7060260 透镜实验 ----------------
class LensExperiment(OpsSkill):
    """选择：敌方携带光系技能时本次威力 +50，或应对状态时被应对的技能变为透射。

    明支路按使用时的敌方技能列表判定（光系 element 4）；暗支路应对成功后在回合末
    把被应对的技能替换为透射（7060230，永久，替换该技能位）。
    """

    skill_id = 7060260
    name = "透镜实验"
    category = 0
    choice = True
    counter_target = COUNTER_STATUS
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        enemy = ctx.target
        if (
            ctx.choice_branch == 0
            and enemy is not None
            and any(skill.element == LIGHT_ELEMENT for skill in enemy.skills)
        ):
            flat += 50
        return (percent, flat)

    def on_counter(self, ctx):
        if ctx.choice_branch != 1:
            return
        enemy = ctx.target
        incoming = ctx.extra.get("incoming_skill")
        if enemy is None or incoming is None:
            return
        index = next(
            (i for i, skill in enumerate(enemy.skills) if skill is incoming), None
        )
        if index is None:
            return
        enemy.skills[index] = bind_skill(skill_by_id(7060230), enemy)


register(LensExperiment())


# 7070020 齿轮扭矩
class GearTorque(OpsSkill):
    """每回合位置发生变化时，本技能威力永久+15。

    位置变化由引擎在传动重排后广播（STAGE_SLOT_CHANGE，覆盖开局排序 / 回合末
    重排 / 换人后的重排，只结算在场精灵）。
    """

    skill_id = 7070020
    name = "齿轮扭矩"
    category = 0
    implemented = True
    slot_change_effects = (SkillGrowth(field=GROWTH_POWER, delta=15),)


register(GearTorque())


# ---------------- 7070220 轮班 ----------------
class ShiftAttack(OpsSkill):
    """物理攻击；明支路按 1 号位加威力，暗支路本回合额外传动。"""

    skill_id = 7070220
    name = "轮班"
    category = 0
    drive = 1
    choice = True
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.choice_branch == 0 and ctx.skill_index == 0:
            flat += 65
        return (percent, flat)

    def on_after_use(self, ctx):
        if ctx.choice_branch == 1:
            ctx.skill.skill_state["extra_drive"] = (
                int(ctx.skill.skill_state.get("extra_drive", 0) or 0) + 1
            )


register(ShiftAttack())


# ---------------- 7080320 鸣沙陷阱 / 7150250 闪击（共用差值威力表） ----------------
# 差值 → 威力（闪击与鸣沙共用）；差 ≤0 取数据桩值 60。
_DIFF_POWER_TABLE = (
    (30, 80),
    (60, 100),
    (90, 120),
    (120, 140),
    (150, 150),
    (180, 160),
    (210, 170),
    (240, 180),
    (270, 190),
)


def _power_by_diff(diff: int) -> int:
    """按速度/物防差查威力（闪击/鸣沙共用表）。"""
    if diff <= 0:
        return 60
    for hi, power in _DIFF_POWER_TABLE:
        if diff <= hi:
            return power
    return 200


def _effective_speed_of(state, side: str) -> int:
    """在场精灵有效速度（buff/印记/特性修正全计入，同 battle._effective_speed）。

    battle 在模块级导入本包，这里只能惰性引用。
    """
    from ...battle import _effective_speed

    return _effective_speed(state, side)


def _effective_def(state, pet) -> float:
    """有效物防：面板 × buff 倍率 × 特性倍率（与伤害公式同一口径）。"""
    return (
        pet.stats["def"]
        * buffs.get_stat_multiplier(pet, "def")
        * (1.0 + traits.query_stat_multiplier(state, pet, "def"))
    )


class SingingSand(OpsSkill):
    """物防比敌方越高，本次技能威力越高。

    数据威力 60 是桩值（物防差 ≤0 时，D6）：实际威力按双方**有效**物防差查表，
    经 absolute_power 绝对覆盖。
    """

    skill_id = 7080320
    name = "鸣沙陷阱"
    category = 0
    implemented = True

    def absolute_power(self, ctx):
        if ctx.target is None:
            return 60
        diff = _effective_def(ctx.state, ctx.actor) - _effective_def(
            ctx.state, ctx.target
        )
        return _power_by_diff(int(diff))


register(SingingSand())


# 7090110 暴风雪
class Blizzard(OpsSkill):
    """敌方获得1层冻结。

    命中后（STAGE_HIT）敌方获得 1 层冻结（含未造成伤害的情形，S7；一次施加
    一个事件，"获得冻结时追加"类特性响应一次）。
    """

    skill_id = 7090110
    name = "暴风雪"
    category = 0
    implemented = True

    hit_effects = (ApplyBuff(buff_type=buffs.BuffType.FREEZE, value=1, target=ENEMY),)


register(Blizzard())


# 7090130 冰雹
class Hail(OpsSkill):
    """应对状态：额外使敌方获得全技能能耗+3。

    只有对方本回合使用状态行动才算应对成功，此时由引擎在 STAGE_COUNTER
    （回合末，B46）结算。ENERGY_COST 正值 = 减益，常规时长、离场清除；付费 /
    校验 / 显示同走 true_energy_cost 管线。
    """

    skill_id = 7090130
    name = "冰雹"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True

    counter_effects = (
        ApplyBuff(buff_type=buffs.BuffType.ENERGY_COST, value=3, target=ENEMY),
    )


register(Hail())


# 7100160 龙之利爪
class DragonClaw(OpsSkill):
    """蓄力，造成物伤并吸血50%。

    蓄力是静态属性（windup=True）：首回合选择时支付能耗进入蓄力，次回合再次
    选择该技能时释放。吸血走技能侧吸血修正查询（skills.query_lifesteal），与
    buff/特性吸血叠加。
    """

    skill_id = 7100160
    name = "龙之利爪"
    category = 0
    windup = True
    lifesteal = 0.50
    implemented = True


register(DragonClaw())


# ---------------- 7130350 草虫冲击 ----------------
class GrassBugCharge(OpsSkill):
    """造成物伤；若敌方本回合更换精灵，本次威力 +90 且无视敌方系别抵抗。"""

    skill_id = 7130350
    name = "草虫冲击"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if EnemySwitchedThisTurn().test(ctx):
            flat += 90
        return (percent, flat)

    def ignore_resist(self, ctx):
        return EnemySwitchedThisTurn().test(ctx)


register(GrassBugCharge())


# 7140130 截拳
class InterceptFist(OpsSkill):
    """应对状态：造成打断，回复被打断技能能耗的能量。

    打断是静态属性（counter_interrupt，SPEC B19）：应对成功时对方的技能/聚能
    行动立即作废。"回复被打断技能能耗的能量"是应对奖励从句，按 B46 回合末结算，
    取被应对技能当前能耗回复自己（同 GainEnergy 管线）。
    """

    skill_id = 7140130
    name = "截拳"
    category = 0
    counter_target = COUNTER_STATUS
    counter_interrupt = True
    implemented = True

    def on_counter(self, ctx):
        incoming = ctx.extra.get("incoming_skill")
        if incoming is None:
            return
        GainEnergy(value=int(incoming.energy_cost or 0)).apply(ctx)


register(InterceptFist())


# ---------------- 7150380 飞箭 ----------------
class FlyingArrow(OpsSkill):
    """造成魔伤，3 连击；巧变：翼系防御技能。"""

    skill_id = 7150380
    name = "飞箭"
    category = 1
    hit_count_flat = 2
    implemented = True

    def on_bind(self, pet, skill):
        pool = [
            skill_by_id(sid)
            for sid, raw in build_skill_map().items()
            if raw["element"] == WING_ELEMENT and raw["category"] == 2
        ]
        return {"morph_pool": pool}


register(FlyingArrow())


# ---------------- 7150200 羽刃 ----------------
class FeatherBlade(OpsSkill):
    """造成物伤；应对状态：回合结束使敌方紧急脱离。"""

    skill_id = 7150200
    name = "羽刃"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True

    counter_effects = (LeaveField(mode=LEAVE_ENEMY),)


register(FeatherBlade())


class FlashStrike(OpsSkill):
    """速度比敌方越高，本次技能威力越高。

    数据威力 60 是桩值（速度差 ≤0 时，D6）：实际威力按双方**有效**速度差查表，
    经 absolute_power 绝对覆盖；威力增量（buff/技能修正）照常叠加。
    """

    skill_id = 7150250
    name = "闪击"
    category = 0
    implemented = True

    def absolute_power(self, ctx):
        if ctx.target is None:
            return 60
        diff = _effective_speed_of(ctx.state, ctx.actor.side) - _effective_speed_of(
            ctx.state, ctx.target.side
        )
        return _power_by_diff(diff)


register(FlashStrike())


# 7170100 惊吓盒子
class ScareBox(OpsSkill):
    """应对状态：使敌方失去 6 能量。

    应对奖励从句延迟到回合末结算（B46），因此对方本回合的行动不受扣能影响——
    不会把对方的行动"吸"到无法支付。
    """

    skill_id = 7170100
    name = "惊吓盒子"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True

    counter_effects = (LoseEnergy(value=6, target=ENEMY),)


register(ScareBox())


# 7170120 坟场搏击
class GraveyardBrawl(OpsSkill):
    """敌方每有 1 能量，本次技能威力 -10%。

    能量在**使用技能时**实时读取（伤害计算时），选择技能时的能量不作数。
    """

    skill_id = 7170120
    name = "坟场搏击"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.target is not None:
            percent -= 10.0 * ctx.target.energy
        return (percent, flat)


register(GraveyardBrawl())


# 7180130 极限撕裂
class LimitTear(OpsSkill):
    """若自己生命高于 50%，使用后自己获得双攻 -50%。

    生命条件在**使用技能时**实时判定；满足时给自己物攻/魔攻各 -5 层（属性
    10%/层），常规时长、离场清除。
    """

    skill_id = 7180130
    name = "极限撕裂"
    category = 0
    implemented = True

    def on_after_use(self, ctx):
        if ctx.actor.hp * 2 <= ctx.actor.max_hp:
            return
        ApplyBuff(buff_type=buffs.BuffType.ATK, value=-5).apply(ctx)
        ApplyBuff(buff_type=buffs.BuffType.SPATK, value=-5).apply(ctx)


register(LimitTear())


# 7180410 困兽
class CorneredBeast(OpsSkill):
    """若自己生命低于 50%，本次攻击吸血 50%。

    生命条件在**使用技能时**实时判定（吸血比例查询），由引擎按本次实际伤害
    结算。
    """

    skill_id = 7180410
    name = "困兽"
    category = 0
    implemented = True

    def modify_lifesteal(self, ctx):
        base = super().modify_lifesteal(ctx)
        if ctx.actor.hp * 2 < ctx.actor.max_hp:
            base += 0.5
        return base


register(CorneredBeast())


# 7180420 下注
class BetWager(OpsSkill):
    """选择：本次威力 +40 且使用后自己生命 -10%，或生命低于 50% 时威力 +100%。

    明支路使用后自己失去 10% 最大生命（代价类，LoseHp 管线）；暗支路条件在
    **使用技能时**实时判定，不成立时该支路无效果。
    """

    skill_id = 7180420
    name = "下注"
    category = 0
    choice = True
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.choice_branch == 0:
            flat += 40
        elif ctx.actor.hp * 2 < ctx.actor.max_hp:
            percent += 100.0
        return (percent, flat)

    def on_after_use(self, ctx):
        if ctx.choice_branch == 0:
            LoseHp(percent=0.10).apply(ctx)


register(BetWager())


# 7020560 垂死反击
class DesperateCounter(OpsSkill):
    """自己每失去 5% 生命，本次技能威力 +5。

    步进用整数算术，满血为 0（per_missing_hp，目标为自己）。
    """

    skill_id = 7020560
    name = "垂死反击"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        return (percent, flat + per_missing_hp(5, step=0.05)(ctx))


register(DesperateCounter())


# 7021150 逆袭
class CostSurge(OpsSkill):
    """本技能能耗每 +1，威力 +50。

    能耗差 = 真实能耗 - 数据能耗，真实能耗走 ``true_energy_cost``（buff / 印记 /
    天气 / 特性 / 技能自身修正，最后钳制到 0），与付费、显示同一条管线。能耗
    低于数据值时不减威力。
    """

    skill_id = 7021150
    name = "逆袭"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        cost = skill_utils.true_energy_cost(
            ctx.state, ctx.actor, ctx.skill, skill_index=ctx.skill_index
        )
        flat += 50 * max(0, cost - ctx.skill.energy_cost)
        return (percent, flat)


register(CostSurge())


# 7030530 抽枝
class BranchDraw(OpsSkill):
    """应对状态成功时回复 50% 生命与 5 能量。

    应对奖励在回合末第一步结算（B46），回复与扣能的目标都按结算时的在场状态
    解析。
    """

    skill_id = 7030530
    name = "抽枝"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True
    counter_effects = (Heal(percent=0.5), GainEnergy(value=5))


register(BranchDraw())


# 7030590 丰收
class Harvest(OpsSkill):
    """命中后回复 20% 生命。

    命中附加立即结算（B32），回复量经 ``traits.query_heal`` 过滤后写入生命。
    """

    skill_id = 7030590
    name = "丰收"
    category = 0
    implemented = True
    hit_effects = (Heal(percent=0.2),)


register(Harvest())


# 7040650 焚身
class SelfImmolate(OpsSkill):
    """自己下回合获得眩晕。

    眩晕在**回合开始时**施加：本回合命中只登记 ``BattlePet.pending_dizzy``，
    下一回合开始时转为眩晕层数，因此下回合无法行动、该回合结束时减 1 层（B45）。
    """

    skill_id = 7040650
    name = "焚身"
    category = 0
    implemented = True

    def on_hit(self, ctx):
        ctx.actor.pending_dizzy += 1


register(SelfImmolate())


# 7080470 砂石冲撞
class SandRam(OpsSkill):
    """若敌方本回合更换精灵，自己获得物防 +100%。

    条件复用 ``EnemySwitchedThisTurn``；物防 +100% = 10 层（每层 10%）。
    """

    skill_id = 7080470
    name = "砂石冲撞"
    category = 0
    implemented = True
    hit_effects = (
        When(condition=EnemySwitchedThisTurn(),
             effects=(ApplyBuff(buff_type=buffs.BuffType.DEF, value=10),)),
    )


register(SandRam())


# 7090430 冷凝
class Condense(OpsSkill):
    """敌方每有 1 层冻结，自己回复 1 能量。

    层数在命中时实时读取（per_stack，目标为敌方）。
    """

    skill_id = 7090430
    name = "冷凝"
    category = 0
    implemented = True
    hit_effects = (GainEnergy(value=per_stack(buffs.BuffType.FREEZE, 1, ENEMY)),)


register(Condense())


# 7080140 岩土暴击
class RockCrit(OpsSkill):
    """每被攻击 1 次，本技能能耗永久 -1。

    受击广播按**攻击次数**计（一次多段攻击只广播一次）。
    """

    skill_id = 7080140
    name = "岩土暴击"
    category = 0
    implemented = True

    def on_take_damage(self, ctx):
        SkillGrowth(field=GROWTH_ENERGY_COST, delta=-1).apply(ctx)


register(RockCrit())


# 7080160 裂石
class RockSplit(OpsSkill):
    """应对状态成功时使敌方获得物防 -80%（-8 层）。"""

    skill_id = 7080160
    name = "裂石"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True
    counter_effects = (
        ApplyBuff(buff_type=buffs.BuffType.DEF, value=-8, target=ENEMY),
    )


register(RockSplit())


# 7110180 电弧
class ArcBurst(OpsSkill):
    """入场后首次行动威力 +40（迸发）。

    判定同超导 / 天旋地转：``has_acted_since_entry`` 为 False 时加成。
    """

    skill_id = 7110180
    name = "电弧"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if not ctx.actor.has_acted_since_entry:
            flat += 40
        return (percent, flat)


register(ArcBurst())


# 7140060 崩拳
class BreakingFist(OpsSkill):
    """应对状态成功时自己获得物攻 +100%（10 层）。"""

    skill_id = 7140060
    name = "崩拳"
    category = 0
    counter_target = COUNTER_STATUS
    implemented = True
    counter_effects = (ApplyBuff(buff_type=buffs.BuffType.ATK, value=10),)


register(BreakingFist())


# 7140360 回旋踢
class SpinKick(OpsSkill):
    """若敌方本回合更换精灵，本次技能威力翻倍。

    "翻倍"按增量折算为 +100%（P11），条件复用 ``EnemySwitchedThisTurn``。
    """

    skill_id = 7140360
    name = "回旋踢"
    category = 0
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if EnemySwitchedThisTurn().test(ctx):
            percent += 100
        return (percent, flat)


register(SpinKick())


# 7150390 俯冲
class Dive(OpsSkill):
    """先手 +1（技能侧静态增量）。"""

    skill_id = 7150390
    name = "俯冲"
    category = 0
    priority_delta = 1
    implemented = True


register(Dive())


# ---------------- 无连击 · 魔攻 ----------------


# 7020470 追打
class Pursuit(OpsSkill):
    """应对状态：本技能变为3连击。

    应对成功时连击数**变为 3**（强制值覆盖 buff/技能增量，与特性强制值取较大
    者）。与"威力变为N倍"同属 B46 延迟结算的例外——连击数在伤害计算时就需要，
    故经 modify_hit_count 按 ctx.is_counter 即时判定，不走 STAGE_COUNTER 的
    回合末登记。
    """

    skill_id = 7020470
    name = "追打"
    category = 1
    counter_target = COUNTER_STATUS
    implemented = True

    def modify_hit_count(self, ctx):
        flat, percent, forced = super().modify_hit_count(ctx)
        if ctx.is_counter:
            return (flat, percent, 3)
        return (flat, percent, forced)


register(Pursuit())


# 7020550 魔能爆
class MagicBurst(OpsSkill):
    """造成魔伤；使用时消耗全部能量，威力按消耗量查表，10 点为上限。

    威力 = 数据桩值 1 + 增量表前缀和。增量表按消耗 0~10 点逐点给出：
    45 / 25 / 20 / 20 / 25 / 20 / 10 / 15 / 10 / 10 / 10；超过 10 点不再增加，
    能量照常全部消耗。使用后能量清零。
    """

    skill_id = 7020550
    name = "魔能爆"
    category = 1
    implemented = True

    _POWER_GAIN = (45, 25, 20, 20, 25, 20, 10, 15, 10, 10, 10)

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        spent = min(ctx.actor.energy, len(self._POWER_GAIN) - 1)
        return (percent, flat + sum(self._POWER_GAIN[: spent + 1]))

    def on_after_use(self, ctx):
        ctx.actor.energy = 0


register(MagicBurst())


# 7020600 蓄能轰击
class ChargedBlast(OpsSkill):
    """每使用1次其他普通系技能，本技能能耗永久-2。

    按使用记录（BattlePet.used_skill_counts）中**其他**普通系技能的次数逐次
    -2——动态计算与"永久"等价：记录只增不减、整场保留。自身使用不计入。
    """

    skill_id = 7020600
    name = "蓄能轰击"
    category = 1
    implemented = True

    def modify_energy_cost(self, ctx):
        skill_map = build_skill_map()
        uses = sum(
            n
            for sid, n in ctx.actor.used_skill_counts.items()
            if sid != self.skill_id
            and sid in skill_map
            and skill_map[sid]["element"] == 0
        )
        return super().modify_energy_cost(ctx) - 2 * uses


register(ChargedBlast())


# 7021060 彗星
class Comet(OpsSkill):
    """每失去5%生命，本次技能威力-10，使用后消耗全部生命。

    威力减益按**自己**已失去生命的 5% 整数步进逐档 -10（per_missing_hp，满血
    不减）。"消耗全部生命"由 on_after_use 直接扣血 9999（是扣血而非置零），引擎
    在 STAGE_AFTER_USE 结算后按力竭处理（倒下、扣魔力、等待换人）。
    """

    skill_id = 7021060
    name = "彗星"
    category = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        return (percent, flat + per_missing_hp(-10, step=0.05)(ctx))

    def on_after_use(self, ctx):
        ctx.actor.hp = max(0, ctx.actor.hp - 9999)


register(Comet())


# 7021170 倾泻
class PourOut(OpsSkill):
    """若本次攻击未被防御技能应对，则驱散双方所有印记。

    引擎中只有防御技能以攻击为应对目标，故 countered_by == "defense" 即被防御
    应对。排序期判定后随命中登记快照（ctx.extra["countered_by"]），回合末按
    B32 结算时判定。
    """

    skill_id = 7021170
    name = "倾泻"
    category = 1
    implemented = True

    def on_hit(self, ctx):
        if ctx.extra.get("countered_by", "") == COUNTER_DEFENSE:
            return
        apply_effects(ctx, (DispelMarks(count=None, target=FIELD),))


register(PourOut())


# 7021190 吹散
class DisperseAttack(OpsSkill):
    """明支路驱散敌方全部增益，暗支路驱散双方各1层印记。

    明支路含永久时长；特性自身的展示效果不是增益，不受影响（S18）。
    """

    skill_id = 7021190
    name = "吹散"
    category = 1
    choice = True
    implemented = True

    def on_hit(self, ctx):
        if ctx.choice_branch == 0:
            apply_effects(ctx, (DispelBuffs(kind="buff", count=None, target=ENEMY),))
        else:
            apply_effects(ctx, (DispelMarks(count=1, target=FIELD),))


register(DisperseAttack())


# 7021220 同频
class MagicMorphAttack(OpsSkill):
    """巧变为随机其他魔攻技能；巧变临时技能能耗 -1。"""

    skill_id = 7021220
    name = "同频"
    category = 1
    implemented = True

    def on_bind(self, pet, skill):
        pool = [
            skill_by_id(sid)
            for sid, raw in build_skill_map().items()
            if raw["category"] == 1 and sid != self.skill_id
        ]
        return {"morph_pool": pool}


register(MagicMorphAttack())


# 7030570 甜蜜陷阱
class SweetTrap(OpsSkill):
    """自己每有 1 能量，本次技能威力 +10。

    能量在**使用技能时**实时读取，描述无 % → 固定值增量。
    """

    skill_id = 7030570
    name = "甜蜜陷阱"
    category = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        return (percent, flat + 10 * ctx.actor.energy)


register(SweetTrap())


# 7030580 撒花
class FlowerScatter(OpsSkill):
    """选择：生命高于 80% 时威力 +50，或应对状态时自己回复 35% 生命。

    明支路条件是**使用技能时**的生命（伤害计算时实时判定）。暗支路的应对判定
    属排序期快照，奖励从句走回合末结算（B46）。
    """

    skill_id = 7030580
    name = "撒花"
    category = 1
    choice = True
    counter_target = COUNTER_STATUS
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.choice_branch == 0 and ctx.actor.hp * 5 > ctx.actor.max_hp * 4:
            flat += 50
        return (percent, flat)

    def on_counter(self, ctx):
        if ctx.choice_branch == 1:
            Heal(percent=0.35).apply(ctx)


register(FlowerScatter())


# 7040220 持续高温
class SustainedHeat(OpsSkill):
    """应对状态：下次攻击技能威力翻倍。

    应对从句延迟到回合末结算（B46），故"下次攻击技能"必然指之后的回合。

    "威力翻倍"按 P11 增量语义折算成 +100%，以一次性增益
    （BuffType.NEXT_ATTACK_POWER_PERCENT，真·百分比 1%/层，100 = +100%）挂在
    自己身上：下一次攻击技能行动时由引擎取走并计入本次威力（只作用一次——同一
    行动内多次执行时由首次执行消耗）；蓄力回合不算使用攻击技能、不消耗，释放
    回合照常消耗。常规时长：离场清除、可被驱散增益剥掉。
    """

    skill_id = 7040220
    name = "持续高温"
    category = 1
    counter_target = COUNTER_STATUS
    implemented = True

    counter_effects = (
        # target 缺省即 SELF
        ApplyBuff(
            buff_type=buffs.BuffType.NEXT_ATTACK_POWER_PERCENT,
            value=100,
        ),
    )


register(SustainedHeat())


# 7040460 燃尽
class BurnOut(OpsSkill):
    """敌方每失去5%生命，本次技能威力-5。

    按敌方在场精灵已失去生命的 5% 整数步进逐档 -5（固定值增量，满血不减），走
    query_power，显示威力同步计入。
    """

    skill_id = 7040460
    name = "燃尽"
    category = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        return (percent, flat + per_missing_hp(-5, step=0.05, target=ENEMY)(ctx))


register(BurnOut())


# 7050300 水波术
class HydroPulse(OpsSkill):
    """回合结束时，本技能威力永久+20。

    在场上**无条件**成长、回合末结算，不要求本回合使用过；场下不成长（引擎只对
    在场精灵发射 STAGE_ROUND_END）。成长写入 skill_state，威力查询 / 伤害 / 显示
    同走 query_power。
    """

    skill_id = 7050300
    name = "水波术"
    category = 1
    implemented = True

    round_end_effects = (SkillGrowth(field=GROWTH_POWER, delta=20),)


register(HydroPulse())


# 7060130 折射
class Refraction(OpsSkill):
    """携带其他系别技能会给本技能带来不同效果。

    每个**其他**携带技能按其系别各贡献一次效果（同系别多个技能重复计入）：命中
    后登记、回合末统一结算（B32，紧随应对奖励之后；本次伤害按携带效果生效前的
    状态结算——威力/连击类是给后续的 buff）。效果表见 _ON_HIT。
    """

    skill_id = 7060130
    name = "折射"
    category = 1
    implemented = True

    # 系别 → 命中后效果（属性增益 10%/层；速度每层 10；吸血 10%/层）
    _ON_HIT = {
        0: (
            ApplyBuff(buff_type=buffs.BuffType.SKILL_POWER_FLAT, value=10),
        ),  # 普通：技能威力+10
        1: (Heal(percent=0.15),),  # 草：回复15%
        2: (
            ApplyBuff(buff_type=buffs.BuffType.BURN, value=4, target=ENEMY),
        ),  # 火：灼烧4层
        3: (
            ApplyBuff(buff_type=buffs.BuffType.ENERGY_COST, value=-1),
        ),  # 水：全技能能耗-1
        4: (ApplyBuff(buff_type=buffs.BuffType.SPATK, value=3),),  # 光：魔攻+30%
        5: (
            ApplyBuff(
                buff_type=buffs.BuffType.SPEED, value=-4, target=ENEMY
            ),  # 地：敌方速度-40
            ApplyBuff(buff_type=buffs.BuffType.HIT_COUNT_FLAT, value=-2, target=ENEMY),
        ),  # 连击-2
        6: (
            ApplyBuff(buff_type=buffs.BuffType.FREEZE, value=2, target=ENEMY),
        ),  # 冰：冻结2层
        7: (
            ApplyBuff(buff_type=buffs.BuffType.SPDEF, value=-4, target=ENEMY),
        ),  # 龙：敌方魔防-40%
        8: (ApplyBuff(buff_type=buffs.BuffType.SPEED, value=2),),  # 电：速度+20
        9: (
            ApplyBuff(buff_type=buffs.BuffType.POISON, value=2, target=ENEMY),
        ),  # 毒：中毒2层
        10: (
            ApplyBuff(buff_type=buffs.BuffType.DEF, value=-4, target=ENEMY),
        ),  # 虫：敌方物防-40%
        11: (ApplyBuff(buff_type=buffs.BuffType.ATK, value=3),),  # 武：物攻+30%
        12: (
            ApplyBuff(buff_type=buffs.BuffType.HIT_COUNT_FLAT, value=1),
        ),  # 翼：连击+1
        13: (
            ApplyBuff(
                buff_type=buffs.BuffType.ATK, value=-3, target=ENEMY
            ),  # 萌：敌方双攻-30%
            ApplyBuff(buff_type=buffs.BuffType.SPATK, value=-3, target=ENEMY),
        ),
        14: (LoseEnergy(value=2, target=ENEMY),),  # 幽：敌方能量-2
        15: (ApplyBuff(buff_type=buffs.BuffType.LIFESTEAL, value=3),),  # 恶：吸血+30%
        16: (ApplyBuff(buff_type=buffs.BuffType.DEF, value=3),),  # 机械：物防+30%
        17: (AddMark(mark_id=STAR_MARK, stacks=1),),  # 幻：敌方1层星陨印记
    }

    def _other_elements(self, ctx) -> list:
        """本技能以外的携带技能的系别（按槽位顺序，同系别重复计入）。"""
        return [s.element for s in ctx.actor.skills if s.skill_id != self.skill_id]

    def on_hit(self, ctx):
        for element in self._other_elements(ctx):
            apply_effects(ctx, self._ON_HIT.get(element, ()))


register(Refraction())


# 7060220 天光
class SkyLight(OpsSkill):
    """本技能系别和天气系别相同。

    使用时按当前天气改写本技能系别（雨天=水系、暴风雪=冰系、沙暴=地系、
    雷鸣=电系）：STAB 与属性克制都按改写后的系别结算；无天气时不改写。
    """

    skill_id = 7060220
    name = "天光"
    category = 1
    implemented = True

    def modify_element(self, ctx):
        return weather.element_of(ctx.weather)


register(SkyLight())


# 7090290 寒风吹
class ColdWind(OpsSkill):
    """敌方获得魔防-50%。

    命中附加效果在 STAGE_HIT 登记、回合末统一结算（B32），结算时按在场状态解析
    对象。魔防-50% = 5 层（属性增益 10%/层）。
    """

    skill_id = 7090290
    name = "寒风吹"
    category = 1
    implemented = True

    hit_effects = (ApplyBuff(buff_type=buffs.BuffType.SPDEF, value=-5, target=ENEMY),)


register(ColdWind())


# 7090310 碎冰冰
class IceShard(OpsSkill):
    """敌方每有1层冻结，本次技能威力+20。

    按敌方在场精灵的冻结层数逐层 +20（固定值增量），与特性同一增量语义，显示
    威力同步计入。
    """

    skill_id = 7090310
    name = "碎冰冰"
    category = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        return (percent, flat + per_stack(buffs.BuffType.FREEZE, 20)(ctx))


register(IceShard())


# 7090440 寒潮
class ColdSnap(OpsSkill):
    """敌方获得1层冻结，应对状态：额外获得4层冻结，巧变：冻结相关技能。

    - 命中后（STAGE_HIT）获得 1 层冻结（含未造成伤害的情形，S7）。
    - 应对状态（对方本回合使用状态行动）时，STAGE_COUNTER 再追加 4 层（合计
      5 层）。
    - 巧变：用后随机变成 skill_groups.json 中 freeze_apply 组的一个技能
      （能耗-1），该临时技能用后还原为寒潮。
    """

    skill_id = 7090440
    name = "寒潮"
    category = 1
    counter_target = COUNTER_STATUS
    implemented = True

    hit_effects = (ApplyBuff(buff_type=buffs.BuffType.FREEZE, value=1, target=ENEMY),)
    counter_effects = (
        ApplyBuff(buff_type=buffs.BuffType.FREEZE, value=4, target=ENEMY),
    )

    def on_bind(self, pet, skill):
        pool = [
            skill_by_id(sid)
            for sid in skill_group_ids("freeze_apply")
            if sid != self.skill_id
        ]
        return {"morph_pool": pool}


register(ColdSnap())


# 7100150 升龙咆哮
class DragonRoar(OpsSkill):
    """蓄力一回合后释放。"""

    skill_id = 7100150
    name = "升龙咆哮"
    category = 1
    windup = True
    implemented = True


register(DragonRoar())


# 7100260 绵里藏针
class SilkenThorn(OpsSkill):
    """若自己上回合未使用攻击技能，本技能威力永久+20。

    - 在刚结束的回合末按 attack_used_this_turn 结算，使下一回合显示与出招立即用
      增长后的威力，避免晚一回合。蓄力回合、聚能、防御及状态技能不算使用攻击
      技能。
    - 每回合最多一次，不要求使用本技能；场下不成长。
    """

    skill_id = 7100260
    name = "绵里藏针"
    category = 1
    implemented = True

    def on_round_end(self, ctx):
        if ctx.state_of("growth_checked_turn") == ctx.state.turn:
            return
        ctx.set_state("growth_checked_turn", ctx.state.turn)
        if not ctx.actor.attack_used_this_turn:
            SkillGrowth(field=GROWTH_POWER, delta=20).apply(ctx)


register(SilkenThorn())


# ---------------- 7110380 感电 ----------------
class StaticCharge(OpsSkill):
    """造成魔伤；每离场 1 次，本技能使用次数永久 +1。"""

    skill_id = 7110380
    name = "感电"
    category = 1
    implemented = True

    def modify_use_count(self, ctx):
        return ctx.actor.leave_count


register(StaticCharge())


# ---------------- 7120100 毒液渗透 ----------------
class VenomSeep(OpsSkill):
    """造成魔伤；敌方每有 1 层中毒，本技能能耗 -1；敌方获得 1 层中毒。"""

    skill_id = 7120100
    name = "毒液渗透"
    category = 1
    implemented = True

    hit_effects = (
        ApplyBuff(buff_type=buffs.BuffType.POISON, value=1, target=ENEMY),
    )

    def modify_energy_cost(self, ctx):
        enemy = ctx.opponent()
        if enemy is None:
            return 0
        return -buffs.get_buff_value(enemy, buffs.BuffType.POISON)


register(VenomSeep())


# 7130340 拟寄生
class PseudoParasite(OpsSkill):
    """偷取敌方1层印记。

    偷取 = DispelMarks(count=1, steal=True)：敌方阵营正/负印记各被取走 1 层转给
    己方阵营（同 id、同层数）；命中登记、回合末结算（B32）。
    """

    skill_id = 7130340
    name = "拟寄生"
    category = 1
    implemented = True

    hit_effects = (DispelMarks(count=1, steal=True, target=ENEMY),)


register(PseudoParasite())


# ---------------- 7090140 极寒领域 ----------------
class FrozenDomain(OpsSkill):
    """造成魔伤；敌方有冻结时本次威力 +60，应对状态：使冻结翻倍。"""

    skill_id = 7090140
    name = "极寒领域"
    category = 1
    counter_target = COUNTER_STATUS
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        enemy = ctx.opponent()
        if enemy is not None and buffs.get_buff_value(enemy, buffs.BuffType.FREEZE) > 0:
            flat += 60
        return (percent, flat)

    counter_effects = (
        DoubleBuffs(kind="debuff", target=ENEMY),
    )


register(FrozenDomain())


# ---------------- 7060120 过曝 ----------------
class Overexposure(OpsSkill):
    """造成魔伤；每使用过 1 个其他系别技能，本技能威力永久 +30。

    按使用记录统计**不同**的、属性与自身不同的技能个数（"1个"计技能数而非次数），
    记录只增不减，动态计算与"永久"等价。
    """

    skill_id = 7060120
    name = "过曝"
    category = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        skill_map = build_skill_map()
        own = skill_map[self.skill_id]["element"]
        distinct = {
            sid
            for sid in ctx.actor.used_skill_counts
            if sid != self.skill_id
            and sid in skill_map
            and skill_map[sid]["element"] != own
        }
        return (percent, flat + 30 * len(distinct))


register(Overexposure())


# ---------------- 7150080 翼击 ----------------
class WingStrike(OpsSkill):
    """造成魔伤，迅捷。"""

    skill_id = 7150080
    name = "翼击"
    category = 1
    swift = True
    implemented = True


register(WingStrike())


# 7170110 背袭
class AmbushFromBehind(OpsSkill):
    """若敌方能量等于 0，本次技能威力变为 20 倍。

    能量在**使用技能时**实时读取；"20 倍"按增量语义折算为 +1900%（P11）。
    """

    skill_id = 7170110
    name = "背袭"
    category = 1
    implemented = True

    def modify_power(self, ctx):
        percent, flat = super().modify_power(ctx)
        if ctx.target is not None and ctx.target.energy == 0:
            percent += 1900.0
        return (percent, flat)


register(AmbushFromBehind())


# 7190240 四维降解
class FourDimDegrade(OpsSkill):
    """敌方每有1层印记，本技能能耗-1。

    印记按**阵营**计：敌方阵营正/负印记层数合计（不限种类），每层 -1。能耗修正
    走统一管线，与 buff/印记/天气/特性修正叠加后钳制到 0（B22）。
    """

    skill_id = 7190240
    name = "四维降解"
    category = 1
    implemented = True

    def modify_energy_cost(self, ctx):
        return super().modify_energy_cost(ctx) - per_any_mark(1)(ctx)


register(FourDimDegrade())


# ---------------- 7190260 多维击打 ----------------
class DimensionStrike(OpsSkill):
    """造成魔伤；1 连击，敌方每有 1 层星陨印记，本次技能连击数 +1。"""

    skill_id = 7190260
    name = "多维击打"
    category = 1
    implemented = True

    def modify_hit_count(self, ctx):
        flat, percent, forced = super().modify_hit_count(ctx)
        enemy = ctx.opponent()
        if enemy is not None:
            flat += marks.get_stacks(ctx.state, enemy.side, STAR_MARK)
        return (flat, percent, forced)


register(DimensionStrike())


# 7190270 错乱
class Confusion(OpsSkill):
    """应对状态：敌方获得3层星陨印记。

    只有对方本回合使用状态行动才算应对成功，此时由引擎在 STAGE_COUNTER 结算。
    星陨印记（7 号，负面）的触发条件是"非幻系攻击"，所以错乱自己施加的印记不会
    被本次攻击消耗掉，顺序上不存在自触发问题。
    """

    skill_id = 7190270
    name = "错乱"
    category = 1
    counter_target = COUNTER_STATUS
    implemented = True

    counter_effects = (AddMark(mark_id=STAR_MARK, stacks=3),)


register(Confusion())


# ---------------- 连击 · 物攻 ----------------


# 7140100 反击拳
class CounterPunch(OpsSkill):
    """2连击，若后手攻击，改为3连击。

    "后手"按本回合行动顺序判定（ctx.is_first，由排序期给出——连击数在伤害计算
    时即需确定）。"改为"按强制值覆盖。
    """

    skill_id = 7140100
    name = "反击拳"
    category = 0
    hit_count_flat = 1
    implemented = True

    def modify_hit_count(self, ctx):
        flat, percent, forced = super().modify_hit_count(ctx)
        if not ctx.is_first:
            return (flat, percent, 3)
        return (flat, percent, forced)


register(CounterPunch())


# 7180110 撕咬
class Bite(OpsSkill):
    """3连击，若自己的生命低于50%，本次技能连击数+2。

    生命**严格低于** 50%（整数比较 hp*2 < max_hp，避免浮点边界）时再 +2，合计
    5 连击。连击数走统一汇总（compute_hit_count = 基础1 + 技能修正 + buff +
    特性）。
    """

    skill_id = 7180110
    name = "撕咬"
    category = 0
    hit_count_flat = 2
    implemented = True

    def modify_hit_count(self, ctx):
        flat, percent, forced = super().modify_hit_count(ctx)
        if ctx.actor.hp * 2 < ctx.actor.max_hp:
            flat += 2
        return (flat, percent, forced)


register(Bite())


# 7020460 连续爪击
class DoubleClaw(OpsSkill):
    """2 连击；应对状态成功时本次连击数翻倍。

    翻倍作用在**最终连击数**上（buff / 特性 / 成长之后），走
    ``adjust_hit_count`` 乘算而不是强制值覆盖。
    """

    skill_id = 7020460
    name = "连续爪击"
    category = 0
    counter_target = COUNTER_STATUS
    hit_count_flat = 1
    implemented = True

    def adjust_hit_count(self, ctx, count):
        return count * 2 if ctx.is_counter else count


register(DoubleClaw())


# 7140070 散手
class Flurry(OpsSkill):
    """2 连击；应对状态成功时改为 6 连击。

    "改为"按强制值覆盖，连击数在伤害计算时即时判定。
    """

    skill_id = 7140070
    name = "散手"
    category = 0
    counter_target = COUNTER_STATUS
    hit_count_flat = 1
    implemented = True

    def modify_hit_count(self, ctx):
        flat, percent, forced = super().modify_hit_count(ctx)
        if ctx.is_counter:
            return (flat, percent, 6)
        return (flat, percent, forced)


register(Flurry())


# 7120080 连续毒针
class PoisonNeedles(OpsSkill):
    """2 连击；每次连击使敌方获得 1 层中毒。

    按实际连击数逐次施加，每次独立触发获得事件（B36 / S19 的重复语义）。
    """

    skill_id = 7120080
    name = "连续毒针"
    category = 0
    hit_count_flat = 1
    implemented = True
    hit_effects = (
        Repeat(count=lambda ctx: ctx.hit_count,
               effects=(ApplyBuff(buff_type=buffs.BuffType.POISON, value=1,
                                  target=ENEMY),)),
    )


register(PoisonNeedles())


# ---------------- 连击 · 魔攻 ----------------


# 7140270 叠势
class MomentumStack(OpsSkill):
    """2 连击；每成功应对一次，永久增加本技能 2 连击。"""

    skill_id = 7140270
    name = "叠势"
    category = 1
    counter_target = COUNTER_STATUS
    hit_count_flat = 1
    implemented = True

    counter_effects = (SkillGrowth(field=GROWTH_HIT_COUNT, delta=2),)


register(MomentumStack())


# 7170230 灵光
class SpiritLight(OpsSkill):
    """3连击，若敌方本回合更换精灵，本次连击数翻倍。

    "翻倍"作用在**最终连击数**上（buff/特性/成长全部结算之后），故走
    ``adjust_hit_count`` 钩子做乘算，而不是用 forced 覆盖——覆盖会连带丢掉连击
    buff/特性（暴风眼 +100%、特性 +1 等）。换人先于行动结算（step 中 switch
    先行），故敌方本回合主动换人在结算时 EnemySwitchedThisTurn 即刻成立。
    """

    skill_id = 7170230
    name = "灵光"
    category = 1
    hit_count_flat = 2
    implemented = True

    def adjust_hit_count(self, ctx, count):
        if EnemySwitchedThisTurn().test(ctx):
            return count * 2
        return count


register(SpiritLight())
