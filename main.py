"""
main.py - Universal IR Remote Controller for Raspberry Pi Pico (RP2040)
Direct 8x8 Keypad Matrix (51 Buttons, 4.5mm 3x2 Holes) + Dedicated IR TX/RX Optics
3.7V 500mAh Rechargeable Battery (Direct Motherboard Connection, No Switch)
Internal Pico LED Status Feedback (Zero External RGB Dependencies)
Finalized V2 22x65 Perfboard Architecture (pcb_design_v2.html).

Hardware Pin Assignment Summary:
  1. Horizontal Pico (90° Rotated): Rows 5 to 12 (Cols B–U).
  2. Direct 7-Set Keypad Matrix (15 GPIOs on Pico Bottom Header, Physical Pins 1 to 20):
       - Rows (7 Outputs, active-LOW):
           * Row 0 -> GP12 (Physical Pin 16 @ Q14 ➔ Q20 ➔ Row 20 Bus)
           * Row 1 -> GP11 (Physical Pin 15 @ P14 ➔ P17 ➔ Q17 ➔ Q26 ➔ Row 26 Bus)
           * Row 2 -> GP0  (Physical Pin 1  @ B14 ➔ B32 ➔ C32 ➔ Row 32 Bus)
           * Row 3 -> GP15 (Physical Pin 20 @ U14 ➔ U38 ➔ T38 ➔ Row 38 Bus)
           * Row 4 -> GP8  (Physical Pin 11 @ L14 ➔ L44 ➔ Row 44 Bus)
           * Row 5 -> GP7  (Physical Pin 10 @ K14 ➔ K50 ➔ Row 50 Bus & K54 ➔ Row 54 Bus)
           * Row 6 -> GP3  (Physical Pin 5  @ F14 ➔ F62 ➔ Row 62 Bus)
           (Note: GP4 on Pin 6 is completely unassigned/freed)
       - Columns (8 Inputs with Internal Pull-Ups, idle HIGH):
           * Col 0 (Rail B) -> GP1  (Physical Pin 2  @ C12 ➔ C16 ➔ B16 ➔ B63)
           * Col 1 (Rail D) -> GP2  (Physical Pin 4  @ E12 ➔ D15)
           * Col 2 (Rail G) -> GP5  (Physical Pin 7  @ H12 ➔ H16 ➔ G16 ➔ G63)
           * Col 3 (Rail I) -> GP6  (Physical Pin 9  @ J12 ➔ I15)
           * Col 4 (Rail N) -> GP9  (Physical Pin 12 @ M12 ➔ M15 ➔ N15 ➔ N63)
           * Col 5 (Rail P) -> GP10 (Physical Pin 14 @ O12 ➔ O16 ➔ P16 ➔ P63)
           * Col 6 (Rail S) -> GP13 (Physical Pin 17 @ R12 ➔ R15 ➔ S15 ➔ S63)
           * Col 7 (Rail U) -> GP14 (Physical Pin 19 @ T12 ➔ T15 ➔ U15 ➔ U63)

  3. Dedicated IR Optical Transceivers (Pico Top Header, Physical Pins 21 to 40):
       - IR Transmitter (Dual 940nm LEDs + 2N2222 Q1 + R1 220Ω @ M4–M5):
           * SIG -> GP22 (Physical Pin 29 @ M7 ➔ M5 ➔ R1 ➔ M4 ➔ Q1 Base @ M2, 38kHz PWM)
           * GND -> Pico Pin 28 (GND @ N7 ➔ Q1 Emitter @ N2)
           * VSYS -> Battery 3.7V via Pad A1/A2, limited by R2 (B1–C1) & R3 (F2–G2)
       - IR Demodulating Receiver (VS1838B / TSOP @ R2, S2, T2):
           * DAT -> GP18 (Physical Pin 24 @ R7, Active-LOW from RX1 OUT @ R2)
           * GND -> Pico Pin 23 (GND @ S7) & Battery GND via S3 ➔ V3 ➔ V1
           * VCC -> Pico Pin 36 (3.3V System Rail @ F7 ➔ F6 ➔ K1 ➔ T1 ➔ T2)

  4. Power Supply (3x 3.7V 500mAh Li-Po / Li-ion Battery, Direct Connection):
       - Battery (+) Red Lead -> Motherboard Pad A1 (+VSYS IN) ➔ Pico Pin 39 (VSYS @ C7 via C2 ➔ C7)
       - Battery (-) Black Lead -> Motherboard Pad V1 (-BAT GND IN) ➔ V3 ➔ S3 ➔ Pico Pin 23 (GND @ S7)
       - External Bench Charging with standalone 3.7V 0.5A charger (Zero onboard switches/ports)
       - Battery Monitoring -> GP29 / ADC3 (Internal VSYS/3 divider)

  5. Status Feedback:
       - Pico Onboard LED ("LED" on Pico W / GP25 on standard Pico).
       - Zero external RGB strip required.

  6. Fixed System Buttons (Hardware-locked & Immutable):
       - Button 2 = LEARN (Amber Cap): Fixed Trigger for Handheld IR Learning
       - Button 3 = MODE  (Emerald Cap): Fixed Appliance Profile Switcher
       * Buttons 2 & 3 CANNOT be changed or overwritten!
       * All other 49 buttons (Button 1, and Buttons 4 to 64) can be programmed/learned freely.
"""

