#include <Arduino.h>
#include <Wire.h>

// MCP23017 I2C address
// Address = 0x20 + (A0*1 + A1*2 + A2*4)
// If A0, A1, A2 are all connected to GND: 0x20 + (0+0+0) = 0x20
// Can be 0x20-0x27 depending on A0-A2 pin configuration
#define MCP23017_ADDRESS 0x20

// MCP23017 Register addresses
#define MCP23017_IODIRA   0x00  // I/O direction register for Port A
#define MCP23017_IODIRB   0x01  // I/O direction register for Port B
#define MCP23017_GPIOA    0x12  // GPIO register for Port A
#define MCP23017_GPIOB    0x13  // GPIO register for Port B
#define MCP23017_OLATA    0x14  // Output latch register for Port A
#define MCP23017_OLATB    0x15  // Output latch register for Port B

// Command buffer (increased for MCP23017 state array)
#define MAX_CMD_LENGTH 128
char cmdBuffer[MAX_CMD_LENGTH];
int cmdIndex = 0;

// MCP23017 initialization flag
bool mcpInitialized = false;

// Command structure: COMMAND:PARAM1:PARAM2:...
// Available commands:
// PIN_MODE:pin:mode        - Set pin mode (INPUT, OUTPUT, INPUT_PULLUP)
// DIGITAL_WRITE:pin:value   - Write digital value (0 or 1)
// DIGITAL_READ:pin          - Read digital value
// ANALOG_WRITE:pin:value    - Write PWM value (0-255)
// ANALOG_READ:pin           - Read analog value (0-4095)
// HELP                      - Show available commands

// Forward declarations
void processCommand(char* cmd);
void handlePinMode();
void handleDigitalWrite();
void handleDigitalRead();
void handleAnalogWrite();
void handleAnalogRead();
void handleMCP23017Write();
void printHelp();

// MCP23017 helper functions
bool initMCP23017();
void writeMCP23017Register(uint8_t reg, uint8_t value);
uint8_t readMCP23017Register(uint8_t reg);

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(100);
  
  // Clear command buffer
  memset(cmdBuffer, 0, MAX_CMD_LENGTH);
  cmdIndex = 0;
  
  // Initialize I2C for MCP23017
  Wire.begin();
  
  // Initialize MCP23017
  mcpInitialized = initMCP23017();
  
  Serial.println("\n=== ESP32 GPIO Control ===");
  if (mcpInitialized) {
    Serial.println("MCP23017 initialized successfully");
  } else {
    Serial.println("WARNING: MCP23017 not found (I2C address 0x20)");
    Serial.println("ESP32 GPIO commands will still work");
  }
  
  Serial.println("Ready to accept commands");
  Serial.println("Type HELP for available commands\n");
}

void loop() {
  // Read serial data
  while (Serial.available() > 0) {
    char c = Serial.read();
    
    // Handle newline or carriage return as command terminator
    if (c == '\n' || c == '\r') {
      if (cmdIndex > 0) {
        cmdBuffer[cmdIndex] = '\0';
        processCommand(cmdBuffer);
        cmdIndex = 0;
        memset(cmdBuffer, 0, MAX_CMD_LENGTH);
      }
    } else if (cmdIndex < MAX_CMD_LENGTH - 1) {
      cmdBuffer[cmdIndex++] = c;
    }
  }
  
  delay(10);
}

void processCommand(char* cmd) {
  // Parse command
  char* token = strtok(cmd, ":");
  
  if (token == NULL) {
    Serial.println("ERROR: Invalid command format");
    return;
  }
  
  // Convert to uppercase for case-insensitive matching
  String command = String(token);
  command.toUpperCase();
  
  if (command == "PIN_MODE") {
    handlePinMode();
  } else if (command == "DIGITAL_WRITE") {
    handleDigitalWrite();
  } else if (command == "DIGITAL_READ") {
    handleDigitalRead();
  } else if (command == "ANALOG_WRITE") {
    handleAnalogWrite();
  } else if (command == "ANALOG_READ") {
    handleAnalogRead();
  } else if (command == "MCP23017_WRITE") {
    handleMCP23017Write();
  } else if (command == "HELP") {
    printHelp();
  } else {
    Serial.print("ERROR: Unknown command: ");
    Serial.println(token);
    Serial.println("Type HELP for available commands");
  }
}

