"""批调度对局：同一进程内同时推进多局，每个 tick 合并前向。"""

from __future__ import annotations

import copy
import math
import random as _random

import torch

from server import make_team
from sim.battle import (
    apply_drive,
    create_team_battle,
    resume_after_leave,
    step,
    switch_in,
    trait_leave_switch,
)

from .arena import (
    apply_choice,
    collate_batch,
    encode_request,
    forward,
    record_opponent_actions,
    select_index,
    valid_logits,
)
from .features import ObservationEncoder, selectable_candidates
from .fast_arena import (
    SPIRITS,
    _action,
    _decision_request,
    _lead_request,
    _team_config,
)
from .network import EVENT_CHUNK_SIZE, AlphaRoco, HistoryState
from .rng import THREAD_RANDOM


def _event_blocks(item):
    return max(1, math.ceil(len(item["events"]) / EVENT_CHUNK_SIZE))


class _Game:
    def __init__(
        self,
        candidate,
        reference,
        encoder,
        team_a,
        team_b,
        seed,
        forced_first,
        resume=None,
    ):
        self.configs = {"A": _team_config(team_a), "B": _team_config(team_b)}
        self.models = {"A": candidate, "B": reference}
        self.state = None if resume is None else copy.deepcopy(resume["state"])
        self.histories = (
            {"A": HistoryState(), "B": HistoryState()}
            if resume is None
            else {
                "A": copy.deepcopy(resume["history_a"]),
                "B": copy.deepcopy(resume["history_b"]),
            }
        )
        self.private_events = {"A": [], "B": []} if resume is None else {}
        self.event_cursor = (
            {"A": 0, "B": 0}
            if resume is None
            else {"A": len(self.state.log), "B": len(self.state.log)}
        )
        self.encoder = encoder
        self.random = (
            _random.Random(seed)
            if resume is not None
            else _random.Random(_random.Random(seed).randrange(2**32))
        )
        self.forced_first = forced_first
        self.forcing = forced_first is not None
        self.coroutine = self._trajectory()
        self.pending = None
        self.winner = None

    def start(self):
        self.pending = self._send(None)

    def advance(self, actions):
        self.pending = self._send(actions)

    def _send(self, actions):
        THREAD_RANDOM.setstate(self.random.getstate())
        pending = self.coroutine.send(actions)
        self.random.setstate(THREAD_RANDOM.getstate())
        return pending

    def _forced(self, side, request):
        if self.forcing and side == "A" and request["phase"] == "action":
            self.forcing = False
            return self.forced_first
        return None

    def _decide(self, state, side, phase):
        request = _decision_request(
            state,
            side,
            phase,
            self.configs[side],
            self.event_cursor,
            self.private_events,
        )
        action = (yield [(side, request, self._forced(side, request))])[side]
        self.private_events[side] = [action]
        return action

    def _trajectory(self):
        if self.state is None:
            pets_a = make_team("A", self.configs["A"]["team"], SPIRITS)
            pets_b = make_team("B", self.configs["B"]["team"], SPIRITS)
            actions = yield [
                (
                    "A",
                    _lead_request("A", self.configs["A"], pets_a, pets_b),
                    None,
                ),
                (
                    "B",
                    _lead_request("B", self.configs["B"], pets_b, pets_a),
                    None,
                ),
            ]
            for side in ("A", "B"):
                self.private_events[side] = [actions[side]]
            state = create_team_battle(
                pets_a,
                pets_b,
                active_a=actions["A"]["lead"],
                active_b=actions["B"]["lead"],
            )
            state.resonance_magic["A"] = self.configs["A"].get("resonance")
            state.resonance_magic["B"] = self.configs["B"].get("resonance")
        else:
            state = self.state

        while state.winner is None:
            replaced = False
            for side in ("A", "B"):
                if state.active[side] >= 0:
                    continue
                action = yield from self._decide(state, side, "replacement")
                index = action["pet_index"]
                state.active[side] = index
                pet = state.teams[side][index]
                state.log.append(f"{side} 换上 {pet.name}")
                switch_in(state, side, pet, state.log, thorn=False, active_switch=False)
                apply_drive(state, side)
                replaced = True
            if replaced:
                continue

            requests = {}
            for side in ("A", "B"):
                requests[side] = _decision_request(
                    state,
                    side,
                    "action",
                    self.configs[side],
                    self.event_cursor,
                    self.private_events,
                )
            pending = [
                (side, requests[side], self._forced(side, requests[side]))
                for side in ("A", "B")
            ]
            actions = yield pending
            for side in ("A", "B"):
                self.private_events[side] = [actions[side]]
            record_opponent_actions(
                self.histories, self.models, self.encoder, requests, actions
            )
            state = step(state, _action(actions["A"]), _action(actions["B"]))

            while state.paused_turn is not None and state.winner is None:
                side = state.paused_turn["leave_side"]
                action = yield from self._decide(state, side, "replacement")
                incoming = state.teams[side][action["pet_index"]]
                state = resume_after_leave(state, side, incoming)

            switched = False
            for side in ("A", "B"):
                if not state.pending_switch[side]:
                    continue
                state.pending_switch[side] = False
                action = yield from self._decide(state, side, "replacement")
                incoming = state.teams[side][action["pet_index"]]
                trait_leave_switch(state, side, incoming, state.log)
                apply_drive(state, side)
                switched = True
            if switched:
                continue
        self.winner = state.winner
        yield None


