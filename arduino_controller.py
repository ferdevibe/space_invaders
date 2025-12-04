import serial
import serial.tools.list_ports
import time
import threading
import queue

class ArduinoController:
    def __init__(self):
        self.ser = None
        self.connected = False
        self.data_queue = queue.Queue()
        self.running = False
        self.thread = None
        
        # Default values
        self.joystick_x = 512  # Center position
        self.button_state = 0  # Not pressed
        self.fire_button = 0
        self.last_fire_time = 0
        self.fire_cooldown = 300  # milliseconds
        
    def auto_detect_port(self):
        """Auto detect Arduino port"""
        ports = serial.tools.list_ports.comports()
        arduino_ports = []
        
        for port in ports:
            port_lower = port.description.lower()
            if ('arduino' in port_lower or 
                'ch340' in port_lower or 
                'usb serial' in port_lower or
                'usb2.0-serial' in port_lower):
                arduino_ports.append(port.device)
        
        if arduino_ports:
            print(f"[ARDUINO] Found ports: {arduino_ports}")
            return arduino_ports[0]
        
        # Try common ports if auto-detection fails
        common_ports = ['COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 
                       '/dev/ttyUSB0', '/dev/ttyUSB1', '/dev/ttyACM0']
        
        for port in common_ports:
            try:
                s = serial.Serial(port)
                s.close()
                print(f"[ARDUINO] Found port: {port}")
                return port
            except:
                continue
        
        print("[ARDUINO] No Arduino detected")
        return None
    
    def connect(self, port=None, baud_rate=9600):
        """Connect to Arduino"""
        try:
            if not port:
                port = self.auto_detect_port()
                if not port:
                    print("[ARDUINO] No Arduino detected")
                    return False
            
            print(f"[ARDUINO] Connecting to {port} at {baud_rate} baud...")
            self.ser = serial.Serial(port, baud_rate, timeout=0.1)
            time.sleep(2)  # Wait for Arduino to initialize
            
            # Clear any existing data
            self.ser.flushInput()
            
            # Test connection
            self.ser.write(b"PING\n")
            time.sleep(0.1)
            
            # Start reading thread
            self.running = True
            self.thread = threading.Thread(target=self._read_serial)
            self.thread.daemon = True
            self.thread.start()
            
            self.connected = True
            print(f"[ARDUINO] Connected successfully to {port}")
            return True
            
        except Exception as e:
            print(f"[ARDUINO] Connection failed: {e}")
            self.connected = False
            return False
    
    def _read_serial(self):
        """Background thread to read serial data"""
        while self.running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self.data_queue.put(line)
            except Exception as e:
                if self.running:  # Only print error if we're supposed to be running
                    print(f"[ARDUINO] Read error: {e}")
                break
            time.sleep(0.01)  # Small delay to prevent CPU overload
    
    def update(self):
        """Update controller state from serial data"""
        if not self.connected:
            return
        
        # Process all available data
        while not self.data_queue.empty():
            try:
                line = self.data_queue.get_nowait()
                # Remove any non-printable characters
                line = ''.join(char for char in line if char.isprintable())
                
                # Expected format: "512,0" (joystick X, button) or "x,y,button"
                if ',' in line:
                    data = line.split(',')
                    
                    if len(data) >= 2:
                        try:
                            # Format 1: "512,0" (joystick X, button)
                            if len(data) == 2:
                                joystick_val = int(data[0].strip())
                                button_val = int(data[1].strip())
                                
                                # Clamp joystick values
                                self.joystick_x = max(0, min(1023, joystick_val))
                                self.button_state = 1 if button_val > 0 else 0
                                
                            # Format 2: "x,y,button" (for joystick with both axes)
                            elif len(data) == 3:
                                joystick_val = int(data[0].strip())
                                button_val = int(data[2].strip())
                                
                                self.joystick_x = max(0, min(1023, joystick_val))
                                self.button_state = 1 if button_val > 0 else 0
                            
                            # Detect button press (edge detection)
                            current_time = time.time() * 1000
                            if self.button_state == 1:
                                if current_time - self.last_fire_time > self.fire_cooldown:
                                    self.fire_button = 1
                                    self.last_fire_time = current_time
                                else:
                                    self.fire_button = 0
                            else:
                                self.fire_button = 0
                                
                        except ValueError as e:
                            # Skip invalid data
                            pass
                            
            except Exception as e:
                # Skip processing errors
                pass
    
    def get_joystick_value(self):
        """Get normalized joystick value (-1.0 to 1.0)"""
        if not self.connected:
            return 0.0
        
        # Normalize joystick value (512 is center)
        normalized = (self.joystick_x - 512) / 512.0
        
        # Apply dead zone (ignore small movements near center)
        dead_zone = 0.15
        if abs(normalized) < dead_zone:
            normalized = 0.0
        else:
            # Scale to compensate for dead zone
            if normalized > 0:
                normalized = (normalized - dead_zone) / (1 - dead_zone)
            else:
                normalized = (normalized + dead_zone) / (1 - dead_zone)
        
        # Clamp to -1.0 to 1.0
        return max(-1.0, min(1.0, normalized))
    
    def get_fire_button(self):
        """Get fire button state (1 if pressed, 0 otherwise)"""
        if not self.connected:
            return 0
        
        # Return and reset fire button (edge triggered)
        result = self.fire_button
        self.fire_button = 0  # Reset after reading
        return result
    
    def get_button_state(self):
        """Get raw button state"""
        return self.button_state
    
    def get_raw_joystick(self):
        """Get raw joystick value (0-1023)"""
        return self.joystick_x
    
    def is_connected(self):
        """Check if Arduino is connected"""
        return self.connected
    
    def disconnect(self):
        """Disconnect from Arduino"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1)
        
        if self.ser and self.ser.is_open:
            self.ser.close()
        
        self.connected = False
        print("[ARDUINO] Disconnected")

# Global instance
arduino = ArduinoController()