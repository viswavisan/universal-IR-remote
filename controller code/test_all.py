"""
test_all.py - Complete Hardware Diagnostics & Modular Test Suite
Raspberry Pi Pico Universal IR Remote (Finalized V2 Perfboard Layout)

Hardware Pin Assignment (pcb_design_v2.html):
  1. Direct 7-Set Keypad Matrix (51 Buttons, 15 GPIO Pins on Pico Bottom Header):
     - Rows (7 Outputs, Active-LOW):
         * Row 0 (Set 1, Row 20 Bus): GP12 (Physical Pin 16 @ Q14 ➔ Q20)
         * Row 1 (Set 2, Row 26 Bus): GP11 (Physical Pin 15 @ P14 ➔ P17 ➔ Q17 ➔ Q26)
         * Row 2 (Set 3, Row 32 Bus): GP0  (Physical Pin 1  @ B14 ➔ B32 ➔ C32)
         * Row 3 (Set 4, Row 38 Bus): GP15 (Physical Pin 20 @ U14 ➔ U38 ➔ T38)
         * Row 4 (Set 5, Row 44 Bus): GP8  (Physical Pin 11 @ L14 ➔ L44)
         * Row 5 (Set 6, Rows 50 & 54): GP7 (Physical Pin 10 @ K14 ➔ K50)
         * Row 6 (Set 7, Row 62 Bus): GP3  (Physical Pin 5  @ F14 ➔ F62)
         (GP4 on Physical Pin 6 is completely unassigned/freed)
     - Columns (8 Inputs with Internal Pull-Ups, idle HIGH):
         * Col 0 (Rail B): GP1  (Physical Pin 2  @ C14 ➔ C18 ➔ B18 ➔ B48)
         * Col 1 (Rail D): GP2  (Physical Pin 4  @ E14 ➔ E17 ➔ D17 ➔ D64)
         * Col 2 (Rail G): GP5  (Physical Pin 7  @ H14 ➔ H18 ➔ G18 ➔ G48)
         * Col 3 (Rail I): GP6  (Physical Pin 9  @ J14 ➔ J17 ➔ I17 ➔ I60)
         * Col 4 (Rail N): GP9  (Physical Pin 12 @ M14 ➔ M17 ➔ N17 ➔ N48)
         * Col 5 (Rail P): GP10 (Physical Pin 14 @ O14 ➔ O18 ➔ P18 ➔ P65)
         * Col 6 (Rail S): GP13 (Physical Pin 17 @ R14 ➔ R17 ➔ S17 ➔ S48)
         * Col 7 (Rail U): GP14 (Physical Pin 19 @ T14 ➔ T17 ➔ U17 ➔ U46)

  2. Dedicated IR Optics (Pico Top Header, Physical Pins 21 to 40):
     - IR Transmitter: GP22 (Physical Pin 29 @ M7 ➔ M5 ➔ R1 [220Ω] ➔ M4 ➔ Q1 Base @ M2, 38kHz PWM)
     - Q1 Emitter GND: Pico Pin 28 (GND @ N7 ➔ N2)
     - Dual 940nm LEDs: LED1 @ D1–E1 (R2 22Ω limiter) & LED2 @ H2–I2 (R3 22Ω limiter)
     - IR Receiver   : GP18 (Physical Pin 24 @ R7, Active-LOW Data IN from RX1 OUT @ R2)
     - RX1 Ground    : Pico Pin 23 (GND @ S7 ➔ S2) & Battery GND via S3 ➔ V3 ➔ V1
     - RX1 3.3V Power: Pico Pin 36 (3V3 @ F7 ➔ F6 ➔ K1 ➔ T1 ➔ T2)

  3. Optional Addressable RGB LED Strip (WS2812B / NeoPixel):
     - DIN -> GP16 (Physical Pin 21 @ Perfboard U7)
     - VCC -> 3.3V (Pin 36 @ F7) or VSYS 3.7V (Pin 39 @ C7)
     - GND -> Ground (Pin 23 @ S7)

  4. Power Architecture (3× 3.7V 500mAh Li-Po / Li-ion Battery, Direct Connection):
     - Direct Battery Positive (+) -> Pad A1 (+VSYS IN) ➔ C2 ➔ Pico Pin 39 (VSYS @ C7) & IR LEDs
     - Direct Battery Ground (-)   -> Pad V1 (-BAT GND IN) ➔ V3 ➔ S3 ➔ Pico Pin 23 (GND @ S7)
     - Battery Monitoring          -> GP29 / ADC3 (Internal VSYS/3 divider)
     - External Bench Charging with standalone 3.7V 0.5A charger (Zero onboard switches/ports)
"""