void handlePinMode() {
  char* pinStr = strtok(NULL, ":");
  char* modeStr = strtok(NULL, ":");
  
  if (pinStr == NULL || modeStr == NULL) {
    Serial.println("ERROR: PIN_MODE requires pin and mode");
    Serial.println("Usage: PIN_MODE:pin:mode");
    Serial.println("Modes: INPUT, OUTPUT, INPUT_PULLUP");
    return;
  }
  
  int pin = atoi(pinStr);
  String mode = String(modeStr);
  mode.toUpperCase();
  
  if (mode == "INPUT") {
    pinMode(pin, INPUT);
    Serial.print("OK: Pin ");
    Serial.print(pin);
    Serial.println(" set to INPUT");
  } else if (mode == "OUTPUT") {
    pinMode(pin, OUTPUT);
    Serial.print("OK: Pin ");
    Serial.print(pin);
    Serial.println(" set to OUTPUT");
  } else if (mode == "INPUT_PULLUP") {
    pinMode(pin, INPUT_PULLUP);
    Serial.print("OK: Pin ");
    Serial.print(pin);
    Serial.println(" set to INPUT_PULLUP");
  } else {
    Serial.println("ERROR: Invalid mode. Use INPUT, OUTPUT, or INPUT_PULLUP");
  }
}

void handleDigitalWrite() {
  char* pinStr = strtok(NULL, ":");
  char* valueStr = strtok(NULL, ":");
  
  if (pinStr == NULL || valueStr == NULL) {
    Serial.println("ERROR: DIGITAL_WRITE requires pin and value");
    Serial.println("Usage: DIGITAL_WRITE:pin:value");
    Serial.println("Value: 0 (LOW) or 1 (HIGH)");
    return;
  }
  
  int pin = atoi(pinStr);
  int value = atoi(valueStr);
  
  if (value != 0 && value != 1) {
    Serial.println("ERROR: Value must be 0 (LOW) or 1 (HIGH)");
    return;
  }
  
  digitalWrite(pin, value);
  Serial.print("OK: Pin ");
  Serial.print(pin);
  Serial.print(" set to ");
  Serial.println(value == 1 ? "HIGH" : "LOW");
}

void handleDigitalRead() {
  char* pinStr = strtok(NULL, ":");
  
  if (pinStr == NULL) {
    Serial.println("ERROR: DIGITAL_READ requires pin number");
    Serial.println("Usage: DIGITAL_READ:pin");
    return;
  }
  
  int pin = atoi(pinStr);
  int value = digitalRead(pin);
  
  Serial.print("OK: Pin ");
  Serial.print(pin);
  Serial.print(" = ");
  Serial.println(value);
}

void handleAnalogWrite() {
  char* pinStr = strtok(NULL, ":");
  char* valueStr = strtok(NULL, ":");
  
  if (pinStr == NULL || valueStr == NULL) {
    Serial.println("ERROR: ANALOG_WRITE requires pin and value");
    Serial.println("Usage: ANALOG_WRITE:pin:value");
    Serial.println("Value: 0-255 (PWM duty cycle)");
    return;
  }
  
  int pin = atoi(pinStr);
  int value = atoi(valueStr);
  
  if (value < 0 || value > 255) {
    Serial.println("ERROR: Value must be between 0 and 255");
    return;
  }
  
  analogWrite(pin, value);
  Serial.print("OK: Pin ");
  Serial.print(pin);
  Serial.print(" PWM set to ");
  Serial.println(value);
}

void handleAnalogRead() {
  char* pinStr = strtok(NULL, ":");
  
  if (pinStr == NULL) {
    Serial.println("ERROR: ANALOG_READ requires pin number");
    Serial.println("Usage: ANALOG_READ:pin");
    return;
  }
  
  int pin = atoi(pinStr);
  int value = analogRead(pin);
  
  Serial.print("OK: Pin ");
  Serial.print(pin);
  Serial.print(" = ");
  Serial.println(value);
}

