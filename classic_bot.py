"""Baseline: a typical 'sensible student' heuristic bot (for local testing only)."""
from __future__ import annotations
from collections import defaultdict
from durak_bot.bot import AttackMove, Card, DefendMove, DurakBot, GameState, Move, PassMove, TakeMove


class ClassicBot(DurakBot):
    def get_name(self) -> str:
        return "ClassicBot"

    def make_move(self, state: GameState) -> Move:
        return self._attack(state) if state.is_attacking else self._defend(state)

    def _attack(self, s: GameState) -> Move:
        hand = sorted(s.hand)
        if not hand:
            return PassMove()
        non_trump = [c for c in hand if c.suit != s.trump_suit]
        if s.table:
            ranks = {a.rank for a, _ in s.table}
            room = 6 - len(s.table)
            cands = [c for c in non_trump if c.rank in ranks][:room]
            return AttackMove(tuple(cands)) if cands else PassMove()
        if not non_trump:
            return AttackMove((hand[0],))
        groups: dict[str, list[Card]] = defaultdict(list)
        for c in non_trump:
            groups[c.rank].append(c)
        lowest = min(groups, key=lambda r: min(groups[r]))
        return AttackMove(tuple(groups[lowest]))

    def _defend(self, s: GameState) -> Move:
        und = s.undefended_cards
        if not und:
            return TakeMove()
        remaining = list(s.hand)
        beats: list[tuple[Card, Card]] = []
        used_trump = False
        for a in sorted(und):
            cands = [c for c in remaining if c.beats(a, s.trump_suit)]
            if not cands:
                return TakeMove()
            cands.sort(key=lambda c: (c.suit == s.trump_suit, c))
            pick = cands[0]
            if pick.suit == s.trump_suit and a.suit != s.trump_suit:
                used_trump = True
            beats.append((a, pick))
            remaining.remove(pick)
        if used_trump and s.deck_size > 6 and len(und) <= 2 and all(a.rank in ("6", "7", "8", "9", "10") for a in und):
            return TakeMove()
        return DefendMove(tuple(beats))
