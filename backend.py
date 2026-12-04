# backend.py
import Data_acquisition
import Processing
import os
import numpy as np
import pandas as pd
from datetime import datetime
import h5py
import pygame
import time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages  # Not used for JPEG saving
import MovementsMCS as Mov  # Replace with your actual hardware module


# Global stop flag
stop_flag = False

def stop_measurement():
    global stop_flag
    stop_flag = True
    print("Measurement stopped by user.")
        
def start_measurement(params, canvas_objects):
    global stop_flag
    stop_flag = False  # Reset the stop flag

    try:
        # Unpack measurement parameters and canvas objects.
        # 'params' now holds: start_wave, end_wave, resolution, sampling_factor, spectral_points
        (start_wave, end_wave, resolution, sampling_factor, spectral_points) = params
        ax_interferogram = canvas_objects["ax_interferogram"]
        ax_spectrum = canvas_objects["ax_spectrum"]
        canvas = canvas_objects["canvas"]
        progress_bar = canvas_objects["progress_bar"]
        root = canvas_objects["root"]
        gui_widgets = canvas_objects["gui_widgets"]

        apodization_width = 0.2  # Fixed value

        print("Initializing...")
        P_freq2wave, P_wave2freq = Processing.spectral_calibration()

        system_index, channelIndex, errorflag = Mov.initialization()
        if errorflag == 1:
            print("Error: System initialization failed!")
            return

        print("Setting scan parameters...")
        lambda_mean = (start_wave + end_wave) / 2
        start_position, end_position = Processing.scan_range(lambda_mean, resolution)

        # Adjust positions using a reference file (assumes one file ending with "parameters_int.txt" exists)
        items = os.listdir(".")
        for names in items:
            if names.endswith("parameters_int.txt"):
                filename = names
        ref = pd.read_csv(filename, sep="\t", header=None)
        first_row = ref.iloc[0]
        position_ref = first_row.to_numpy(dtype="float64")
        if start_position < position_ref[0]:
            start_position = position_ref[0]
        if end_position > position_ref[-1]:
            end_position = position_ref[-1]

        freq = np.polyval(P_wave2freq, 1 / start_wave)
        freq_mm = 1 / freq
        number_steps = int(np.ceil((abs(start_position - end_position)) / (freq_mm / sampling_factor)))
        step = (end_position - start_position) / number_steps

        # Set up the progress bar with the total number of steps
        if progress_bar is not None:
            progress_bar["maximum"] = number_steps
            progress_bar["value"] = 0

        # Connect to the detector and, if using Zurich, initialize the lock-in settings      
        try: 
            Data_acquisition.connect_to_detector()
            if Data_acquisition.current_detector == "Zurich":
            	Data_acquisition.initialize_zurich_lockin()
            	#Data_acquisition.adjust_aux_scale_to_5V()
        except Exception as e:
            print(f"Error connecting to detector: {e}")

        print("Acquiring Data...")
        next_position = start_position
        Mov.move_absolute(system_index, channelIndex, next_position)
        data_acquired = [Data_acquisition.data_acquisition()]
        positions = [start_position]

        # Setup interferogram plot
        ax_interferogram.clear()
        ax_interferogram.set_title("Interferogram Acquisition")
        ax_interferogram.set_xlabel("Position [mm]")
        ax_interferogram.set_ylabel("Amplitude")
        line_interferogram, = ax_interferogram.plot([], [], '-', lw=2)

        # Setup spectrum plot
        ax_spectrum.clear()
        ax_spectrum.set_title("Wavelength Spectrum")
        ax_spectrum.set_xlabel("Wavelength [nm]")
        line_spectrum, = ax_spectrum.plot([], [], '-', lw=2)
        canvas.draw()

        # Main measurement loop
        for i in range(number_steps):
            if stop_flag:
                print("Measurement stopped by user.")
                break

            next_position += step
            Mov.move_absolute(system_index, channelIndex, next_position)
            while True:
                status = Mov.get_status(system_index, channelIndex)
                if ((Mov.identify() == "SCU" and (status.value == 0 or status.value == 4)) or
                    (Mov.identify() == "MCS" and (status.value == 0 or status.value == 3))):
                    break

            data_acquired.append(Data_acquisition.data_acquisition())
            positions.append(Mov.get_position(system_index, channelIndex))

            # Update the interferogram plot
            line_interferogram.set_xdata(positions)
            line_interferogram.set_ydata(data_acquired)
            ax_interferogram.relim()
            ax_interferogram.autoscale_view()
            canvas.draw()
            canvas.flush_events()

            # Update the progress bar
            if progress_bar is not None:
                progress_bar["value"] = i + 1
                progress_bar.update_idletasks()
            if root is not None:
                root.update_idletasks()

        Mov.close_system()

        if not stop_flag:
            signal = np.array(data_acquired).flatten()
            position_axis = np.array(positions)

            print("Calculating spectrum...")
            # The processing returns:
            # spectrum, wave, freq, signal_out, spectrum_energy, energy
            spectrum, wave, freq, signal_out, spectrum_energy, energy = Processing.get_spectrum(
                signal, Processing.get_calibrated_position_axis(position_axis), start_wave, end_wave, spectral_points, apodization_width)

            # Update the spectrum plot
            line_spectrum.set_xdata(wave)
            line_spectrum.set_ydata(spectrum)
            ax_spectrum.relim()
            ax_spectrum.autoscale_view()
            canvas.draw()

            # Retrieve the (possibly updated) filename and directory.
            file_name = gui_widgets["entry_file_name"].get()
            save_directory = gui_widgets["entry_save_directory"].get()
            # Create a composite file name for saving (including the detector used)
            file_name_res_sf = f"{file_name}_det={Data_acquisition.current_detector}_res={int(resolution)}_sf={int(sampling_factor)}"
            # Append lock-in time constant if Zurich is selected.
            if Data_acquisition.current_detector == "Zurich" and Data_acquisition.lock_time_constant is not None:
                lit_ms = int(Data_acquisition.lock_time_constant * 1000)
                file_name_res_sf += f"_LIT={lit_ms}ms"
            if Data_acquisition.current_detector == "Zurich" and Data_acquisition.lockin_scale is not None:
                lis = int(Data_acquisition.lockin_scale)
                file_name_res_sf += f"_LIS={int(lis/1e3)}k"



            # Save the HDF5 file (unchanged)
            save_interferogram_h5(position_axis, signal, wave, spectrum, energy, spectrum_energy, file_name_res_sf, save_directory)
            # Save the JPEG file containing the two spectrum plots:
            save_spectrum_jpeg(wave, spectrum, spectrum_energy, energy, file_name_res_sf, save_directory)
            print(f"Measurement completed and saved: {file_name_res_sf}.h5")
            
            current_dir = os.path.dirname(os.path.abspath(__file__))
            sound_file = os.path.join(current_dir, "marimba.mp3")
            pygame.mixer.init()
            pygame.mixer.music.load(sound_file)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                time.sleep(0.1)
            pygame.mixer.quit()
            
        Data_acquisition.close_detector_connection()

    except Exception as e:
        print(f"Error: {str(e)}")