void handleMCP23017Write() {
  if (!mcpInitialized) {
    Serial.println("ERROR: MCP23017 not initialized");
    return;
  }
  
  // Get the state array string (everything after the command)
  char* stateStr = strtok(NULL, ":");
  
  if (stateStr == NULL) {
    Serial.println("ERROR: MCP23017_WRITE requires state array");
    Serial.println("Usage: MCP23017_WRITE:0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0");
    Serial.println("Format: 16 comma-separated values (0 or 1)");
    Serial.println("First 8 values = Port A (pins 0-7), Last 8 values = Port B (pins 8-15)");
    return;
  }
  
  // Parse comma-separated values
  int states[16];
  int count = 0;
  char* token = strtok(stateStr, ",");
  
  while (token != NULL && count < 16) {
    int value = atoi(token);
    if (value != 0 && value != 1) {
      Serial.println("ERROR: State values must be 0 or 1");
      return;
    }
    states[count] = value;
    count++;
    token = strtok(NULL, ",");
  }
  
  if (count != 16) {
    Serial.print("ERROR: Expected 16 values, got ");
    Serial.println(count);
    Serial.println("Usage: MCP23017_WRITE:0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0");
    return;
  }
  
  // Write to MCP23017
  // Port A (pins 0-7)
  uint8_t portA = 0;
  for (int i = 0; i < 8; i++) {
    if (states[i] == 1) {
      portA |= (1 << i);
    }
  }
  
  // Port B (pins 8-15)
  uint8_t portB = 0;
  for (int i = 0; i < 8; i++) {
    if (states[i + 8] == 1) {
      portB |= (1 << i);
    }
  }
  
  // Write to GPIO registers using direct I2C
  writeMCP23017Register(MCP23017_GPIOA, portA);
  writeMCP23017Register(MCP23017_GPIOB, portB);
  
  Serial.print("OK: MCP23017 Port A = 0x");
  if (portA < 16) Serial.print("0");
  Serial.print(portA, HEX);
  Serial.print(", Port B = 0x");
  if (portB < 16) Serial.print("0");
  Serial.println(portB, HEX);
}

// MCP23017 helper functions
bool initMCP23017() {
  // Try to communicate with MCP23017 by reading a register
  Wire.beginTransmission(MCP23017_ADDRESS);
  Wire.write(MCP23017_IODIRA);
  if (Wire.endTransmission() != 0) {
    return false;  // Device not responding
  }
  
  // Set all pins to OUTPUT mode (0x00 = all outputs)
  writeMCP23017Register(MCP23017_IODIRA, 0x00);
  writeMCP23017Register(MCP23017_IODIRB, 0x00);
  
  // Initialize all outputs to LOW
  writeMCP23017Register(MCP23017_GPIOA, 0x00);
  writeMCP23017Register(MCP23017_GPIOB, 0x00);
  
  return true;
}

void writeMCP23017Register(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MCP23017_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  Wire.endTransmission();
}

uint8_t readMCP23017Register(uint8_t reg) {
  Wire.beginTransmission(MCP23017_ADDRESS);
  Wire.write(reg);
  Wire.endTransmission();
  
  Wire.requestFrom(MCP23017_ADDRESS, (uint8_t)1);
  if (Wire.available()) {
    return Wire.read();
  }
  return 0;
}

void printHelp() {
  Serial.println("\n=== Available Commands ===");
  Serial.println("PIN_MODE:pin:mode");
  Serial.println("  Set pin mode (INPUT, OUTPUT, INPUT_PULLUP)");
  Serial.println("  Example: PIN_MODE:2:OUTPUT");
  Serial.println("");
  Serial.println("DIGITAL_WRITE:pin:value");
  Serial.println("  Write digital value (0=LOW, 1=HIGH)");
  Serial.println("  Example: DIGITAL_WRITE:2:1");
  Serial.println("");
  Serial.println("DIGITAL_READ:pin");
  Serial.println("  Read digital value");
  Serial.println("  Example: DIGITAL_READ:2");
  Serial.println("");
  Serial.println("ANALOG_WRITE:pin:value");
  Serial.println("  Write PWM value (0-255)");
  Serial.println("  Example: ANALOG_WRITE:2:128");
  Serial.println("");
  Serial.println("ANALOG_READ:pin");
  Serial.println("  Read analog value (0-4095)");
  Serial.println("  Example: ANALOG_READ:34");
  Serial.println("");
  Serial.println("MCP23017_WRITE:state_array");
  Serial.println("  Write state array to MCP23017 (16 values: 0-7=PortA, 8-15=PortB)");
  Serial.println("  Example: MCP23017_WRITE:0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0");
  Serial.println("");
  Serial.println("HELP");
  Serial.println("  Show this help message");
  Serial.println("\n=== End of Help ===\n");
}