import time
import json
import gc

try:
    import machine
except ImportError:
    machine = None

# =============================================================================
# HARDWARE PIN DEFINITIONS (V2 Finalized)
# =============================================================================
ROW_PINS = [12, 11, 0, 15, 8, 7, 3]
COL_PINS = [1, 2, 5, 6, 9, 10, 13, 14]

KEYPAD_ROWS = tuple(ROW_PINS)
KEYPAD_COLS = tuple(COL_PINS)

ROW_PIN_NAMES = {
    12: "Row 0 / Set 1 (Pin 16 @ Q14 ➔ Q20)",
    11: "Row 1 / Set 2 (Pin 15 @ P14 ➔ Q26)",
    0:  "Row 2 / Set 3 (Pin 1  @ B14 ➔ C32)",
    15: "Row 3 / Set 4 (Pin 20 @ U14 ➔ T38)",
    8:  "Row 4 / Set 5 (Pin 11 @ L14 ➔ L44)",
    7:  "Row 5 / Set 6 (Pin 10 @ K14 ➔ K50)",
    3:  "Row 6 / Set 7 (Pin 5  @ F14 ➔ F62)",
}

COL_PIN_NAMES = {
    1:  "Col 0 / Rail B (Pin 2  @ C14 ➔ B18)",
    2:  "Col 1 / Rail D (Pin 4  @ E14 ➔ D17)",
    5:  "Col 2 / Rail G (Pin 7  @ H14 ➔ G18)",
    6:  "Col 3 / Rail I (Pin 9  @ J14 ➔ I17)",
    9:  "Col 4 / Rail N (Pin 12 @ M14 ➔ N17)",
    10: "Col 5 / Rail P (Pin 14 @ O14 ➔ P18)",
    13: "Col 6 / Rail S (Pin 17 @ R14 ➔ S17)",
    14: "Col 7 / Rail U (Pin 19 @ T14 ➔ U17)",
}

# 7-Set Keymap (Rows 0 to 6 x Cols 0 to 7) - 51 Buttons Active
KEYMAP = [
    ["1",  "5",  "2",  "6",  "3",  "7",  "4",  "8" ],  # Row 0: GP12 (Set 1) -> 1..8
    ["9",  "13", "10", "14", "11", "15", "12", "16"],  # Row 1: GP11 (Set 2) -> 9..16
    ["17", "21", "18", "22", "19", "23", "20", "24"],  # Row 2: GP0  (Set 3) -> 17..24
    ["25", "29", "26", "30", "27", "31", "28", "32"],  # Row 3: GP15 (Set 4) -> 25..32
    ["33", "37", "34", "38", "35", "39", "36", "40"],  # Row 4: GP8  (Set 5) -> 33..40
    ["41", "53", "42", "54", "50", "43", "55", "44"],  # Row 5: GP7  (Set 6) -> 41..44 + D-Pad Left(53), OK(54), Up(50), Right(55)
    [None, "61", None, "58", None, None, "64", None],  # Row 6: GP3  (Set 7) -> Nav: Back(61), Down(58), Menu(64)
]

BUTTON_ROLES = {
    "1":  "Button 1 [POWER / User Key]",
    "2":  "Button 2 [FIXED SYSTEM: LEARN] (Amber)",
    "3":  "Button 3 [FIXED SYSTEM: MODE] (Emerald)",
    "4":  "Button 4 [MUTE]",
    "50": "Button 50 [D-Pad UP]",
    "53": "Button 53 [D-Pad LEFT]",
    "54": "Button 54 [D-Pad OK / ENTER]",
    "55": "Button 55 [D-Pad RIGHT]",
    "58": "Button 58 [D-Pad DOWN]",
    "61": "Button 61 [Nav BACK]",
    "64": "Button 64 [Nav MENU]",
}

