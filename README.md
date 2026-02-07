# ESP32 GPIO Control via Serial

This project provides a serial command interface to control GPIO pins on an ESP32-WROOM32 board using the Arduino framework in PlatformIO.

## Hardware Requirements

- ESP32-WROOM32 development board
- USB cable for serial communication

## Setup

1. Install PlatformIO (if not already installed)
2. Open this project in PlatformIO
3. Connect your ESP32 board via USB
4. Build and upload the project:
   ```bash
   pio run -t upload
   ```
5. Open serial monitor:
   ```bash
   pio device monitor
   ```

## Serial Communication

- **Baud Rate**: 115200
- **Command Format**: `COMMAND:PARAM1:PARAM2:...`
- Commands are case-insensitive
- Commands must end with newline (`\n`) or carriage return (`\r`)

## Available Commands

### PIN_MODE
Set the mode of a GPIO pin.

**Syntax**: `PIN_MODE:pin:mode`

**Parameters**:
- `pin`: GPIO pin number (e.g., 2, 4, 5, etc.)
- `mode`: Pin mode - `INPUT`, `OUTPUT`, or `INPUT_PULLUP`

**Example**:
```
PIN_MODE:2:OUTPUT
PIN_MODE:4:INPUT_PULLUP
```

### DIGITAL_WRITE
Write a digital value (HIGH or LOW) to a GPIO pin.

**Syntax**: `DIGITAL_WRITE:pin:value`

**Parameters**:
- `pin`: GPIO pin number
- `value`: `0` (LOW) or `1` (HIGH)

**Example**:
```
DIGITAL_WRITE:2:1    // Set pin 2 to HIGH
DIGITAL_WRITE:2:0    // Set pin 2 to LOW
```

### DIGITAL_READ
Read the digital value from a GPIO pin.

**Syntax**: `DIGITAL_READ:pin`

**Parameters**:
- `pin`: GPIO pin number

**Example**:
```
DIGITAL_READ:4
```

**Response**: `OK: Pin 4 = 0` or `OK: Pin 4 = 1`

### ANALOG_WRITE
Write a PWM value to a GPIO pin (supports PWM-capable pins).

**Syntax**: `ANALOG_WRITE:pin:value`

**Parameters**:
- `pin`: GPIO pin number (must support PWM)
- `value`: PWM duty cycle (0-255)

**Example**:
```
ANALOG_WRITE:2:128   // Set pin 2 to 50% duty cycle
ANALOG_WRITE:2:255   // Set pin 2 to 100% duty cycle
```

### ANALOG_READ
Read the analog value from a GPIO pin (ADC-capable pins only).

**Syntax**: `ANALOG_READ:pin`

**Parameters**:
- `pin`: GPIO pin number (must be ADC-capable, e.g., GPIO 34, 35, 36, 39)

**Example**:
```
ANALOG_READ:34
```

**Response**: `OK: Pin 34 = 2048` (value range: 0-4095)

### HELP
Display available commands and usage information.

**Syntax**: `HELP`

## Usage Examples

### Blink an LED
```
PIN_MODE:2:OUTPUT
DIGITAL_WRITE:2:1
DIGITAL_WRITE:2:0
```

### Read a button
```
PIN_MODE:4:INPUT_PULLUP
DIGITAL_READ:4
```

### Control LED brightness
```
PIN_MODE:2:OUTPUT
ANALOG_WRITE:2:128
```

### Read analog sensor
```
ANALOG_READ:34
```

## Important Notes

- **GPIO Pins**: Not all GPIO pins are available on ESP32-WROOM32. Some pins are used for flash, PSRAM, or other functions.
- **ADC Pins**: Only certain pins support ADC (GPIO 32, 33, 34, 35, 36, 39). GPIO 34, 35, 36, 39 are input-only.
- **PWM Pins**: Most GPIO pins support PWM, but check ESP32 documentation for specific limitations.
- **Input-only pins**: GPIO 34, 35, 36, 39 are input-only and cannot be set to OUTPUT mode.

## Error Handling

The program will respond with error messages if:
- Invalid command format
- Missing parameters
- Invalid pin numbers
- Invalid values (out of range)
- Unknown commands

All errors start with `ERROR:` prefix, successful operations start with `OK:` prefix.

## Python Test Script

A Python script is provided to test GPIO commands and control the ESP32 from your computer.

### Installation

1. Install Python 3 (if not already installed)
2. Install required dependencies:
   ```bash
   pip3 install -r requirements.txt
   ```

### Usage

#### List Available Serial Ports
```bash
python3 test_gpio.py --list-ports
```

#### Blink LED on Pin 2
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001 --blink 2
```

#### Blink LED 10 Times with 1 Second Delay
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001 --blink 2 --count 10 --delay 1.0
```

#### Write Digital Value
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001 --write 2 1
```

#### Read Digital Value
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001 --read 4
```

#### Set Pin Mode
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001 --mode 2 OUTPUT
```

#### Write PWM Value
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001 --pwm 2 128
```

#### Read Analog Value
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001 --analog-read 34
```

#### Interactive Mode
If you run the script with just the port, it enters interactive mode:
```bash
python3 test_gpio.py --port /dev/cu.usbserial-0001
```

In interactive mode, you can use commands like:
- `blink 2 5 0.5` - Blink pin 2, 5 times, 0.5s delay
- `write 2 1` - Write HIGH to pin 2
- `read 4` - Read pin 4
- `mode 2 OUTPUT` - Set pin 2 to OUTPUT
- `pwm 2 128` - Set PWM on pin 2 to 128
- `aread 34` - Read analog value from pin 34
- `help` - Show ESP32 help
- `quit` - Exit

### Finding Your Serial Port on macOS

Common serial port names on macOS:
- `/dev/cu.usbserial-*` (FTDI, CH340, etc.)
- `/dev/cu.SLAB_USBtoUART` (Silicon Labs)
- `/dev/cu.wchusbserial*` (CH340)

Use `--list-ports` to see all available ports:
```bash
python3 test_gpio.py --list-ports
```

