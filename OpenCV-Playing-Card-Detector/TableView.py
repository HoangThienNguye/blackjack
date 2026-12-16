############## Blackjack table screen ###############
#
# Description: Draws the blackjack table at the size of the Raspberry Pi
# screen (1024 x 600): dealer on top, up to 4 players below, every card drawn
# as a playing card, and a row of touch buttons at the bottom (seats, undo,
# new round). The dealer's hole card is drawn as a card back until all
# players are done.
# Only OpenCV drawing calls are used, so no image files are needed.
#

import cv2
import numpy as np

import Blackjack
import settings

TABLE_W = settings.SCREEN_W
TABLE_H = settings.SCREEN_H
CARD_W = 86
CARD_H = 124
K = CARD_W / 110.0            # card details were designed for 110 px wide cards

FELT = (40, 110, 30)          # BGR green
FELT_LINE = (70, 150, 60)
DARK = (20, 50, 15)
WHITE = (255, 255, 255)
GREY = (170, 170, 170)
YELLOW = (0, 220, 255)
GREEN = (80, 255, 80)
RED = (40, 40, 210)
BLACK = (20, 20, 20)
BACK = (140, 60, 20)          # blue card back

font = cv2.FONT_HERSHEY_SIMPLEX
AA = cv2.LINE_AA

# Layout (y positions)
TOP_BAR_H = 44
DEALER_Y = 84
PLAYER_Y = 262
INFO_Y = 452
TOUCH_Y = 482
TOUCH_H = 106


### ---- suit symbols, drawn as shapes ---- ###

def _heart(img, cx, cy, s, color, flip=False):
    """Heart of height ~2s. flip=True gives the top of a spade."""
    r = s / 2.0
    d = -1 if flip else 1
    cv2.circle(img, (int(cx - r), int(cy - d * r / 2)), int(r), color, -1, AA)
    cv2.circle(img, (int(cx + r), int(cy - d * r / 2)), int(r), color, -1, AA)
    pts = np.array([
        (cx - 2 * r + 1, cy - d * r / 4),
        (cx + 2 * r - 1, cy - d * r / 4),
        (cx, cy + d * 1.6 * r),
    ], np.int32)
    cv2.fillPoly(img, [pts], color, AA)


def _stem(img, cx, cy, s, color):
    pts = np.array([(cx, cy), (cx - s * 0.35, cy + s * 0.9), (cx + s * 0.35, cy + s * 0.9)], np.int32)
    cv2.fillPoly(img, [pts], color, AA)


def draw_suit(img, center, size, suit):
    """Draw a suit symbol: H harten, D ruiten, S schoppen, C klaveren."""
    cx, cy = center
    s = float(size)
    if suit == "H":
        _heart(img, cx, cy - s * 0.15, s, RED)
    elif suit == "D":
        pts = np.array([(cx, cy - s), (cx + 0.7 * s, cy), (cx, cy + s), (cx - 0.7 * s, cy)], np.int32)
        cv2.fillPoly(img, [pts], RED, AA)
    elif suit == "S":
        _heart(img, cx, cy - s * 0.1, s, BLACK, flip=True)
        _stem(img, cx, cy + s * 0.1, s, BLACK)
    elif suit == "C":
        r = int(s * 0.45)
        cv2.circle(img, (int(cx), int(cy - s * 0.5)), r, BLACK, -1, AA)
        cv2.circle(img, (int(cx - s * 0.5), int(cy + s * 0.05)), r, BLACK, -1, AA)
        cv2.circle(img, (int(cx + s * 0.5), int(cy + s * 0.05)), r, BLACK, -1, AA)
        cv2.circle(img, (int(cx), int(cy - s * 0.05)), int(r * 0.6), BLACK, -1, AA)  # fill the middle
        _stem(img, cx, cy, s, BLACK)


### ---- cards ---- ###