PIN_TX_PWM = 22               # GP22 (Physical Pin 29 @ M7) -> 38kHz PWM Transmitter (via R1 220Ω @ M4–M5)
PIN_RX_OUT = 18               # GP18 (Physical Pin 24 @ R7) -> Demodulated Data IN (Active-LOW from RX1 OUT @ R2)
PIN_RGB_LED = 16              # GP16 (Physical Pin 21 @ U7) -> WS2812B NeoPixel DIN
NUM_RGB_LEDS = 8              # 8-pixel addressable strip

# Status LED helper
status_led = None
if machine is not None:
    try:
        status_led = machine.Pin("LED", machine.Pin.OUT)
    except Exception:
        try:
            status_led = machine.Pin(25, machine.Pin.OUT)
        except Exception:
            status_led = None

def blink(times=1, delay_ms=40):
    """Blink the onboard LED for visual confirmation."""
    if status_led:
        for _ in range(times):
            status_led.value(1)
            time.sleep_ms(delay_ms)
            status_led.value(0)
            time.sleep_ms(delay_ms)


def get_button_label(btn_id):
    if not btn_id:
        return "Empty"
    return BUTTON_ROLES.get(str(btn_id), "Button " + str(btn_id))


# =============================================================================
# 1. INDIVIDUAL TEST: 51-BUTTON DIRECT KEYPAD MATRIX
# =============================================================================
def test_keypad():
    """
    Test direct 51-button keypad matrix (7 Sets: Rows GP12, GP11, GP0, GP15, GP8, GP7, GP3).
    Columns: GP1, GP2, GP5, GP6, GP9, GP10, GP13, GP14.
    Tracks pressed buttons and shows live verification counter. Press Ctrl+C to exit.
    """
    print("\n" + "=" * 70)
    print("  [INDIVIDUAL TEST] DIRECT 51-BUTTON MATRIX KEYPAD TESTER")
    print("=" * 70)
    print("Hardware Wiring:")
    print("  Rows (7 Outputs, Active-LOW):")
    for r in ROW_PINS:
        print("    - GP%-2d: %s" % (r, ROW_PIN_NAMES[r]))
    print("  Columns (8 Inputs with Internal Pull-Ups):")
    for c in COL_PINS:
        print("    - GP%-2d: %s" % (c, COL_PIN_NAMES[c]))
    print("-" * 70)
    print("Fixed System Keys (Hardware-Locked):")
    print("  Button 2: [FIXED: LEARN] (Row 0 GP12 x Col 2 GP5) --> Hardcoded IR Learning Trigger")
    print("  Button 3: [FIXED: MODE]  (Row 0 GP12 x Col 4 GP9) --> Hardcoded Appliance Profile Switcher")
    print("-" * 70)

    all_active_buttons = set()
    for r_idx in range(len(KEYMAP)):
        for c_idx in range(len(KEYMAP[r_idx])):
            btn_id = KEYMAP[r_idx][c_idx]
            if btn_id:
                all_active_buttons.add(btn_id)

    total_buttons = len(all_active_buttons)
    print(f"Total Active Buttons on Motherboard: {total_buttons}")
    print("Press each button on the remote to verify! (Press Ctrl+C to stop):\n")

    if machine is None:
        print("[!] Offline mode: machine module not available.")
        return

    # Initialize Rows as Outputs, default HIGH (inactive)
    rows = [machine.Pin(p, machine.Pin.OUT, value=1) for p in ROW_PINS]
    # Initialize Columns as Inputs with internal Pull-Ups
    cols = [machine.Pin(p, machine.Pin.IN, machine.Pin.PULL_UP) for p in COL_PINS]

    verified = set()
    last_pressed = None

    try:
        while True:
            pressed_now = None
            for r_idx, r_pin in enumerate(rows):
                r_pin.value(0)
                time.sleep_us(5)

                for c_idx, c_pin in enumerate(cols):
                    if c_pin.value() == 0:
                        btn_id = KEYMAP[r_idx][c_idx]
                        if btn_id:
                            pressed_now = btn_id
                            break

                r_pin.value(1)
                if pressed_now:
                    break

            if pressed_now and pressed_now != last_pressed:
                verified.add(pressed_now)
                label = get_button_label(pressed_now)
                extra = ""
                if pressed_now == "2":
                    extra = " ==> [FIXED SYSTEM KEY: LEARN - Hardware-locked]"
                elif pressed_now == "3":
                    extra = " ==> [FIXED SYSTEM KEY: MODE - Hardware-locked]"
                elif pressed_now in ("50", "53", "54", "55", "58"):
                    extra = " ==> [D-PAD NAVIGATION KEY]"
                elif pressed_now in ("61", "64"):
                    extra = " ==> [NAVIGATION CONTROL KEY]"

                blink(1, 30)
                print(f"--> [BUTTON PRESSED]: {label:<32}{extra} ({len(verified)}/{total_buttons} verified)")

            last_pressed = pressed_now
            time.sleep_ms(20)

    except KeyboardInterrupt:
        print("\n" + "-" * 70)
        print(f"[+] Keypad test stopped. Verified {len(verified)} of {total_buttons} active buttons.")
        if len(verified) == total_buttons:
            print(">>> ALL 51 BUTTONS VERIFIED 100% OPERATIONAL! <<<")
        print("-" * 70)


