"""TempoBot: a card-counting Durak bot built around *initiative*.

Why initiative?  In this engine the attacker may open with up to six cards of
any ranks, and the defender must beat **all** of them or take the whole table.
Whoever keeps forcing takes keeps the initiative, drains the deck, and - once
the deck is empty - wins by dumping a hand of at most six cards in one attack.

The bot therefore:

* tracks every card it has seen (``CardTracker``) so the opponent's hidden hand
  can be *sampled* instead of guessed;
* estimates, for each candidate attack, the probability that the opponent can
  cover it (``_cover_probability``) and picks the attack with the best
  trade-off between forcing a take and keeping valuable cards;
* defends with the cheapest full cover, saving trumps whenever possible.

The file is intentionally self-contained: the tournament runner loads exactly
one ``DurakBot`` subclass per file.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from durak_bot.bot import (
    RANK_VALUES,
    RANKS,
    SUITS,
    AttackMove,
    Card,
    DefendMove,
    DurakBot,
    GameState,
    Move,
    PassMove,
    TakeMove,
)

ALL_CARDS: tuple[Card, ...] = tuple(Card(r, s) for r in RANKS for s in SUITS)
MAX_TABLE = 6
HAND_SIZE = 6

Pair = tuple[Card, Card | None]


# --------------------------------------------------------------------------- #
#  Card helpers                                                               #
# --------------------------------------------------------------------------- #


def keep_value(card: Card, trump: str) -> float:
    """How much we want to *keep* a card (high = valuable, low = junk)."""
    rank = RANK_VALUES[card.rank]
    if card.suit == trump:
        return 8.0 + 2.0 * rank
    return 1.0 + 0.5 * rank


def can_cover(attacks: list[Card], hand: list[Card], trump: str) -> bool:
    """Fast feasibility test: can ``hand`` beat every card in ``attacks``?

    Greedy and exact: trump attacks are matched with the smallest higher
    trump; every other suit is matched hardest-first with the smallest higher
    card of its own suit, and whatever is left needs one spare trump each.
    """
    trumps = sorted(c for c in hand if c.suit == trump)
    for atk in sorted((a for a in attacks if a.suit == trump), reverse=True):
        for i, t in enumerate(trumps):
            if t > atk:
                del trumps[i]
                break
        else:
            return False

    leftovers = 0
    for suit in SUITS:
        if suit == trump:
            continue
        suit_attacks = sorted((a for a in attacks if a.suit == suit), reverse=True)
        if not suit_attacks:
            continue
        covers = sorted(c for c in hand if c.suit == suit)
        for atk in suit_attacks:
            for i, c in enumerate(covers):
                if c > atk:
                    del covers[i]
                    break
            else:
                leftovers += 1
    return leftovers <= len(trumps)


def cheapest_cover(
    attacks: list[Card], hand: list[Card], trump: str
) -> list[tuple[Card, Card]] | None:
    """Return the full cover that spends the least ``keep_value``, or ``None``."""
    ordered = sorted(attacks, key=lambda a: -keep_value(a, trump))
    options: list[list[Card]] = []
    for atk in ordered:
        opts = sorted(
            (c for c in hand if c.beats(atk, trump)), key=lambda c: keep_value(c, trump)
        )
        if not opts:
            return None
        options.append(opts)

    best_cost = float("inf")
    best: list[tuple[Card, Card]] | None = None

    def search(idx: int, used: set[Card], cost: float, chosen: list[tuple[Card, Card]]) -> None:
        nonlocal best_cost, best
        if cost >= best_cost:
            return
        if idx == len(ordered):
            best_cost, best = cost, list(chosen)
            return
        for card in options[idx]:
            if card in used:
                continue
            used.add(card)
            chosen.append((ordered[idx], card))
            search(idx + 1, used, cost + keep_value(card, trump), chosen)
            chosen.pop()
            used.discard(card)

    search(0, set(), 0.0, [])
    return best


# --------------------------------------------------------------------------- #
#  Card counting                                                              #
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class _Turn:
    """What we saw and did on our previous decision."""

    round_number: int
    was_attacking: bool
    table: tuple[Pair, ...]
    move: Move


class CardTracker:
    """Reconstructs the opponent's hand from the states the engine shows us.

    The engine never calls ``on_opponent_move``, and a round can end without
    us seeing the opponent's last covers, so everything is inferred from the
    ``GameState`` snapshots plus our own moves.

    Attributes:
        dead: Cards we saw leave the game (discarded).
        opp_known: Cards the opponent is certainly holding (they took them).
        hidden_discards: Number of discarded cards whose identity we missed.
    """

    def __init__(self) -> None:
        self.trump = ""
        self.dead: set[Card] = set()
        self.opp_known: set[Card] = set()
        self.hidden_discards = 0
        self._last: _Turn | None = None

    def reset(self, trump: str) -> None:
        """Forget everything (new game with the given trump suit)."""
        self.trump = trump
        self.dead = set()
        self.opp_known = set()
        self.hidden_discards = 0
        self._last = None

    # -- updates ------------------------------------------------------------ #

    def observe(self, state: GameState) -> None:
        """Update knowledge from a fresh state, before we choose a move."""
        table_cards = {c for pair in state.table for c in pair if c is not None}
        self.opp_known -= table_cards  # visible on the table => left their hand
        last = self._last
        if last is not None and state.round_number != last.round_number:
            self._close_round(state, last)
            self._last = None

    def record(self, state: GameState, move: Move) -> None:
        """Remember our move so the round can be reconstructed later."""
        self._last = _Turn(state.round_number, state.is_attacking, state.table, move)

    def _close_round(self, state: GameState, last: _Turn) -> None:
        cards = {c for pair in last.table for c in pair if c is not None}
        if last.was_attacking:
            mine = last.move.cards if isinstance(last.move, AttackMove) else ()
            cards |= set(mine)
            if state.is_attacking:
                # We attack again => the opponent took the entire table.
                self.opp_known |= cards
            else:
                # Opponent covered our last cards; we never saw those covers.
                self.dead |= cards
                if mine:
                    self.hidden_discards += len(mine)
                    self.opp_known = self._without_possible_covers(mine)
        elif isinstance(last.move, DefendMove):
            cards |= {d for _, d in last.move.beats}
            self.dead |= cards
        # TakeMove: those cards are in our own hand now; nothing to record.

    def _without_possible_covers(self, attacks: tuple[Card, ...]) -> set[Card]:
        """``opp_known`` minus cards that might have been spent covering ``attacks``.

        We did not see those covers, so any known card able to beat one of our
        attack cards becomes "uncertain" and returns to the unknown pool.
        """
        return {
            card
            for card in self.opp_known
            if not any(card.beats(a, self.trump) for a in attacks)
        }

    # -- queries ------------------------------------------------------------ #

    def unknown_pool(self, state: GameState) -> list[Card]:
        """Cards that may be in the opponent's hidden hand, the deck, or discards."""
        visible = set(state.hand) | self.dead | self.opp_known
        visible |= {c for pair in state.table for c in pair if c is not None}
        return [c for c in ALL_CARDS if c not in visible]

    def sample_opponent_hands(self, state: GameState, rng: random.Random, n: int) -> list[list[Card]]:
        """Draw ``n`` plausible opponent hands consistent with what we know."""
        pool = self.unknown_pool(state)
        hidden_count = max(0, min(len(pool), state.opponent_card_count - len(self.opp_known)))
        known = list(self.opp_known)
        return [known + rng.sample(pool, hidden_count) for _ in range(n)]


