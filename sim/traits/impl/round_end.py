"""回合结束类特性（on_round_end / on_dot_damage / on_defense）。"""

from __future__ import annotations

from ... import buffs as B
from ... import marks as M
from ... import skill_utils
from ... import traits as T
from ...enums import Element as E
from ..base import TraitHandler
from ..registry import register

LIGHT = E.LIGHT


class CinderGrass(TraitHandler):
    trait_id = 200203
    name = "煤渣草"
    desc = "在场时，所有灼烧的衰减变为增长。"
    implemented = True

    def modify_burn_growth(self, ctx):
        return ctx.is_active()


class TwoWayLightSpeed(TraitHandler):
    trait_id = 200095
    name = "双向光速"
    desc = "在场时，双方回合结束时的效果会额外触发1次。"
    implemented = True

    def modify_round_end_repeats(self, ctx):
        if not ctx.is_active():
            return 0
        return 1


class Fallen(TraitHandler):
    trait_id = 200241
    name = "陨落"
    desc = "在场时，双方回合结束时的效果不会触发。"
    implemented = True

    def modify_round_end_repeats(self, ctx):
        if not ctx.is_active():
            return 0
        return -1


class NourishReabsorb(TraitHandler):
    trait_id = 200080
    name = "养分重吸收"
    desc = "回合结束时，回复3能量。"
    implemented = True

    def on_round_end(self, ctx):
        if not ctx.is_active():
            return
        T.grant_energy(ctx.state, ctx.actor, 3)


class Growth(TraitHandler):
    trait_id = 200087
    name = "生长"
    desc = "回合结束时，回复12%生命。"
    implemented = True

    def on_round_end(self, ctx):
        if not ctx.is_active():
            return
        heal = int(ctx.actor.max_hp * 0.12)
        ctx.actor.hp = min(ctx.actor.max_hp, ctx.actor.hp + heal)


class Encore(TraitHandler):
    trait_id = 200290
    name = "安可"
    desc = "使用光系技能后，回合结束时自己返场。"
    implemented = True

    def on_skill_end(self, ctx):
        if ctx.subject is not ctx.actor or ctx.skill is None:
            return
        if ctx.skill.element != LIGHT:
            return
        ctx.set_state("used_light", True)

    def on_round_end(self, ctx):
        if not ctx.is_active():
            return
        if not ctx.state_of("used_light", False):
            return
        # 清除触发标记后立即完成返场，入场事件也在本侧特性阶段内结算。
        ctx.set_state("used_light", False)
        from ...battle import reenter
        reenter(ctx.state, ctx.actor.side, ctx.state.log)


class AccretionDisk(TraitHandler):
    trait_id = 200189
    name = "吸积盘"
    desc = "回合结束时，敌方获得2层星陨印记。"
    implemented = True

    def on_round_end(self, ctx):
        if not ctx.is_active():
            return
        enemy = ctx.opponent()
        if enemy is None:
            return
        from ... import marks

        marks.add_mark(
            ctx.state,
            enemy.side,
            7,
            2,
            source=marks.source_of(ctx.state, ctx.actor, ctx.actor.trait_id),
        )


class HardyKing(TraitHandler):
    trait_id = 200240
    name = "耐活王"
    desc = "敌方受到中毒效果伤害时，自己回复等量生命。"
    implemented = True

    def on_dot_damage(self, ctx):
        # 敌方（subject=受毒击的精灵）受到中毒伤害；自己/己方不触发
        if ctx.subject is None or ctx.subject.side == ctx.actor.side:
            return
        if ctx.extra.get("dot_type") != "poison":
            return
        if ctx.damage <= 0:
            return
        if not ctx.is_active():
            return
        ctx.actor.hp = min(ctx.actor.max_hp, ctx.actor.hp + ctx.damage)


class Etching(TraitHandler):
    trait_id = 200187
    name = "蚀刻"
    desc = "回合结束时，敌方每2层中毒转化为1层中毒印记。"
    implemented = True

    def on_round_end(self, ctx):
        if not ctx.is_active():
            return
        enemy = ctx.opponent()
        if enemy is None:
            return
        poison = B.get_buff_value(enemy, B.BuffType.POISON)
        n = poison // 2
        if n <= 0:
            return
        # 转化 = 消耗中毒 buff（-2n 层）并生成中毒印记（+n 层，negative 槽 id=4）
        B.add_buff(enemy, B.BuffType.POISON, -n * 2)
        M.add_mark(
            ctx.state,
            enemy.side,
            4,
            n,
            source=M.source_of(ctx.state, ctx.actor, ctx.actor.trait_id),
        )