def _rounded_rect(img, x, y, w, h, color, radius=9, filled=True):
    x, y, w, h = int(x), int(y), int(w), int(h)
    if not filled:
        cv2.rectangle(img, (x, y), (x + w, y + h), color, 2, AA)
        return
    cv2.rectangle(img, (x + radius, y), (x + w - radius, y + h), color, -1, AA)
    cv2.rectangle(img, (x, y + radius), (x + w, y + h - radius), color, -1, AA)
    for cx, cy in ((x + radius, y + radius), (x + w - radius, y + radius),
                   (x + radius, y + h - radius), (x + w - radius, y + h - radius)):
        cv2.circle(img, (cx, cy), radius, color, -1, AA)


def draw_card(img, x, y, code):
    """A face-up card such as '10H' with its top-left corner at (x, y)."""
    code = str(code).strip().upper()
    rank, suit = code[:-1], code[-1]
    color = RED if suit in ("H", "D") else BLACK
    scale = 0.8 * K

    _rounded_rect(img, x + 3, y + 4, CARD_W, CARD_H, DARK)   # shadow
    _rounded_rect(img, x, y, CARD_W, CARD_H, WHITE)

    # Rank and small suit in the top-left and bottom-right corners
    cv2.putText(img, rank, (int(x + 7 * K), int(y + 28 * K)), font, scale, color, 2, AA)
    draw_suit(img, (int(x + 18 * K), int(y + 46 * K)), 9 * K, suit)
    (tw, _), _ = cv2.getTextSize(rank, font, scale, 2)
    cv2.putText(img, rank, (int(x + CARD_W - tw - 7 * K), int(y + CARD_H - 12 * K)), font, scale, color, 2, AA)
    draw_suit(img, (int(x + CARD_W - 18 * K), int(y + CARD_H - 50 * K)), 9 * K, suit)

    # Large suit in the middle
    draw_suit(img, (x + CARD_W // 2, y + CARD_H // 2), 26 * K, suit)


def draw_card_back(img, x, y):
    """The back of a card, for the dealer's hidden card."""
    _rounded_rect(img, x + 3, y + 4, CARD_W, CARD_H, DARK)
    _rounded_rect(img, x, y, CARD_W, CARD_H, WHITE)
    m = 6
    inner = img[y + m:y + CARD_H - m, x + m:x + CARD_W - m]
    inner[:] = BACK
    h, w = inner.shape[:2]
    for k in range(-h, w, 12):   # diagonal lattice
        cv2.line(inner, (k, 0), (k + h, h), (190, 110, 60), 1, AA)
        cv2.line(inner, (k + h, 0), (k, h), (190, 110, 60), 1, AA)
    cv2.putText(img, "?", (x + CARD_W // 2 - 10, y + CARD_H // 2 + 12), font, 1.1, WHITE, 3, AA)


def draw_slot(img, x, y):
    """Dashed outline where the next card will land."""
    for i in range(0, CARD_W, 12):
        cv2.line(img, (x + i, y), (x + min(i + 6, CARD_W), y), YELLOW, 2)
        cv2.line(img, (x + i, y + CARD_H), (x + min(i + 6, CARD_W), y + CARD_H), YELLOW, 2)
    for i in range(0, CARD_H, 12):
        cv2.line(img, (x, y + i), (x, y + min(i + 6, CARD_H)), YELLOW, 2)
        cv2.line(img, (x + CARD_W, y + i), (x + CARD_W, y + min(i + 6, CARD_H)), YELLOW, 2)


def _centered(img, text, cx, y, scale, color, thick=2):
    (tw, _), _ = cv2.getTextSize(text, font, scale, thick)
    cv2.putText(img, text, (int(cx - tw / 2), int(y)), font, scale, color, thick, AA)


### ---- hands ---- ###

def _draw_hand(img, label, left, right, y, cards, hidden, next_here, active=False, result=""):
    """One hand between x=left and x=right: label with the score, then the cards
    (overlapping when there are many), then the result at the end of a round."""
    score = str(Blackjack.hand_value(cards)) + (" + ?" if hidden else "")
    if not cards and not hidden:
        score = "-"
    color = YELLOW if (next_here or active) else WHITE
    scale = 0.75 if right - left > 300 else 0.62
    cv2.putText(img, label + "   " + score, (left, y - 12), font, scale, color, 2, AA)

    if active:   # whose turn it is
        cv2.rectangle(img, (left - 8, y - 38), (right + 8, y + CARD_H + 40), YELLOW, 2, AA)

    n = len(cards) + (1 if hidden else 0) + (1 if next_here else 0)
    step = CARD_W + 12
    if n > 1 and left + step * (n - 1) + CARD_W > right:
        step = (right - left - CARD_W) // (n - 1)   # overlap so everything fits

    x = left
    for code in cards:
        draw_card(img, x, y, code)
        x += step
    if hidden:
        draw_card_back(img, x, y)
        x += step
    if next_here:
        draw_slot(img, x, y)

    if result:
        r_color = GREEN if ("Wint" in result or "BLACKJACK" in result) else \
            (WHITE if "Gelijk" in result else (80, 80, 255))
        cv2.putText(img, result, (left, y + CARD_H + 28), font, 0.6, r_color, 2, AA)


### ---- touch buttons ---- ###

QUIT_RECT = (TABLE_W - 52, 4, 46, 36)


def touch_buttons(game):
    """The touch buttons as dicts: rect (x, y, w, h), action, title, sub, enabled."""
    buttons = []
    margin, gap, n = 12, 10, Blackjack.MAX_PLAYERS + 2
    w = (TABLE_W - 2 * margin - gap * (n - 1)) // n
    can_seat = game.can_change_seats()
    for i in range(Blackjack.MAX_PLAYERS):
        seat = i + 1
        taken = seat in game.seats
        if not can_seat:
            sub = "na deze ronde"
        elif taken:
            sub = "laatste speler" if len(game.seats) == 1 else "tik = weggaan"
        else:
            sub = "tik = zitten"
        buttons.append({
            "rect": (margin + i * (w + gap), TOUCH_Y, w, TOUCH_H),
            "action": ("seat", seat),
            "title": ("SPELER " if taken else "STOEL ") + str(seat),
            "sub": sub,
            "taken": taken,
            "enabled": can_seat and not (taken and len(game.seats) == 1),
        })
    x = margin + Blackjack.MAX_PLAYERS * (w + gap)
    buttons.append({"rect": (x, TOUCH_Y, w, TOUCH_H), "action": "undo",
                    "title": "ONGEDAAN", "sub": "laatste stap terug",
                    "enabled": bool(game.history)})
    x += w + gap
    buttons.append({"rect": (x, TOUCH_Y, w, TOUCH_H), "action": "new",
                    "title": "NIEUWE", "sub": "RONDE", "enabled": True,
                    "highlight": game.phase == Blackjack.DONE})
    buttons.append({"rect": QUIT_RECT, "action": "quit", "title": "X", "sub": "", "enabled": True})
    return buttons


def button_at(game, x, y):
    """Action of the enabled touch button under (x, y), or None."""
    for b in touch_buttons(game):
        bx, by, bw, bh = b["rect"]
        if b["enabled"] and bx <= x <= bx + bw and by <= y <= by + bh:
            return b["action"]
    return None


def _draw_button(img, b, armed):
    x, y, w, h = b["rect"]
    if b["action"] == "quit":
        cv2.rectangle(img, (x, y), (x + w, y + h), (60, 60, 160) if armed == "quit" else (60, 60, 60), -1, AA)
        _centered(img, "X", x + w / 2, y + h / 2 + 9, 0.8, WHITE)
        return
    if armed == b["action"]:
        fill, text, sub = (0, 140, 255), BLACK, "nog eens tikken"
    elif not b["enabled"]:
        fill, text, sub = (35, 75, 28), (110, 150, 100), b["sub"]
    elif b.get("highlight"):
        fill, text, sub = (60, 200, 60), BLACK, b["sub"]
    elif b.get("taken"):
        fill, text, sub = WHITE, BLACK, b["sub"]
    else:
        fill, text, sub = (55, 55, 55), WHITE, b["sub"]
    _rounded_rect(img, x, y, w, h, fill, radius=12)
    if b.get("taken") is False and b["enabled"] and armed != b["action"]:
        _rounded_rect(img, x, y, w, h, FELT_LINE, filled=False)
    _centered(img, b["title"], x + w / 2, y + h / 2 - 2, 0.75, text)
    _centered(img, sub, x + w / 2, y + h / 2 + 30, 0.5, text, 1)


### ---- the table ---- ###

def render_table(game, info=None, armed=None):
    """Image of the whole table for the current game state.

    info:  optional dict with "candidate" (name of the card being recognised),
           "progress" (0-1), "message" (warning) and "fps".
    armed: action of a touch button that waits for a second tap.
    """
    info = info or {}
    img = np.zeros((TABLE_H, TABLE_W, 3), np.uint8)
    img[:] = FELT
    cv2.ellipse(img, (TABLE_W // 2, -140), (TABLE_W // 2 + 60, 380), 0, 0, 180, FELT_LINE, 2, AA)

    # Top bar: what to do now, or the end of the round
    img[:TOP_BAR_H] = (img[:TOP_BAR_H] * 0.4).astype(np.uint8)
    color = GREEN if game.phase == Blackjack.DONE else YELLOW
    text = game.status()
    scale = 0.7
    while cv2.getTextSize(text, font, scale, 2)[0][0] > TABLE_W - 130 and scale > 0.45:
        scale -= 0.05
    _centered(img, text, (TABLE_W - 60) / 2, 30, scale, color)

    target = game.next_target()
    turn = game.current_player()

    _draw_hand(img, "DEALER", 24, TABLE_W - 24, DEALER_Y, game.visible_dealer(),
               game.dealer_hidden(), target == Blackjack.DEALER)

    # Players side by side, each in their own column
    n = len(game.seats)
    margin, gap = 24, 28
    col_w = (TABLE_W - 2 * margin - gap * (n - 1)) // n
    for i, seat in enumerate(game.seats):
        left = margin + i * (col_w + gap)
        _draw_hand(img, Blackjack.player_name(seat), left, left + col_w, PLAYER_Y,
                   game.hands[seat], False, target == seat,
                   active=(seat == turn), result=game.results.get(seat, ""))

    # Info line: card recognition, warnings, second-tap hints
    if armed == "quit":
        cv2.putText(img, "Tik nog eens op X om te stoppen", (24, INFO_Y), font, 0.6, (0, 140, 255), 2, AA)
    elif armed == "new":
        cv2.putText(img, "Ronde is bezig: tik nog eens op NIEUWE RONDE", (24, INFO_Y), font, 0.6, (0, 140, 255), 2, AA)
    elif info.get("message"):
        cv2.putText(img, info["message"], (24, INFO_Y), font, 0.6, (0, 140, 255), 2, AA)
    elif info.get("candidate"):
        cv2.putText(img, "Herkennen: " + info["candidate"], (24, INFO_Y), font, 0.6, (255, 200, 0), 2, AA)
        bar_w = int(300 * info.get("progress", 0))
        cv2.rectangle(img, (24, INFO_Y + 8), (24 + 300, INFO_Y + 14), DARK, -1)
        cv2.rectangle(img, (24, INFO_Y + 8), (24 + bar_w, INFO_Y + 14), (255, 200, 0), -1)
    if info.get("fps"):
        cv2.putText(img, "%.1f fps" % info["fps"], (TABLE_W - 90, INFO_Y), font, 0.45, GREY, 1, AA)

    for b in touch_buttons(game):
        _draw_button(img, b, armed)
    return img
