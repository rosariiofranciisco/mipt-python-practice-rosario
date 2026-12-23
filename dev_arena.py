"""Local arena for evaluating Durak bots.

The stock engine can loop forever when both hands become empty at the same
time, so this arena wraps ``DurakGame`` with a round cap and reports such
games as draws.

Usage::

    python dev_arena.py smart_durak_bot.py random_bot.py aggressive_bot.py --games 200
"""

from __future__ import annotations

import argparse
import itertools
import sys
import time
from pathlib import Path

from durak_bot.bot import DurakBot
from durak_bot.game import DurakGame
from durak_bot.runner import load_bot_from_file

MAX_ROUNDS = 400


class SafeGame(DurakGame):
    """DurakGame that gives up (draw) after ``MAX_ROUNDS`` rounds."""

    def play_game(self) -> int | None:
        self._setup()
        while self._round_num < MAX_ROUNDS:
            result = self._play_round()
            if result is not None:
                return result
        return None


def duel(bot_a: DurakBot, bot_b: DurakBot, games: int, seed: int = 1000) -> tuple[int, int, int]:
    """Play ``2 * games`` games (both seat orders). Returns (a_wins, b_wins, draws)."""
    a_wins = b_wins = draws = 0
    for i in range(games):
        for first_is_a in (True, False):
            first, second = (bot_a, bot_b) if first_is_a else (bot_b, bot_a)
            winner = SafeGame(first, second, seed=seed + i * 2 + (0 if first_is_a else 1)).play_game()
            if winner is None:
                draws += 1
            elif (winner == 0) == first_is_a:
                a_wins += 1
            else:
                b_wins += 1
    return a_wins, b_wins, draws


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("bots", nargs="+")
    parser.add_argument("--games", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1000)
    args = parser.parse_args()

    sys.path.insert(0, ".")
    bots: list[tuple[str, DurakBot]] = []
    for path in args.bots:
        bot = load_bot_from_file(Path(path))
        bots.append((bot.get_name(), bot))

    score: dict[str, float] = {name: 0.0 for name, _ in bots}
    played: dict[str, int] = {name: 0 for name, _ in bots}
    t0 = time.time()
    for (na, ba), (nb, bb) in itertools.combinations(bots, 2):
        aw, bw, d = duel(ba, bb, args.games, args.seed)
        total = aw + bw + d
        print(f"{na:<22} vs {nb:<22}  {aw:>4} - {bw:<4} (draws {d})   {100 * aw / total:5.1f}% / {100 * bw / total:5.1f}%")
        score[na] += aw + 0.5 * d
        score[nb] += bw + 0.5 * d
        played[na] += total
        played[nb] += total
    print("\nOverall win rate:")
    for name, s in sorted(score.items(), key=lambda kv: -kv[1] / played[kv[0]]):
        print(f"  {name:<22} {100 * s / played[name]:5.1f}%")
    print(f"({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
