"""
File: osc-stream-viewer.py
Author: Jesse Cogswell
Date Created: 8/3/2025
Version: 1.0.0
Revisions:

Description:
Opens a TKinter GUI allowing user to connect to an OSC source using UDP and monitor incoming OSC messages
"""

from pythonosc.osc_server import AsyncIOOSCUDPServer
from pythonosc.dispatcher import Dispatcher
import asyncio
import tkinter as tk
from tkinter import scrolledtext

async def main():
    root = tk.Tk()
    viewer = OSCViewer(root)
    task1 = viewer.loop.create_task(viewer.tk_loop())
    viewer.tasks.append(task1)
    await task1

class OSCViewer:
    def __init__(self, root):
        self.__class__.active = False
        self.gui = True
        self.__class__.ip_address = "127.0.0.1"
        self.__class__.port = 8001
        self.root = root
        self.loop = asyncio.get_running_loop()
        self.tasks = []

        self.root.title("OSC Stream Viewer")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.configure(bg="gray7")
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)
        self.create_widgets()

        self.dispatcher = Dispatcher()
        self.dispatcher.map("*", self.filter_handler)
    
    def create_widgets(self):
        # Create and grid Main frame
        self.frame = tk.LabelFrame(self.root, height=200, width = 200, relief="ridge", text="OSC Stream", bg="gray7", fg="ghost white")
        self.frame.grid(row=0, column=0, padx=10, pady=10, sticky=tk.N + tk.W + tk.E + tk.S)
        self.text_box = scrolledtext.ScrolledText(self.frame, bg="gray10", fg="light gray", height=20, width=80, relief="groove", borderwidth=2, state="disabled", wrap="none")
        self.text_box.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.frame.grid_columnconfigure(0, weight=1)
        self.frame.grid_rowconfigure(0, weight=1)

        #Create and grid control subframe
        self.control_frame = tk.Frame(self.root, relief="flat", bg="gray7")
        self.control_frame.grid(row=1,column=0, sticky=tk.W)
        self.entry_frame = tk.Frame(self.control_frame, relief="flat", bg="gray7")
        self.entry_frame.grid(row=0, column=0, sticky=tk.W, padx=5)
        self.ip_label = tk.Label(self.entry_frame, text="IP Address: ", fg="ghost white", bg="gray7")
        self.ip_label.grid(row=1, column=0, sticky=tk.E, pady=5)
        self.port_label = tk.Label(self.entry_frame, text="Port: ", fg="ghost white", bg="gray7")
        self.port_label.grid(row=2, column=0, sticky=tk.E)
        self.ip_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray")
        self.ip_entry.insert(0, self.ip_address)
        self.ip_entry.grid(row=1, column=1, sticky=tk.W)
        self.port_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray")
        self.port_entry.insert(0, f"{self.port}")
        self.port_entry.grid(row=2, column=1, sticky=tk.W)

        self.connect_button = tk.Button(self.control_frame, text="Connect", command=self.toggle_connect, default=tk.ACTIVE, relief="groove", fg="ghost white", bg="gray7", width=12, height=2)
        self.connect_button.grid(row=0, column=1, sticky=tk.S, padx=10, pady=20)
        self.connect_button.focus_set()
    
    def toggle_connect(self):
        if self.active:
            self.active = False
            self.text_box.configure(state="normal", fg="dim gray")
            self.text_box.insert(tk.INSERT, "Ending Stream\n")
            self.text_box.configure(state="disabled")
            self.connect_button.configure(relief="groove", bg="gray7")
            self.ip_entry.configure(state=tk.NORMAL)
            self.port_entry.configure(state=tk.NORMAL)
        else:
            try:
                self.ip_address = self.ip_entry.get()
                self.port = int(self.port_entry.get())
                self.active = True
                self.text_box.configure(state="normal", fg="light gray")
                self.text_box.insert(tk.INSERT, f"Starting Stream on {self.ip_address}: {self.port}...\n")
                self.text_box.configure(state="disabled")
                self.connect_button.configure(relief="sunken", bg="dodger blue")
                self.ip_entry.configure(state=tk.DISABLED)
                self.port_entry.configure(state=tk.DISABLED)
                
                self.tasks.append(self.loop.create_task(self.init_main()))
            except:
                pass
        
        self.text_box.see("end")
    
    def add_text(self, text):
        self.text_box.configure(state="normal")
        self.text_box.insert(tk.INSERT, f"{text}\n")
        self.text_box.configure(state="disabled")
        self.text_box.see("end")
    
    def close_window(self):
        self.active = False
        self.gui = False
        print("Closing OSC Stream Viewer")

    async def tk_loop(self):
        print("Starting OSC Stream Viewer")
        while self.gui:
            self.root.update()
            await asyncio.sleep(1 / 20)
    
    async def osc_loop(self):
        while self.active:
           await asyncio.sleep(1 / 20)
    
    async def init_main(self):
        print(f"Listening on {self.ip_address}: {self.port}")
        server = AsyncIOOSCUDPServer((self.ip_address, self.port), self.dispatcher, asyncio.get_event_loop())
        transport, protocol = await server.create_serve_endpoint()

        await self.osc_loop()

        transport.close()
    
    def filter_handler(self, address, *args):
        if self.active:
            self.add_text(f"{address}: {args}")    

if __name__ == "__main__":
    asyncio.run(main())