# NIREOS GEMINI FTIR measurement GUI

Small Python program (Tkinter window) that runs a Fourier-transform measurement with a
NIREOS GEMINI interferometer. It moves the GEMINI's SmarAct positioner step by step, reads
the detector at each position, shows the interferogram while it is being measured, then
computes the spectrum and saves both to an HDF5 file and a JPEG picture.

Two detectors are supported:

| Detector                         | Connection                                   | Value read at each position |
|----------------------------------|----------------------------------------------|-----------------------------|
| **SNSPD** (Single Quantum)       | network, `192.168.1.1`, ports 12000 / 12345  | count rate                  |
| **Zurich InGaAs** (Zurich Instruments lock-in `dev3830`) | Zurich Instruments LabOne API | Aux Output 1 voltage        |

> Windows only: the positioner is driven through the SmarAct DLLs included in this folder.

## Requirements

- Windows, 64-bit Python 3 with Tkinter (included in the python.org installer)
- Python packages:

  ```bash
  pip install numpy scipy pandas matplotlib h5py pygame zhinst ScopeFoundry
  ```

  `zhinst` is the Zurich Instruments API. `ScopeFoundry` is needed because the `SNSPC`
  package loads it when it is imported, even though the measurement itself only uses
  `SNSPC/WebSQControl.py`.
- Hardware:
  - the GEMINI with its SmarAct **MCS** controller connected and powered on (USB)
  - for the SNSPD: the Single Quantum driver reachable on the network at `192.168.1.1`
  - for the Zurich detector: the lock-in connected and LabOne running; the detector signal
    must be routed to **Aux Output 1** (the time constant of demodulator 1 and the
    Aux Output 1 scale are read from the lock-in, not set by the program)

## Running

Open a terminal **in this folder** and start the GUI:

```bash
python gui.py
```

It must be started from this folder: the calibration files, the DLLs and the
refractive-index tables are looked up in the current folder.

1. Fill in the fields:

   | Field                      | Default                          | Meaning                                                       |
   |----------------------------|----------------------------------|---------------------------------------------------------------|
   | File Name                  | `PL_x_T=K_P=mW_laser=_LPF=`      | name of the saved files (template to complete)                |
   | Save Directory             | `E:\Nireos Measurement Data`     | folder for the results (created if missing)                   |
   | Detector                   | SNSPD                            | SNSPD or Zurich InGaAs                                        |
   | Start / End Wavelength [nm]| 1000 / 2400                      | spectral range of the computed spectrum                       |
   | Resolution [nm]            | 20                               | sets the scan length: finer resolution = longer scan          |
   | Sampling Factor            | 4                                | points per fringe at the start wavelength: higher = more steps|
   | Spectral Points            | 1000                             | number of points of the computed spectrum                     |

2. Click **Start Measurement**. The interferogram is drawn live on the left plot and the
   progress bar at the bottom shows the scan progress.
3. When the scan is finished the spectrum appears on the right plot, the files are saved
   and a short sound (`marimba.mp3`) is played.

**Stop Measurement** ends the scan early; in that case the spectrum is not computed and
nothing is saved. Messages and errors are printed in the terminal.

The File Name and Save Directory are read at the end of the scan, so they can still be
changed while the measurement is running.

## Output

Two files are written in the save directory, named

```
YYYY-MM-DD_HH-MM_<File Name>_det=<SNSPD|Zurich>_res=<resolution>_sf=<sampling factor>[_LIT=<ms>ms][_LIS=<scale>k]
```

`_LIT` (lock-in time constant, ms) and `_LIS` (Aux Output 1 scale, in thousands) are added
only with the Zurich detector.

- **`.h5`** – HDF5 file with the datasets:

  | Dataset           | Content                                      |
  |-------------------|----------------------------------------------|
  | `position_axis`   | positioner positions of the scan (mm)        |
  | `interferogram`   | detector value at each position              |
  | `wave`            | wavelength axis (nm)                         |
  | `spectrum`        | spectrum vs wavelength                       |
  | `energy`          | photon energy axis (eV)                      |
  | `spectrum_energy` | spectrum vs energy (with the Jacobian applied) |

- **`.jpeg`** – picture with the spectrum vs wavelength (top) and vs energy (bottom).

## How the spectrum is computed

1. The scan range is calculated from the mean wavelength and the resolution, using the
   ordinary/extraordinary refractive indices of the interferometer's birefringent crystal
   (`Tamosauskas-o.csv`, `Tamosauskas-e.csv`), and limited to the calibrated range.
2. The positioner moves in equal steps; with the Zurich detector each point is the average
   of 5 readings taken after waiting 5 time constants.
3. The measured positions are corrected with the reference interferogram of the device
   calibration (`…_parameters_int.txt`).
4. The slowly varying background is subtracted (moving average), a Gaussian apodization
   (width 0.2) is applied, and the spectrum is obtained with a phase-corrected discrete
   Fourier transform.
5. The frequency axis is converted to wavelength with the spectral calibration
   (`…_parameters_cal.txt`), then to energy.

## Files

| File / folder                         | Content                                                         |
|---------------------------------------|-----------------------------------------------------------------|
| `gui.py`                              | the window; start the program with this file                    |
| `backend.py`                          | measurement loop, plotting, saving the h5 and jpeg files        |
| `Data_acquisition.py`                 | detector selection and reading (SNSPD and Zurich lock-in)        |
| `Processing.py`                       | scan range, position calibration, apodization, Fourier transform |
| `MovementsMCS.py`                     | SmarAct MCS positioner control (used)                            |
| `MovementsSCU.py`                     | SmarAct SCU positioner control (alternative, see below)          |
| `MCSControl.dll/.lib`, `SCU3DControl.dll/.lib` | SmarAct controller libraries                           |
| `SNSPC/`                              | Single Quantum SNSPD network client (`WebSQControl.py`, MIT licence) |
| `202301003_parameters_cal.txt`        | GEMINI spectral calibration (wavelength ↔ frequency)            |
| `202301003_parameters_int.txt`        | GEMINI reference interferogram (position calibration)           |
| `202301003_parameters_scale.txt`      | GEMINI calibration value (not read by the scripts)              |
| `Tamosauskas-o.csv`, `Tamosauskas-e.csv` | ordinary / extraordinary refractive index vs wavelength (µm) |
| `marimba.mp3`                         | sound played at the end of a measurement                        |
| `Data_acquisition_Zurich.py`          | older stand-alone Zurich reader (not used by the GUI)           |

The calibration files are specific to one GEMINI unit (`202301003`). With another unit,
replace them with that unit's files; any file ending in `parameters_cal.txt` /
`parameters_int.txt` is picked up.

### Using an SCU controller instead of MCS

In `backend.py` change

```python
import MovementsMCS as Mov
```

to

```python
import MovementsSCU as Mov
```
