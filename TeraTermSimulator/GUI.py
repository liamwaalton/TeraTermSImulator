from turtle import circle
import command_handler
import tkinter
from tkinter import Menu, Tk, ttk
from tkinter import filedialog
from tkinter import *
from tkinter import simpledialog
from tkinter import messagebox
import tkinter.messagebox
import customtkinter
import threading
import time
from serial import Serial, SerialException
import serial
import TeraTermSimulator
import serial_connection
from customtkinter import CTkCanvas
import tkinter.messagebox as msgbox

customtkinter.set_appearance_mode("Light")  # Modes: "System" (standard), "Dark", "Light"
customtkinter.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

class App(customtkinter.CTk):
    def __init__(self, serial):
        super().__init__()

        # Initialize simulation mode flag
        self.simulation_mode = False
        self.mySerial = serial
        
        # Fire simulation state
        self.fire_simulation_active = False
        self.fire_simulation_thread = None

        # Show different message based on mode availability
        result = msgbox.showinfo("Welcome", "Fire Panel Simulator\n\nYou can use SIMULATION MODE for demos\nor connect to real hardware via Setup > Serial Port")

        # configure window
        self.title("Vigilon Loop Device Simulator Tool")
        self.geometry(f"{800}x{400}")

        # configure grid layout (4x4)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure((2, 3), weight=0)
        self.grid_rowconfigure((0, 1, 2), weight=1)

        # Create toolbar
        menu = Menu(self)
        item = Menu(menu)
        option = Menu(self)
        about = Menu(self)
        setup = Menu(self)
        item.add_command(label='Clear', command=self.clearTextBox)
        item.add_command(label='Build')
        setup.add_command(label='Serial Port', command=self.openSerialPortWindow)
        setup.add_separator()
        setup.add_command(label='Start Simulation Mode', command=self.startSimulationMode)
        setup.add_command(label='Stop Simulation Mode', command=self.stopSimulationMode)
        option.add_command(label='Show Textbox', command=self.showTextboxWindow)
        option.add_command(label='Import')
        option.add_command(label='Exit', command=self.onExit)
        menu.add_cascade(label='File', menu=item)
        menu.add_cascade(label='Options', menu=option)
        menu.add_cascade(label='Setup', menu=setup)
        menu.add_cascade(label='About', menu=about)
        about.add_command(label='About Device Simulator', command=self.aboutDeviceSimulator)
        self.config(menu=menu)

        self.addToRunningFlag = True
        
        self.config(menu=menu)

        ## create sidebar frame with widgets
        self.serialCommsFrame = customtkinter.CTkFrame(self, width=140, corner_radius=0)
        self.serialCommsFrame.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.serialCommsFrame.grid_rowconfigure(8, weight=1)

        # Add simulation mode indicator at top of sidebar
        self.simulationModeLabel = customtkinter.CTkLabel(self.serialCommsFrame, text="MODE:", font=("Arial", 10, "bold"))
        self.simulationModeLabel.grid(row=0, column=0, columnspan=1, padx=10, pady=(10, 0), sticky="")
        self.simulationModeStatus = customtkinter.CTkLabel(self.serialCommsFrame, text="DISCONNECTED", text_color="red", font=("Arial", 10, "bold"))
        self.simulationModeStatus.grid(row=1, column=0, columnspan=1, padx=10, pady=(0, 10), sticky="")

        self.serialCommsLabel2 = customtkinter.CTkLabel(self.serialCommsFrame, text="Sector: ")
        self.serialCommsLabel2.grid(row=2, column=0, columnspan=1, padx=10, pady=20, sticky="")
        self.serialCommsLabelValue2 = customtkinter.CTkLabel(self.serialCommsFrame, text="")
        self.serialCommsLabelValue2.grid(row=3, column=0, columnspan=1, padx=10, pady=5, sticky="")

        self.serialCommsLabel3 = customtkinter.CTkLabel(self.serialCommsFrame, text="Sector State: ")
        self.serialCommsLabel3.grid(row=4, column=0, columnspan=1, padx=10, pady=20, sticky="")
        self.serialCommsLabelValue3 = customtkinter.CTkLabel(self.serialCommsFrame, text="")
        self.serialCommsLabelValue3.grid(row=5, column=0, columnspan=1, padx=10, pady=5, sticky="")

        self.serialCommsLabel4 = customtkinter.CTkLabel(self.serialCommsFrame, text="Channels: ")
        self.serialCommsLabel4.grid(row=6, column=0, columnspan=1, padx=10, pady=20, sticky="")
        self.serialCommsLabelValue4 = customtkinter.CTkLabel(self.serialCommsFrame, text="")
        self.serialCommsLabelValue4.grid(row=7, column=0, columnspan=1, padx=10, pady=5, sticky="")

       # TREE VIEW ADDED HERE
        self.treeview = ttk.Treeview(self, height=6)
        self.treeview.grid(row=0, column=1, columnspan=1, padx=(20, 0), pady=(50, 30), sticky="nsew")
        self.treeview.bind("<<TreeviewSelect>>", self.on_treeview_select)
  
        # Add a vertical scrollbar to the treeview
        vscroll = ttk.Scrollbar(self.treeview, orient="vertical", command=self.treeview.yview)
        vscroll.pack(side="right", fill="y")
        self.treeview.configure(yscrollcommand=vscroll.set)

        # create tabview
        self.evenOptions = customtkinter.CTkTabview(self, width=250, height=100)
        self.evenOptions.grid(row=0, column=3, padx=(20, 0), pady=(20, 0), sticky="nsew")
        self.evenOptions.add("Command Options")
        self.evenOptions.add("Trigger Fire")
        self.evenOptions.tab("Command Options").grid_columnconfigure(0, weight=1)  # configure grid of individual tabs
        self.combobox_1 = customtkinter.CTkComboBox(self.evenOptions.tab("Command Options"),
                                                    values = [
"Set analogue for dev",
"Show analogue readings for device",
"Ramp analogue channel",
"Scale analogue channel",
"Show device <n> config",
"Dump eeprom of device",
"Dump",
"Show status of device",
"Show status of device (shortform)",
"Write eeprom to device",
"Check eeprom checksums of device",
"Show map",
"wiring split/join",
"Apply an offset to the reply time for device",
"Play analogue simulation to device",
"Add a new device",
"Delete all devices",
"Change a device",
"Open/Close Breaker",
"Lose a device",
"Restore a device",
"Execute commands from file",
"Load devices backup file",
"Save devices backup file",
"Save devices config file/output",
"Set debug level to n or save current to flash",
"Set the time"
])
        self.combobox_1.grid(row=1, column=0, padx=20, pady=(10, 10))
        self.send_command_button = customtkinter.CTkButton(self.evenOptions.tab("Command Options"), text="Send Command",
                                                           command=self.comboBoxsendVariables)
        self.send_command_button.grid(row=2, column=0, padx=20, pady=(10, 10))
        self.loadTreeBtn = customtkinter.CTkButton(self.evenOptions.tab("Command Options"), text="Load Tree", command=self.loadTree)
        self.loadTreeBtn.grid(row=4, column=0, padx=20, pady=(10, 10))
        
      # Trigger Fire Tab Options
        self.evenOptions.tab("Trigger Fire").grid_columnconfigure(0, weight=1)
        self.evenOptions.tab("Trigger Fire").grid_rowconfigure(0, weight=0)
        self.evenOptions.tab("Trigger Fire").grid_rowconfigure(1, weight=0)
        self.evenOptions.tab("Trigger Fire").grid_rowconfigure(2, weight=0)
        self.evenOptions.tab("Trigger Fire").grid_rowconfigure(3, weight=0)

        self.combobox_fire = customtkinter.CTkComboBox(self.evenOptions.tab("Trigger Fire"),
                                            values=["Real Fire","Optical Fire", "MCP"])
        self.combobox_fire.grid(row=1, column=0, padx=20, pady=(10, 10))

        self.send_command_button1 = customtkinter.CTkButton(self.evenOptions.tab("Trigger Fire"), text="Send Command",
                                                   command=self.comboBoxsend2)
        self.send_command_button1.grid(row=2, column=0, padx=20, pady=(10, 10))
        
        self.clearTextBox1 = customtkinter.CTkButton(self.evenOptions.tab("Trigger Fire"), text="Stop Fire",
                                                           command=self.stopFire)
        self.clearTextBox1.grid(row=3, column=0, padx=20, pady=(10, 10))
       
      # create uioptions frame
        self.combobox_1.set("Select Command")
        self.combobox_fire.set("")

    # ============== SIMULATION MODE METHODS ==============
    
    def startSimulationMode(self):
        """Start simulation mode - no hardware required"""
        self.simulation_mode = True
        self.simulationModeStatus.configure(text="SIMULATION", text_color="blue")
        # Don't auto-open textbox window - remove this line:
        # self.showTextboxWindow()
        
        # Auto-load simulated devices
        self.loadSimulatedDevices()
        
        self.logToTextbox("[SIMULATION] Simulation mode started")
        self.logToTextbox("[SIMULATION] No hardware connection required")
        self.logToTextbox("[SIMULATION] All commands will be simulated with realistic responses")
        msgbox.showinfo("Simulation Mode", "Simulation mode is now active.\n\nSimulated devices have been loaded.\nSelect a device and trigger fire events.")


    
    def stopSimulationMode(self):
        """Stop simulation mode"""
        self.simulation_mode = False
        self.simulationModeStatus.configure(text="DISCONNECTED", text_color="red")
        self.logToTextbox("[SIMULATION] Simulation mode stopped")
    
    def logToTextbox(self, message):
        """Helper to log messages to the textbox"""
        timestamp = time.strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\n"
        if hasattr(self, 'serialReceiveTextBox'):
            self.serialReceiveTextBox.insert('end', formatted_message)
            self.serialReceiveTextBox.see('end')
        print(formatted_message.strip())
    
    def simulateCommand(self, command, description=""):
        """Simulate a command and generate realistic response"""
        self.showTextboxWindow()
        self.logToTextbox(f"[TX] {command.strip()}")
        
        # Simulate processing delay
        def delayed_response():
            time.sleep(0.15)  # Simulate transmission delay
            response = self.generateSimulatedResponse(command)
            self.after(0, lambda: self.logToTextbox(f"[RX] {response}"))
        
        threading.Thread(target=delayed_response, daemon=True).start()
    
    def generateSimulatedResponse(self, command):
        """Generate a simulated response based on command type"""
        cmd = command.lower().strip()
        
        if cmd.startswith("an "):
            # Analogue command
            parts = cmd.split()
            if len(parts) >= 4:
                return f"OK - Analogue set: Device {parts[1]}, Channel {parts[2]}, Value {parts[3]}"
            return "OK - Analogue command accepted"
        
        elif cmd.startswith("ar "):
            # Analogue readings
            return "Device 1: Ch1=25, Ch2=30, Ch3=18, Ch4=22, Ch5=0, Ch6=0"
        
        elif cmd.startswith("play "):
            # Play fire simulation
            if "stop" in cmd:
                return "OK - Fire simulation stopped"
            return "OK - Fire simulation started"
        
        elif cmd.startswith("ds"):
            # Device status - return simulated device list
            return "OK - Device list loaded (simulation)"
        
        elif cmd.startswith("dc "):
            return "Device Config: Type=Optical, Sector=1, State=Normal"
        
        elif cmd.startswith("map"):
            return "MAP: Loop 1 - 5 devices active"
        
        elif cmd.startswith("reset") or cmd.startswith("rst"):
            return "OK - Panel reset complete"
        
        elif cmd.startswith("silence") or cmd.startswith("sil"):
            return "OK - Alarms silenced"
        
        else:
            return "OK - Command acknowledged"
    
    def loadSimulatedDevices(self):
        """Load simulated devices into the treeview"""
        # Clear existing items
        for item in self.treeview.get_children():
            self.treeview.delete(item)
        
        # Create simulated device data
        self.arraylist = [{
            'child_data_list': [
                {'sector': '1', 'sector_state': 'Normal', 'anal': 'Ch1=25, Ch2=30'},
                {'sector': '1', 'sector_state': 'Normal', 'anal': 'Ch1=22, Ch2=28'},
                {'sector': '2', 'sector_state': 'Normal', 'anal': 'Ch1=20, Ch2=25'},
                {'sector': '2', 'sector_state': 'Normal', 'anal': 'Ch1=18, Ch2=22'},
                {'sector': '3', 'sector_state': 'Normal', 'anal': 'Ch1=30, Ch2=35'},
                {'sector': '3', 'sector_state': 'Normal', 'anal': 'Ch1=28, Ch2=32'},
                {'sector': '4', 'sector_state': 'Normal', 'anal': 'Ch1=15, Ch2=20'},
                {'sector': '4', 'sector_state': 'Normal', 'anal': 'Ch1=12, Ch2=18'},
                {'sector': '5', 'sector_state': 'Normal', 'anal': 'Ch1=35, Ch2=40'},
                {'sector': '5', 'sector_state': 'Normal', 'anal': 'Ch1=33, Ch2=38'},
            ]
        }]
        
        # Add simulated devices to treeview - more realistic device list
        simulated_devices = [
            "1 Optical Smoke Detector - Corridor A",
            "2 Heat Detector - Kitchen", 
            "3 Optical Smoke Detector - Office 101",
            "4 MCP (Manual Call Point) - Main Entrance",
            "5 Multi-Sensor - Server Room",
            "6 Optical Smoke Detector - Corridor B",
            "7 Heat Detector - Plant Room",
            "8 MCP (Manual Call Point) - Fire Exit",
            "9 Beam Detector - Warehouse",
            "10 Multi-Sensor - Reception",
        ]
        
        for i, device in enumerate(simulated_devices, 1):
            self.treeview.insert('', 'end', text=device, iid=str(i*4-3))
        
        # Only log if textbox exists
        if hasattr(self, 'serialReceiveTextBox'):
            self.logToTextbox("[SIMULATION] Loaded 10 simulated devices")
            self.logToTextbox("[SIMULATION] Select a device to view details")
        
        print("[SIMULATION] Loaded 10 simulated devices")

    # ============== MODIFIED EXISTING METHODS ==============

    def on_treeview_select(self, event):
        try:
            selection = self.treeview.selection()
            if not selection:
                return
                
            # Get the selected item's ID
            selected_item_id = (int(selection[0]) - 1) // 4
            print(f"Selected item ID: {selected_item_id}")

            # Check if arraylist exists
            if not hasattr(self, 'arraylist') or not self.arraylist:
                if self.simulation_mode:
                    self.loadSimulatedDevices()
                return

            # Get the corresponding data from the arraylist
            child_data_list = self.arraylist[0]['child_data_list']

            # Check if the index is within the bounds of the list
            if 0 <= selected_item_id < len(child_data_list):
                selected_data = child_data_list[selected_item_id]
                print(f"Selected data: {selected_data}")

                # Update the labels with the selected data
                self.serialCommsLabelValue2.configure(text=selected_data['sector'])
                self.serialCommsLabelValue4.configure(text=selected_data['anal'])
                sector_state = selected_data['sector_state']
                self.serialCommsLabelValue3.configure(text=(str(sector_state) if sector_state else "N/A"))
            else:
                print("Index out of range.")
        except Exception as e:
            print(f"Selection error: {e}")

    def showTextboxWindow(self):
        if hasattr(self, 'textboxWindow') and self.textboxWindow.winfo_exists():
            # Use existing window
            self.textboxWindow.deiconify()
        else:
            # Create new window
            self.textboxWindow = Toplevel(self)
            self.textboxWindow.title("Command Terminal")
            self.textboxWindow.geometry("550x450")

            # Add mode indicator
            mode_text = "SIMULATION MODE" if self.simulation_mode else "HARDWARE MODE"
            mode_color = "blue" if self.simulation_mode else "green"
            self.terminalModeLabel = customtkinter.CTkLabel(self.textboxWindow, text=mode_text, 
                                                            text_color=mode_color, font=("Arial", 12, "bold"))
            self.terminalModeLabel.pack(pady=5)

            self.serialReceiveTextBox = customtkinter.CTkTextbox(self.textboxWindow, width=500, height=350,
                                                                  font=("Consolas", 10))
            self.serialReceiveTextBox.pack(pady=5)
            
            buttonFrame = customtkinter.CTkFrame(self.textboxWindow)
            buttonFrame.pack(pady=5)
            
            clearTextboxBtn = customtkinter.CTkButton(buttonFrame, text="Clear", command=self.clearTextBox)
            closeTextboxBtn = customtkinter.CTkButton(buttonFrame, text="Close", command=self.closeTextboxWindow)

            clearTextboxBtn.pack(side='left', padx=5)
            closeTextboxBtn.pack(side='right', padx=5)

    def closeTextboxWindow(self):
        self.textboxWindow.destroy()
        delattr(self, 'textboxWindow')

    def comboBoxsendVariables(self):
        selected_command = self.combobox_1.get()
        print("Selected Command:", selected_command)
        if selected_command:
            selected_command = selected_command[:30]
        # Create a dictionary to map each command to its corresponding entry
        command_entries = {
            "Set analogue for dev": "an <n> <c> [r]",
            "Show analogue readings for device": "ar <n>",
            "Ramp analogue channel": "ramp <n> <c> <s> <f> <d>",
            "Scale analogue channel": "scale <n> <c> <s>",
            "Show device <n> config": "dc <n>",
            "Dump eeprom of device": "de <n>",
            "Dump": "df <x> <y>",
            "Show status of device": "dd <n> [m]",
            "Show status of device (shortform)": "ds <n> [m]",
            "Write eeprom to device": "we <n> <x> <y...>",
            "Check eeprom checksums of device": "ce <n> [m]",
            "Show map": "map",
            "wiring split/join": "wiring split/join <n><p>",
            "Apply an offset to the reply time for device": "reply <n> <o>",
            "Play analogue simulation to device": "play <n> <num/file/stop>",
            "Add a new device": "device add",
            "Delete all devices": "device delete all",
            "Change a device": "device <n>",
            "Open/Close Breaker": "breaker <o/c> <n> <dev>",
            "Lose a device": "lose <n>",
            "Restore a device": "restore <n>",
            "Execute commands from file": "exec <file>",
            "Load devices backup file": "load backup <file>",
            "Save devices backup file": "save backup <file>",
            "Save devices config file/output": "save config <file/->",
            "Set debug level to n or save current to flash": "debug n/save",
            "Set the time": "time [hh:mm:ss dd/mm/yy]"
        }

        # Get the corresponding entry for the selected command
        entry = command_entries.get(selected_command, "")
        print("Entry:", entry)
        dialog = customtkinter.CTkInputDialog(text=entry, title="Send Selected Command")
        result = dialog.get_input()
        if result is None:
            print("Dialog was cancelled.")
            return
        result = result + "\r\n"
        
        # Check if in simulation mode
        if self.simulation_mode:
            self.simulateCommand(result)
        else:
            self.mySerial.write(result.encode())
            print("Result:", result)
            try:
                self.showTextboxWindow()
                self.serialReceiveTextBox.insert('end', self.mySerial.serialDataReceived.encode())
            except tkinter.TclError:
                print("Error: Textbox has been closed.")
            
    def loadTree(self):
        # Check if in simulation mode
        if self.simulation_mode:
            self.loadSimulatedDevices()
            return
            
        # Original code for real hardware
        self.mySerial.commandInProgress = True
        self.mySerial.write("ds\n\r".encode())
        threadCommand = threading.Thread(target=command_handler.treeViewHandler, args=(self, self.mySerial))
        threadCommand.start()
    
    def comboBoxsend2(self):
        selected_text = self.combobox_fire.get()
        selected_item = self.treeview.selection()

        self.command_mapping = {
            "Heat 1 Deg": "5",
            "Heat 3 Deg": "4",
            "Heat 5 Deg": "3",
            "Heat 10 Deg": "2",
            "Heat 20 Deg": "1",
            "Heat 30 Deg": "0",
            "TS1 Fire": "15",
            "TS2 Fire": "16",
            "TS3 Fire": "17",
            "TS4 Fire": "18",
            "TS5 Fire": "19",
            "TS8 Fire": "20"
        }

        # For Optical Fire and MCP, require device selection
        if selected_text in ["Optical Fire", "MCP"]:
            if not selected_item:
                messagebox.showerror("Error", "Please select a device from the tree first.")
                return
            
            # Get device info for the message
            device_name = self.treeview.item(selected_item)["text"]
            device_id = device_name.split(" ")[0] if device_name.split(" ")[0].isdigit() else "1"
            
            if selected_text == "Optical Fire":
                command = f"an {device_id} 1 60\r\n"
            elif selected_text == "MCP":
                command = f"an {device_id} 6 MCPFIRE\r\n"
            
            # Check simulation mode
            if self.simulation_mode:
                self.simulateCommand(command, f"Triggering {selected_text}")
                self.simulateFireEvent(selected_text, device_name)
            else:
                self.mySerial.write(command.encode())
                if not hasattr(self, 'textboxWindow'):
                    self.showTextboxWindow()
                self.serialReceiveTextBox.insert('end', self.mySerial.serialDataReceived)
                
        elif selected_text == "Real Fire":
            # Real Fire requires device selection and shows options dialog
            if not selected_item:
                messagebox.showerror("Error", "Please select a device from the tree first.")
                return
                
            item_id = self.treeview.item(selected_item)["text"]
            if item_id.split(" ")[0].isdigit():
                item_id = int(item_id.split(" ")[0])
            
                # Create the dialog window
                dialog = Toplevel(self)
                dialog.title("Select Fire Type")
                dialog.geometry("250x120")
                
                label = customtkinter.CTkLabel(dialog, text="Select fire simulation type:")
                label.pack(pady=5)
                
                # Create the CTkComboBox widget
                options = list(self.command_mapping.keys())
                playFireBtn = customtkinter.CTkComboBox(dialog, values=options)
                playFireBtn.pack(pady=5)
                playFireBtn.set(options[0])
                
                btn_other = customtkinter.CTkButton(dialog, text="Start Fire", 
                                                    command=lambda: self.sendOption(playFireBtn.get(), dialog, item_id))
                btn_other.pack(pady=10)
            else:
                print("Selected item does not contain a valid integer.")
        else:
            messagebox.showerror("Error", "Please select a fire type from the dropdown.")

    def simulateFireEvent(self, fire_type, device_name="Device 1"):
        """Simulate a fire event with realistic analogue ramping"""
        self.showTextboxWindow()
        self.fire_simulation_active = True
        
        # Get device ID from name
        device_id = device_name.split(" ")[0] if device_name.split(" ")[0].isdigit() else "1"
        
        def fire_sequence():
            # Determine thresholds based on fire type
            if "Heat" in fire_type:
                # Heat detector - temperature rises
                channel = "Temperature"
                unit = "°C"
                start_value = 22  # Room temperature
                pre_alarm_threshold = 54
                alarm_threshold = 62
                max_value = 85
                increment = 2.5
                delay = 0.4
            elif "MCP" in fire_type or "Manual" in device_name:
                # MCP is instant - no ramping needed
                self.after(0, lambda: self.logToTextbox(f"[{device_name}] Manual Call Point ACTIVATED"))
                time.sleep(0.2)
                self.after(0, lambda: self.logToTextbox("[PANEL] *** FIRE ALARM - MCP ACTIVATION ***"))
                self.after(0, lambda: self.logToTextbox("[PANEL] Zone 1 in ALARM"))
                self.after(0, lambda: self.logToTextbox("[PANEL] Sounders ACTIVATED"))
                self.after(0, lambda: self.logToTextbox("[PANEL] Cause/Effect program running"))
                
                # Update sidebar to show ALARM state
                self.after(0, lambda: self.serialCommsLabelValue3.configure(text="FIRE ALARM", text_color="red"))
                return
            else:
                # Optical/Smoke detector - obscuration increases  
                channel = "Obscuration"
                unit = "%obs/m"
                start_value = 0.2
                pre_alarm_threshold = 1.5
                alarm_threshold = 2.5
                max_value = 4.0
                increment = 0.15
                delay = 0.3
            
            current_value = start_value
            pre_alarm_triggered = False
            alarm_triggered = False
            
            self.after(0, lambda: self.logToTextbox(f"[{device_name}] Starting fire simulation..."))
            self.after(0, lambda: self.logToTextbox(f"[{device_name}] {channel}: {current_value:.1f}{unit}"))
            
            while self.fire_simulation_active and current_value < max_value:
                time.sleep(delay)
                
                # Add some randomness to make it realistic
                import random
                current_value += increment * random.uniform(0.8, 1.2)
                
                # Update channel display in sidebar
                channel_text = f"Ch1={current_value:.1f}"
                self.after(0, lambda t=channel_text: self.serialCommsLabelValue4.configure(text=t))
                
                # Log the current reading
                self.after(0, lambda v=current_value: self.logToTextbox(
                    f"[{device_name}] {channel}: {v:.1f}{unit}"))
                
                # Check for pre-alarm threshold
                if not pre_alarm_triggered and current_value >= pre_alarm_threshold:
                    pre_alarm_triggered = True
                    self.after(0, lambda: self.logToTextbox(""))
                    self.after(0, lambda: self.logToTextbox(f"[PANEL] *** PRE-ALARM on {device_name} ***"))
                    self.after(0, lambda: self.logToTextbox(f"[PANEL] {channel} threshold exceeded: {pre_alarm_threshold}{unit}"))
                    self.after(0, lambda: self.serialCommsLabelValue3.configure(text="PRE-ALARM", text_color="orange"))
                    time.sleep(0.5)
                
                # Check for fire alarm threshold
                if not alarm_triggered and current_value >= alarm_threshold:
                    alarm_triggered = True
                    self.after(0, lambda: self.logToTextbox(""))
                    self.after(0, lambda: self.logToTextbox("=" * 50))
                    self.after(0, lambda: self.logToTextbox(f"[PANEL] *** FIRE ALARM on {device_name} ***"))
                    self.after(0, lambda: self.logToTextbox("=" * 50))
                    self.after(0, lambda: self.logToTextbox(f"[PANEL] {channel} alarm threshold: {alarm_threshold}{unit}"))
                    self.after(0, lambda: self.logToTextbox("[PANEL] Zone 1 in ALARM"))
                    self.after(0, lambda: self.logToTextbox("[PANEL] Sounders ACTIVATED"))
                    self.after(0, lambda: self.logToTextbox("[PANEL] Cause/Effect program running"))
                    self.after(0, lambda: self.logToTextbox("[PANEL] Fire brigade notification sent"))
                    self.after(0, lambda: self.serialCommsLabelValue3.configure(text="FIRE ALARM", text_color="red"))
            
            if not self.fire_simulation_active:
                self.after(0, lambda: self.logToTextbox("[SIMULATION] Fire simulation stopped by user"))
        
        self.fire_simulation_thread = threading.Thread(target=fire_sequence, daemon=True)
        self.fire_simulation_thread.start()

    def stopFire(self):
        """Stop fire simulation and reset panel"""
        self.fire_simulation_active = False
        
        if self.simulation_mode:
            self.showTextboxWindow()
            self.logToTextbox("")
            self.logToTextbox("[PANEL] *** SYSTEM RESET ***")
            self.logToTextbox("[PANEL] Alarms silenced")
            self.logToTextbox("[PANEL] Sounders deactivated")
            self.logToTextbox("[PANEL] System returning to normal...")
            
            # Reset sidebar values
            self.serialCommsLabelValue3.configure(text="Normal", text_color="green")
            self.serialCommsLabelValue4.configure(text="Ch1=0.2")
            
            time.sleep(0.5)
            self.logToTextbox("[PANEL] System normal - monitoring active")
        else:
            self.mySerial.write("play stop\r\n".encode())

    def sendOption(self, selected_text, dialog, item_id):
        if not hasattr(self, 'command_mapping'):
            error_message = "Please load the list of devices and select a device."
            messagebox.showerror("Error", error_message)
            return

        selected_command = self.command_mapping.get(selected_text, None)
        if selected_command:
            result = "play " + str(item_id) + " " + selected_command + "\r\n"
            
            # Get device name for display
            selected_item = self.treeview.selection()
            device_name = f"Device {item_id}"
            if selected_item:
                device_name = self.treeview.item(selected_item)["text"]
            
            # Check simulation mode
            if self.simulation_mode:
                self.simulateCommand(result, f"Playing {selected_text} on device {item_id}")
                self.simulateFireEvent(selected_text, device_name)
            else:
                self.mySerial.write(result.encode())
                print("Result:", result)
                self.showTextboxWindow()
                self.serialReceiveTextBox.insert('end', self.mySerial.serialDataReceived.encode())
            
            dialog.destroy()
        else:
            print("Selected text not found in command mapping.")

    def change_appearance_mode_event(self, new_appearance_mode: str):
        customtkinter.set_appearance_mode(new_appearance_mode)
        
    def change_scaling_event(self, new_scaling: str):
        new_scaling_float = int(new_scaling.replace("%", "")) / 100
        customtkinter.set_widget_scaling(new_scaling_float)
       
    def stopSerCommsEvent(self):
        # Deactivate the Stop button and activate the Start button and Exit button
        self.mySerial.closePort()
        self.simulationModeStatus.configure(text="DISCONNECTED", text_color="red")
      
    def openSerialPortWindow(self):
        # Create a new window
        top = tkinter.Toplevel(self)
        top.title("Serial Port Selection")

        # Create the label
        self.serialCommsLabel = customtkinter.CTkLabel(top, text="Serial Comms Connection")
        self.serialCommsLabel.grid(row=5, column=0, columnspan=1, padx=10, pady=10, sticky="")

        # Add simulation mode option to the port list
        available_ports = ["SIMULATION MODE"] + [port.device for port in serial.tools.list_ports.comports()]
        
        # Create the comportCombo combobox
        self.comportCombo = customtkinter.CTkComboBox(top, values=available_ports)
        self.comportCombo.grid(row=6, column=0, pady=10, padx=20, sticky="n")
        self.comportCombo.set("SIMULATION MODE")  # Default to simulation

        # Create the baudrateCombo combobox
        self.baudrateCombo = customtkinter.CTkComboBox(top,
                                                    values=["115200"])
        self.baudrateCombo.grid(row=7, column=0, pady=10, padx=20, sticky="n")

        # Create the start button
        self.startButton = customtkinter.CTkButton(top, text="Start", command=lambda: self.startSerCommsEvent(top))
        self.startButton.grid(row=8, column=0, pady=10, padx=20, sticky="n")
        self.stopButton = customtkinter.CTkButton(top, text="Stop", command=self.stopSerCommsEvent)
        self.stopButton.grid(row=9, column=0, pady=10, padx=20, sticky="n")

    def startSerCommsEvent(self, top):
        global serial_is_open, ser, thread              
        selected_port = self.comportCombo.get()
        
        # Check if simulation mode selected
        if selected_port == "SIMULATION MODE":
            self.startSimulationMode()
            top.destroy()
            return
        
        if self.mySerial.openPort(selected_port):
            self.simulation_mode = False
            self.simulationModeStatus.configure(text="CONNECTED", text_color="green")
            TeraTermSimulator.startThreads(self.mySerial, self)
            print("Serial communication started.")
            # Close the popup window
            top.destroy()
        else:
            tkinter.messagebox.showerror("Error", "Failed to open serial port.")

    def stopFire(self):
        if self.simulation_mode:
            self.simulateCommand("play stop\r\n", "Stopping fire simulation")
            self.logToTextbox("[PANEL] Fire simulation stopped")
            self.logToTextbox("[PANEL] Sounders silenced")
            self.logToTextbox("[PANEL] System returning to normal")
        else:
            self.mySerial.write("play stop\r\n".encode())
     
    def send_command_event(self):
        print("Command Sent")

    def aboutDeviceSimulator(self):
        about_text = """Loop Device Simulator
        
This tool simulates fire panel loop devices for testing and demonstration.

SIMULATION MODE:
- No hardware required
- Realistic command responses
- Fire event simulation

HARDWARE MODE:
- Connect via RS-232 serial
- Real panel communication
        
Originally developed for Honeywell Vigilon panels."""
        dialog = tkinter.messagebox.showinfo(title="About Loop Device Simulator", message=about_text)

    def open_file_event(self):
        self.destroy()

    def onExit(self):
        global running
        running = True
        if running:
            response = messagebox.askyesno("Confirmation", "The application is currently running. Are you sure you want to exit?")
            if response:
                self.destroy()

    def retrieveDevices(self):
          while True:
            data = ser.readline().decode().strip()
            if data:
                devices = data.split(',')
            for device in devices:
                self.treeview.insert('', 'end', text=device)

    def clearTextBox(self):
        if hasattr(self, 'serialReceiveTextBox'):
            self.serialReceiveTextBox.delete('1.0', END)

    def updateTextBox(self, someText):
        self.serialReceiveTextBox += someText

    def update_clear_button(self):
        if self.serialReceiveTextBox.get('1.0', 'end-1c') == '':
            self.clearTextBox.config(state="disabled")
        else:
            self.clearTextBox.config(state="normal")

    def AddToRunningTextBox(self, textToDisplay):
        if self.addToRunningFlag == True:
            if hasattr(self, 'textboxWindow'):
                self.showTextboxWindow()
                self.serialReceiveTextBox.insert('end', textToDisplay)
                
    def manageRunningTextBox(self, addFlag):
        self.addToRunningFlag = addFlag
        print(self.addToRunningFlag)