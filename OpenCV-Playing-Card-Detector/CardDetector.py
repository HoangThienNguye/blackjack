############## Python-OpenCV Playing Card Detector - Blackjack ###############
#
# Author: Evan Juras
# Date: 9/5/17
# Description: Play blackjack with real cards in front of a webcam, on a
# laptop or on a Raspberry Pi with a touchscreen and hit/stand buttons.
# Identification uses a YOLOv8 model trained on all 52 cards. The game rules
# live in Blackjack.py, the table screen in TableView.py, the GPIO buttons in
# Buttons.py and everything that differs per device in settings.py.
#
# Keys: H = hit, S = stand, U = undo last card/action, N = new round,
#       1-4 = player sits down at / leaves that seat (before the first card), Q = quit
#

import os
import time

import cv2
import numpy as np
from ultralytics import YOLO

import Blackjack
import Buttons
import TableView
import VideoStream
import settings
from settings import DRAW_CONF, REGISTER_CONF, STABLE_FRAMES, GONE_FRAMES

KEYS_HELP = "H hit  S stand  U ongedaan  N nieuwe ronde  1-4 speler erbij/weg  Q stop"
TABLE_WINDOW = "Blackjack tafel"
CAMERA_WINDOW = "Blackjack camera"
CONFIRM_SECONDS = 3   # time for the second tap on X or a mid-round NIEUWE RONDE

## Initialize calculated frame rate because it's calculated AFTER the first time it's displayed
frame_rate_calc = 1
freq = cv2.getTickFrequency()

## Define font to use
font = cv2.FONT_HERSHEY_SIMPLEX

RANKS = {
    "A": "Aas",
    "2": "Twee",
    "3": "Drie",
    "4": "Vier",
    "5": "Vijf",
    "6": "Zes",
    "7": "Zeven",
    "8": "Acht",
    "9": "Negen",
    "10": "Tien",
    "J": "Boer",
    "Q": "Vrouw",
    "K": "Heer",
}
SUITS = {
    "S": "schoppen",
    "H": "harten",
    "D": "ruiten",
    "C": "klaveren",
}


def card_name(code):
    """Turn a model class such as '10H' or 'AS' into a readable Dutch name."""
    code = str(code).strip().upper()
    if len(code) < 2:
        return code
    rank, suit = code[:-1], code[-1]
    if rank in RANKS and suit in SUITS:
        return RANKS[rank] + " van " + SUITS[suit]
    return code