try:
    import machine
except ImportError:
    machine = None
import time
import sys
from universal_ir import UniversalIR
from keypad import KeypadMatrix8x8, create_keypad, DEFAULT_KEYMAP_8X8

# =============================================================================
# PIN CONFIGURATION (V2 Layout)
# =============================================================================
PIN_IR_TX = 22       # GP22 (Physical Pin 29 @ M7) -> 38kHz PWM Transmitter
PIN_IR_RX = 18       # GP18 (Physical Pin 24 @ R7) -> Demodulated Data IN (Active-LOW from R2)

# Direct Keypad Matrix (7 Rows × 8 Cols, 51 active buttons)
KEYPAD_ROWS = (12, 11, 0, 15, 8, 7, 3)
KEYPAD_COLS = (1, 2, 5, 6, 9, 10, 13, 14)

# Supported Appliances
SUPPORTED_DEVICES = ["tv", "ac", "soundbar", "projector"]
current_device_index = 0

# =============================================================================
# BUTTON DEFINITIONS & SYSTEM LOCKS
# =============================================================================
# Fixed System Buttons (IMMUTABLE: Cannot be overwritten or selected for learning)
FIXED_SYSTEM_BUTTONS = {
    "2": "LEARN",  # Dedicated Handheld IR Learning Trigger
    "3": "MODE",   # Dedicated Appliance Profile Switcher
}

# Optional Friendly Aliases for standard remote functions.
BUTTON_ALIASES = {
    "1": "power",
    "4": "mute",
    "5": "up",
    "6": "down",
    "7": "left",
    "8": "right",
    "9": "ok",
    "10": "vol_up",
    "11": "vol_down",
    "12": "ch_up",
    "13": "ch_down",
    "14": "back",
    "15": "home",
    "16": "menu",
}

# On-board LED indicator (Pico W uses "LED", standard Pico uses GP25)
status_led = None
if machine is not None:
    try:
        status_led = machine.Pin("LED", machine.Pin.OUT)
    except Exception:
        try:
            status_led = machine.Pin(25, machine.Pin.OUT)
        except Exception:
            status_led = None

def led_blink(times=1, delay_ms=50):
    """Blink the Pico onboard LED to provide crisp tactile feedback."""
    if status_led:
        for _ in range(times):
            status_led.value(1)
            time.sleep_ms(delay_ms)
            status_led.value(0)
            time.sleep_ms(delay_ms)

def wait_for_key_press(keypad, timeout_ms=8000):
    """Wait for any keypress on the keypad with timeout."""
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
        k = keypad.scan()
        if k:
            return k
        low_power_sleep(15)
    return None


# =============================================================================
# ULTRA-LOW-POWER BATTERY OPTIMIZATIONS (RP2040 Eco Engine)
# =============================================================================
FREQ_TURBO = 125_000_000   # 125 MHz: Full clock for microsecond-precise IR TX/RX
FREQ_IDLE = 24_000_000     # 24 MHz: Ultra-low power idle scanning (~4.5mA)
STANDBY_TIMEOUT_MS = 15000 # 15 seconds: Inactivity threshold before deep standby

def set_cpu_freq(hz):
    """Dynamically scale CPU clock speed to minimize battery drain."""
    if machine is not None and hasattr(machine, 'freq'):
        try:
            machine.freq(hz)
        except Exception:
            try:
                machine.freq(48_000_000)  # Safe 48MHz fallback
            except Exception:
                pass

