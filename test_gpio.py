#!/usr/bin/env python3
"""
ESP32 GPIO Control Test Script for macOS
This script allows you to test GPIO commands and blink an LED on the ESP32.
"""

import serial
import time
import sys
import argparse
from typing import Optional

class ESP32GPIOController:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1.0):
        """
        Initialize the ESP32 GPIO controller.
        
        Args:
            port: Serial port (e.g., '/dev/cu.usbserial-*' or '/dev/cu.SLAB_USBtoUART')
            baudrate: Serial baud rate (default: 115200)
            timeout: Serial timeout in seconds (default: 1.0)
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser: Optional[serial.Serial] = None
        
    def connect(self) -> bool:
        """Connect to the ESP32 via serial port."""
        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                write_timeout=self.timeout
            )
            print(f"✓ Connected to {self.port} at {self.baudrate} baud")
            # Wait a bit for ESP32 to initialize
            time.sleep(2)
            # Clear any initial output
            self.ser.reset_input_buffer()
            return True
        except serial.SerialException as e:
            print(f"✗ Error connecting to {self.port}: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the ESP32."""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("✓ Disconnected")
    
    def send_command(self, command: str, wait_response: bool = True) -> Optional[str]:
        """
        Send a command to the ESP32 and optionally wait for response.
        
        Args:
            command: Command string to send
            wait_response: Whether to wait for and return the response
            
        Returns:
            Response string if wait_response is True, None otherwise
        """
        if not self.ser or not self.ser.is_open:
            print("✗ Not connected to ESP32")
            return None
        
        try:
            # Send command with newline
            cmd_bytes = (command + '\n').encode('utf-8')
            self.ser.write(cmd_bytes)
            
            if wait_response:
                # Wait for response
                time.sleep(0.1)
                response = ""
                start_time = time.time()
                
                while time.time() - start_time < self.timeout:
                    if self.ser.in_waiting > 0:
                        line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                        if line:
                            response += line + "\n"
                            # If we got an OK or ERROR, we're done
                            if line.startswith("OK:") or line.startswith("ERROR:"):
                                break
                    time.sleep(0.01)
                
                return response.strip() if response else None
            return None
            
        except serial.SerialException as e:
            print(f"✗ Error sending command: {e}")
            return None
    
    def pin_mode(self, pin: int, mode: str) -> bool:
        """Set pin mode."""
        mode = mode.upper()
        if mode not in ['INPUT', 'OUTPUT', 'INPUT_PULLUP']:
            print(f"✗ Invalid mode: {mode}")
            return False
        
        response = self.send_command(f"PIN_MODE:{pin}:{mode}")
        if response:
            print(f"  {response}")
            return "OK:" in response
        return False
    
    def digital_write(self, pin: int, value: int) -> bool:
        """Write digital value to pin."""
        if value not in [0, 1]:
            print(f"✗ Invalid value: {value} (must be 0 or 1)")
            return False
        
        response = self.send_command(f"DIGITAL_WRITE:{pin}:{value}")
        if response:
            print(f"  {response}")
            return "OK:" in response
        return False
    
    def digital_read(self, pin: int) -> Optional[int]:
        """Read digital value from pin."""
        response = self.send_command(f"DIGITAL_READ:{pin}")
        if response and "OK:" in response:
            try:
                # Parse "OK: Pin X = Y"
                value_str = response.split('=')[1].strip()
                return int(value_str)
            except (IndexError, ValueError):
                print(f"✗ Could not parse response: {response}")
                return None
        if response:
            print(f"  {response}")
        return None
    
    def analog_write(self, pin: int, value: int) -> bool:
        """Write PWM value to pin."""
        if value < 0 or value > 255:
            print(f"✗ Invalid value: {value} (must be 0-255)")
            return False
        
        response = self.send_command(f"ANALOG_WRITE:{pin}:{value}")
        if response:
            print(f"  {response}")
            return "OK:" in response
        return False
    
    def analog_read(self, pin: int) -> Optional[int]:
        """Read analog value from pin."""
        response = self.send_command(f"ANALOG_READ:{pin}")
        if response and "OK:" in response:
            try:
                # Parse "OK: Pin X = Y"
                value_str = response.split('=')[1].strip()
                return int(value_str)
            except (IndexError, ValueError):
                print(f"✗ Could not parse response: {response}")
                return None
        if response:
            print(f"  {response}")
        return None
    
    def blink_led(self, pin: int, count: int = 5, delay: float = 0.5):
        """
        Blink an LED on the specified pin.
        
        Args:
            pin: GPIO pin number
            count: Number of times to blink
            delay: Delay between on/off states in seconds
        """
        print(f"\n🔄 Blinking LED on pin {pin} ({count} times)...")
        
        # Set pin to OUTPUT mode
        if not self.pin_mode(pin, 'OUTPUT'):
            print("✗ Failed to set pin mode")
            return
        
        # Blink the LED
        for i in range(count):
            print(f"  Blink {i+1}/{count}: ON", end='\r')
            self.digital_write(pin, 1)
            time.sleep(delay)
            
            print(f"  Blink {i+1}/{count}: OFF", end='\r')
            self.digital_write(pin, 0)
            time.sleep(delay)
        
        print(f"  ✓ Completed {count} blinks")
    
    def mcp23017_write(self, state_array: list) -> bool:
        """
        Write state array to MCP23017.
        
        Args:
            state_array: List of 16 values (0 or 1) representing pin states
                        First 8 values = Port A (pins 0-7)
                        Last 8 values = Port B (pins 8-15)
        
        Returns:
            True if successful, False otherwise
        """
        if len(state_array) != 16:
            print(f"✗ State array must have exactly 16 values, got {len(state_array)}")
            return False
        
        # Validate all values are 0 or 1
        for i, value in enumerate(state_array):
            if value not in [0, 1]:
                print(f"✗ Invalid value at index {i}: {value} (must be 0 or 1)")
                return False
        
        # Create comma-separated string
        state_str = ','.join(str(v) for v in state_array)
        command = f"MCP23017_WRITE:{state_str}"
        
        response = self.send_command(command)
        if response:
            print(f"  {response}")
            return "OK:" in response
        return False
    
    def help(self):
        """Request help from ESP32."""
        response = self.send_command("HELP")
        if response:
            print(response)