# =============================================================================
# 2. INDIVIDUAL TEST: IR LED TRANSMITTER (CAMERA BLINK TEST)
# =============================================================================
def test_ir_led():
    """
    Test IR LED Transmitter on GP22 (Physical Pin 29 @ M7).
    Flashes the IR LEDs (LED1 & LED2) with full-power DC pulses (500ms ON, 400ms OFF)
    so any smartphone camera clearly sees the bright purple flash.
    Press Ctrl+C to exit.
    """
    print("\n" + "=" * 65)
    print("  [INDIVIDUAL TEST] IR LED TRANSMITTER TEST (CAMERA BLINK)")
    print("=" * 65)
    print("Wiring:")
    print("  Drive Line: Pico GP22 (Pin 29 @ M7) ➔ M5 ➔ R1 (220Ω) ➔ M4 ➔ Q1 Base @ M2")
    print("  Ground Line: Pico Pin 28 (GND @ N7) ➔ Q1 Emitter @ N2")
    print("  LED Emitters: Dual 940nm LEDs (LED1 @ D1–E1, LED2 @ H2–I2)")
    print("-" * 65)
    print("Look at the IR LEDs through your smartphone camera (front/selfie camera")
    print("typically has a weaker IR-cut filter and shows the purple glow best!).")
    print("Press Ctrl+C to stop.\n")

    if machine is None:
        print("[!] Offline mode.")
        return

    # Use direct GPIO output (100% duty) for maximum camera visibility
    tx = machine.Pin(PIN_TX_PWM, machine.Pin.OUT)

    count = 1
    try:
        while True:
            tx.value(1)
            if status_led:
                status_led.value(1)
            print(f"  [{count}] IR LEDs: FLASHING ON (100% Power) --> (Look at phone screen)", end="\r")
            time.sleep_ms(500)

            tx.value(0)
            if status_led:
                status_led.value(0)
            time.sleep_ms(400)
            count += 1
    except KeyboardInterrupt:
        tx.value(0)
        if status_led:
            status_led.value(0)
        print("\n[+] IR LED transmitter test stopped.")


