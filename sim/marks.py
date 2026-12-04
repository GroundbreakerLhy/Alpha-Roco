"""印记系统：每方各有一个正面/负面印记槽。

离场后保留、由下一只继承；同类叠层，异类替换。
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from . import buffs, events
from .data_loader import load_typechart
from .typechart import type_multiplier

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MARKS_PATH = ROOT / "data" / "marks.json"

POSITIVE = "positive"
NEGATIVE = "negative"


def load_marks():
    with open(MARKS_PATH, encoding="utf-8") as f:
        return json.load(f)["marks"]


def mark_side(mark_id: int) -> str:
    for mark in load_marks():
        if mark["id"] == mark_id:
            return mark["side"]
    return POSITIVE


def source_of(state, pet, trait_id: int | None = None) -> dict:
    """印记来源：施加者阵营、队伍下标与施加特性（技能施加为 None）。"""
    return {
        "side": pet.side,
        "index": next(
            index for index, item in enumerate(state.teams[pet.side]) if item is pet
        ),
        "trait": trait_id,
    }


def add_mark(state, side: str, mark_id: int, amount: int = 1, source=None) -> None:
    if amount <= 0:
        return
    side_name = mark_side(mark_id)
    current = state.marks[side][side_name]
    before = current["stacks"] if current is not None and current["id"] == mark_id else 0
    if current is not None and current["id"] == mark_id:
        current["stacks"] = min(99, current["stacks"] + amount)
        gained = current["stacks"] - before
    else:
        state.marks[side][side_name] = {
            "id": mark_id,
            "stacks": min(99, amount),
            "source": source,
        }
        gained = min(99, amount)
    events.emit(
        state,
        "mark",
        action="add",
        source=events.team_entity(side),
        target=events.team_entity(side),
        attribute=mark_id,
        stacks=gained,
    )


def remove_mark(state, side: str, mark_id: int) -> None:
    for side_name in (POSITIVE, NEGATIVE):
        current = state.marks[side][side_name]
        if current is not None and current["id"] == mark_id:
            events.emit(
                state,
                "mark",
                action="remove",
                source=events.team_entity(side),
                target=events.team_entity(side),
                attribute=mark_id,
                stacks=current["stacks"],
            )
            state.marks[side][side_name] = None


def consume_mark_stacks(state, side: str, mark_id: int, amount: int) -> None:
    """消耗部分层数；耗尽则移除印记。"""
    if amount <= 0:
        return
    side_name = mark_side(mark_id)
    current = state.marks[side][side_name]
    if current is None or current["id"] != mark_id:
        return
    consumed = min(amount, current["stacks"])
    events.emit(
        state,
        "mark",
        action="consume",
        source=events.team_entity(side),
        target=events.team_entity(side),
        attribute=mark_id,
        stacks=consumed,
    )
    if amount >= current["stacks"]:
        state.marks[side][side_name] = None
        return
    current["stacks"] -= amount


def clear_side(state, side: str, side_name: str) -> None:
    current = state.marks[side][side_name]
    if current is not None:
        events.emit(
            state,
            "mark",
            action="clear",
            source=events.team_entity(side),
            target=events.team_entity(side),
            attribute=current["id"],
            stacks=current["stacks"],
        )
    state.marks[side][side_name] = None


def get_marks(state, side: str) -> dict:
    result = {}
    for side_name, value in state.marks[side].items():
        result[side_name] = dict(value) if value is not None else None
    return result


def get_mark(state, side: str, side_name: str):
    current = state.marks[side].get(side_name)
    if current is None:
        return None
    return dict(current)


def get_stacks(state, side: str, mark_id: int) -> int:
    side_name = mark_side(mark_id)
    current = state.marks[side][side_name]
    if current is not None and current["id"] == mark_id:
        return current["stacks"]
    return 0


# 印记 8：获得增益时额外获得印记层数
def amplify_buff_gain(state, side: str, buff_type: str, value: int) -> int:
    if value == 0 or not buffs.is_buff(buff_type, value):
        return value
    positive = state.marks[side]["positive"]
    if positive is not None and positive["id"] == 8:
        stacks = positive["stacks"]
        return value - stacks if value < 0 else value + stacks
    return value


# 回合结束：光合印记(10)、中毒印记(4)
def on_round_end(state) -> None:
    typechart = load_typechart()
    order = list(getattr(state, "round_end_order", ["A", "B"]))
    for side in order:
        active_idx = state.active[side]
        if active_idx < 0:
            continue
        pet = state.teams[side][active_idx]
        if pet.hp <= 0:
            continue

        positive = state.marks[side]["positive"]
        if positive is not None and positive["id"] == 10:
            gain = positive["stacks"]
            before = pet.energy
            pet.energy = min(10, pet.energy + gain)
            gained = pet.energy - before
            events.emit(
                state,
                "energy",
                action="gain",
                effect="mark",
                source=events.mark_entity(side),
                target=events.pet_entity(state, pet),
                attribute=10,
                value=gained,
                line=f"{side} {pet.name} 光合印记回复 {gain} 能量",
            )

        negative = state.marks[side]["negative"]
        if negative is None:
            continue
        if negative["id"] == 4:
            mult = type_multiplier(9, pet.attributes, typechart)
            damage = int(pet.max_hp * 0.03 * negative["stacks"] * mult)
            if damage > 0:
                lost = min(damage, pet.hp)
                pet.hp = max(0, pet.hp - damage)
                events.emit(
                    state,
                    "damage",
                    action="damage",
                    effect="dot",
                    source=events.mark_entity(side),
                    target=events.pet_entity(state, pet),
                    attribute=4,
                    value=lost,
                    line=f"{side} {pet.name} 受到中毒印记 {damage} 伤害",
                )
