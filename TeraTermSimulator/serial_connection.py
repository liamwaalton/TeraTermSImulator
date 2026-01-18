import serial
import serial.tools.list_ports
import threading
import time


class SerialConnection:
    """Handles serial port communication with simulation mode support"""

    def __init__(self, port=None, baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_port = None
        self.is_open = False
        self.simulation_mode = False
        self.serialDataReceived = ""
        self.commandInProgress = False
        self._read_thread = None
        self._running = False

    @staticmethod
    def get_available_ports():
        """Returns list of available COM ports plus simulation option"""
        ports = ["SIMULATION MODE"]
        ports.extend([port.device for port in serial.tools.list_ports.comports()])
        return ports

    def openPort(self, port=None):
        """Open serial port or start simulation mode"""
        if port:
            self.port = port

        if self.port == "SIMULATION MODE":
            self.simulation_mode = True
            self.is_open = True
            print("[SIMULATION] Serial simulation mode started")
            return True

        try:
            self.serial_port = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1
            )
            self.is_open = True
            self.simulation_mode = False
            self._running = True
            return True
        except serial.SerialException as e:
            print(f"Failed to open port: {e}")
            return False

    def closePort(self):
        """Close serial port or stop simulation"""
        self._running = False

        if self.simulation_mode:
            self.is_open = False
            print("[SIMULATION] Serial simulation mode stopped")
            return True

        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            self.is_open = False
            return True

        return False

    def write(self, data):
        """Write data to serial port or simulate write"""
        if not self.is_open:
            print("Error: Port not open")
            return False

        if self.simulation_mode:
            # Simulate write
            if isinstance(data, bytes):
                data_str = data.decode('utf-8', errors='ignore')
            else:
                data_str = str(data)
            print(f"[SIMULATION TX] {data_str.strip()}")

            # Generate simulated response
            self.serialDataReceived = self._generate_simulated_response(data_str)
            return True

        try:
            if isinstance(data, str):
                data = data.encode()
            self.serial_port.write(data)
            return True
        except serial.SerialException as e:
            print(f"Write error: {e}")
            return False

    def read(self, size=1):
        """Read data from serial port or simulate read"""
        if not self.is_open:
            return b''

        if self.simulation_mode:
            return self.serialDataReceived.encode() if self.serialDataReceived else b''

        try:
            return self.serial_port.read(size)
        except serial.SerialException:
            return b''

    def readline(self):
        """Read a line from serial port or simulate"""
        if not self.is_open:
            return b''

        if self.simulation_mode:
            return self.serialDataReceived.encode() if self.serialDataReceived else b''

        try:
            return self.serial_port.readline()
        except serial.SerialException:
            return b''

    def _generate_simulated_response(self, command):
        """Generate simulated response based on command"""
        cmd = command.lower().strip()

        if cmd.startswith("ds"):
            return "1: Optical Detector\n2: Heat Detector\n3: MCP\n4: Sounder\n5: Multi-sensor\nOK"
        elif cmd.startswith("an "):
            return "OK - Analogue value set"
        elif cmd.startswith("ar "):
            return "Ch1=25, Ch2=30, Ch3=18, Ch4=22\nOK"
        elif cmd.startswith("play"):
            if "stop" in cmd:
                return "OK - Simulation stopped"
            return "OK - Fire simulation started"
        elif cmd.startswith("dc "):
            return "Type: Optical\nSector: 1\nState: Normal\nOK"
        elif cmd.startswith("map"):
            return "Loop 1: 5 devices\nLoop 2: 3 devices\nOK"
        else:
            return "OK"

    @property
    def in_waiting(self):
        """Return number of bytes waiting"""
        if self.simulation_mode:
            return len(self.serialDataReceived) if self.serialDataReceived else 0
        if self.serial_port:
            return self.serial_port.in_waiting
        return 0