# =============================================================================
# 3. INDIVIDUAL TEST: IR RECEIVER (LISTEN TO HOUSEHOLD REMOTES)
# =============================================================================
def test_ir_receiver():
    """
    Test TSOP / VS1838B IR Receiver sensor on GP18 (Physical Pin 24 @ R7).
    Uses hardware interrupts (IRQ) to catch 100% of incoming 38kHz remote pulses.
    Point any household remote (TV, AC) and press any button.
    Press Ctrl+C to exit.
    """
    print("\n" + "=" * 65)
    print("  [INDIVIDUAL TEST] IR RECEIVER TEST (TSOP38238 @ R2, S2, T2 on GP18)")
    print("=" * 65)
    print("Wiring:")
    print("  Pin 1 OUT (Data)   ──> Pad R2 ➔ Pico GP18 (Physical Pin 24 @ R7)")
    print("  Pin 2 GND (Ground) ──> Pad S2 ➔ Pico Pin 23 (GND @ S7) & Battery GND")
    print("  Pin 3 VCC (Power)  ──> Pad T2 ➔ 3.3V (via F7 ➔ F6 ➔ K1 ➔ T1 ➔ T2)")
    print("-" * 65)

    if machine is None:
        print("[!] Offline mode.")
        return

    rx = machine.Pin(PIN_RX_OUT, machine.Pin.IN, machine.Pin.PULL_UP)
    idle = rx.value()
    print(f"Status: Pin GP18 idle state is {'HIGH [OK - Ready]' if idle == 1 else 'LOW [ERROR - Check GND/VCC wiring!]'}")
    print("Hardware interrupt attached to GP18.")
    print("Point ANY TV/AC remote at the sensor (2-10 cm away) and press buttons.")
    print("Press Ctrl+C to stop.\n")

    pulse_count = 0

    def irq_handler(pin):
        nonlocal pulse_count
        pulse_count += 1

    rx.irq(trigger=machine.Pin.IRQ_FALLING, handler=irq_handler)

    burst_num = 1
    last_reported = 0

    try:
        while True:
            if pulse_count > last_reported:
                # Give a moment for the full remote packet to finish transmitting
                time.sleep_ms(80)
                edges = pulse_count - last_reported
                blink(1, 40)
                print(f"  [{burst_num}] SIGNAL RECEIVED! Captured {edges} pulse edges (WORKING!)")
                burst_num += 1
                last_reported = pulse_count
            time.sleep_ms(30)
    except KeyboardInterrupt:
        rx.irq(handler=None)
        print("\n[+] IR receiver test stopped.")


# =============================================================================
# 4. OPTICAL LOOPBACK SELF-TEST (IR LED BLASTS -> RECEIVER VERIFIES)
# =============================================================================
def test_loopback():
    """
    Automated hardware self-test:
    Fires 5 bursts of 38kHz PWM on GP22 and verifies reception on GP18.
    """
    print("\n" + "=" * 65)
    print("  [OPTICAL LOOPBACK SELF-TEST] IR TX (GP22) -> IR RX (GP18)")
    print("=" * 65)

    if machine is None:
        print("[!] Offline mode.")
        return

    rx = machine.Pin(PIN_RX_OUT, machine.Pin.IN, machine.Pin.PULL_UP)
    pwm = machine.PWM(machine.Pin(PIN_TX_PWM))
    pwm.freq(38000)
    pwm.duty_u16(0)

    duty_33 = int(65535 * 0.33)
    detected = 0

    print("Firing 5 test bursts (hold your hand or a reflective card in front of LEDs/Sensor):")
    for i in range(5):
        pwm.duty_u16(duty_33)
        blink(1, 10)
        time.sleep_ms(8)

        rx_val = rx.value()
        pwm.duty_u16(0)
        time.sleep_ms(40)

        if rx_val == 0:
            print(f"  Pulse #{i+1}: [PASS] Receiver detected 38kHz burst!")
            detected += 1
        else:
            print(f"  Pulse #{i+1}: [WAIT] No reflection detected.")

    pwm.deinit()
    print("-" * 65)
    if detected >= 3:
        print(f"  RESULT: >>> SUCCESS ({detected}/5 bursts confirmed)! <<<")
    else:
        print(f"  RESULT: Detected {detected}/5. Try placing white paper 5-10cm in front.")


