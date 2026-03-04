#!/usr/bin/env python3
"""
Simple button test - minimal test for quick verification
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from hardware.gpio_controller import GPIOController
    import RPi.GPIO as GPIO
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("This test requires Raspberry Pi with RPi.GPIO installed")
    sys.exit(1)

def simple_button_test():
    """Simple interactive button test"""
    print("🎮 SIMPLE BUTTON TEST")
    print("=" * 50)
    print("Press buttons to see them light up here.")
    print("Press Ctrl+C to exit")
    print("-" * 50)
    
    controller = GPIOController()
    controller.start_polling()
    
    try:
        while True:
            pressed = controller.get_pressed_buttons()
            if pressed:
                # Clear line and print pressed buttons
                print('\r' + ' ' * 50 + '\r', end='')
                print(f"Pressed: {', '.join(pressed)}", end='', flush=True)
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\nTest complete!")
    finally:
        controller.cleanup()

def pin_test():
    """Test individual GPIO pins"""
    print("📌 GPIO PIN TEST")
    print("=" * 50)
    
    GPIO.setmode(GPIO.BCM)
    
    # Test a few pins
    test_pins = [5, 6, 13, 19, 26, 16]  # Common button pins
    
    for pin in test_pins:
        try:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            state = GPIO.input(pin)
            status = "HIGH ✓" if state else "LOW  (pressed?)"
            print(f"GPIO {pin:2}: {status}")
        except Exception as e:
            print(f"GPIO {pin:2}: ERROR - {e}")
    
    GPIO.cleanup()

if __name__ == "__main__":
    import time
    
    if len(sys.argv) > 1 and sys.argv[1] == "pins":
        pin_test()
    else:
        simple_button_test()