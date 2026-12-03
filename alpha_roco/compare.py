from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from .arena import (
    EVALUATION,
    SEARCH,
    _play_game,
    evaluation_team_pairs,
    load_model,
)
from .features import ObservationEncoder


def main() -> None:
    parser = argparse.ArgumentParser(description="逐局记录候选模型与参考模型的对战日志")
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--games", type=int, default=12)
    parser.add_argument("--split", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    device = torch.device(args.device)
    encoder = ObservationEncoder()
    candidate = load_model(args.candidate, encoder, device)
    reference = load_model(args.reference, encoder, device)
    team_pairs = evaluation_team_pairs(args.games)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "summary.jsonl").open("a", encoding="utf-8") as summary:
        for index in range(args.games):
            swapped = args.split and index % 2 == 1
            first, second = (
                (reference, candidate) if swapped else (candidate, reference)
            )
            outcome = _play_game(
                first,
                second,
                encoder,
                game_index=index,
                seed=EVALUATION.seed,
                device=device,
                sample=False,
                timeout=EVALUATION.timeout,
                search=False,
                search_top_k=SEARCH.top_k,
                search_risk=SEARCH.risk,
                team_pairs=team_pairs,
                log_dir=args.output / f"game{index:02d}",
            )
            summary.write(
                json.dumps(
                    {
                        "game": index,
                        "candidate_side": "B" if swapped else "A",
                        "winner": {"win": "A", "loss": "B"}.get(outcome, "both_lose"),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )


if __name__ == "__main__":
    main()