# =============================================================================
# 5. IR LEARN & INSTANT REPLAY TEST
# =============================================================================
def test_learn_replay():
    """
    Capture a remote signal on GP18, save it, and blast it immediately back on GP22.
    """
    print("\n" + "=" * 65)
    print("  [LEARN & INSTANT REPLAY] CAPTURE & TRANSMIT TEST")
    print("=" * 65)

    from universal_ir import UniversalIR
    ir = UniversalIR(rx_pin=PIN_RX_OUT, tx_pin=PIN_TX_PWM, carrier_freq=38000, duty_percent=33)

    print("Point your household remote at the VS1838B sensor (GP18 @ R2).")
    print("Press a button on your remote NOW to record it...")

    success = ir.learn("test_device", "test_btn", timeout_ms=7000)
    if not success:
        print("[-] Learning timed out. Try holding the remote closer (2-5 cm).")
        return

    pulses = ir.get_code("test_device", "test_btn")
    print(f"\n[+] Successfully captured {len(pulses)} raw microsecond transitions!")
    print("Blasting the signal back 3 times on GP22 (38kHz PWM)...")

    time.sleep_ms(1000)
    for i in range(3):
        print(f"  Transmission #{i+1}...")
        blink(1, 60)
        ir.send("test_device", "test_btn", repeat=1)
        time.sleep_ms(500)

    print("[+] Transmission complete! Target appliance should respond.")


# =============================================================================
# 6. INDIVIDUAL TEST: WS2812B RGB ADDRESSABLE LED STRIP
# =============================================================================
def test_rgb_strip():
    """
    Test WS2812B / NeoPixel addressable RGB LED strip on GP16 (Pin 21 @ U7).
    Demonstrates ambient device colors, transmit flash, learn indicators, and rainbow.
    """
    print("\n" + "=" * 65)
    print("  [INDIVIDUAL TEST] WS2812B RGB ADDRESSABLE LED STRIP TEST")
    print("=" * 65)
    print("Wiring:")
    print("  DIN (Data In)  ──> Pico GP16 (Physical Pin 21 @ Perfboard U7)")
    print("  VCC (Power)    ──> Pico Pin 36 (3V3 @ F7) or Pin 39 (VSYS @ C7)")
    print("  GND (Ground)   ──> Pico Pin 23 (GND @ S7)")
    print("-" * 65)

    from rgb_strip import RGBIndicator
    rgb = RGBIndicator(pin=PIN_RGB_LED, num_leds=NUM_RGB_LEDS, brightness=0.35)

    if not rgb.enabled:
        print("[-] RGB NeoPixel not initialized. (Running in offline/virtual mode)")
        return

    print("[1/5] Running Smooth Rainbow Cycle...")
    rgb.rainbow_cycle(loops=2, speed_ms=6)

    print("[2/5] Demonstrating Appliance Mode Indicator Colors:")
    modes = [("TV", "tv"), ("AC", "ac"), ("SOUNDBAR", "soundbar"), ("PROJECTOR", "projector")]
    for name, mode in modes:
        print(f"      * Mode: [{name}]")
        rgb.set_mode(mode)
        time.sleep_ms(700)

    print("[3/5] Simulating IR Transmit Flash (Emerald Green Pulse)...")
    for _ in range(3):
        rgb.flash_tx(80)
        time.sleep_ms(300)

    print("[4/5] Simulating Handheld Learning Indicators:")
    print("      * Step 1: Destination Key Selected (Pulsing Amber)")
    rgb.show_learn_step1()
    time.sleep_ms(1200)

    print("      * Step 2: Listening for Remote Signal (Flashing Magenta)")
    rgb.show_learn_step2()
    time.sleep_ms(1200)

    print("      * Step 3: Success Cascade Sweep (Bright Green)")
    rgb.flash_success()
    time.sleep_ms(800)

    print("      * Step 4: Error/Timeout Alert (Red Strobe)")
    rgb.flash_error()
    time.sleep_ms(800)

    print("[5/5] Re-establishing TV Ambient Backlight...")
    rgb.set_mode("tv")
    print("[+] RGB Addressable LED Strip Test Completed Successfully!")


