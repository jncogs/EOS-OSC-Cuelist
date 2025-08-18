# OSC Cuelist Viewer for ETC Eos

## Version

1.0.1 - 8/18/2025

## Description

A Python application allowing user to connect to an [ETC Eos lighting console](https://www.etcconnect.com/Eos/) using [OpenSoundControl](https://opensoundcontrol.stanford.edu/) (OSC) messages over UDP using the [Python-OSC library](https://python-osc.readthedocs.io/en/latest/#) to build a synchronized cuelist with a TKinter GUI and to monitor OSC input and output.

The applications contained within this git repo were intended as a proof of concept and to better learn working with OSC message, TKinter, and asynchronous programming in Python. Go easy on me, it's my first day.

The applications are intended to be run on Windows machines with at least Python 3.13 installed. There is nothing stopping users from downloading or cloning this repo to Mac systems, but I offer no guarantee that it will work as it has not been tested as such. One would need to write .sh scripts equivalent to the .bat scripts at the very least to run the applications outside of a terminal.

As **Eos** does not have a linux version, these applications are not intended to operate on linux systems.

## Installation

To install the application on Windows, follow the steps below:

1. Clone the repository or download as a **.zip** file to a location on your local machine.
2. If downloaded as a **.zip** file, extract the contents.
3. Run the **[setup_virtual_machine_environment.bat](setup_virtual_machine_environment.bat)** script. This will install the [venv](https://docs.python.org/3/library/venv.html) virtual environment and needed dependencies on your local machine.

## Eos Console Settings

The included applications utilize sending and receiving OSC messages over a UDP network connection with an ETC Eos family lighting console. As such, please ensure that the console is configured properly.

![Eos Show Control Settings](images/Eos-OSC-Settings.jpg)

1. Ensure that **OSC RX** is enabled.
2. Ensure that **OSC UDP RX Port** has a value. ETC recommends using port range 4703-4727 or port 8000.
3. Ensure that **OSC TX** is enabled.
4. Ensure that **OSC UDP TX Port** has a value. ETC recommends using port range 4703-4727 or port 8001. This must not match **OSC UDP RX Port**.
5. Ensure that **OSC UDP TX IP Address** contains the IP address of the machine running this application. In this example, the internal loopback address is used for the Eos software and the application to be on the same machine.

## Eos OSC Cuelist Application

Running the **[eos_osc_cuelist.bat](eos_osc_cuelist.bat)** script will automatically launch the **venv** environment and the **eos-osc-cuelist.py** application.

### Initial Dialog Explanation

![Eos OSC Cuelist Initial View](images/eos-osc-cuelist-initial-dialog.jpg)

1. **Eos Output Window:** This window will populate with OSC messages sent from the Eos console to the machine running the application.  All messages will be in the format "_<address/of/command>: (\<arguments>)_" such as `/eos/out/get/version: ('3.2.11.27', '3.2.10.23', 0)`
2. **OSC Command Line:** This combobox serves as a way to send single OSC messages to the console. The _/eos/_ header will be included automatically. Specific formatting is required, please see the section titled [Formatting OSC Command Lines](#formatting-osc-command-lines) for details.
    1. Pressing the **Enter** key while active will send the entered message.
    2. Pressing the **Up Arrow** key while active will load the last sent command into the box.
    3. Pressing the **Down Arrow** key will allow you to choose from any previously sent command.
3. **Cuelist Window:** Once synchronized, the Eos cuelist will appear in this window, titled to match the name of Cuelist 1 in the console.
4. **OSC Stream Window:** All incoming and outgoing OSC messages will appear in this window. All messages will be formatted as outlined above, with incoming messages having an _RX_ prefix and outgoing messages having a _TX_ prefix.
5. **Get Cues Button:** Pressing this button will pull the cue data from the console and generate the Cuelist. This process can be quite lengthy depending on the number of cues in the console, so it's recommended to only press this button for the initial synchronization and to use the **Subscribe** button to stay synchronized. This button is disabled when the application is not connected to a console. Pressing the **Alt+G** key combination anywhere in the application will press this button.
6. **Follow Console Button:** This button acts as a toggle switch for "follow mode." When engaged, the button will be lit up in <span style="color:dodgerblue">blue</span> and the currently active console cue will appear in the **Cuelist Window** with a <span style="color:dodgerblue">dark blue</span> background. The **Cuelist Window** will also automatically advance as cues are fired on the console. Pressing the **Alt+F** key combination anywhere in the application will press this button.
7. **Subscribe Button:** This button acts as a toggle switch for whether the application will be "subscribed" to cuelist 1 on the console. When Subscription is active, the button will be lit up in <span style="color:dodgerblue">blue</span> and the console will send an _/eos/out/notify_ OSC message anytime a cue is modified in cuelist 1. When this happens, the application will determine what kind of modification has occurred and will update the cuelist accordingly. This button will only engage when connected to a console and when a cuelist has been synchronized. It is strongly recommended to toggle this off before disconnecting from the console and closing the application, as the subscription may still be active. Pressing the **Alt+S** key combination anywhere in the application will press this button.
8. **Progress Bar:** The progress bar will show synchronization progress when the **Get Cues** button is pressed and will also show current progress through cuelist 1 for the active cue when **Follow Console** is engaged.
9. **Machine IP Address Entry:** IP address of the machine running the application. This will automatically populate with the first active NIC IP address or the internal loopback address (**127.0.0.1**) if a network is not currently connected. This field will be disabled when the console is connected. Press the **Alt+A** key combination anywhere in the application to enter this field and press the **Enter** key to execute a **Connect** button press.
10. **Console IP Address:** IP address of the Eos console. This will default to the internal loopback address. When connecting to an external console, this field must match the IP address of the **Primary** device, not a **Backup** or **Client** device. Keep this in mind when using an [RPU](https://www.etcconnect.com/Products/Consoles/Eos-Consoles/Accessories/Processors/Features.aspx). This field will be disabled when the console is connected. Press the **Alt+D** key combination anywhere in the application to enter this field and press the **Enter** key to execute a **Connect** button press.
11. **RX Port:** RX Port for UDP communication. This should match the **OSC UDP TX Port** setting on the console. This will default to **8001**. This field will be disabled when the console is connected. Press the **Alt+R** key combination from anywhere in the application to enter the field and press the **Enter** key to execute a **Connect** button press.
12. **TX Port:** TX Port for UDP communication. This should match the **OSC UDP RX Port** setting on the console. This will default to **8000**. This field will be disabled when the console is connected. Press the **Alt+T** key combination from anywhere in the application to enter the field and press the **Enter** key to execute a **Connect** button press.
13. **Connect Button:** Pressing this button will start the UDP client and server and will send an `/eos/get/version` OSC message to the console. If a reply is received, the application will enter an "active" state, with the **Connect** button lit up in <span style="color:dodgerblue">blue</span>, the **Network Settings** entry fields disabled and the **Get Cues** button enabled. Pressing this button while in an "active" state will stop the client and server set the application into an "inactive" state and enable changing **Network Settings**. Press the **Alt+C** key comination from anywhere in the application to press this button.

### Dialog After Console Connection

![Eos OSC Cuelist Dialog Connected](images/eos-osc-cuelist-connected-dialog.jpg)

1. **Eos Output Window** showing response from connected console.
2. **OSC Stream Window** showing `/eos/get/version` request and `/eos/out/get/version` response.
3. **Get Cues** button now active and focused.
4. **Network Settings** fields disabled.
5. **Connect Button** engaged and lit in <span style="color:dodgerblue">blue</span>.

### Full Dialog Example

![Eos OSC Cuelist Dialog Example](images/eos-osc-cuelist-example-dialog.jpg)

1. **Cue Scene Labels** will appear in the cuelist with a <span style="color:green">green</span> background.
2. When **Follow Console** mode is engaged, the currently active cue will appear with a <span style="color:dodgerblue">dark blue</span> background. When a cue is fired on the console, the cuelist will automatically advance to show the active cue on the fifth row of the cuelist.
3. Cues containing multiple **Parts** will have the Part data nested. This will default to be "collapsed" with the data hidden, but can be exposed by clicking on the "carrots." Please note that when the cuelist is refreshed after a `notify` message is received, all multi-part cues will collapse.
4. An example of a mutli-part cue expanded to reveal the cue parts.
5. **Follow Console Button** engaged, displaying in <span style="color:dodgerblue">blue</span>.
6. **Subscribe Button** engaged, displaying in <span style="color:dodgerblue">blue</span>.

### Formatting OSC Command Lines

A typical OSC message contains two components, the **address** and the **arguments**. These arguments can be a combination of integers, strings, and/or floats and are used to pass in things like parameter values, cue timing values, and cue labels.

The command line in this application allows for this flexibility. The syntax for this is to type out the **address** (omitting the initial _/eos/_ prefix), an equal sign ("**=**"), then the arguments separated by a "pipe" character ("**|**"). The arguments need a prefix to tell the system what type the value is, so you'll need to include a prefix of "**i\\**" for integers, "**s\\**" for strings, and "**f\\**" for floats.

For example, the **Subscribe** OSC message requires an integer to set, **1** for active and **0** for inactive. So the command line to engage subscription for cuelist 1 would look like: `subscribe/cuelist/1=i\1`. Likewise, the command to disengage subscription would look like: `subscribe/cuelist/1=i\0`.

For another example, setting a cue 1's **Label** field would use the command `set/cue/1/1/label=s\Blah`.

Not all OSC messages require arguments. In these cases, the equal sign ("**=**") and following arguments may be omitted, such as `get/version` or `get/cue/1/1`.

### Note About Synchronization

The synchronization process involves _a lot_ of UDP passages being passed back and forth. An `/eos/get/cue/1/index/#` request is made for each Cue and Cue Part, with the console replying with four OSC messages per Cue or Cue Part. This means that for shows with many cues or multi-part cues the syncing process can take a bit of time (the application waits for a response before sending each `get` message, this only takes a fraction of a second but really adds up with large shows), and it is not recommended to sync while in running conditions to prevent other show control OSC traffic from slipping through the cracks.

## Eos OSC Command Line Application

Running the **[eos_osc_command_line.bat](eos_osc_comamand_line.bat)** script will automatically launch the **venv** environment and the **eos-osc-command-line.py** application.

This application was written to test sending and receiving specific OSC messages before writing the main **Eos OSC Cuelist** application. As this was written before the main one, you'll find the code to be not as cleanly commented, and features such as verifying a response before the application being "Active" have not been implemented. This application is included _as-is_ and will not be updated in the future.

![Eos OSC Command Line Dialog](images/command%20line-example-dialog.jpg)

The dialog will work largely in the same way as the **Eos OSC Cuelist** application outlined above. The command line entry will operate exactly the same as outlined in the [dialog section above](#initial-dialog-explanation). The syntax will match the syntax outlined [above](#formatting-osc-command-lines) as well.

## OSC Stream Viewer Application

Running the **[osc_stream_viewer.bat](osc_stream_viewer.bat)** script will automatically launch the **venv** environment and the **osc-stream-viewer.py** application.

This application was written as a quick way to visualize receiving OSC messages from a console. Like the **Eos OSC Command Line** application, this application is provided _as-is_ and will likely not be updated in the future.

![OSC Stream Viewer Dialog](images/osc-stream-viewer-dialog.jpg)

## Release Notes

| Date | Version | Note |
| :--: | :--: | :--- |
| 08/17/2025 | 1.0.0 | Initial Release |
| 08/18/2025 | 1.0.1 | Fixed bug with cue total not updating and follow not advancing when Subscribed |

## Future Features

- [ ] Change **Machine IP Address** entry to a Combobox containing all detected active IP addresses.
- [ ] Add option for TCP connection.
- [ ] Add button to toggle Cue Parts expanded/collapsed
- [ ] Add button to show/hide Cue Scene Labels

## License

No license, do with it what you will.