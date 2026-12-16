############## Blackjack game rules ###############
#
# Description: The rules of one blackjack round for 1 to 4 players, kept
# apart from the camera. CardDetector.py feeds recognised cards in with
# add_card() and the keys with hit(), stand(), undo(), new_round() and
# toggle_seat().
#
# Course of a round:
#   0. Before the first card: keys 1-4 let players sit down or leave.
#   1. Deal, round the table twice: every player, then the dealer.
#      The dealer's first card is open. The second (hole card) is shown to
#      the camera and remembered, but the screen keeps it hidden.
#   2. Players take turns in seat order: hit (one more card) or stand.
#      Above 21 is bust. A blackjack or 21 ends a player's turn by itself.
#   3. Dealer turn: the hole card is turned over on screen, then the dealer
#      draws until 17 or more (only if some player is still in the game).
#   4. Each player gets a result against the dealer.
#

import copy

DEALER = "dealer"     # players are their seat number: 1, 2, 3 or 4
MAX_PLAYERS = 4

# Phases of a round
DEAL = "deal"                    # initial cards, see deal_order
PLAYER_TURN = "player_turn"      # waiting for h or s from the current player
PLAYER_HIT = "player_hit"        # waiting for the current player's extra card
DEALER_HIT = "dealer_hit"        # dealer draws until 17
DONE = "done"

DEALER_STANDS_ON = 17


def card_value(code):
    """Blackjack value of a card code such as '10H', 'KS' or 'AD'. Ace counts 11 here."""
    rank = str(code).strip().upper()[:-1]
    if rank == "A":
        return 11
    if rank in ("J", "Q", "K"):
        return 10
    return int(rank)


def hand_value(cards):
    """Best total of a hand: aces count 11 unless that makes the hand go over 21."""
    total = sum(card_value(c) for c in cards)
    aces = sum(1 for c in cards if str(c).strip().upper().startswith("A"))
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total


def is_blackjack(cards):
    return len(cards) == 2 and hand_value(cards) == 21


def player_name(seat):
    return "SPELER " + str(seat)


def target_name(target):
    return "DEALER" if target == DEALER else player_name(target)


