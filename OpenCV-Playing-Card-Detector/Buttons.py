############## GPIO buttons ###############
#
# Description: Reads the one shared hit button and the one shared stand
# button on the Raspberry Pi with gpiozero. They act for whichever player's
# turn it is. A press is put in a queue by gpiozero's own
# thread; the main loop takes them out with poll().
# Without gpiozero (on the laptop) the buttons are simply not available
# and the keyboard keeps working.
#

import queue


class GameButtons:
    def __init__(self, pins, bounce_time=0.05):
        """pins: {"hit": gpio, "stand": gpio}"""
        self.events = queue.Queue()
        self.buttons = []
        self.available = False
        self.error = ""
        try:
            from gpiozero import Button
        except ImportError:
            self.error = "gpiozero niet gevonden: knoppen uit (toetsenbord werkt wel)"
            return
        try:
            for action, gpio in pins.items():
                button = Button(gpio, pull_up=True, bounce_time=bounce_time)
                button.when_pressed = self._make_handler(action)
                self.buttons.append(button)
            self.available = True
        except Exception as exc:   # no GPIO chip, no permission, pin in use, ...
            self.close()
            self.error = "Knoppen konden niet starten: " + str(exc)

    def _make_handler(self, action):
        def handler():
            self.events.put(action)
        return handler

    def poll(self):
        """All presses since the last call, as "hit" or "stand"."""
        presses = []
        while True:
            try:
                presses.append(self.events.get_nowait())
            except queue.Empty:
                return presses

    def close(self):
        for button in self.buttons:
            button.close()
        self.buttons = []
