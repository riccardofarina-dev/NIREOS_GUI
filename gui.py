import tkinter as tk
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from backend import start_measurement, stop_measurement
from Data_acquisition import set_detector  # Import the detector setter

# Create main window
root = tk.Tk()
root.title("Gemini FTIR Measurement")
root.geometry("1100x900")  # Adjust size as needed

# -------------------------------
# Create frames for layout
# -------------------------------
# Top frame for parameters and buttons
top_frame = ttk.Frame(root)
top_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)

# Middle frame for plots
canvas_frame = ttk.Frame(root)
canvas_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
root.grid_rowconfigure(1, weight=1)
root.grid_columnconfigure(0, weight=1)

# Bottom frame for the progress bar (always visible)
bottom_frame = ttk.Frame(root)
bottom_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=10)

# -------------------------------
# Create the matplotlib canvas in the canvas_frame
# -------------------------------
fig, (ax_interferogram, ax_spectrum) = plt.subplots(1, 2, figsize=(10, 4))
ax_interferogram.set_title("Interferogram Acquisition")
ax_interferogram.set_xlabel("Position [mm]")
ax_interferogram.set_ylabel("Amplitude")
ax_spectrum.set_title("Wavelength Spectrum")
ax_spectrum.set_xlabel("Wavelength [nm]")
ax_spectrum.set_ylabel("Amplitude")

canvas = FigureCanvasTkAgg(fig, master=canvas_frame)
canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

# -------------------------------
# Create the progress bar in the bottom_frame
# -------------------------------
progress_bar = ttk.Progressbar(bottom_frame, orient="horizontal", length=400, mode="determinate")
progress_bar.pack(pady=10)

# -------------------------------
# Top frame: Create parameter input fields and buttons
# -------------------------------
field_font = ("Arial", 14)

# File Name
ttk.Label(top_frame, text="File Name:", font=field_font).grid(row=0, column=0, sticky="e", padx=5, pady=5)
entry_file_name = ttk.Entry(top_frame, width=70, font=field_font)
entry_file_name.insert(0, "PL_x_T=K_P=mW_laser=_LPF=")
entry_file_name.grid(row=0, column=1, padx=5, pady=5)

# Save Directory
ttk.Label(top_frame, text="Save Directory:", font=field_font).grid(row=1, column=0, sticky="e", padx=5, pady=5)
entry_save_directory = ttk.Entry(top_frame, width=70, font=field_font)
entry_save_directory.insert(0, r"E:\Nireos Measurement Data")
entry_save_directory.grid(row=1, column=1, padx=5, pady=5)

# --- Detector Selection via Radiobuttons ---
ttk.Label(top_frame, text="Detector:", font=field_font).grid(row=2, column=0, sticky="e", padx=5, pady=5)
detector_var = tk.StringVar(value="SNSPD")
radiobutton_frame = ttk.Frame(top_frame)
radiobutton_frame.grid(row=2, column=1, sticky="w", padx=5, pady=5)
ttk.Radiobutton(radiobutton_frame, text="SNSPD", variable=detector_var, value="SNSPD").pack(side="left", padx=5)
ttk.Radiobutton(radiobutton_frame, text="Zurich InGaAs", variable=detector_var, value="Zurich").pack(side="left", padx=5)

# Additional measurement parameters
fields = [
    ("Start Wavelength [nm]", "1000"),
    ("End Wavelength [nm]", "2400"),
    ("Resolution [nm]", "20"),
    ("Sampling Factor", "4"),
    ("Spectral Points", "1000")
]
entries = []
# Start from row 3 because rows 0-2 are already used.
for i, (label_text, default_value) in enumerate(fields):
    ttk.Label(top_frame, text=label_text, font=field_font).grid(row=i+3, column=0, sticky="e", padx=5, pady=5)
    entry = ttk.Entry(top_frame, width=40, font=field_font)
    entry.insert(0, default_value)
    entry.grid(row=i+3, column=1, padx=5, pady=5)
    entries.append(entry)
(entry_start_wave, entry_end_wave, entry_resolution, entry_sampling_factor, entry_spectral_points) = entries

# Button frame for start/stop buttons
button_frame = ttk.Frame(top_frame)
button_frame.grid(row=8, column=0, columnspan=2, pady=10)

def start():
    # Set the detector based on the selected radiobutton
    set_detector(detector_var.get())
    # Capture measurement parameters (the file name and directory will be read at the end)
    params = (
        float(entry_start_wave.get()),
        float(entry_end_wave.get()),
        float(entry_resolution.get()),
        float(entry_sampling_factor.get()),
        int(entry_spectral_points.get())
    )
    # Pass the widget references so that their content can be retrieved later.
    gui_widgets = {
         "entry_file_name": entry_file_name,
         "entry_save_directory": entry_save_directory
    }
    canvas_objects = {
         "ax_interferogram": ax_interferogram,
         "ax_spectrum": ax_spectrum,
         "canvas": canvas,
         "progress_bar": progress_bar,
         "root": root,
         "gui_widgets": gui_widgets
    }
    start_measurement(params, canvas_objects)

ttk.Button(button_frame, text="Start Measurement", command=start).grid(row=0, column=0, padx=5)
ttk.Button(button_frame, text="Stop Measurement", command=stop_measurement).grid(row=0, column=1, padx=5)

# -------------------------------
# Run the GUI mainloop
# -------------------------------
root.mainloop()
