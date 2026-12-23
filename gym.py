"""Evaluate a TempoBot variant against the opponent gauntlet, split by seat."""
from __future__ import annotations
import sys, time
sys.path.insert(0, ".")
from dev_arena import SafeGame
from opp_family import make_family
from dump_bot import DumpBot
from aggressive_bot import AggressiveBot
from classic_bot import ClassicBot
from random_bot import RandomBot


def gauntlet():
    return [DumpBot(), AggressiveBot(), ClassicBot(), RandomBot(3)] + make_family(7)


def evaluate(make_bot, games=60, seed=5000, verbose=True, opponents=None):
    """Return overall win rate; prints per-opponent results (first-seat / second-seat)."""
    opponents = opponents or gauntlet()
    total_w = total_n = 0
    rows = []
    t0 = time.time()
    for oi, opp in enumerate(opponents):
        w_first = w_second = draws = 0
        for i in range(games):
            bot = make_bot()
            g = SafeGame(bot, opp, seed=seed + oi * 100000 + i)
            r = g.play_game(); w_first += (r == 0); draws += (r is None)
            bot = make_bot()
            g = SafeGame(opp, bot, seed=seed + oi * 100000 + i + 50000)
            r = g.play_game(); w_second += (r == 1); draws += (r is None)
        n = games * 2
        total_w += w_first + w_second + 0.5 * draws; total_n += n
        rows.append((opp.get_name(), w_first / games, w_second / games, (w_first + w_second + 0.5 * draws) / n))
    if verbose:
        print(f"{'opponent':<20} {'as 1st':>7} {'as 2nd':>7} {'total':>7}")
        for name, a, b, t in rows:
            print(f"{name:<20} {100*a:6.0f}% {100*b:6.0f}% {100*t:6.1f}%")
        print(f"OVERALL {100*total_w/total_n:.1f}%   (min opponent: {100*min(r[3] for r in rows):.1f}%)  [{time.time()-t0:.0f}s]")
    return total_w / total_n, min(r[3] for r in rows)


if __name__ == "__main__":
    from tempo_bot import TempoBot
    evaluate(lambda: TempoBot(), games=int(sys.argv[1]) if len(sys.argv) > 1 else 60)
