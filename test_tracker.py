"""Validate CardTracker against the engine's true hidden state (test-only peeking)."""
import sys
sys.path.insert(0, ".")
from collections import Counter
from durak_bot.bot import *
from dev_arena import SafeGame
from tempo_bot import TempoBot, ALL_CARDS
from random_bot import RandomBot
from aggressive_bot import AggressiveBot
from classic_bot import ClassicBot
from dump_bot import DumpBot

stats = Counter()

class Checked(TempoBot):
    game = None; me = 0
    def make_move(self, state):
        self._tracker.observe(state)           # same first step as TempoBot.make_move
        g, me = Checked.game, Checked.me
        opp_hand = set(g._hands[1 - me])
        tr = self._tracker
        pool = tr.unknown_pool(state)
        # 1) every card we believe is certainly in the opponent's hand really is
        stats["checks"] += 1
        if not tr.opp_known <= opp_hand:
            stats["opp_known_wrong"] += 1
        # 2) cards we believe dead are really not in any hand / deck
        alive = set(g._hands[0]) | set(g._hands[1]) | set(g._deck)
        if tr.dead & alive:
            stats["dead_but_alive"] += 1
        # 3) the opponent's real hand minus known must lie inside the pool
        if not (opp_hand - tr.opp_known) <= set(pool):
            stats["opp_hand_outside_pool"] += 1
        # 4) conservation identity
        expect = (state.opponent_card_count - len(tr.opp_known)) + state.deck_size + tr.hidden_discards
        if len(pool) != expect:
            stats["identity_broken"] += 1
        stats["known_cards_total"] += len(tr.opp_known)
        # let the real bot continue (observe is idempotent for same round)
        move = self._attack(state) if state.is_attacking else self._defend(state)
        self._tracker.record(state, move)
        return move

def run(opp_factory, n=150):
    for i in range(n):
        for me_first in (True, False):
            bot = Checked(seed=i)
            Checked.me = 0 if me_first else 1
            opp = opp_factory()
            first, second = (bot, opp) if me_first else (opp, bot)
            g = SafeGame(first, second, seed=500 + i * 2 + me_first)
            Checked.game = g
            g.play_game()

for name, fac in [("Random", lambda: RandomBot(1)), ("Aggressive", AggressiveBot), ("Classic", ClassicBot), ("Dump", DumpBot), ("Tempo", lambda: TempoBot(seed=99))]:
    stats.clear()
    run(fac)
    print(f"vs {name:<10}", dict(stats))