class BlackjackGame:
    def __init__(self, players=1):
        self.seats = list(range(1, max(1, min(players, MAX_PLAYERS)) + 1))
        self.new_round()

    ### ---- state ---- ###

    def new_round(self):
        """Clear the table. The seats stay as they are."""
        self.hands = {seat: [] for seat in self.seats}
        self.dealer = []          # all dealer cards, the hole card included
        self.hole_revealed = False
        self.phase = DEAL
        self.deal_order = self.seats + [DEALER] + self.seats + [DEALER]
        self.deal_index = 0
        self.turn_index = 0       # index into seats of the player whose turn it is
        self.results = {}
        self.used = set()         # every card dealt this round; a deck has each card once
        self.history = []

    def _save(self):
        state = {k: copy.deepcopy(v) for k, v in self.__dict__.items() if k != "history"}
        self.history.append(state)

    def undo(self):
        """Take back the last card or action (for a misread card)."""
        if not self.history:
            return False
        self.__dict__.update(self.history.pop())
        return True

    ### ---- seats ---- ###

    def can_change_seats(self):
        """Players can only sit down or leave before the first card of a round."""
        return self.phase == DEAL and self.deal_index == 0

    def toggle_seat(self, seat):
        """Let a player sit down at, or leave, seat 1-4. At least one player stays."""
        if not self.can_change_seats() or not 1 <= seat <= MAX_PLAYERS:
            return False
        if seat in self.seats:
            if len(self.seats) == 1:
                return False
            self.seats.remove(seat)
        else:
            self.seats = sorted(self.seats + [seat])
        self.new_round()
        return True

    ### ---- questions for the camera loop and the screen ---- ###

    def wants_card(self):
        return self.phase in (DEAL, PLAYER_HIT, DEALER_HIT)

    def current_player(self):
        """Seat whose turn it is, or None."""
        if self.phase in (PLAYER_TURN, PLAYER_HIT):
            return self.seats[self.turn_index]
        return None

    def next_target(self):
        """Who the next shown card goes to: a seat number, DEALER, or None."""
        if self.phase == DEAL:
            return self.deal_order[self.deal_index]
        if self.phase == PLAYER_HIT:
            return self.current_player()
        if self.phase == DEALER_HIT:
            return DEALER
        return None

    def next_is_hole_card(self):
        """True while the camera waits for the dealer's hidden card."""
        return self.phase == DEAL and self.deal_index == len(self.deal_order) - 1

    def hole_card(self):
        """The dealer's hidden card while it is still hidden, else None."""
        if len(self.dealer) >= 2 and not self.hole_revealed:
            return self.dealer[1]
        return None

    def dealer_hidden(self):
        """True while the dealer's second card lies face down."""
        return self.hole_card() is not None

    def visible_dealer(self):
        """Dealer cards the players are allowed to see."""
        return self.dealer[:1] if self.dealer_hidden() else list(self.dealer)

    def status(self):
        """Instruction line for the screen."""
        if self.phase == DEAL:
            if self.next_is_hole_card():
                return "Dealer: laat de DICHTE kaart zien (blijft verborgen)"
            return "Laat kaart zien voor: " + target_name(self.deal_order[self.deal_index])
        if self.phase == PLAYER_TURN:
            return player_name(self.current_player()) + ": HIT (zwart) of STAND (rood)"
        if self.phase == PLAYER_HIT:
            return "Laat de hit-kaart zien voor: " + player_name(self.current_player())
        if self.phase == DEALER_HIT:
            return "Dealer heeft " + str(hand_value(self.dealer)) + ": laat nog een kaart zien"
        d = hand_value(self.dealer)
        dealer_text = "Dealer bust (" + str(d) + ")" if d > 21 else "Dealer " + str(d)
        return dealer_text + " - ronde klaar"

    ### ---- actions ---- ###

    def add_card(self, code):
        """Give a recognised card to whoever is next. Returns True if it was accepted."""
        code = str(code).strip().upper()
        if not self.wants_card() or code in self.used:
            return False
        self._save()
        self.used.add(code)

        if self.phase == DEAL:
            target = self.deal_order[self.deal_index]
            (self.dealer if target == DEALER else self.hands[target]).append(code)
            self.deal_index += 1
            if self.deal_index == len(self.deal_order):
                self.turn_index = -1
                self._next_player()
        elif self.phase == PLAYER_HIT:
            hand = self.hands[self.current_player()]
            hand.append(code)
            if hand_value(hand) >= 21:    # bust, or 21 that can't get better
                self._next_player()
            else:
                self.phase = PLAYER_TURN
        else:  # DEALER_HIT
            self.dealer.append(code)
            self._dealer_continue()
        return True

    def hit(self):
        if self.phase != PLAYER_TURN:
            return False
        self._save()
        self.phase = PLAYER_HIT
        return True

    def stand(self):
        if self.phase != PLAYER_TURN:
            return False
        self._save()
        self._next_player()
        return True

    def _next_player(self):
        """Turn passes to the next seat; players with blackjack are skipped."""
        self.turn_index += 1
        while self.turn_index < len(self.seats) and \
                is_blackjack(self.hands[self.seats[self.turn_index]]):
            self.turn_index += 1
        if self.turn_index >= len(self.seats):
            self.turn_index = len(self.seats) - 1
            self._dealer_turn()
        else:
            self.phase = PLAYER_TURN

    def _dealer_turn(self):
        """All players are done: turn the hole card over and let the dealer play."""
        self.hole_revealed = True
        self._dealer_continue()

    def _dealer_continue(self):
        # The dealer only draws while some player is still in the game:
        # not bust and without blackjack.
        live = any(hand_value(h) <= 21 and not is_blackjack(h) for h in self.hands.values())
        if live and hand_value(self.dealer) < DEALER_STANDS_ON:
            self.phase = DEALER_HIT
        else:
            self._finish()

    def _finish(self):
        self.phase = DONE
        self.hole_revealed = True   # end of round: everything on the table is open
        self.results = {seat: self._result(cards) for seat, cards in self.hands.items()}

    def _result(self, cards):
        """Short result of one player's hand against the dealer."""
        p, d = hand_value(cards), hand_value(self.dealer)
        p_bj, d_bj = is_blackjack(cards), is_blackjack(self.dealer)
        if p > 21:
            return "Bust - verliest"
        if p_bj and d_bj:
            return "Gelijkspel"
        if p_bj:
            return "BLACKJACK! Wint"
        if d_bj:
            return "Verliest (dealer blackjack)"
        if d > 21 or p > d:
            return "Wint"
        if d > p:
            return "Verliest"
        return "Gelijkspel"