def disable_wifi_power():
    """Explicitly shut down CYW43 Wi-Fi radio on Pico W to eliminate 15-25mA idle draw."""
    try:
        import network
        for if_mode in (network.STA_IF, network.AP_IF):
            wlan = network.WLAN(if_mode)
            if wlan.active():
                wlan.active(False)
    except Exception:
        pass

def low_power_sleep(ms=20):
    """Pause CPU execution using hardware lightsleep instead of busy-wait."""
    if machine is not None and hasattr(machine, 'lightsleep'):
        try:
            machine.lightsleep(ms)
            return
        except Exception:
            pass
    time.sleep_ms(ms)

def standby_sleep_until_key(keypad):
    """
    Ultra-low-power standby mode when remote is unused:
    - Drops CPU clock to 24 MHz.
    - Sets all matrix rows LOW.
    - Enters lightsleep(100) loop until any button contacts.
    - Standby power draw drops to ~1.0 - 1.5 mA (weeks of battery life!).
    """
    if machine is None or not hasattr(keypad, 'rows') or not hasattr(keypad, 'cols'):
        time.sleep_ms(100)
        return

    set_cpu_freq(FREQ_IDLE)

    # Drive all rows LOW so any switch contact pulls its column LOW
    for r in keypad.rows:
        r.value(0)

    # Low-power loop: sleep in 100ms chunks until any button is pressed
    while True:
        button_pressed = False
        for c in keypad.cols:
            if c.value() == 0:
                button_pressed = True
                break

        if button_pressed:
            break

        try:
            machine.lightsleep(100)
        except Exception:
            time.sleep_ms(100)

    # Restore rows to idle HIGH
    for r in keypad.rows:
        r.value(1)

    # Boost back to 125 MHz for active operation
    set_cpu_freq(FREQ_TURBO)