# =============================================================================
# 7. BATTERY & POWER SUBSYSTEM TEST (3.7V 500mAh LI-PO / LI-ION)
# =============================================================================
def test_battery():
    """Test 500mAh Battery Voltage & Charge Level via Pico internal ADC3 (GP29 / VSYS)."""
    print("\n" + "-" * 60)
    print(">>> Testing 3.7V 500mAh Li-Po / Li-ion Battery & VSYS via ADC (GP29)...")
    print("-" * 60)
    if machine is None:
        print("[!] MicroPython 'machine' module not available (host simulation mode).")
        print("    Simulated 500mAh Battery: 3.85V (Approx. 65% capacity)")
        return

    try:
        # Pico RP2040 internal ADC3 (GPIO 29) measures VSYS divided by 3
        adc = machine.ADC(29)
        raw = adc.read_u16()
        voltage = raw * 3.3 / 65535 * 3
        # 1S Li-ion/Li-Po voltage profile: 4.2V = 100%, 3.7V = ~50%, 3.2V = ~5%, <3.0V = Cutoff
        pct = max(0, min(100, int((voltage - 3.2) / (4.2 - 3.2) * 100)))

        print(f"[+] Raw ADC (16-bit):                {raw}")
        print(f"[+] Measured VSYS / Battery Voltage: {voltage:.2f} V")
        print(f"[+] Estimated 500mAh Charge Level:  {pct}%")

        if voltage > 4.25:
            print("[+] Status: [CHARGING] External Bench Charger or USB connected.")
        elif voltage >= 3.70:
            print("[+] Status: [HEALTHY] Normal operating voltage (3.7V - 4.2V).")
        elif voltage >= 3.30:
            print("[!] Status: [LOW BATTERY] Voltage < 3.7V. Recharging/swapping cell recommended.")
        else:
            print("[!] Status: [CRITICAL] Voltage < 3.3V. Swap with fresh 500mAh pack!")
    except Exception as e:
        print(f"[-] Error reading battery voltage on GP29: {e}")


# =============================================================================
# 8. ALL-IN-ONE AUTOMATED PRE-FLIGHT DIAGNOSTICS
# =============================================================================
def test_all_hardware():
    """Run non-interactive hardware checks sequentially."""
    print("\n" + "#" * 65)
    print("  RUNNING COMPLETE HARDWARE DIAGNOSTICS (V2 PERFBOARD)")
    print("#" * 65)

    print("\n>>> Step 1/4: Checking 500mAh Battery & VSYS Voltage...")
    test_battery()

    print("\n>>> Step 2/4: Checking Onboard Pico LED Status Indicator...")
    blink(3, 80)
    print("    [+] Onboard Pico LED verified (3 confirmation blinks).")

    print("\n>>> Step 3/4: Checking Optical Loopback (GP22 -> GP18)...")
    test_loopback()

    print("\n>>> Step 4/4: Checking 51-Button Keypad Matrix...")
    print("Press Ctrl+C anytime to finish.")
    test_keypad()


# =============================================================================
# INTERACTIVE TEST MENU
# =============================================================================
def print_menu():
    print("\n" + "=" * 65)
    print("      RASPBERRY PI PICO HARDWARE TEST SUITE (V2 FINALIZED)")
    print("=" * 65)
    print("  1. Test 51-Button Keypad Matrix (51 Buttons, LEARN, MODE, D-Pad)")
    print("  2. Test IR LED Transmitter (Camera Flash on GP22 via R1)")
    print("  3. Test IR Receiver Sensor (Listen to Remotes on GP18)")
    print("  4. Optical Loopback Self-Test (GP22 TX -> GP18 RX)")
    print("  5. IR Learn & Instant Replay Test")
    print("  6. Test WS2812B RGB Addressable LED Strip (GP16 - Optional)")
    print("  7. Test 500mAh Battery Voltage via Pico ADC (GP29 / VSYS)")
    print("  8. Run Full Automated Diagnostics")
    print("  0. Exit")
    print("=" * 65)

def main():
    while True:
        print_menu()
        try:
            choice = input("Select test [0-8]: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if choice == "1":
            test_keypad()
        elif choice == "2":
            test_ir_led()
        elif choice == "3":
            test_ir_receiver()
        elif choice == "4":
            test_loopback()
        elif choice == "5":
            test_learn_replay()
        elif choice == "6":
            test_rgb_strip()
        elif choice == "7":
            test_battery()
        elif choice == "8":
            test_all_hardware()
        elif choice == "0":
            print("\nDiagnostics complete. Exiting.")
            break
        else:
            print("[-] Invalid selection. Enter 0 to 8.")

if __name__ == "__main__":
    main()
