"""
keypad.py - Direct Keypad Matrix Driver for Raspberry Pi Pico (RP2040)
Scans 51 tactile buttons across 7 Sets using 7 Row GPIOs and 8 Column GPIOs.
Fully matched to the finalized V2 22x65 Perfboard Layout (pcb_design_v2.html).

Wiring (15 GPIO Pins on Pico Bottom Header):
  Rows (7 Output Pins, active-LOW):
    - Row 0 (Set 1, Row 20 Bus): GP12 (Pin 16)
    - Row 1 (Set 2, Row 26 Bus): GP11 (Pin 15)
    - Row 2 (Set 3, Row 32 Bus): GP0  (Pin 1)
    - Row 3 (Set 4, Row 38 Bus): GP15 (Pin 20)
    - Row 4 (Set 5, Row 44 Bus): GP8  (Pin 11)
    - Row 5 (Set 6, Rows 50 & 54 Buses): GP7 (Pin 10)
    - Row 6 (Set 7, Row 62 Bus): GP3  (Pin 5)
    (Note: GP4 on Pin 6 is completely unassigned/freed)

  Cols (8 Input Pins with Internal Pull-Ups, idle HIGH):
    - Col 0 (Col B Rail): GP1  (Pin 2)
    - Col 1 (Col D Rail): GP2  (Pin 4)
    - Col 2 (Col G Rail): GP5  (Pin 7)
    - Col 3 (Col I Rail): GP6  (Pin 9)
    - Col 4 (Col N Rail): GP9  (Pin 12)
    - Col 5 (Col P Rail): GP10 (Pin 14)
    - Col 6 (Col S Rail): GP13 (Pin 17)
    - Col 7 (Col U Rail): GP14 (Pin 19)

Dedicated System Keys:
  - Button 2: LEARN (Row 20 GP12 x Col G GP5)
  - Button 3: MODE  (Row 20 GP12 x Col N GP9)
"""

try:
    import machine
except ImportError:
    machine = None

import time

# 7-Set Keymap (Rows 0 to 6 x Cols 0 to 7)
DEFAULT_KEYMAP = [
    ["1",  "5",  "2",  "6",  "3",  "7",  "4",  "8" ],  # Row 0: GP12 (Set 1) -> Upper: 1..4 | Lower: 5..8
    ["9",  "13", "10", "14", "11", "15", "12", "16"],  # Row 1: GP11 (Set 2) -> Upper: 9..12 | Lower: 13..16
    ["17", "21", "18", "22", "19", "23", "20", "24"],  # Row 2: GP0  (Set 3) -> Upper: 17..20 | Lower: 21..24
    ["25", "29", "26", "30", "27", "31", "28", "32"],  # Row 3: GP15 (Set 4) -> Upper: 25..28 | Lower: 29..32
    ["33", "37", "34", "38", "35", "39", "36", "40"],  # Row 4: GP8  (Set 5) -> Upper: 33..36 | Lower: 37..40
    ["41", "53", "42", "54", "50", "43", "55", "44"],  # Row 5: GP7  (Set 6) -> 41, 53(L), 42, 54(OK), 50(U@Col N), 43(@Col P), 55(R@Col S), 44(@Col U)
    [None, "61", None, "58", None, None, "64", None],  # Row 6: GP3  (Set 7) -> Nav: 61(Back@Col D), 58(Down@Col I), 64(Menu@Col S)
]

DEFAULT_KEYMAP_8X8 = DEFAULT_KEYMAP

DEFAULT_ROW_PINS = (12, 11, 0, 15, 8, 7, 3)
DEFAULT_COL_PINS = (1, 2, 5, 6, 9, 10, 13, 14)


class KeypadMatrix8x8:
    """
    Direct GPIO Keypad Matrix Scanner (51 buttons across 7 Sets, 7 Rows x 8 Cols).
    - Rows are driven LOW one at a time.
    - Cols are sampled with RP2040 internal pull-up resistors (Active-LOW).
    - Stateful debouncing: triggers ONCE per physical button press (leading edge).
    - Requires button release before the same key can trigger again, or
      provides hold-to-repeat for long continuous presses (>550ms).
    """

    def __init__(self, row_pins=DEFAULT_ROW_PINS, col_pins=DEFAULT_COL_PINS,
                 keymap=None, debounce_ms=40, hold_repeat_ms=550):
        self.row_pin_nums = list(row_pins)
        self.col_pin_nums = list(col_pins)
        self.keymap = keymap if keymap is not None else DEFAULT_KEYMAP_8X8
        self.debounce_ms = debounce_ms
        self.hold_repeat_ms = hold_repeat_ms

        self.rows = []
        self.cols = []

        if machine is not None:
            # Initialize Rows as Outputs (idle HIGH)
            self.rows = [machine.Pin(p, machine.Pin.OUT, value=1) for p in self.row_pin_nums]
            # Initialize Cols as Inputs with internal Pull-Up resistors (idle HIGH)
            self.cols = [machine.Pin(p, machine.Pin.IN, machine.Pin.PULL_UP) for p in self.col_pin_nums]

        self.last_press_time = 0
        self.current_key = None
        self.key_reported = False

    def get_raw_key(self):
        """Scan matrix immediately and return the raw key currently contacting, or None."""
        if machine is None:
            return None

        for r_idx, row_pin in enumerate(self.rows):
            row_pin.value(0)
            time.sleep_us(5)

            detected = None
            for c_idx, col_pin in enumerate(self.cols):
                if col_pin.value() == 0:
                    detected = self.keymap[r_idx][c_idx]
                    break

            row_pin.value(1)
            if detected is not None:
                return detected

        return None

    def is_pressed(self):
        """Return True if any button is currently physically held down."""
        return self.get_raw_key() is not None

    def scan(self):
        """
        Scan matrix and return the pressed button string (e.g. '1', '2', ..., '64').
        Returns the key ONCE on initial press.
        Ignores button hold until held > hold_repeat_ms (550ms), and filters release bounce.
        Returns None when no new press event occurs.
        """
        if machine is None:
            return None

        now = time.ticks_ms()
        raw_key = self.get_raw_key()

        # Case 1: No key is currently contacting (Button is RELEASED)
        if raw_key is None:
            if self.current_key is not None:
                if time.ticks_diff(now, self.last_press_time) >= self.debounce_ms:
                    self.current_key = None
                    self.key_reported = False
            return None

        # Case 2: New key pressed (different from previous)
        if raw_key != self.current_key:
            self.current_key = raw_key
            self.last_press_time = now
            self.key_reported = True
            return raw_key

        # Case 3: Same key is still physically held down
        if not self.key_reported:
            if time.ticks_diff(now, self.last_press_time) >= self.debounce_ms:
                self.key_reported = True
                return self.current_key
        else:
            # Already reported this press. Only repeat if held continuously > hold_repeat_ms
            if self.hold_repeat_ms and time.ticks_diff(now, self.last_press_time) >= self.hold_repeat_ms:
                self.last_press_time = now - (self.hold_repeat_ms - 200)  # Subsequent repeats every 200ms
                return self.current_key

        return None


# Backward-compatible aliases
KeypadMatrix4x4 = KeypadMatrix8x8
KeypadMatrix = KeypadMatrix8x8

def create_keypad(row_pins=DEFAULT_ROW_PINS, col_pins=DEFAULT_COL_PINS, keymap=None):
    """Factory helper to instantiate the direct 8x8 matrix keypad."""
    return KeypadMatrix8x8(row_pins=row_pins, col_pins=col_pins, keymap=keymap)