# =============================================================================
# KEYPAD REMOTE CONTROLLER ENGINE
# =============================================================================
def handle_keypad_matrix(ir):
    """
    Monitor direct 8x8 Keypad Matrix (51 buttons).
    - Button 2 (LEARN): Fixed system key to record new codes into flash.
    - Button 3 (MODE):  Fixed system key to cycle target appliances.
    - All other buttons: Transmit learned signal or learn a new one.
    """
    global current_device_index
    keypad = create_keypad(row_pins=KEYPAD_ROWS, col_pins=KEYPAD_COLS)

    print("\n" + "=" * 70)
    print("      RASPBERRY PI PICO UNIVERSAL IR REMOTE (51 BUTTON MATRIX)")
    print("=" * 70)
    print("Hardware Configuration (Finalized V2 Perfboard):")
    print(f"  Rows (7x) -> GP12, GP11, GP0, GP15, GP8, GP7, GP3")
    print(f"  Cols (8x) -> GP1, GP2, GP5, GP6, GP9, GP10, GP13, GP14")
    print(f"  Optics    -> IR RX @ GP18 (Pin 24) | IR TX @ GP22 (Pin 29)")
    print(f"  Indicator -> Onboard Pico LED")
    print("-" * 70)
    print("Fixed System Buttons (IMMUTABLE - CANNOT BE OVERWRITTEN):")
    print("  [ Btn 02: LEARN (Amber Cap) ]  -->  Fixed Handheld IR Learning Trigger")
    print("  [ Btn 03: MODE  (Green Cap) ]  -->  Fixed Appliance Switcher")
    print("-" * 70)
    print("Programmable Buttons (49 Total):")
    print("  Button 01, and Buttons 04 through 64 are ALL available for IR learning.")
    print("=" * 70)
    active_dev = SUPPORTED_DEVICES[current_device_index]
    print(f"Active Device: [{active_dev.upper()}] (Profile #{current_device_index + 1})")
    led_blink(current_device_index + 1, 80)
    print(">>> REMOTE IS READY! Press any button on the remote... <<<")
    print(">>> Press Button 2 anytime to LEARN a remote button. <<<\n")

    last_activity_time = time.ticks_ms()

    try:
        while True:
            # If idle for >15s, drop to 24MHz and sleep in ultra-low power mode until a key is touched
            if time.ticks_diff(time.ticks_ms(), last_activity_time) > STANDBY_TIMEOUT_MS:
                standby_sleep_until_key(keypad)
                last_activity_time = time.ticks_ms()

            key = keypad.scan()
            if key:
                last_activity_time = time.ticks_ms()
                set_cpu_freq(FREQ_TURBO)  # 125 MHz boost for instant IR TX/RX execution
                # =============================================================
                # FIXED BUTTON 2: HANDHELD LEARN TRIGGER (IMMUTABLE)
                # =============================================================
                if key == "2":
                    active_dev = SUPPORTED_DEVICES[current_device_index]
                    print("\n" + "=" * 65)
                    print(f"  [LEARN MODE ACTIVATED] Target Device: [{active_dev.upper()}]")
                    print("  STEP 1: Press the button (1, 4..64) where you want to store the signal.")
                    print("  * Note: Button 2 (LEARN) and Button 3 (MODE) are fixed and cannot be changed.")
                    print("=" * 65)
                    led_blink(2, 60)

                    # Step 1: Wait for destination key to store
                    target_key = wait_for_key_press(keypad, timeout_ms=9000)

                    # Check for timeout or cancel
                    if not target_key:
                        print("[-] Canceled: Timed out waiting for destination key.")
                        print("    Returning to normal remote mode.\n")
                        led_blink(1, 150)
                        continue

                    # STRICT IMMUTABILITY CHECK: Reject Button 2 or Button 3
                    if target_key in FIXED_SYSTEM_BUTTONS:
                        sys_btn_role = FIXED_SYSTEM_BUTTONS[target_key]
                        print("\n" + "!" * 65)
                        print(f"  [-] REJECTED: Button [{target_key}] is a FIXED SYSTEM BUTTON ({sys_btn_role})!")
                        print(f"      Button {target_key} is permanently locked and CANNOT be overwritten.")
                        print("      Please pick any other button: Button 1, or Buttons 4 through 64.")
                        print("!" * 65 + "\n")
                        led_blink(4, 40)
                        continue

                    # Determine naming for the learnable button
                    alias = BUTTON_ALIASES.get(target_key)
                    btn_id = f"btn_{target_key}"
                    label = f"Button [{target_key}] ({alias})" if alias else f"Button [{target_key}]"

                    print("\n" + "=" * 65)
                    print(f"  STEP 2: SIGNAL MATCHING FOR {label}")
                    print(f"  Target Device: [{active_dev.upper()}]")
                    print("  Instructions : Point original remote at the TSOP IR sensor (GP18)")
                    print("                 and press the button NOW!")
                    print("  Waiting for 38kHz infrared pulses (timeout in 7 seconds)...")
                    print("=" * 65)

                    if status_led:
                        status_led.value(1)

                    # Step 2: Signal Matching / Capture IR pulses
                    pulses = ir.capture_raw(timeout_ms=7000)
                    if status_led:
                        status_led.value(0)

                    if pulses and len(pulses) >= 4:
                        # Save under btn_id (e.g. btn_1, btn_4) and also alias if exists
                        ir.save_code(active_dev, btn_id, pulses)
                        if alias:
                            ir.save_code(active_dev, alias, pulses)

                        print("\n" + "*" * 65)
                        print(f"  [+] SIGNAL MATCHED & SAVED SUCCESSFULLY!")
                        print(f"  Device Name    : [{active_dev.upper()}]")
                        print(f"  Assigned Key   : {label}")
                        print(f"  Captured Pulses: {len(pulses)} raw microsecond transitions")
                        print(f"  Storage Keys   : '{btn_id}'" + (f" and '{alias}'" if alias else ""))
                        print(f"  Storage Status : Permanently saved in flash (ir_codes.json)")
                        print("*" * 65)
                        print(f"  --> Press Button [{target_key}] anytime to transmit this signal!\n")

                        led_blink(3, 80)
                        time.sleep_ms(300)
                    else:
                        print("\n[-] SIGNAL MATCHING TIMEOUT: No valid IR signal detected.")
                        print("    Tips:")
                        print("      - Point remote 2-5 cm directly in front of the GP18 receiver.")
                        print("      - Press Button 2 anytime to try again.\n")
                        led_blink(2, 200)
                        time.sleep_ms(300)

                # =============================================================
                # FIXED BUTTON 3: APPLIANCE MODE SWITCHER (IMMUTABLE)
                # =============================================================
                elif key == "3":
                    current_device_index = (current_device_index + 1) % len(SUPPORTED_DEVICES)
                    active_dev = SUPPORTED_DEVICES[current_device_index]
                    print(f"\n[MODE BUTTON 3] Target Device Switched to: ---> [{active_dev.upper()}] <---")
                    # Blink onboard LED: 1x for TV, 2x for AC, 3x for Soundbar, 4x for Projector
                    led_blink(current_device_index + 1, 80)

                # =============================================================
                # ALL OTHER BUTTONS: TRANSMIT LEARNED SIGNAL
                # =============================================================
                else:
                    active_dev = SUPPORTED_DEVICES[current_device_index]
                    alias = BUTTON_ALIASES.get(key)
                    btn_id = f"btn_{key}"
                    label = f"Button [{key}] ({alias})" if alias else f"Button [{key}]"

                    # Check if learned signal exists under btn_id or alias
                    action_to_send = None
                    if ir.get_code(active_dev, btn_id):
                        action_to_send = btn_id
                    elif alias and ir.get_code(active_dev, alias):
                        action_to_send = alias

                    if action_to_send:
                        print(f"[*] Pressed {label} ➜ Transmitting '{active_dev}.{action_to_send}'...")
                        if status_led:
                            status_led.value(1)
                        ir.send(active_dev, action_to_send, repeat=1)
                        if status_led:
                            status_led.value(0)
                        print(f"    [+] Transmitted 38kHz signal for {label} successfully!")
                    else:
                        print(f"[*] Pressed {label}")
                        print(f"    [-] NOTICE: Button [{key}] has not been programmed for '{active_dev}' yet.")
                        print(f"        -> Press Button 2 (LEARN) on the remote to program it now!")
                        led_blink(2, 40)

            # Low-power hardware lightsleep between matrix scans (saves CPU energy)
            low_power_sleep(20)
    except KeyboardInterrupt:
        print("\n[!] Exited Keypad Remote Mode. Entering Serial CLI Loop...")
        cli_loop(ir)