def save_interferogram_h5(position_axis, signal, wave, spectrum, energy, spectrum_energy, file_name, save_directory):
    if not os.path.exists(save_directory):
        os.makedirs(save_directory)
    h5_save_path = os.path.join(save_directory, f"{datetime.now().strftime('%Y-%m-%d_%H-%M')}_{file_name}.h5")
    with h5py.File(h5_save_path, 'w') as h5f:
        h5f.create_dataset("position_axis", data=position_axis, maxshape=(None,), compression="gzip")
        h5f.create_dataset("interferogram", data=signal, maxshape=(None,), compression="gzip")
        h5f.create_dataset("wave", data=wave, maxshape=(None,), compression="gzip")
        h5f.create_dataset("spectrum", data=spectrum, maxshape=(None,), compression="gzip")
        h5f.create_dataset("energy", data=energy, maxshape=(None,), compression="gzip")
        h5f.create_dataset("spectrum_energy", data=spectrum_energy, maxshape=(None,), compression="gzip")
    print(f"Data saved in HDF5 format at: {h5_save_path}")

def save_spectrum_jpeg(wave, spectrum, spectrum_energy, energy, file_name, save_directory):
    """
    Create a figure with two vertically stacked subplots:
      - Top: Spectrum vs. Wavelength.
      - Bottom: Energy Spectrum vs. Energy.
    Save the composite figure as a JPEG file.
    """
    fig, axs = plt.subplots(2, 1, figsize=(8, 10))
    
    # Top subplot: Spectrum (Wavelength)
    axs[0].plot(wave, spectrum, lw=2)
    axs[0].set_title("Spectrum (Wavelength)")
    axs[0].set_xlabel("Wavelength [nm]")
    axs[0].set_ylabel("Amplitude")
    
    # Bottom subplot: Spectrum (Energy)
    axs[1].plot(energy, spectrum_energy, lw=2)
    axs[1].set_title("Spectrum (Energy)")
    axs[1].set_xlabel("Energy [eV]")  # Adjust unit as needed
    axs[1].set_ylabel("Amplitude")
    
    fig.tight_layout()
    
    if not os.path.exists(save_directory):
        os.makedirs(save_directory)
    jpeg_path = os.path.join(save_directory, f"{datetime.now().strftime('%Y-%m-%d_%H-%M')}_{file_name}.jpeg")
    fig.savefig(jpeg_path, format="jpeg")
    plt.close(fig)
    print(f"JPEG saved at: {jpeg_path}")