# --------------------------------------------------------------------------- #
#  The bot                                                                    #
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Params:
    """Tunable knobs of the strategy (defaults found by self-play search).

    Attributes:
        samples: Opponent hands sampled per decision.
        initiative_value: Score for keeping the initiative (opponent must take).
        per_card_gain: Extra score per card the opponent is forced to take.
        cover_loss: Penalty when the opponent covers (initiative changes hands).
        keep_weight: Cost of spending valuable (high / trump) cards in an attack.
        junk_level: ``keep_value`` below which a card counts as free to throw.
        take_cost_limit: When defending a small early attack, take instead of
            cover if the cover would spend more than this much valuable material.
        take_deck_min: That rule only applies while the deck has this many cards.
        take_max_cards: ... and the attack has at most this many cards.
    """

    samples: int = 24
    initiative_value: float = 9.0
    per_card_gain: float = 0.5
    cover_loss: float = 12.0
    keep_weight: float = 1.5
    junk_level: float = 3.0
    take_cost_limit: float = 6.0
    take_deck_min: int = 10
    take_max_cards: int = 3


class TempoBot(DurakBot):
    """Initiative-driven Durak bot with card counting."""

    def __init__(self, params: Params | None = None, seed: int = 2025) -> None:
        self.params = params or Params()
        self._rng = random.Random(seed)
        self._tracker = CardTracker()

    # -- DurakBot interface -------------------------------------------------- #

    def get_name(self) -> str:
        return "TempoBot"

    def on_game_start(self, trump_suit: str, hand: tuple[Card, ...]) -> None:
        self._tracker.reset(trump_suit)

    def make_move(self, state: GameState) -> Move:
        self._tracker.observe(state)
        try:
            move = self._attack(state) if state.is_attacking else self._defend(state)
        except Exception:  # never let a bug forfeit the game through the engine's fallback
            move = self._fallback(state)
        self._tracker.record(state, move)
        return move

    # -- attacking ------------------------------------------------------------ #

    def _attack(self, state: GameState) -> Move:
        hand = list(state.hand)
        if not hand:
            return PassMove()
        trump = state.trump_suit
        if state.table:
            pool = self._matching_cards(state)
            room = MAX_TABLE - len(state.table)
            if not pool or room <= 0:
                return PassMove()
            ordered = sorted(pool, key=lambda c: keep_value(c, trump))
            candidates: list[list[Card]] = [ordered[:k] for k in range(1, min(room, len(ordered)) + 1)]
            candidates.append([])
        else:
            if state.deck_size == 0 and len(hand) <= MAX_TABLE:
                return AttackMove(tuple(hand))  # dumping everything wins on the spot
            ordered = sorted(hand, key=lambda c: keep_value(c, trump))
            candidates = self._opening_candidates(ordered)

        hands = self._tracker.sample_opponent_hands(state, self._rng, self.params.samples)
        best_set: list[Card] = []
        best_score = float("-inf")
        for cand in candidates:
            pc = 1.0 if not cand else self._cover_probability(cand, hands, trump)
            score = self._attack_score(cand, pc, state)
            if score > best_score:
                best_score, best_set = score, cand
        if not best_set:
            return PassMove()
        return AttackMove(tuple(best_set))

    @staticmethod
    def _matching_cards(state: GameState) -> list[Card]:
        ranks = {a.rank for a, _ in state.table}
        return [c for c in state.hand if c.rank in ranks]

    @staticmethod
    def _opening_candidates(ordered: list[Card]) -> list[list[Card]]:
        """Junk-first prefixes, plus variants that swap in the strongest cards."""
        limit = min(MAX_TABLE, len(ordered))
        result: list[list[Card]] = []
        seen: set[tuple[Card, ...]] = set()
        for k in range(1, limit + 1):
            for strong in range(0, min(2, k) + 1):
                cand = ordered[: k - strong] + (ordered[len(ordered) - strong :] if strong else [])
                key = tuple(sorted(set(cand), key=str))
                if len(set(cand)) == k and key not in seen:
                    seen.add(key)
                    result.append(cand)
        return result

    @staticmethod
    def _cover_probability(cand: list[Card], hands: list[list[Card]], trump: str) -> float:
        covered = sum(1 for h in hands if can_cover(cand, h, trump))
        return covered / len(hands)

    def _attack_score(self, cand: list[Card], pc: float, state: GameState) -> float:
        p = self.params
        trump = state.trump_suit
        keep_cost = sum(max(0.0, keep_value(c, trump) - p.junk_level) for c in cand)
        if cand and self._cover_ends_game(state, len(cand)):
            return (1.0 - pc) * 100.0 - 0.01 * keep_cost
        gain = p.initiative_value + p.per_card_gain * len(cand)
        return (1.0 - pc) * gain - pc * p.cover_loss - p.keep_weight * keep_cost

    @staticmethod
    def _cover_ends_game(state: GameState, k: int) -> bool:
        """True if the opponent covering ``k`` cards would hand them a winning attack."""
        mine = len(state.hand) - k
        theirs = state.opponent_card_count - k
        need_me = max(0, HAND_SIZE - mine)
        need_them = max(0, HAND_SIZE - theirs)
        if state.deck_size > need_me + need_them:
            return False
        their_hand = theirs + max(0, state.deck_size - need_me)
        return their_hand <= HAND_SIZE + 1

    # -- defending ------------------------------------------------------------ #

    def _defend(self, state: GameState) -> Move:
        attacks = list(state.undefended_cards)
        if not attacks:
            return TakeMove()
        trump = state.trump_suit
        cover = cheapest_cover(attacks, list(state.hand), trump)
        if cover is None:
            return TakeMove()
        p = self.params
        if state.deck_size >= p.take_deck_min and len(attacks) <= p.take_max_cards:
            cost = sum(max(0.0, keep_value(d, trump) - p.junk_level) for _, d in cover)
            if cost > p.take_cost_limit:
                return TakeMove()
        return DefendMove(tuple(cover))

    # -- safety net ------------------------------------------------------------ #

    @staticmethod
    def _fallback(state: GameState) -> Move:
        if state.is_attacking:
            if state.table or not state.hand:
                return PassMove()
            return AttackMove((min(state.hand),))
        return TakeMove()
