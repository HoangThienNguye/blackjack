############## Settings ###############
#
# Description: Everything that differs between the laptop and the
# Raspberry Pi. The Pi is recognised automatically (Linux on an ARM chip);
# set FORCE_PI to True or False to override that.
#

import platform
import sys

FORCE_PI = None   # None = detect automatically

IS_PI = FORCE_PI if FORCE_PI is not None else (
    sys.platform.startswith("linux") and platform.machine() in ("aarch64", "arm64", "armv7l")
)

## Screen
# Waveshare 7 inch HDMI LCD (H): 1024 x 600. The table is drawn at this size.
SCREEN_W = 1024
SCREEN_H = 600
FULLSCREEN = IS_PI          # Pi: table fills the screen
SHOW_CAMERA = not IS_PI     # camera window with recognised cards (laptop only:
                            # on the Pi it would show the dealer's hidden card)

## Camera (USB webcam)
CAMERA_INDEX = 0
CAMERA_SIZE = (640, 480) if IS_PI else (1280, 720)

## Card recognition
# The Pi is much slower: smaller images and fewer frames before a card counts.
IMGSZ = 416 if IS_PI else 640
STABLE_FRAMES = 3 if IS_PI else 6   # frames in a row a card must be seen
GONE_FRAMES = 3 if IS_PI else 5     # frames a counted card must be gone
DRAW_CONF = 0.20                    # boxes drawn from this confidence
REGISTER_CONF = 0.50                # a card only counts from this confidence

## Players
START_PLAYERS = 1

## Buttons (GPIO numbers, not pin numbers). Every button sits between its
## GPIO pin and GND; the Pi's internal pull-up resistor is used.
## One black button = HIT (one more card), one red button = STAND (done).
## Both act for the player whose turn it is.
BUTTON_PINS = {"hit": 21, "stand": 20}   # zwart GPIO21, rood GPIO20
BUTTON_BOUNCE = 0.05   # seconds; ignores contact bounce of a press
