"""
File: eos-osc-cuelist.py
Author: Jesse Cogswell
Date Created: 8/16/2025
Version 1.0.0
Revisions:
    8/18/2025   1.0.1   Fixed bug with Subscribe mode when adding or deleting cues, added /eos/reset anytime a cue is added or deleted

Description:
Opens a TKinter GUI allowing user to connect to an ETC Eos console with OSC using UDP and pull cue data and subscribe to an OSC stream
"""

from pythonosc.osc_server import AsyncIOOSCUDPServer
from pythonosc.dispatcher import Dispatcher
from pythonosc.udp_client import SimpleUDPClient
import asyncio
import socket
import tkinter as tk
from tkinter import scrolledtext, ttk
from cue import Cue, CueChange
from cuepart import CuePart
from time import sleep

def get_machine_ip(index):
    """Returns IP address of NIC of given index. If IP does not exist, returns loopback."""
    hostname = socket.gethostname()
    ips = socket.gethostbyname_ex(hostname)[2]
    try:
        return ips[index]
    except:
        return "127.0.0.1"

async def main():
    loop = asyncio.get_event_loop()
    root = tk.Tk()
    command_line = OSCCuelist(root)
    root.bind("<Alt-c>", lambda event: command_line.toggle_connect())
    root.bind("<Alt-g>", lambda event: command_line.get_cues())
    root.bind("<Alt-f>", lambda event: command_line.toggle_follow())
    root.bind("<Alt-s>", lambda event: command_line.toggle_subscribe())
    root.bind("<Alt-a>", lambda event: command_line.enter_select_rx_ip())
    root.bind("<Alt-d>", lambda event: command_line.enter_select_tx_ip())
    root.bind("<Alt-r>", lambda event: command_line.enter_select_rx_port())
    root.bind("<Alt-t>", lambda event: command_line.enter_select_tx_port())

    task1 = command_line.loop.create_task(command_line.tk_loop())
    #command_line.tasks.append(task1)
    await task1