# 聚能按"0 能耗 / 状态类型 / 属性18"参与比较（属性18 不与任何常规系别相同，
# 只有双方都聚能时系别才算相同）。
_CHARGE_SNAPSHOT = (18, 3, 0)


def _skill_snapshot(state, pet, action):
    """本回合行动技能的(属性, 类型, 实际能耗)；物攻与魔攻同属攻击类型。"""
    if action is None:
        return None
    if action.kind == "charge":
        return _CHARGE_SNAPSHOT
    if action.kind != "skill" or action.skill_index is None:
        return None
    if not (0 <= action.skill_index < len(pet.skills)):
        return None
    skill = pet.skills[action.skill_index]
    return (
        skill.element,
        0 if skill.category in (0, 1) else skill.category,
        skill_utils.true_energy_cost(
            state, pet, skill, skill_index=action.skill_index
        ),
    )


class Sync(TraitHandler):
    trait_id = 200275
    name = "合拍"
    desc = "本回合与敌方使用的技能在系别/类型/能耗上每有1项相同，回合结束时获得物攻和物防永久+10%。"
    implemented = True

    def on_turn_start(self, ctx):
        # 快照双方本回合技能的(属性, 类别, 实际能耗)；换人为 None
        if not ctx.is_active():
            return
        my_action = ctx.action_a if ctx.actor.side == "A" else ctx.action_b
        enemy_action = ctx.action_b if ctx.actor.side == "A" else ctx.action_a
        foe = ctx.opponent()
        ctx.set_state("own_skill", _skill_snapshot(ctx.state, ctx.actor, my_action))
        ctx.set_state(
            "enemy_skill",
            _skill_snapshot(ctx.state, foe, enemy_action) if foe is not None else None,
        )

    def on_round_end(self, ctx):
        own = ctx.state_of("own_skill")
        foe = ctx.state_of("enemy_skill")
        ctx.set_state("own_skill", None)
        ctx.set_state("enemy_skill", None)
        if not ctx.is_active() or own is None or foe is None:
            return
        same = (
            (1 if own[0] == foe[0] else 0)
            + (1 if own[1] == foe[1] else 0)
            + (1 if own[2] == foe[2] else 0)
        )
        if same <= 0:
            return
        # 每项相同：物攻与物防永久各 +10%（1 层）
        B.grant_buff(ctx.actor, B.BuffType.ATK, same, B.DurationKind.PERMANENT,
                     source_kind="trait", state=ctx.state)
        B.grant_buff(ctx.actor, B.BuffType.DEF, same, B.DurationKind.PERMANENT,
                     source_kind="trait", state=ctx.state)
        ctx.add_state("stacks", same)

    def display(self, state, pet):
        n = pet.trait_state.get("stacks", 0)
        if n <= 0:
            return None
        return [{"name": "物攻物防", "layers": n, "per": "10%", "gain": True}]


class Mobius(TraitHandler):
    trait_id = 200297
    name = "莫比乌斯"
    desc = "回合结束时，若自己的能量为0，则回复10能量。"
    implemented = True

    def on_round_end(self, ctx):
        if not ctx.is_active():
            return
        if ctx.actor.energy != 0:
            return
        T.grant_energy(ctx.state, ctx.actor, 10)


class NutrientInnerCycle(TraitHandler):
    trait_id = 280013
    name = "养分内循环"
    desc = "回合结束时，回复6能量。"
    implemented = True

    def on_round_end(self, ctx):
        if not ctx.is_active():
            return
        T.grant_energy(ctx.state, ctx.actor, 6)


def register_round_end() -> None:
    register(CinderGrass())
    register(TwoWayLightSpeed())
    register(Fallen())
    register(NourishReabsorb())
    register(Growth())
    register(Encore())
    register(AccretionDisk())
    register(HardyKing())
    register(Etching())
    register(Sync())
    register(Mobius())
    register(NutrientInnerCycle())


register_round_end()