def put_text(image, text, org, color, scale=0.7):
    """Text with a black outline so it stays readable on any background."""
    cv2.putText(image, text, org, font, scale, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(image, text, org, font, scale, color, 2, cv2.LINE_AA)


def draw_detection(image, box, name, confidence):
    """Draw one card box and its name on the camera image."""
    x1, y1, x2, y2 = [int(v) for v in box]
    label = name + " " + str(int(confidence * 100)) + "%"
    cv2.rectangle(image, (x1, y1), (x2, y2), (255, 0, 0), 2)
    y_text = y1 - 8 if y1 > 30 else y1 + 24
    put_text(image, label, (x1, y_text), (50, 200, 200))


class CardRegistrar:
    """Decides when a card in view counts as dealt.

    The model sees the same card in every frame. A card counts once, after it
    has been seen STABLE_FRAMES frames in a row. The next card only counts
    after the previous one has left the picture.
    """

    def __init__(self):
        self.candidate = None
        self.count = 0
        self.blocked = set()   # cards that must leave the picture first
        self.gone_count = 0
        self.message = ""

    def block(self, codes):
        """Ignore these cards until they have left the picture."""
        self.blocked = set(codes)
        self.gone_count = 0
        self.candidate, self.count = None, 0

    def progress(self):
        return min(1.0, self.count / float(STABLE_FRAMES))

    def update(self, seen, game):
        """Feed the cards seen this frame. Returns the card that was dealt, or None."""
        self.message = ""
        if self.blocked:
            if self.blocked & seen:
                self.gone_count = 0
                self.message = "Haal de kaart weg"
                return None
            self.gone_count += 1
            if self.gone_count < GONE_FRAMES:
                return None
            self.blocked = set()

        new = seen - game.used
        if not game.wants_card() or len(new) != 1:
            if game.wants_card() and len(new) > 1:
                self.message = "Laat 1 kaart tegelijk zien"
            self.candidate, self.count = None, 0
            return None

        code = next(iter(new))
        if code == self.candidate:
            self.count += 1
        else:
            self.candidate, self.count = code, 1
        if self.count < STABLE_FRAMES:
            return None

        self.candidate, self.count = None, 0
        if game.add_card(code):
            self.block(seen)
            return code
        return None


def wrap_text(text, max_width, scale):
    """Split text into lines that fit max_width pixels."""
    lines, line = [], ""
    for word in text.split(" "):
        test = word if not line else line + " " + word
        if cv2.getTextSize(test, font, scale, 2)[0][0] <= max_width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def hand_line(label, cards, hidden=False):
    """One hand as text. With hidden=True, cards are only the visible ones."""
    names = [card_name(c) for c in cards]
    if hidden:
        names.append("[dicht]")
        total = str(Blackjack.hand_value(cards)) + " + ?"
    else:
        total = str(Blackjack.hand_value(cards))
    return label + " (" + total + "): " + (", ".join(names) if names else "-")


def draw_game_panel(image, game, registrar):
    """Darkened panel top-left with all hands, the instruction and the keys."""
    x, y, width = 10, 10, 760
    scale, line_h = 0.65, 28
    # Highlight whoever gets the next card, or the player whose turn it is
    active = game.next_target() or game.current_player()

    rows = []  # (text, color)
    hands = [(Blackjack.DEALER, "DEALER", game.visible_dealer(), game.dealer_hidden())]
    for seat in game.seats:
        hands.append((seat, Blackjack.player_name(seat), game.hands[seat], False))
    for who, label, cards, hidden in hands:
        line = hand_line(label, cards, hidden)
        if who in game.results:
            line += "  -> " + game.results[who]
        color = (0, 200, 255) if who == active else (255, 255, 255)
        for text in wrap_text(line, width - 20, scale):
            rows.append((text, color))
    rows.append(("", None))
    status_color = (0, 255, 0) if game.phase == Blackjack.DONE else (0, 255, 255)
    for text in wrap_text(game.status(), width - 20, scale):
        rows.append((text, status_color))
    if registrar.message:
        rows.append((registrar.message, (0, 140, 255)))
    elif registrar.candidate:
        name = "dichte kaart" if game.next_is_hole_card() else card_name(registrar.candidate)
        rows.append(("Herkennen: " + name, (255, 200, 0)))
    rows.append((KEYS_HELP, (200, 200, 200)))

    height = len(rows) * line_h + 16
    region = image[y:y + height, x:x + width]
    image[y:y + height, x:x + width] = (region * 0.35).astype(np.uint8)

    ty = y + 28
    for text, color in rows:
        if text:
            put_text(image, text, (x + 10, ty), color, scale)
        ty += line_h

    # Progress bar while a card is being recognised
    if registrar.candidate:
        bar_w = int((width - 20) * registrar.progress())
        cv2.rectangle(image, (x + 10, y + height - 6), (x + 10 + bar_w, y + height - 2), (255, 200, 0), -1)


def load_model():
    """The NCNN version of the model is much faster on the Pi; use it when it exists."""
    path = os.path.dirname(os.path.abspath(__file__))
    ncnn_path = os.path.join(path, "models", "playing_cards_ncnn_model")
    pt_path = os.path.join(path, "models", "playing_cards.pt")
    if os.path.isdir(ncnn_path):
        print("Model: " + ncnn_path)
        return YOLO(ncnn_path, task="detect")
    if not os.path.isfile(pt_path):
        raise SystemExit("Kaartmodel ontbreekt: " + pt_path)
    print("Model: " + pt_path)
    return YOLO(pt_path)


def open_table_window(clicks):
    # FREERATIO: fill the window instead of keeping the aspect ratio with bars
    cv2.namedWindow(TABLE_WINDOW, cv2.WINDOW_NORMAL | cv2.WINDOW_FREERATIO)
    if settings.FULLSCREEN:
        # On the Pi (Wayland) a fullscreen request before the window is on
        # screen is ignored and the window lands below the top panel. So show
        # it first, then move it to the corner and make it fullscreen.
        cv2.imshow(TABLE_WINDOW, np.zeros((settings.SCREEN_H, settings.SCREEN_W, 3), np.uint8))
        cv2.waitKey(1)
        cv2.moveWindow(TABLE_WINDOW, 0, 0)
        cv2.setWindowProperty(TABLE_WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        cv2.waitKey(1)
    else:
        cv2.resizeWindow(TABLE_WINDOW, settings.SCREEN_W, settings.SCREEN_H)

    # The touchscreen works as a mouse: a tap is a left click
    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            clicks.append((x, y))
    cv2.setMouseCallback(TABLE_WINDOW, on_mouse)


def main():
    global frame_rate_calc

    cam_w, cam_h = settings.CAMERA_SIZE
    # PiOrUSB: 1 = PiCamera, 2 = USB / webcam. Last argument is the camera index.
    videostream = VideoStream.VideoStream((cam_w, cam_h), 30, 2, settings.CAMERA_INDEX).start()
    time.sleep(1)  # Give the camera time to warm up
    if videostream.read() is None:
        videostream.stop()
        raise SystemExit(
            "No frame from the webcam. Check that a camera is connected, "
            "or change CAMERA_INDEX in settings.py."
        )

    try:
        model = load_model()
    except SystemExit:
        videostream.stop()
        raise
    # First call loads the network. Do it before the window opens.
    model.predict(np.zeros((cam_h, cam_w, 3), dtype=np.uint8), imgsz=settings.IMGSZ,
                  conf=DRAW_CONF, verbose=False, device="cpu")

    buttons = Buttons.GameButtons(settings.BUTTON_PINS, settings.BUTTON_BOUNCE)
    if not buttons.available:
        print(buttons.error)

    game = Blackjack.BlackjackGame(settings.START_PLAYERS)
    registrar = CardRegistrar()
    clicks = []
    open_table_window(clicks)
    armed, armed_at = None, 0.0   # touch action waiting for its second tap
    seen = set()

    running = True
    while running:
        t1 = cv2.getTickCount()
        image = videostream.read()
        if image is not None:
            image = image.copy()  # the camera thread keeps writing to its own frame
            result = model.predict(image, imgsz=settings.IMGSZ, conf=DRAW_CONF,
                                   verbose=False, device="cpu")[0]

            # The model often finds both corners of one card: a set counts it once.
            # The dealer's hole card must not be readable on screen: while the camera
            # waits for it, and while it is hidden, its box gets "?" instead of a name.
            hole = game.hole_card()
            hiding = game.next_is_hole_card()
            seen = set()
            if result.boxes is not None:
                for box in result.boxes:
                    code = str(model.names[int(box.cls[0])]).strip().upper()
                    conf = float(box.conf[0])
                    if settings.SHOW_CAMERA:
                        secret = code == hole or (hiding and code not in game.used)
                        name = "?" if secret else card_name(code)
                        draw_detection(image, box.xyxy[0].tolist(), name, conf)
                    if conf >= REGISTER_CONF:
                        seen.add(code)
            registrar.update(seen, game)

            if settings.SHOW_CAMERA:
                draw_game_panel(image, game, registrar)
                put_text(image, "FPS: " + str(int(frame_rate_calc)), (10, cam_h - 15), (255, 0, 255))
                cv2.imshow(CAMERA_WINDOW, image)

        ## Hit and stand buttons: shared, they act for the player whose turn it is
        for action in buttons.poll():
            if game.current_player() is not None:
                game.hit() if action == "hit" else game.stand()

        ## Touchscreen
        if armed and time.time() - armed_at > CONFIRM_SECONDS:
            armed = None
        for x, y in clicks:
            action = TableView.button_at(game, x, y)
            if action is None:
                continue
            if action == "quit" or (action == "new" and game.used and game.phase != Blackjack.DONE):
                # Needs a second tap: stopping or throwing away a running round
                if armed != action:
                    armed, armed_at = action, time.time()
                    continue
            armed = None
            if action == "quit":
                running = False
            elif action == "new":
                game.new_round()
                registrar.block(seen)
            elif action == "undo":
                if game.undo():
                    registrar.block(seen)
            elif action[0] == "seat":
                game.toggle_seat(action[1])
        clicks.clear()

        ## Table screen
        candidate = None
        if registrar.candidate:
            candidate = "dichte kaart" if game.next_is_hole_card() else card_name(registrar.candidate)
        info = {"candidate": candidate, "progress": registrar.progress(),
                "message": registrar.message, "fps": frame_rate_calc}
        cv2.imshow(TABLE_WINDOW, TableView.render_table(game, info, armed))

        ## Keyboard (laptop, or a keyboard on the Pi)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), ord("Q")):
            running = False
        elif key in (ord("h"), ord("H")):
            game.hit()
        elif key in (ord("s"), ord("S")):
            game.stand()
        elif key in (ord("u"), ord("U")):
            if game.undo():
                registrar.block(seen)
        elif key in (ord("n"), ord("N")):
            game.new_round()
            registrar.block(seen)
        elif ord("1") <= key <= ord("4"):
            game.toggle_seat(key - ord("0"))

        # Closing the window with the mouse also stops the game
        if cv2.getWindowProperty(TABLE_WINDOW, cv2.WND_PROP_VISIBLE) < 1:
            running = False

        frame_rate_calc = freq / max(1, cv2.getTickCount() - t1)

    buttons.close()
    cv2.destroyAllWindows()
    videostream.stop()


if __name__ == "__main__":
    main()
