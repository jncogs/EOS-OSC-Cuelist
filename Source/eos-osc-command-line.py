"""
File: eos-osc-command-line.py
Author: Jesse Cogswell
Date Created: 8/3/2025
Version 1.0.0
Revisions:

Description:
Opens a TKinter GUI allowing user to connect to an ETC Eos console with OSC using UDP and read the full OSC stream as well as send Eos OSC strings
"""

from pythonosc.osc_server import AsyncIOOSCUDPServer
from pythonosc.dispatcher import Dispatcher
from pythonosc.udp_client import SimpleUDPClient
import asyncio
import tkinter as tk
from tkinter import scrolledtext, ttk

async def main():
    loop = asyncio.get_event_loop()
    root = tk.Tk()
    command_line = OSCCommandLine(root)
    task1 = command_line.loop.create_task(command_line.tk_loop())
    command_line.tasks.append(task1)
    await task1

class OSCCommandLine:
    def __init__(self, root):
        self.active = False
        self.gui = True
        self.rx_ip_address = "127.0.0.1"
        self.tx_ip_address = "127.0.0.1"
        self.rx_port = 8001
        self.tx_port = 8000
        self.interval = 1 / 20
        self.root = root
        self.loop = asyncio.get_running_loop()
        self.tasks = []
        self.last_command = ""
        self.command_var = tk.StringVar()
        self.command_values = []

        self.root.title("Eos OSC Command Line")
        self.root.columnconfigure(0, weight=10)
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.configure(bg="gray7")
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("active.TCombobox", fieldbackground="gray10", foreground="ghost white", background="gray10", arrowcolor="ghost white", insertcolor="light gray")
        style.configure("disable.TCombobox", fieldbackground="gray7", foreground="dim gray", background="gray7", arrowcolor="ghost white", insertcolor="dim gray")
        self.create_widgets()

        self.stream_dispatch = Dispatcher()
        self.stream_dispatch.map("*", self.stream_filter_handler)
        self.stream_dispatch.map("/eos/out/get/*", self.get_filter_handler)
        self.stream_dispatch.map("/eos/out/notify/*", self.notify_filter_handler)
    
    def create_widgets(self):
        self.left_frame = tk.Frame(self.root, bg="gray7")
        self.right_frame = tk.Frame(self.root, bg="gray7")
        self.left_frame.grid(row=0, column=0, sticky=tk.N + tk.W + tk.E + tk.S)
        self.right_frame.grid(row=0, column=1, sticky=tk.N + tk.W + tk.E + tk.S)
        self.left_frame.grid_columnconfigure(0, weight=1)
        self.left_frame.grid_rowconfigure(0, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(0, weight=1)

        self.output_frame = tk.LabelFrame(self.left_frame, height=200, width=200, relief="ridge", text="Eos Output", bg="gray7", fg="ghost white")
        self.output_window = scrolledtext.ScrolledText(self.output_frame, bg="gray10", fg="light gray", height=20, width=100, relief="groove", borderwidth=2, state="disabled")
        self.command_frame = tk.Frame(self.left_frame, bg="gray7")
        self.output_frame.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.output_window.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.command_frame.grid(row=1, column=0, padx=5, pady=5, sticky=tk.W + tk.E)
        self.output_frame.grid_columnconfigure(0, weight=1)
        self.output_frame.grid_rowconfigure(0, weight=1)
        self.command_frame.grid_columnconfigure(1, weight=1)

        self.command_label = tk.Label(self.command_frame, text="OSC Command Line: /eos/", fg="ghost white", bg="gray7")
        self.command_label.option_add("*TCombobox*Listbox.background", "gray10")
        self.command_label.option_add("*TCombobox*Listbox.foreground", "ghost white")
        self.command_entry = ttk.Combobox(self.command_frame, textvariable=self.command_var, values=self.command_values, style="disable.TCombobox")
        self.command_label.grid(row=0, column=0)
        self.command_entry.grid(row=0, column=1, sticky=tk.E + tk.W)
        self.command_entry.bind("<Return>", self.on_command_enter)
        self.command_entry.bind("<Up>", self.on_command_up)

        self.stream_frame = tk.LabelFrame(self.right_frame, height=200, width=200, relief="ridge", text="OSC Stream", bg="gray7", fg="ghost white")
        self.stream_window = scrolledtext.ScrolledText(self.stream_frame, bg="gray10", fg="light gray", height=20, width=60, relief="groove", borderwidth=2, state="disabled")
        self.settings_frame = tk.LabelFrame(self.right_frame, height=200, width=200, relief="ridge", text="Network Settings", bg="gray7", fg="ghost white")
        self.entry_frame = tk.Frame(self.settings_frame, bg="gray7")
        self.stream_frame.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.stream_window.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.settings_frame.grid(row=1, column=0, padx=5, pady=5, sticky=tk.W +tk.E)
        self.entry_frame.grid(row=0, column=0, sticky=tk.W + tk.E)
        self.stream_frame.grid_columnconfigure(0, weight=1)
        self.stream_frame.grid_rowconfigure(0, weight=1)
        self.settings_frame.grid_columnconfigure(0, weight=1)
        self.entry_frame.grid_columnconfigure(1, weight=1)

        self.rx_ip_label = tk.Label(self.entry_frame, text="Machine IP Address: ", fg="ghost white", bg="gray7")
        self.tx_ip_label = tk.Label(self.entry_frame, text="Console IP Address", fg="ghost white", bg="gray7")
        self.rx_port_label = tk.Label(self.entry_frame, text="RX Port: ", fg="ghost white", bg="gray7")
        self.tx_port_label = tk.Label(self.entry_frame, text="TX Port: ", fg="ghost white", bg="gray7")
        self.rx_ip_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.tx_ip_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.rx_port_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.tx_port_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.rx_ip_entry.insert(0, self.rx_ip_address)
        self.tx_ip_entry.insert(0, self.tx_ip_address)
        self.rx_port_entry.insert(0, self.rx_port)
        self.tx_port_entry.insert(0, self.tx_port)
        self.rx_ip_label.grid(row=0, column=0, padx=5, sticky=tk.E)
        self.tx_ip_label.grid(row=1, column=0, padx=5, sticky=tk.E)
        self.rx_port_label.grid(row=2, column=0, padx=5, pady=5, sticky=tk.E)
        self.tx_port_label.grid(row=3, column=0, padx=5, sticky=tk.E)
        self.rx_ip_entry.grid(row=0, column=1, padx=5, sticky=tk.W + tk.E)
        self.tx_ip_entry.grid(row=1, column=1, padx=5, sticky=tk.W + tk.E)
        self.rx_port_entry.grid(row=2, column=1, padx=5, sticky=tk.W + tk.E)
        self.tx_port_entry.grid(row=3, column=1, padx=5, sticky=tk.W + tk.E)

        self.connect_button = tk.Button(self.settings_frame, text="Connect", command=self.toggle_connect, default=tk.ACTIVE, relief="groove", fg="ghost white", bg="gray7", width=12, height=2)
        self.connect_button.grid(row=1, column=0, padx=5, pady=5, sticky=tk.E + tk.W)
        self.connect_button.focus_set()

    def toggle_connect(self):
        if self.active:
            self.active = False
            self.stream_window.configure(state="normal", fg="dim gray")
            self.stream_window.insert(tk.INSERT, "Ending Stream\n")
            self.stream_window.configure(state="disabled")
            self.output_window.configure(fg="dim gray")
            self.connect_button.configure(relief="groove", bg="gray7")
            self.rx_ip_entry.configure(state=tk.NORMAL)
            self.tx_ip_entry.configure(state=tk.NORMAL)
            self.rx_port_entry.configure(state=tk.NORMAL)
            self.tx_port_entry.configure(state=tk.NORMAL)
            self.command_entry.delete(0, tk.END)
            self.command_entry.configure(style="disable.TCombobox")
        else:
            try:
                self.rx_ip_address = self.rx_ip_entry.get()
                self.tx_ip_address = self.tx_ip_entry.get()
                self.rx_port = int(self.rx_port_entry.get())
                self.tx_port = int(self.tx_port_entry.get())
                self.active = True
                self.stream_window.configure(state="normal", fg="light gray")
                self.stream_window.insert(tk.INSERT, f"Starting Stream on {self.rx_ip_address}: {self.rx_port}...\n")
                self.stream_window.configure(state="disabled")
                self.output_window.configure(fg="light gray")
                self.connect_button.configure(relief="sunken", bg="dodger blue")
                self.rx_ip_entry.configure(state=tk.DISABLED)
                self.tx_ip_entry.configure(state=tk.DISABLED)
                self.rx_port_entry.configure(state=tk.DISABLED)
                self.tx_port_entry.configure(state=tk.DISABLED)
                self.command_entry.configure(style="active.TCombobox")
                self.command_entry.focus_set()

                self.tasks.append(self.loop.create_task(self.init_main()))
            except:
                pass
        
        self.stream_window.see("end")

    def add_stream_text(self, text):
        self.stream_window.configure(state="normal")
        self.stream_window.insert(tk.INSERT, f"{text}\n")
        self.stream_window.configure(state="disabled")
        self.stream_window.see("end")
    
    def add_output_text(self, text):
        self.output_window.configure(state="normal")
        self.output_window.insert(tk.INSERT, f"{text}\n")
        self.output_window.configure(state="disabled")
        self.output_window.see("end")
    
    def on_command_up(self, event):
        self.command_entry.insert(0, self.last_command)
    
    def on_command_enter(self, event):
        if self.active:
            text = f"/eos/{self.command_entry.get()}"
            self.last_command = self.command_entry.get()
            if self.last_command not in self.command_values:
                self.command_values.append(self.last_command)
                self.command_entry.configure(values=self.command_values)
            text_split = text.split("=", maxsplit=1)
            address = text_split[0]
            address.strip()
            if len(text_split) > 1:
                arg_str = text_split[1]
                arg_str.strip()
                args = arg_str.split("|")
                for i in range(len(args)):
                    arg = args[i]
                    arg_split = arg.split("\\")
                    arg_type = arg_split[0]
                    arg_value = arg_split[1]

                    match (arg_type):
                        case ("i"):
                            args[i] = int(arg_value)
                        case ("f"):
                            args[i] = float(arg_value)
                        case __:
                            args[i] = arg_value
            else:
                args = None
            print(f"Sending on {self.tx_ip_address}: {self.tx_port}: {address} | {args}")
            self.add_stream_text(f"TX {address}: {args}")
            client = SimpleUDPClient(self.tx_ip_address, self.tx_port)
            client.send_message(address, args)

        self.command_entry.delete(0, tk.END)
    
    def close_window(self):
        self.gui = False
        self.active = False
        print("Closing Eos OSC Command Line")

    async def tk_loop(self):
        print("Starting Eos OSC Command Line")
        while self.gui:
            self.root.update()
            await asyncio.sleep(self.interval)
    
    async def stream_loop(self):
        while self.active:
            await asyncio.sleep(self.interval)
    
    async def init_main(self):
        print(f"Listening on {self.rx_ip_address}: {self.rx_port}")
        server = AsyncIOOSCUDPServer((self.rx_ip_address, self.rx_port), self.stream_dispatch, asyncio.get_event_loop())
        transport, stream_protocol = await server.create_serve_endpoint()
        
        await self.stream_loop()
        
        transport.close()
        
    def stream_filter_handler(self, address, *args):
        if self.active:
            self.add_stream_text(f"RX {address}: {args}")
    
    def get_filter_handler(self, address, *args):
        if self.active:
            self.add_output_text(f"{address}: {args}")
    
    def notify_filter_handler(self, address, *args):
        if self.active:
            self.add_output_text(f"{address}: {args}")

if __name__ == "__main__":
    asyncio.run(main())