def list_serial_ports():
    """List available serial ports on macOS."""
    import serial.tools.list_ports
    ports = serial.tools.list_ports.comports()
    
    if not ports:
        print("No serial ports found")
        return []
    
    print("\nAvailable serial ports:")
    port_list = []
    for i, port in enumerate(ports, 1):
        print(f"  {i}. {port.device} - {port.description}")
        port_list.append(port.device)
    
    return port_list


def main():
    parser = argparse.ArgumentParser(
        description='ESP32 GPIO Control Test Script',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List available ports
  python3 test_gpio.py --list-ports
  
  # Blink LED on pin 2
  python3 test_gpio.py --port /dev/cu.usbserial-0001 --blink 2
  
  # Blink LED 10 times with 1 second delay
  python3 test_gpio.py --port /dev/cu.usbserial-0001 --blink 2 --count 10 --delay 1.0
  
  # Set pin 2 to HIGH
  python3 test_gpio.py --port /dev/cu.usbserial-0001 --write 2 1
  
  # Read pin 4
  python3 test_gpio.py --port /dev/cu.usbserial-0001 --read 4
  
  # Write MCP23017 state array
  python3 test_gpio.py --port /dev/cu.usbserial-0001 --mcp23017 0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0
        """
    )
    
    parser.add_argument('--port', '-p', type=str, help='Serial port (e.g., /dev/cu.usbserial-0001)')
    parser.add_argument('--baudrate', '-b', type=int, default=115200, help='Baud rate (default: 115200)')
    parser.add_argument('--list-ports', '-l', action='store_true', help='List available serial ports')
    
    # GPIO operations
    parser.add_argument('--blink', type=int, metavar='PIN', help='Blink LED on specified pin')
    parser.add_argument('--count', type=int, default=5, help='Number of blinks (default: 5)')
    parser.add_argument('--delay', type=float, default=0.5, help='Delay between blinks in seconds (default: 0.5)')
    parser.add_argument('--write', nargs=2, type=int, metavar=('PIN', 'VALUE'), help='Write digital value (0 or 1)')
    parser.add_argument('--read', type=int, metavar='PIN', help='Read digital value from pin')
    parser.add_argument('--mode', nargs=2, metavar=('PIN', 'MODE'), help='Set pin mode (INPUT, OUTPUT, INPUT_PULLUP)')
    parser.add_argument('--pwm', nargs=2, type=int, metavar=('PIN', 'VALUE'), help='Write PWM value (0-255)')
    parser.add_argument('--analog-read', type=int, metavar='PIN', dest='analog_read', help='Read analog value from pin')
    parser.add_argument('--mcp23017', type=str, metavar='STATE_ARRAY', help='Write MCP23017 state array (16 comma-separated values: 0,1,1,0,...)')
    parser.add_argument('--help-esp32', action='store_true', help='Show ESP32 help')
    
    args = parser.parse_args()
    
    # List ports if requested
    if args.list_ports:
        list_serial_ports()
        return
    
    # Need a port for other operations
    if not args.port:
        print("✗ Error: --port is required (use --list-ports to see available ports)")
        print("\nTip: On macOS, common ports are:")
        print("  /dev/cu.usbserial-*")
        print("  /dev/cu.SLAB_USBtoUART")
        print("  /dev/cu.wchusbserial*")
        return
    
    # Create controller and connect
    controller = ESP32GPIOController(args.port, args.baudrate)
    
    if not controller.connect():
        return
    
    try:
        # Execute requested operations
        if args.blink is not None:
            controller.blink_led(args.blink, args.count, args.delay)
        
        elif args.write is not None:
            pin, value = args.write
            print(f"\n📝 Writing {value} to pin {pin}...")
            controller.pin_mode(pin, 'OUTPUT')
            controller.digital_write(pin, value)
        
        elif args.read is not None:
            print(f"\n📖 Reading pin {args.read}...")
            value = controller.digital_read(args.read)
            if value is not None:
                print(f"  ✓ Pin {args.read} = {value}")
        
        elif args.mode is not None:
            pin, mode = args.mode
            print(f"\n⚙️  Setting pin {pin} to {mode}...")
            controller.pin_mode(pin, mode)
        
        elif args.pwm is not None:
            pin, value = args.pwm
            print(f"\n📊 Writing PWM {value} to pin {pin}...")
            controller.analog_write(pin, value)
        
        elif args.analog_read is not None:
            print(f"\n📖 Reading analog value from pin {args.analog_read}...")
            value = controller.analog_read(args.analog_read)
            if value is not None:
                print(f"  ✓ Pin {args.analog_read} = {value}")
        
        elif args.mcp23017 is not None:
            print(f"\n🔌 Writing MCP23017 state array...")
            try:
                # Parse comma-separated state array
                state_array = [int(x.strip()) for x in args.mcp23017.split(',')]
                controller.mcp23017_write(state_array)
            except ValueError as e:
                print(f"✗ Invalid state array format: {e}")
                print("  Expected format: 0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0")
                print("  (16 comma-separated values, 0 or 1)")
        
        elif args.help_esp32:
            print("\n📚 ESP32 Help:")
            controller.help()
        
        else:
            # Interactive mode
            print("\n" + "="*50)
            print("ESP32 GPIO Control - Interactive Mode")
            print("="*50)
            print("\nAvailable commands:")
            print("  blink <pin> [count] [delay]  - Blink LED")
            print("  write <pin> <value>          - Write digital (0 or 1)")
            print("  read <pin>                   - Read digital")
            print("  mode <pin> <mode>            - Set pin mode")
            print("  pwm <pin> <value>            - Write PWM (0-255)")
            print("  aread <pin>                  - Read analog")
            print("  mcp23017 <state_array>       - Write MCP23017 (16 comma-separated values)")
            print("  help                         - Show ESP32 help")
            print("  quit                         - Exit")
            print("\nExample: blink 2 5 0.5")
            print("="*50 + "\n")
            
            while True:
                try:
                    cmd = input("ESP32> ").strip().split()
                    if not cmd:
                        continue
                    
                    command = cmd[0].lower()
                    
                    if command == 'quit' or command == 'exit':
                        break
                    elif command == 'help':
                        controller.help()
                    elif command == 'blink':
                        if len(cmd) >= 2:
                            pin = int(cmd[1])
                            count = int(cmd[2]) if len(cmd) > 2 else 5
                            delay = float(cmd[3]) if len(cmd) > 3 else 0.5
                            controller.blink_led(pin, count, delay)
                        else:
                            print("Usage: blink <pin> [count] [delay]")
                    elif command == 'write':
                        if len(cmd) >= 3:
                            pin = int(cmd[1])
                            value = int(cmd[2])
                            controller.pin_mode(pin, 'OUTPUT')
                            controller.digital_write(pin, value)
                        else:
                            print("Usage: write <pin> <value>")
                    elif command == 'read':
                        if len(cmd) >= 2:
                            pin = int(cmd[1])
                            value = controller.digital_read(pin)
                            if value is not None:
                                print(f"  Pin {pin} = {value}")
                        else:
                            print("Usage: read <pin>")
                    elif command == 'mode':
                        if len(cmd) >= 3:
                            pin = int(cmd[1])
                            mode = cmd[2]
                            controller.pin_mode(pin, mode)
                        else:
                            print("Usage: mode <pin> <mode>")
                    elif command == 'pwm':
                        if len(cmd) >= 3:
                            pin = int(cmd[1])
                            value = int(cmd[2])
                            controller.analog_write(pin, value)
                        else:
                            print("Usage: pwm <pin> <value>")
                    elif command == 'aread':
                        if len(cmd) >= 2:
                            pin = int(cmd[1])
                            value = controller.analog_read(pin)
                            if value is not None:
                                print(f"  Pin {pin} = {value}")
                        else:
                            print("Usage: aread <pin>")
                    elif command == 'mcp23017':
                        if len(cmd) >= 2:
                            try:
                                # Join all arguments after 'mcp23017' in case user didn't use quotes
                                state_str = ' '.join(cmd[1:])
                                state_array = [int(x.strip()) for x in state_str.split(',')]
                                controller.mcp23017_write(state_array)
                            except ValueError as e:
                                print(f"✗ Invalid state array: {e}")
                                print("  Usage: mcp23017 0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0")
                        else:
                            print("Usage: mcp23017 <state_array>")
                            print("  Example: mcp23017 0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0")
                    else:
                        print(f"Unknown command: {command}. Type 'help' for ESP32 commands.")
                
                except KeyboardInterrupt:
                    print("\n\nExiting...")
                    break
                except ValueError as e:
                    print(f"✗ Invalid value: {e}")
                except Exception as e:
                    print(f"✗ Error: {e}")
    
    finally:
        controller.disconnect()


if __name__ == '__main__':
    main()

