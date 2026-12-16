############## Raspberry Pi hardware test ###############
#
# Description: Tests the parts of the blackjack setup one at a time, without
# starting the game:
#
#   python pi_test.py scherm    green screen; every tap draws a dot (touch test)
#   python pi_test.py camera    live webcam picture with frames per second
#   python pi_test.py knoppen   prints every hit/stand button press
#   python pi_test.py model     loads the card model step by step, with timings
#
# Over SSH, put DISPLAY=:0 in front for scherm and camera, e.g.:
#   DISPLAY=:0 python pi_test.py scherm
# Stop: press q in the window, tap the red X top-right, or Ctrl+C.
#

import os
import sys
import time

import cv2
import numpy as np

import settings

WINDOW = "Pi test"
font = cv2.FONT_HERSHEY_SIMPLEX
X_SIZE = 60


def open_window(clicks):
    print("Venster openen...", flush=True)
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL | cv2.WINDOW_FREERATIO)
    # Show the window first: on Wayland a fullscreen request before that is
    # ignored and the window lands below the top panel
    cv2.imshow(WINDOW, np.zeros((settings.SCREEN_H, settings.SCREEN_W, 3), np.uint8))
    cv2.waitKey(1)
    cv2.moveWindow(WINDOW, 0, 0)
    cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    cv2.waitKey(1)

    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            clicks.append((x, y))
    cv2.setMouseCallback(WINDOW, on_mouse)
    print("Venster open.", flush=True)


def should_stop(clicks, width, deadline):
    if deadline and time.time() > deadline:
        return True
    if cv2.waitKey(1) & 0xFF == ord("q"):
        return True
    return any(x > width - X_SIZE and y < X_SIZE for x, y in clicks)


def draw_x(img):
    w = img.shape[1]
    cv2.rectangle(img, (w - X_SIZE, 0), (w, X_SIZE), (40, 40, 200), -1)
    cv2.putText(img, "X", (w - 42, 42), font, 1.2, (255, 255, 255), 3, cv2.LINE_AA)


