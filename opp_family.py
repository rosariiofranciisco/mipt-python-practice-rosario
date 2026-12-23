"""A diverse family of plausible opponent bots, to avoid over-fitting to four examples."""
from __future__ import annotations
import random
from collections import defaultdict
from dataclasses import dataclass
from durak_bot.bot import AttackMove, Card, DefendMove, DurakBot, GameState, Move, PassMove, TakeMove


@dataclass(frozen=True)
class Cfg:
    name: str
    open_mode: str      # 'single_rank' | 'lowest_k' | 'all_junk' | 'random_k'
    k: int              # for lowest_k / random_k
    add_mode: str       # 'all' | 'one' | 'none'
    defend_mode: str    # 'cheapest' | 'take_if_trump' | 'random' | 'trump_hoarder'
    use_trumps_attack: bool


class FamilyBot(DurakBot):
    def __init__(self, cfg: Cfg, seed: int = 0) -> None:
        self.cfg = cfg
        self.rng = random.Random(seed)

    def get_name(self) -> str:
        return self.cfg.name

    def make_move(self, s: GameState) -> Move:
        return self._attack(s) if s.is_attacking else self._defend(s)

    def _pool(self, s):
        hand = sorted(s.hand)
        if self.cfg.use_trumps_attack:
            return hand
        nt = [c for c in hand if c.suit != s.trump_suit]
        return nt or hand

    def _attack(self, s: GameState) -> Move:
        hand = sorted(s.hand)
        if not hand:
            return PassMove()
        c = self.cfg
        if s.table:
            if c.add_mode == "none":
                return PassMove()
            ranks = {a.rank for a, _ in s.table}
            room = 6 - len(s.table)
            m = [x for x in self._pool(s) if x.rank in ranks][:room]
            if c.add_mode == "one":
                m = m[:1]
            return AttackMove(tuple(m)) if m else PassMove()
        pool = self._pool(s)
        if c.open_mode == "single_rank":
            groups = defaultdict(list)
            for x in pool:
                groups[x.rank].append(x)
            r = min(groups, key=lambda r: min(groups[r]))
            return AttackMove(tuple(groups[r]))
        if c.open_mode == "lowest_k":
            return AttackMove(tuple(pool[: c.k]))
        if c.open_mode == "all_junk":
            return AttackMove(tuple(pool[:6]))
        k = self.rng.randint(1, min(c.k, len(pool)))
        return AttackMove(tuple(self.rng.sample(pool, k)))

    def _defend(self, s: GameState) -> Move:
        und = s.undefended_cards
        if not und:
            return TakeMove()
        c = self.cfg
        rem = list(s.hand)
        beats: list[tuple[Card, Card]] = []
        trump_used = 0
        for a in sorted(und, reverse=True):
            cands = [x for x in rem if x.beats(a, s.trump_suit)]
            if not cands:
                return TakeMove()
            if c.defend_mode == "random":
                pick = self.rng.choice(cands)
            else:
                cands.sort(key=lambda x: (x.suit == s.trump_suit, x))
                pick = cands[0]
            if pick.suit == s.trump_suit and a.suit != s.trump_suit:
                trump_used += 1
            beats.append((a, pick)); rem.remove(pick)
        if c.defend_mode == "take_if_trump" and trump_used and s.deck_size > 4 and len(und) <= 3:
            return TakeMove()
        if c.defend_mode == "trump_hoarder" and trump_used and len(und) <= 4:
            return TakeMove()
        return DefendMove(tuple(beats))


FAMILY = [
    Cfg("single/all/cheap", "single_rank", 0, "all", "cheapest", False),
    Cfg("single/one/take", "single_rank", 0, "one", "take_if_trump", False),
    Cfg("low2/all/cheap", "lowest_k", 2, "all", "cheapest", False),
    Cfg("low3/all/cheap", "lowest_k", 3, "all", "cheapest", False),
    Cfg("low3/none/take", "lowest_k", 3, "none", "take_if_trump", False),
    Cfg("low4/all/cheap", "lowest_k", 4, "all", "cheapest", False),
    Cfg("low4/all/trump", "lowest_k", 4, "all", "cheapest", True),
    Cfg("dump6/all/cheap", "all_junk", 6, "all", "cheapest", False),
    Cfg("dump6/one/take", "all_junk", 6, "one", "trump_hoarder", False),
    Cfg("dump6/none/rand", "all_junk", 6, "none", "random", True),
    Cfg("rand3/all/cheap", "random_k", 3, "all", "cheapest", True),
    Cfg("rand6/all/rand", "random_k", 6, "all", "random", True),
]


def make_family(seed: int = 0) -> list[DurakBot]:
    return [FamilyBot(c, seed + i) for i, c in enumerate(FAMILY)]