class OSCCuelist:
    def __init__(self, root):
        self.root = root
        self.active = False
        self.gui = True
        self.stream = False
        self.subscribe = False
        self.building = False
        self.query = False
        self.follow = False
        self.console = False
        self.rx_ip_address = get_machine_ip(0)
        self.tx_ip_address = "127.0.0.1"
        self.rx_port = 8001
        self.tx_port = 8000
        self.interval = 1 / 200
        self.loop = asyncio.get_running_loop()
        self.client = None
        self.last_command = ""
        self.command_values = []
        self.num_cues = 0
        self.cuelist = {}
        self.cuelist_title = "Cuelist 1"
        self.active_cue = -1
        self.prog_var_active = tk.StringVar()
        self.prog_var_total = tk.StringVar()
        self.cue_change = {}

        # Setup root frame.
        self.root.title("Eos OSC Cuelist")
        self.root.columnconfigure(0, weight=10)
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.configure(bg="gray7")
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)

        # Build ttk Style.
        style = ttk.Style()
        style.theme_use("default")
        style.configure("active.TCombobox", fieldbackground="gray10", foreground="ghost white", background="gray10", arrowcolor="ghost white", insertcolor="light gray")
        style.configure("disable.TCombobox", fieldbackground="gray7", foreground="dim gray", background="gray7", arrowcolor="ghost white", insertcolor="dim gray")
        style.configure("Treeview.Heading", background="dim gray", foreground="ghost white")
        style.configure("active.Treeview", fieldbackground="gray7", foreground="ghost white", background="gray10")
        style.configure("follow.Treeview", fieldbackground="gray7", foreground="ghost white", background="gray10")
        style.configure("disable.Treeview", fieldbackground="gray7", foreground="dim gray", background="gray7")
        style.map("follow.Treeview", background=[("selected", "medium blue")])
        style.configure("active.Horizontal.TProgressbar", background="dodger blue", troughcolor="gray10")
        style.configure("disable.Horizontal.TProgressbar", background="gray7", troughcolor="gray7")

        # Build GUI and OSC Dispatcher
        self.create_widgets()
        self.grid_widgets()
        self.build_dispatcher()

    def build_dispatcher(self):
        """Builds out OSC Dispatcher with necessary filter handlers."""
        self.stream_dispatch = Dispatcher()
        self.stream_dispatch.map("*", self.stream_filter_handler)
        self.stream_dispatch.map("/eos/out/get/*", self.get_filter_handler)
        self.stream_dispatch.map("/eos/out/notify/cue/*", self.notify_filter_handler)
        self.stream_dispatch.map("/eos/out/get/cue/*/*/*/list/*", self.get_cue_filter_handler)
        self.stream_dispatch.map("/eos/out/get/cue/1/count", self.get_cue_count_filter_handler)
        self.stream_dispatch.map("/eos/out/get/cuelist/1/*", self.get_cuelist_filter_handler)
        self.stream_dispatch.map("/eos/out/active/cue/1/*", self.active_cue_filter_handler)
        self.stream_dispatch.map("/eos/out/get/cue/1/*", self.get_cue_query_filter_handler)
        self.stream_dispatch.map("/eos/out/get/version", self.get_version_filter_handler)

    
    def create_widgets(self):
        """Creates all GUI widgets."""
        # Create main frames.
        self.left_frame = tk.Frame(self.root, bg="gray7")
        self.right_frame = tk.Frame(self.root, bg="gray7")

        # Create left frame widgets.
        self.output_frame = tk.LabelFrame(self.left_frame, height=200, width=400, relief="ridge", text="Eos Output", bg="gray7", fg="ghost white")
        self.output_window = scrolledtext.ScrolledText(self.output_frame, bg="gray10", fg="light gray", height=8, width=100, relief="groove", borderwidth=2, state="disabled")
        self.command_frame = tk.Frame(self.left_frame, bg="gray7")
        self.cuelist_frame = tk.LabelFrame(self.left_frame, height=1000, width=400, relief="ridge", text=self.cuelist_title, bg="gray7", fg="ghost white")
        self.cuelist_tree = ttk.Treeview(self.cuelist_frame, columns=("Int Up", "Int Down", "Dur", "B", "Label"), height=20, selectmode="browse", show="tree headings", style="disable.Treeview")
        self.setup_tree_columns()
        self.progress_bar_frame = tk.Frame(self.left_frame, bg="gray7")
        self.cuelist_controls_frame = tk.Frame(self.left_frame, bg="gray7")

        # Create command frame widgets.
        self.command_label = tk.Label(self.command_frame, text="OSC Command Line: /eos/", fg="ghost white", bg="gray7", takefocus=False)
        self.command_label.option_add("*TCombobox*Listbox.background", "gray10")
        self.command_label.option_add("*TCombobox*Listbox.foreground", "ghost white")
        self.command_entry = ttk.Combobox(self.command_frame, values=self.command_values, style="disable.TCombobox")
        self.command_entry.bind("<Return>", self.on_command_enter)
        self.command_entry.bind("<Up>", self.on_command_up)

        # Create progress bar widgets.
        self.progress_label_frame = tk.Frame(self.progress_bar_frame, bg="gray7")
        self.progress_label_active = tk.Label(self.progress_label_frame, textvariable=self.prog_var_active, fg="dim gray", bg="gray7", takefocus=False, width=4, anchor="e")
        self.progress_label_divider = tk.Label(self.progress_label_frame, text="/", fg="dim gray", bg="gray7", takefocus=False)
        self.progress_label_total = tk.Label(self.progress_label_frame, textvariable=self.prog_var_total, fg="dim gray", bg="gray7", takefocus=False, width=4, anchor="w")
        self.prog_var_active.set("0")
        self.prog_var_total.set("0")
        self.progress_bar = ttk.Progressbar(self.progress_bar_frame, orient="horizontal", length=100, mode="determinate", takefocus=0, style="disable.Horizontal.TProgressbar")

        # Create cuelist control buttons.
        self.get_cues_button = tk.Button(self.cuelist_controls_frame, text="Get Cues", command=self.get_cues, default=tk.ACTIVE, relief="groove", fg="ghost white", bg="gray7", activebackground="gray7", activeforeground="ghost white", width=12, height=2, state="disabled")
        self.follow_button = tk.Button(self.cuelist_controls_frame, text="Follow Console", command=self.toggle_follow, default=tk.ACTIVE, relief="groove", fg="ghost white", bg="gray7", width=15, height=2)
        self.subscribe_button = tk.Button(self.cuelist_controls_frame, text="Subscribe", command=self.toggle_subscribe, default=tk.ACTIVE, relief="groove", fg="ghost white", bg="gray7", width=12, height=2)

        # Create right frame widgets.
        self.stream_frame = tk.LabelFrame(self.right_frame, height=200, width=200, relief="ridge", text="OSC Stream", bg="gray7", fg="ghost white")
        self.stream_window = scrolledtext.ScrolledText(self.stream_frame, bg="gray10", fg="light gray", height=20, width=60, relief="groove", borderwidth=2, state="disabled")
        self.settings_frame = tk.LabelFrame(self.right_frame, height=200, width=200, relief="ridge", text="Network Settings", bg="gray7", fg="ghost white")
        self.entry_frame = tk.Frame(self.settings_frame, bg="gray7")

        # Create entry frame widgets
        self.rx_ip_label = tk.Label(self.entry_frame, text="Machine IP Address: ", fg="ghost white", bg="gray7")
        self.tx_ip_label = tk.Label(self.entry_frame, text="Console IP Address: ", fg="ghost white", bg="gray7")
        self.rx_port_label = tk.Label(self.entry_frame, text="RX Port: ", fg="ghost white", bg="gray7", takefocus=False)
        self.tx_port_label = tk.Label(self.entry_frame, text="TX Port: ", fg="ghost white", bg="gray7", takefocus=False)
        self.rx_ip_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.tx_ip_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.rx_port_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.tx_port_entry = tk.Entry(self.entry_frame, width=16, bg="gray10", fg="ghost white", disabledbackground="gray7", disabledforeground="dim gray", insertbackground="gray")
        self.rx_ip_entry.insert(0, self.rx_ip_address)
        self.tx_ip_entry.insert(0, self.tx_ip_address)
        self.rx_port_entry.insert(0, self.rx_port)
        self.tx_port_entry.insert(0, self.tx_port)
        self.rx_ip_entry.bind("<Return>", lambda event: self.toggle_connect())
        self.tx_ip_entry.bind("<Return>", lambda event: self.toggle_connect())
        self.rx_port_entry.bind("<Return>", lambda event: self.toggle_connect())
        self.tx_port_entry.bind("<Return>", lambda event: self.toggle_connect())

        # Create connect button.
        self.connect_button = tk.Button(self.settings_frame, text="Connect", command=self.toggle_connect, default=tk.ACTIVE, relief="groove", fg="ghost white", bg="gray7", width=12, height=2)

    def grid_widgets(self):
        """Populates GUI with widgets using the .grid method"""
        # Grid main frames.
        self.left_frame.grid(row=0, column=0, sticky=tk.N + tk.W + tk.E + tk.S)
        self.right_frame.grid(row=0, column=1, sticky=tk.N + tk.W + tk.E + tk.S)
        self.left_frame.grid_columnconfigure(0, weight=1)
        self.left_frame.grid_rowconfigure(2, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(0, weight=1)

        # Grid left frame widgets.
        self.output_frame.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E)
        self.output_window.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.command_frame.grid(row=1, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E)
        self.cuelist_frame.grid(row=2, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.cuelist_tree.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.progress_bar_frame.grid(row=3, column=0, padx=5, pady=5, sticky=tk.W + tk.E)
        self.cuelist_controls_frame.grid(row=4, column=0, padx=5, pady=5, sticky=tk.W + tk.E)
        self.output_frame.grid_columnconfigure(0, weight=1)
        self.output_frame.grid_rowconfigure(0, weight=1)
        self.command_frame.grid_columnconfigure(1, weight=1)
        self.cuelist_frame.grid_columnconfigure(0, weight=1)
        self.cuelist_frame.grid_rowconfigure(0, weight=1)
        self.progress_bar_frame.grid_columnconfigure(1, weight=1)

        # Grid command frame widgets.
        self.command_label.grid(row=0, column=0)
        self.command_entry.grid(row=0, column=1, sticky=tk.E + tk.W)

        # Grid progress bar frame widgets.
        self.progress_label_active.grid(row=0, column=0)
        self.progress_label_divider.grid(row=0, column=1)
        self.progress_label_total.grid(row=0, column=2)
        self.progress_label_frame.grid(row=0, column=0)
        self.progress_bar.grid(row=0, column=1, sticky=tk.W + tk.E)

        # Grid cuelist control buttons.
        self.get_cues_button.grid(row=0, column=0, padx=5, pady=5)
        self.follow_button.grid(row=0, column=1, padx=5, pady=5)
        self.subscribe_button.grid(row=0, column=2, padx=5, pady=5)

        # Grid right frame widgets.
        self.stream_frame.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.stream_window.grid(row=0, column=0, padx=5, pady=5, sticky=tk.N + tk.W + tk.E + tk.S)
        self.settings_frame.grid(row=1, column=0, padx=5, pady=5, sticky=tk.W +tk.E)
        self.entry_frame.grid(row=0, column=0, sticky=tk.W + tk.E)
        self.stream_frame.grid_columnconfigure(0, weight=1)
        self.stream_frame.grid_rowconfigure(0, weight=1)
        self.settings_frame.grid_columnconfigure(0, weight=1)
        self.entry_frame.grid_columnconfigure(1, weight=1)

        # Grid entry frame widgets.
        self.rx_ip_label.grid(row=0, column=0, padx=5, sticky=tk.E)
        self.tx_ip_label.grid(row=1, column=0, padx=5, sticky=tk.E)
        self.rx_port_label.grid(row=2, column=0, padx=5, pady=5, sticky=tk.E)
        self.tx_port_label.grid(row=3, column=0, padx=5, sticky=tk.E)
        self.rx_ip_entry.grid(row=0, column=1, padx=5, sticky=tk.W + tk.E)
        self.tx_ip_entry.grid(row=1, column=1, padx=5, sticky=tk.W + tk.E)
        self.rx_port_entry.grid(row=2, column=1, padx=5, sticky=tk.W + tk.E)
        self.tx_port_entry.grid(row=3, column=1, padx=5, sticky=tk.W + tk.E)

        # Grid connect button.
        self.connect_button.grid(row=1, column=0, padx=5, pady=5, sticky=tk.E + tk.W)
        self.connect_button.focus_set()
    
    def setup_tree_columns(self):
        """Builds columns and scrollbar for cuelist Treeview widget."""
        # Setup columns and headings.
        self.cuelist_tree.column("#0", width=25, anchor="center")
        self.cuelist_tree.column("Int Up", width=25, anchor="center")
        self.cuelist_tree.column("Int Down", width=25, anchor="center")
        self.cuelist_tree.column("Dur", width=25, anchor="center")
        self.cuelist_tree.column("B", width=25, anchor="center")
        self.cuelist_tree.column("Label", width=500, anchor="w")
        self.cuelist_tree.heading("#0", text="Cue")
        self.cuelist_tree.heading("Int Up", text="Int Up")
        self.cuelist_tree.heading("Int Down", text="Int Down")
        self.cuelist_tree.heading("Dur", text="Dur")
        self.cuelist_tree.heading("B", text="B")
        self.cuelist_tree.heading("Label", text="Label")

        # Build tags for specific row backgrounds.
        self.cuelist_tree.tag_configure("oddrow", background="gray5")
        self.cuelist_tree.tag_configure("scene", background="dark green")

        # Setup Treeview Scrollbar.
        scrollbar = tk.Scrollbar(self.cuelist_frame, orient="vertical", command=self.cuelist_tree.yview)
        self.cuelist_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, padx=5, pady=5, sticky=tk.N + tk.S)

    # Entry field key binds.
    def enter_select_rx_ip(self):
        self.rx_ip_entry.focus_set()
        self.rx_ip_entry.select_range(0, tk.END)
    
    def enter_select_tx_ip(self):
        self.tx_ip_entry.focus_set()
        self.tx_ip_entry.select_range(0, tk.END)
    
    def enter_select_rx_port(self):
        self.rx_port_entry.focus_set()
        self.rx_port_entry.select_range(0, tk.END)
    
    def enter_select_tx_port(self):
        self.tx_port_entry.focus_set()
        self.tx_port_entry.select_range(0, tk.END)

    def on_command_up(self, event):
        self.command_entry.insert(0, self.last_command)
    
    def on_command_enter(self, event):
        """Sends command entered into TCombobox via OSC.
        Looking for format: <address/of/command>=<type selector>\\<argument>
        Example: subscribe/cuelist/1=i\\1
        """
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
            
            self.loop.create_task(self.send_osc(address, args))

        self.command_entry.delete(0, tk.END)

    # Button commands.
    def toggle_connect(self):
        """Toggles button state and attempts connection to console."""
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
            self.get_cues_button.configure(state="disabled")
            self.cuelist_tree.configure(style="disable.Treeview")
            self.progress_bar.configure(style="disable.Horizontal.TProgressbar")
            self.progress_label_active.configure(fg="dim gray")
            self.progress_label_divider.configure(fg="dim gray")
            self.progress_label_total.configure(fg="dim gray")
        else:
            self.rx_ip_address = self.rx_ip_entry.get()
            self.tx_ip_address = self.tx_ip_entry.get()
            self.rx_port = int(self.rx_port_entry.get())
            self.tx_port = int(self.tx_port_entry.get())
            
            self.stream = True
            self.loop.create_task(self.init_main())
            self.loop.create_task(self.check_connection())
        
        self.stream_window.see("end")

    def get_cues(self):
        """If connection is active, regenerates the full cue list from Eos."""
        if self.active:
            self.cuelist = {}
            self.loop.create_task(self.build_list())
    
    def toggle_follow(self):
        """Toggles Treeview mode and button state and pulls currently active cue."""
        if self.follow:
            self.follow = False
            self.follow_button.configure(relief="groove", bg="gray7")
            self.progress_bar.configure(style="disable.Horizontal.TProgressbar", value=0)
            self.cuelist_tree.configure(selectmode="browse")
            self.progress_label_active.configure(fg="dim gray")
            self.progress_label_divider.configure(fg="dim gray")
            self.progress_label_total.configure(fg="dim gray")
            if self.active:
                self.cuelist_tree.configure(style="active.Treeview")
            else:
                self.cuelist_tree.configure(style="disable.Treeview")
        else:
            self.follow = True
            self.follow_button.configure(relief="sunken", bg = "dodger blue")
            if self.active:
                self.progress_bar.configure(style="active.Horizontal.TProgressbar")
                self.loop.create_task(self.send_osc("/eos/reset", None))
                self.cuelist_tree.configure(selectmode="none", style="follow.Treeview")
                self.progress_label_active.configure(fg="ghost white")
                self.progress_label_divider.configure(fg="ghost white")
                self.progress_label_total.configure(fg="ghost white")

    def toggle_subscribe(self):
        """Sends OSC Subscribe command and toggles button state."""
        if self.active:
            address = "/eos/subscribe/cuelist/1"
            args = []

            if self.subscribe:
                self.subscribe = False
                self.subscribe_button.configure(relief="groove", bg="gray7")
                args.append(0)
            else:
                self.subscribe = True
                self.subscribe_button.configure(relief="sunken", bg="dodger blue")
                args.append(1)
            
            self.loop.create_task(self.send_osc(address, args))
    
    # Treeview functions.
    def populate_treeview(self, cuelist):
        selected = self.cuelist_tree.selection()
        
        for item in self.cuelist_tree.get_children():
            self.cuelist_tree.delete(item)
        
        odd = False

        for cue, data in cuelist.items():
            cue_num = data.num
            int_up = data.up_time
            int_down = data.down_time
            cue_dur = data.get_total_dur()
            block = data.block
            label = data.label

            if int_up <= 0:
                int_up = 0
            if int_down <= 0:
                int_down = int_up
            if data.scene != "":
                scene = self.cuelist_tree.insert("", tk.END, values=("", "", "", "", data.scene))
                self.cuelist_tree.item(scene, tag="scene")
            self.cuelist_tree.insert("", tk.END, iid=cue_num, text='%g'%(float(cue_num)), values=('%g'%(float(int_up / 1000)),
                                                                                                           '%g'%(float(int_down / 1000)),
                                                                                                           '%g'%(float(cue_dur / 1000)),
                                                                                                           block,
                                                                                                           label))
            if odd:
                self.cuelist_tree.item(cue_num, tags="oddrow")

            if data.part_count > 0:
                parts = data.parts
                for part, part_data in parts.items():
                    part_num = part_data.part_num
                    int_up = part_data.up_time
                    int_down = part_data.down_time
                    cue_dur = part_data.get_total_dur()
                    label = part_data.label

                    if int_up <= 0:
                        int_up = 0
                    if int_down <= 0:
                        int_down = int_up
                    
                    self.cuelist_tree.insert(cue_num, tk.END, iid=f"{cue_num}: {part_num}", text=part_num, values=('%g'%(float(int_up / 1000)),
                                                                                    '%g'%(float(int_down / 1000)),
                                                                                    '%g'%(float(cue_dur / 1000)),
                                                                                    "",
                                                                                    label))
                    if odd:
                        self.cuelist_tree.item(f"{cue_num}: {part_num}", tags="oddrow")
            odd = not odd

        if len(selected) > 0:
            self.cuelist_tree.selection_set(selected[0])

    # ScrolledText window functions.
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
    
    def close_window(self):
        self.gui = False
        self.stream = False
        self.active = False
        print("Closing Eos OSC Cuelist")
    
    # General helper functions.
    def get_cue(self, index):
        """Helper function sending OSC Get Cue command directly to avoid multitude of loop tasks."""
        address = f"/eos/get/cue/1/index/{index}"
        args = None
        self.add_stream_text(f"TX {address}: {args}")
        self.client.send_message(address, args)

    # Asynchronous functions.
    async def tk_loop(self):
        """Main GUI event loop."""
        print("Starting Eos OSC Cuelist")
        while self.gui:
            self.root.update()
            await asyncio.sleep(self.interval)
    
    async def stream_loop(self):
        """OSC Server receive loop. Starts on 'Connect' press and runs until window closure"""
        while self.stream:
            await asyncio.sleep(self.interval)
    
    async def build_list(self):
        """Polls Eos for number of cue objects then uses get_cue function to build out cuelist dictionary.
        Once complete, calls populate_treeview to build Treeview.
        Uses self.building variable to pause operation until Eos responds.
        """
        # Get number of cue objects from Eos.
        self.building = True
        self.num_cues = 0
        self.loop.create_task(self.send_osc("/eos/get/cue/1/count", None))

        while self.building:
            await asyncio.sleep(self.interval)
        
        # Get name of Cuelist 1 from Eos and set Treeview frame title.
        self.building = True
        self.loop.create_task(self.send_osc("/eos/get/cuelist/1", None))
        while self.building:
            await asyncio.sleep(self.interval)
        self.cuelist_frame.configure(text=self.cuelist_title)
        
        self.prog_var_total.set(self.num_cues)
        self.progress_bar.configure(maximum=self.num_cues, style="active.Horizontal.TProgressbar")
        
        # Send OSC Get Cue command and wait for Eos reponse for each indexed cue and advance progress bar.
        for i in range(self.num_cues):
            self.building = True
            self.get_cue(i)
            self.prog_var_active.set(i + 1)
            self.progress_bar.configure(value=i + 1)
            while self.building:
                await asyncio.sleep(self.interval)

        # Populate Treeview.
        self.populate_treeview(self.cuelist)
        
        # Reset progress bar.
        self.prog_var_total.set(len(self.cuelist))
        self.prog_var_active.set(0)
        self.progress_bar.configure(maximum=len(self.cuelist), value=0)

        self.cuelist_tree.focus_set()

        if self.follow:
            self.loop.create_task(self.send_osc("/eos/reset", None))
    
    async def process_changes(self, cues):
        """Process list of cue changes from OSC Notify."""
        self.cue_change = {}
        for cue in cues:
            self.cue_change[cue] = (None, CueChange.NONE)
            self.query = True
            self.loop.create_task(self.send_osc(f"/eos/get/cue/1/{cue}", None))
            while self.query:
                await asyncio.sleep(self.interval)
        
        for change in self.cue_change.items():
            cue_num = change[0]
            cue_obj, change_type = change[1]
            match(change_type):
                case CueChange.ADD:
                    self.cuelist[cue_num] = cue_obj
                case CueChange.UPDATE:
                    self.cuelist[cue_num] = cue_obj
                case CueChange.DELETE:
                    del self.cuelist[cue_num]
        
        self.cuelist = dict(sorted(self.cuelist.items()))
        self.populate_treeview(self.cuelist)
        self.prog_var_total.set(len(self.cuelist))
        self.progress_bar.configure(maximum=len(self.cuelist))

        if self.follow:
            self.loop.create_task(self.send_osc("/eos/reset", None))

    async def send_osc(self, address, args):
        """Sends given address string and args list to OSC client"""
        await asyncio.sleep(self.interval)
        self.add_stream_text(f"TX {address}: {args}")
        self.client.send_message(address, args)
    
    async def check_connection(self):
        """Starts UDP client and checks connection to console by waiting for response to OSC Get Version command.
        If connection established, switches widgets to 'Active' state.
        If connection not established, sets self.stream flag to False to kill UDP server.
        """
        self.client = SimpleUDPClient(self.tx_ip_address, self.tx_port)
        address = "/eos/get/version"
        args = None
        self.add_stream_text(f"TX {address}: {args}")
        self.client.send_message(address, args)

        for i in range(10):
            await asyncio.sleep(self.interval)
            if self.active:
                self.stream_window.configure(state="normal", fg="light gray")
                self.stream_window.insert(tk.INSERT, f"Starting RX Stream on {self.rx_ip_address}: {self.rx_port}...\n")
                self.stream_window.configure(state="disabled")
                self.output_window.configure(fg="light gray")
                self.connect_button.configure(relief="sunken", bg="dodger blue")
                self.rx_ip_entry.configure(state=tk.DISABLED)
                self.tx_ip_entry.configure(state=tk.DISABLED)
                self.rx_port_entry.configure(state=tk.DISABLED)
                self.tx_port_entry.configure(state=tk.DISABLED)
                self.command_entry.configure(style="active.TCombobox")
                self.get_cues_button.configure(state="active")
                self.get_cues_button.focus_set()

                if self.follow:
                    self.cuelist_tree.configure(style="follow.Treeview")
                    self.loop.create_task(self.send_osc("/eos/reset", None))
                    self.progress_bar.configure(style="active.Horizontal.TProgressbar")
                    self.progress_label_active.configure(fg="ghost white")
                    self.progress_label_divider.configure(fg="ghost white")
                    self.progress_label_total.configure(fg="ghost white")
                else:
                    self.cuelist_tree.configure(style="active.Treeview")
                break
        
        if not self.active:
            self.stream = False
    
    async def init_main(self):
        """Starts UDP server and main stream event loop."""
        print(f"Listening on {self.rx_ip_address}: {self.rx_port}")
        server = AsyncIOOSCUDPServer((self.rx_ip_address, self.rx_port), self.stream_dispatch, asyncio.get_event_loop())
        transport, stream_protocol = await server.create_serve_endpoint()
        
        await self.stream_loop()
        
        transport.close()

    # Dispatcher Filter Handlers.   
    def stream_filter_handler(self, address, *args):
        """Filter handler listening for any incoming OSC traffic and prints incoming OSC to stream window."""
        if self.active:
            self.add_stream_text(f"RX {address}: {args}")
    
    def get_filter_handler(self, address, *args):
        """Filter handler listening for /eos/out/get OSC messages and prints to output window."""
        if self.active:
            self.add_output_text(f"{address}: {args}")
    
    def notify_filter_handler(self, address, *args):
        """Filter handler listening for /eos/out/notify/cue OSC messages and prints to output window.
        Creates a sorted list of floats for affected cues and starts process_changes function.
        """
        if self.active:
            self.add_output_text(f"{address}: {args}")
            if len(self.cuelist) > 0:
                args = list(args)
                index = args[0]
                cues = args[1:]
                
                for i in range(len(cues)):
                    if isinstance(cues[i], str):
                        if "-" in cues[i]:
                            temp = cues.pop(i)
                            start, end = temp.split("-")
                            start = int(start)
                            end = int(end)
                            for j in range(start, end + 1):
                                cues.append(float(j))

                cues = list(map(float, cues))
                cues.sort()
                self.loop.create_task(self.process_changes(cues))
    
    def get_cue_filter_handler(self, address, *args):
        """Filter handler listening for /eos/out/get/cue/1/*/*/*/list/ OSC message and prints to output window.
        Parses message to determine if incoming message is for a Cue or CuePart, builds necessary object and adds to cuelist dictionary.
        Prints object to Terminal.
        Resets self.building flag when complete.
        """
        if self.active & self.building:
            address_parse = address.split("/eos/out/get/cue/")
            address_parse = address_parse[1].split("/list/")
            cue_data = address_parse[0].split("/")
            cue_num = float(cue_data[1])
            part_num = int(cue_data[2])
            if part_num == 0:
                cue = Cue(cue_num, args)
                cue.index = len(self.cuelist)
                print(cue)
                self.cuelist[cue.num] = cue
            else:
                cuepart = CuePart(cue_num, part_num, args)
                print(cuepart)
                cue = self.cuelist[cue_num]
                cue.add_part(cuepart.part_index, cuepart)
            
            self.building = False
    
    def get_cue_query_filter_handler(self, address, *args):
        """Filter handler listening for the more broad /eos/out/get/cue/1/ OSC message and prints to output window.
        If the self.query flag is set, it will determine what type of CueChange is necessary and will add populate cue_change dictionary with Cue object.
        Resets self.query flag when complete.
        """
        if self.query and ("/links/" not in address and "/fx/" not in address and "/actions/" not in address):
            address_parse = address.split("/eos/out/get/cue/")
            address_parse = address_parse[1].split("/list/")
            cue_data = address_parse[0].split("/")
            cue_num = float(cue_data[1])
            if not args:
                self.cue_change[cue_num] = (None, CueChange.DELETE)
                self.query = False
                return
            part_num = int(cue_data[2])
            if part_num == 0:
                cue = Cue(cue_num, args)
                if cue_num in self.cuelist:
                    self.cue_change[cue_num] = (cue, CueChange.UPDATE)
                else:
                    self.cue_change[cue_num] = (cue, CueChange.ADD)
            else:
                cuepart = CuePart(cue_num, part_num, args)
                cue = self.cue_change[cue_num][0]
                self.cue_change[cue_num][0].add_part(cuepart.part_index, cuepart)
                if cuepart.part_index + 1 == cue.part_count:
                    self.query = False
            
            if cue.part_count == 0:
                self.query = False

    def get_cue_count_filter_handler(self, address, *args):
        """Filter handler listening for /eos/out/get/cue/1/count OSC message to get number of cue objects in cuelist 1.
        Prints to output window and resets self.building flag when finished.
        """
        if self.active:
            self.add_output_text(f"{address}: {args}")
            self.num_cues = args[0]
        self.building = False
    
    def get_cuelist_filter_handler(self, address, *args):
        """Filter handler listening for /eos/out/get/cuelist/1 OSC message to get cuelist name.
        Prints to output window and resets self.building flag when finished.
        """
        if self.active:
            try:
                self.add_output_text(f"{address}: {args}")
                self.cuelist_title = args[2]
            except:
                pass
        self.building = False
    
    def active_cue_filter_handler(self, address, *args):
        """Filter handler listening for /eos/out/active/cue/1 OSC message to get active cue in cuelist 1 when 'Follow' is engaged.
        Prints to output window and sets Treeview scroll and progress bar to match active cue.
        """
        if self.active & self.follow:
            self.add_output_text(f"{address}: {args}")
            address_parse = address.split("/eos/out/active/cue/1/")
            self.active_cue = address_parse[1]
            try:
                self.cuelist_tree.selection_set(float(self.active_cue))
                value = self.cuelist[float(self.active_cue)].index + 1
                self.prog_var_active.set(value)
                self.progress_bar.configure(value=value)
                top_index = self.cuelist_tree.index(float(self.active_cue)) - 4
                self.cuelist_tree.yview_moveto(top_index / len(self.cuelist_tree.get_children()))
            except:
                pass
    
    def get_version_filter_handler(self, address, *args):
        """Filter handler listening for /eos/out/get/version OSC message to check console connection.
        If self.active flag is not set, prints version to output and stream window and sets self.active flag to True.
        """
        if not self.active:
            self.add_stream_text(f"RX {address}: {args}")
            self.add_output_text(f"{address}: {args}")
            self.active = True
            
if __name__ == "__main__":
    asyncio.run(main())