def test_scherm(deadline):
    clicks = []
    open_window(clicks)
    w, h = settings.SCREEN_W, settings.SCREEN_H
    # Where the window really sits and how big it is: should be (0, 0, w, h)
    print("Venster (x, y, breedte, hoogte):", cv2.getWindowImageRect(WINDOW), flush=True)
    # Crosses to tap: the printed offset per cross shows whether the touch is
    # shifted the same everywhere or more towards one side
    targets = [(100, 100), (w // 2, 100), (w - 160, 100),
               (100, h // 2), (w // 2, h // 2), (w - 100, h // 2),
               (100, h - 100), (w // 2, h - 100), (w - 100, h - 100)]
    seen = 0
    while True:
        img = np.zeros((h, w, 3), np.uint8)
        img[:] = (40, 110, 30)
        for tx, ty in targets:
            cv2.line(img, (tx - 20, ty), (tx + 20, ty), (255, 255, 255), 2)
            cv2.line(img, (tx, ty - 20), (tx, ty + 20), (255, 255, 255), 2)
        while seen < len(clicks):
            x, y = clicks[seen]
            tx, ty = min(targets, key=lambda t: (t[0] - x) ** 2 + (t[1] - y) ** 2)
            print("tik x=%4d y=%4d | dichtstbijzijnde kruis (%4d,%4d) | verschil dx=%+4d dy=%+4d"
                  % (x, y, tx, ty, x - tx, y - ty), flush=True)
            seen += 1
        cv2.putText(img, "Scherm werkt!", (40, 90), font, 1.6, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(img, "Tik ergens: er verschijnt een stip (touch-test)", (40, 150),
                    font, 0.8, (0, 220, 255), 2, cv2.LINE_AA)
        cv2.putText(img, "Stoppen: rode X rechtsboven of q", (40, 195),
                    font, 0.7, (220, 220, 220), 2, cv2.LINE_AA)
        # Corner marks: all four must be visible, otherwise the picture is cut off
        for cx, cy in ((0, 0), (w - 1, h - 1), (0, h - 1)):
            cv2.circle(img, (cx, cy), 25, (255, 255, 255), -1)
        for i, (x, y) in enumerate(clicks[-30:]):
            cv2.circle(img, (x, y), 18, (0, 220, 255), -1, cv2.LINE_AA)
        if clicks:
            x, y = clicks[-1]
            cv2.putText(img, "Laatste tik: x=%d y=%d  (%d tikken)" % (x, y, len(clicks)),
                        (40, h - 40), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        draw_x(img)
        cv2.imshow(WINDOW, img)
        if should_stop(clicks, w, deadline):
            break
    print("Tikken gezien: %d" % len(clicks))


def test_camera(deadline):
    backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_V4L2
    print("Camera %d openen..." % settings.CAMERA_INDEX, flush=True)
    cap = cv2.VideoCapture(settings.CAMERA_INDEX, backend)
    if not cap.isOpened():
        cap = cv2.VideoCapture(settings.CAMERA_INDEX)
    if not cap.isOpened():
        raise SystemExit("Camera %d gaat niet open. Probeer CAMERA_INDEX 1 in settings.py, "
                         "of kijk met 'ls /dev/video*' welke camera's er zijn." % settings.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, settings.CAMERA_SIZE[0])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, settings.CAMERA_SIZE[1])
    print("Camera open.", flush=True)

    clicks = []
    open_window(clicks)
    t_last, fps = time.time(), 0.0
    while True:
        ok, frame = cap.read()
        if not ok or frame is None:
            print("Geen beeld van de camera", flush=True)
            time.sleep(0.2)
            continue
        now = time.time()
        fps = 0.9 * fps + 0.1 / max(1e-6, now - t_last)
        t_last = now
        cv2.putText(frame, "%dx%d  %.1f fps" % (frame.shape[1], frame.shape[0], fps), (10, 30),
                    font, 0.8, (0, 255, 0), 2, cv2.LINE_AA)
        draw_x(frame)
        cv2.imshow(WINDOW, frame)
        if should_stop(clicks, frame.shape[1], deadline):
            break
    cap.release()


def test_knoppen(deadline):
    import Buttons
    buttons = Buttons.GameButtons(settings.BUTTON_PINS, settings.BUTTON_BOUNCE)
    if not buttons.available:
        raise SystemExit(buttons.error)
    print("Druk op de knoppen. Stoppen met Ctrl+C.", flush=True)
    names = {"hit": "ZWART (hit)", "stand": "ROOD (stand)"}
    try:
        while not (deadline and time.time() > deadline):
            for action in buttons.poll():
                gpio = settings.BUTTON_PINS[action]
                print("%s  -  GPIO%d" % (names[action], gpio), flush=True)
            time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    buttons.close()


def test_model(deadline):
    t0 = time.time()

    def step(text):
        print("[%5.1f s] %s" % (time.time() - t0, text), flush=True)

    step("torch importeren...")
    import torch
    step("torch %s geladen. Ultralytics importeren..." % torch.__version__)
    from ultralytics import YOLO
    step("Ultralytics geladen. Model laden...")
    here = os.path.dirname(os.path.abspath(__file__))
    ncnn = os.path.join(here, "models", "playing_cards_ncnn_model")
    model = YOLO(ncnn, task="detect") if os.path.isdir(ncnn) else \
        YOLO(os.path.join(here, "models", "playing_cards.pt"))
    step("Model geladen. Eerste herkenning (duurt het langst)...")
    img = np.zeros((settings.CAMERA_SIZE[1], settings.CAMERA_SIZE[0], 3), np.uint8)
    model.predict(img, imgsz=settings.IMGSZ, verbose=False, device="cpu")
    step("Eerste herkenning klaar. 5 herkenningen meten...")
    t1 = time.time()
    for _ in range(5):
        model.predict(img, imgsz=settings.IMGSZ, verbose=False, device="cpu")
    step("Klaar: %.2f s per herkenning (~%.1f fps)" % ((time.time() - t1) / 5, 5 / (time.time() - t1)))


if __name__ == "__main__":
    tests = {"scherm": test_scherm, "camera": test_camera, "knoppen": test_knoppen, "model": test_model}
    mode = sys.argv[1] if len(sys.argv) > 1 else "scherm"
    if mode not in tests:
        raise SystemExit("Gebruik: python pi_test.py [scherm | camera | knoppen | model]")
    # Optional second argument: stop by itself after this many seconds
    deadline = time.time() + float(sys.argv[2]) if len(sys.argv) > 2 else None
    tests[mode](deadline)
    cv2.destroyAllWindows()
