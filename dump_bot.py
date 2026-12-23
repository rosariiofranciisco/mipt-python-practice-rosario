"""Baseline: exploits the 'unlimited first attack' rule by dumping all junk cards."""
from __future__ import annotations
from durak_bot.bot import AttackMove, Card, DefendMove, DurakBot, GameState, Move, PassMove, TakeMove


class DumpBot(DurakBot):
    def get_name(self) -> str:
        return "DumpBot"

    def make_move(self, s: GameState) -> Move:
        hand = sorted(s.hand)
        if s.is_attacking:
            if not hand:
                return PassMove()
            if s.table:
                ranks = {a.rank for a, _ in s.table}
                room = 6 - len(s.table)
                c = [x for x in hand if x.rank in ranks][:room]
                return AttackMove(tuple(c)) if c else PassMove()
            junk = [c for c in hand if c.suit != s.trump_suit]
            return AttackMove(tuple((junk or hand)[:6]))
        und = s.undefended_cards
        if not und:
            return TakeMove()
        rem = list(hand)
        beats: list[tuple[Card, Card]] = []
        for a in sorted(und):
            cands = sorted((c for c in rem if c.beats(a, s.trump_suit)), key=lambda c: (c.suit == s.trump_suit, c))
            if not cands:
                return TakeMove()
            beats.append((a, cands[0])); rem.remove(cands[0])
        return DefendMove(tuple(beats))