def _run(instances, encoder, device, sample):
    thread_state = THREAD_RANDOM.getstate()
    for game in instances:
        game.start()
    while pending_games := [game for game in instances if game.pending is not None]:
        entries = [
            (game, side, request, forced)
            for game in pending_games
            for side, request, forced in game.pending
        ]
        items = [encode_request(encoder, request) for _, _, request, _ in entries]
        groups = {}
        for row, (game, side, _, _) in enumerate(entries):
            groups.setdefault(
                (id(game.models[side]), _event_blocks(items[row])), []
            ).append(row)
        choices = [None] * len(entries)
        for rows in groups.values():
            game, side, _, _ = entries[rows[0]]
            model = game.models[side]
            batch, history = collate_batch(
                model,
                [items[row] for row in rows],
                [entries[row][0].histories[entries[row][1]] for row in rows],
                device,
            )
            output, logits = forward(model, batch, history)
            masked = valid_logits(logits, batch)
            for position, row in enumerate(rows):
                game, side, request, forced = entries[row]
                index = (
                    forced
                    if forced is not None
                    else select_index(masked[position], sample)[0]
                )
                choices[row], _ = apply_choice(
                    model,
                    selectable_candidates(request),
                    output,
                    index,
                    game.histories[side],
                    request["phase"],
                    position,
                )
        actions = {}
        for row, (game, side, _, _) in enumerate(entries):
            actions.setdefault(game, {})[side] = choices[row]
        for game, response in actions.items():
            game.advance(response)
    THREAD_RANDOM.setstate(thread_state)
    return [game.winner for game in instances]


def batch_play_games(
    candidate,
    reference: AlphaRoco,
    encoder: ObservationEncoder,
    games,
    device: torch.device,
    sample: bool = False,
) -> list[str]:
    """games 每项为 (team_a, team_b, seed[, forced_first])，返回按序胜者。"""
    return _run(
        [
            _Game(
                candidate,
                reference,
                encoder,
                spec[0],
                spec[1],
                spec[2],
                spec[3] if len(spec) > 3 else None,
            )
            for spec in games
        ],
        encoder,
        device,
        sample,
    )


def batch_continue_games(
    candidate,
    reference: AlphaRoco,
    encoder: ObservationEncoder,
    snapshots,
    device: torch.device,
    sample: bool = False,
) -> list[str]:
    """snapshots 每项为 (snapshot, forced_first, seed)，从中局继续，返回按序胜者。"""
    return _run(
        [
            _Game(
                candidate,
                reference,
                encoder,
                snapshot["team_a"],
                snapshot["team_b"],
                seed,
                forced,
                snapshot,
            )
            for snapshot, forced, seed in snapshots
        ],
        encoder,
        device,
        sample,
    )