# =============================================================================
# INTERACTIVE CLI & MENUS
# =============================================================================
def print_banner():
    print("=" * 60)
    print("      RASPBERRY PI PICO - UNIVERSAL IR REMOTE")
    print("=" * 60)
    print("Available Commands:")
    print("  learn <device> <button>   - Record IR signal for a button")
    print("  send <device> <button>    - Transmit a stored IR signal")
    print("  repeat <dev> <btn> <n>    - Send command n times (e.g. vol_up 5)")
    print("  list                      - View all learned devices & buttons")
    print("  delete <device> [button]  - Remove a button or entire device")
    print("  test-ir                   - Test IR LED connection & loopback")
    print("  keypad                    - Start 51-Button Keypad Remote")
    print("  help                      - Show this command list")
    print("=" * 60)
    print("System Rules:")
    print("  - Button 2 (LEARN) & Button 3 (MODE) are FIXED SYSTEM BUTTONS.")
    print("  - Buttons 1, and 4 to 64 are all fully programmable.")
    print("=" * 60)

def cli_loop(ir):
    """Main interactive serial loop."""
    print_banner()

    while True:
        try:
            line = input("\nIR-Remote> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if not line:
            continue

        parts = line.split()
        cmd = parts[0].lower()

        if cmd == "help":
            print_banner()

        elif cmd == "learn":
            if len(parts) < 3:
                print("Usage: learn <device> <button>  (e.g., learn tv 1, learn tv power, learn tv 45)")
                continue
            device = parts[1]
            button = parts[2].lower()

            # Protect fixed system buttons 2 and 3
            if button in ("2", "3", "btn_2", "btn_3", "learn", "mode"):
                print(f"[-] ERROR: '{button}' is a FIXED SYSTEM BUTTON and cannot be overwritten.")
                print("    All other buttons (Buttons 1, and 4 to 64) can be programmed freely.")
                continue

            # Standardize button storage key
            storage_key = button
            if button.isdigit():
                storage_key = f"btn_{button}"

            if status_led:
                status_led.value(1)
            success = ir.learn(device, storage_key)
            if status_led:
                status_led.value(0)
            if success:
                led_blink(3, 60)
            else:
                led_blink(2, 150)

        elif cmd == "send":
            if len(parts) < 3:
                print("Usage: send <device> <button>  (e.g., send tv 1, send tv power)")
                continue
            device = parts[1]
            button = parts[2].lower()

            action = button
            if button.isdigit():
                btn_id = f"btn_{button}"
                alias = BUTTON_ALIASES.get(button)
                if ir.get_code(device, btn_id):
                    action = btn_id
                elif alias and ir.get_code(device, alias):
                    action = alias
                else:
                    action = btn_id

            if status_led:
                status_led.value(1)
            ir.send(device, action, repeat=1)
            if status_led:
                status_led.value(0)

        elif cmd in ("test", "test-ir"):
            print(f"\n[*] Testing IR LED connection on GP{PIN_IR_TX} (Pin 29)...")
            detected_count = 0
            for i in range(5):
                ir.tx_pwm.duty_u16(ir.duty_on)
                if status_led:
                    status_led.value(1)
                time.sleep_ms(8)
                rx_val = ir.rx_pin.value()
                ir.tx_pwm.duty_u16(0)
                if status_led:
                    status_led.value(0)
                time.sleep_ms(35)

                if rx_val == 0:
                    print(f"  Pulse #{i+1}: [PASS] IR received! (LEDs firing & receiver detected signal)")
                    detected_count += 1
                else:
                    print(f"  Pulse #{i+1}: [SENT] 38kHz burst sent")

            if detected_count > 0:
                print(f"[+] Result: SUCCESS ({detected_count}/5 pulses confirmed by receiver).")
            else:
                print("[-] Result: No loopback detected. Ensure optics can see each other.")

        elif cmd == "repeat":
            if len(parts) < 4:
                print("Usage: repeat <device> <button> <count>  (e.g., repeat tv 1 5)")
                continue
            device = parts[1]
            button = parts[2].lower()
            try:
                count = int(parts[3])
            except ValueError:
                print("[-] Count must be a valid number.")
                continue

            action = button
            if button.isdigit():
                btn_id = f"btn_{button}"
                alias = BUTTON_ALIASES.get(button)
                if ir.get_code(device, btn_id):
                    action = btn_id
                elif alias and ir.get_code(device, alias):
                    action = alias
                else:
                    action = btn_id

            if status_led:
                status_led.value(1)
            ir.send(device, action, repeat=count)
            if status_led:
                status_led.value(0)

        elif cmd == "list":
            codes = ir.list_codes()
            if not codes:
                print("[-] No IR codes stored in database yet.")
                print("    Use: learn <device> <button> or press Button 2 on the remote to record one!")
            else:
                print("\nStored Devices and Buttons:")
                for dev, buttons in codes.items():
                    print(f"  Device: [{dev}]")
                    for b in sorted(buttons):
                        pulse_count = len(ir.get_code(dev, b) or [])
                        print(f"    - {b:<15} ({pulse_count} transitions)")

        elif cmd == "delete":
            if len(parts) < 2:
                print("Usage: delete <device> [button]")
                continue
            device = parts[1]
            button = parts[2] if len(parts) >= 3 else None

            if button:
                if ir.delete_code(device, button):
                    print(f"[+] Deleted button '{button}' from device '{device}'.")
                else:
                    print(f"[-] Button '{button}' not found for device '{device}'.")
            else:
                confirm = input(f"Are you sure you want to delete entire device '{device}'? (y/N): ").strip().lower()
                if confirm == "y":
                    if ir.delete_code(device):
                        print(f"[+] Deleted device '{device}'.")
                    else:
                        print(f"[-] Device '{device}' not found.")
                else:
                    print("Canceled.")

        elif cmd == "keypad":
            handle_keypad_matrix(ir)

        else:
            print(f"[-] Unknown command '{cmd}'. Type 'help' for available commands.")

def main():
    # 1. Shut down Wi-Fi radio immediately to eliminate 15-25mA parasitic draw
    disable_wifi_power()

    # 2. Establish full 125MHz turbo clock during startup initialization
    set_cpu_freq(FREQ_TURBO)

    # 3. 3 quick blinks on boot using Pico onboard LED
    led_blink(3, 70)
    ir = UniversalIR(rx_pin=PIN_IR_RX, tx_pin=PIN_IR_TX, carrier_freq=38000, duty_percent=33)

    # 4. Launch direct Keypad Remote mode immediately on boot
    handle_keypad_matrix(ir)

if __name__ == "__main__":
    main()
