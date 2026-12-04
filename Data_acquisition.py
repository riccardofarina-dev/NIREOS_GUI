from __future__ import absolute_import
import numpy as np
import time

# --- SNSPD Imports and Functions ---
from SNSPC.WebSQControl import WebSQControl

# --- Zurich Imports and Functions ---
import zhinst.utils as ziutils

# Global variable to select which detector to use.
current_detector = "SNSPD"  # default

# Global objects for SNSPD:
snspd = None

# Global variables to store the session and settling parameters of Zurich LockIn
daq = None
device = None
props = None
lock_time_constant = None
lockin_scale = None
settling_time = None

def set_detector(detector_name):
    """
    Set the current detector.
    Valid values are "SNSPD" and "Zurich".
    """
    global current_detector
    if detector_name not in ["SNSPD", "Zurich"]:
        raise Exception("Invalid detector selection. Must be 'SNSPD' or 'Zurich'.")
    current_detector = detector_name
    print(f"Detector set to {current_detector}")

# --- SNSPD Functions ---
def connect_to_snsd(tcp_ip="192.168.1.1", control_port=12000, counts_port=12345):
    global snspd
    try:
        snspd = WebSQControl(TCP_IP_ADR=tcp_ip, CONTROL_PORT=control_port, COUNTS_PORT=counts_port)
        snspd.connect()
        print("Connection to SNSPD established.")
    except Exception as e:
        raise Exception(f"Failed to connect to SNSPD: {e}")

def data_acquisition_snsd():
    if snspd is None:
        raise Exception("SNSPD is not connected. Please call connect_to_snsd() first.")
    try:
        count_rate = snspd.aquire_count_rate()
        return count_rate
    except Exception as e:
        raise Exception(f"Failed to acquire count rate: {e}")

def close_detector_connection_snsd():
    global snspd
    if snspd is not None:
        try:
            print("Shutting down SNSPD threads...")
            snspd.cnts.shutdown = True
            snspd.talk.shutdown = True
            if hasattr(snspd.cnts, 'join'):
                snspd.cnts.join()
            if hasattr(snspd.talk, 'join'):
                snspd.talk.join()
            snspd.close()
            print("Connection to SNSPD closed.\n------------------------")
        except Exception as cleanup_error:
            print(f"Warning: Failed to properly close SNSPD connection: {cleanup_error}")
        finally:
            snspd = None

# --- Zurich Lockin Functions ---
def connect_to_zurich():
    global daq, device, props
    try:
        apilevel = 6
        daq, device, props = ziutils.create_api_session('dev3830', apilevel)
        print("Connection to Zurich established.")
    except Exception as e:
        raise Exception(f"Failed to connect to Zurich: {e}")


def initialize_zurich_lockin():
    global daq, device, lock_time_constant, settling_time, lockin_scale
    if daq is None or device is None:
        raise Exception("Zurich API session is not available. Please connect first.")
    
    # Retrieve the time constant from the demodulator settings
    time_constant_node = f"/{device}/demods/0/timeConstant"
    lock_time_constant = daq.getDouble(time_constant_node)
    
    # Set the settling time (5 times the time constant)
    settling_time = 5 * lock_time_constant
    
    # Retrieve the aux output scale from the aux output node
    aux_scale_node = f"/{device}/auxouts/0/scale"
    lockin_scale = daq.getDouble(aux_scale_node)
    
    # Print the formatted output including the aux output scale
    print(f"Lockin TC={lock_time_constant*1e3:.2f} ms, settling time={settling_time*1e3:.2f} ms (5xTC), oversampling 5")
    print(f"Aux output scale: {lockin_scale}")


def adjust_aux_scale_to_5V():
    global daq, device, lockin_scale
    if daq is None or device is None:
        raise Exception("Zurich API session is not available. Please connect first.")

    # Define node paths
    aux_value_node = f"/{device}/auxouts/0/value"
    aux_scale_node = f"/{device}/auxouts/0/scale"
    
    # Get the current scale factor
    current_scale = daq.getDouble(aux_scale_node)
    
    # Measure the current aux output value (this value is AFTER scaling)
    measured_value = daq.getDouble(aux_value_node)
    print(f"Measured aux output (after scaling): {measured_value:.2f} V (current scale: {current_scale:.2f})")
    
    # Calculate the raw value (before scaling)
    raw_value = measured_value / current_scale
    if raw_value == 0:
        raise Exception("Raw aux output value is zero; cannot adjust scale!")
    
    # Calculate the new scale so that raw_value becomes 5V
    new_total_scale = 5.0 / raw_value
    
    # Apply the new scale
    daq.setDouble(aux_scale_node, new_total_scale)
    print(f"Setting new aux output scale to: {new_total_scale:.2f}")
    
    # Save the new scale for later use (e.g., in filename as _LIS=xxx)
    lockin_scale = new_total_scale
    
    # Verify by re-measuring the output (should be close to 5V)
    new_measured_value = daq.getDouble(aux_value_node)
    print(f"New measured aux output level: {new_measured_value:.2f} V (target: 5V)")




def data_acquisition_zurich():
    global daq, device, lock_time_constant
    if daq is None or device is None:
        raise Exception("Zurich API session is not available. Please call connect_to_zurich() first.")
    try:
        if lock_time_constant is None:
            raise Exception("Lock-in time constant not defined. Please ensure the device is initialized.")
        
        # Initial settling: wait for 5 time constants.
        time.sleep(settling_time)
        
        acquisitions = []
        # Then acquire 5 times, each acquisition separated by 1 time constant.
        for i in range(5):
            time.sleep(lock_time_constant)
            aux_output_node = f"/{device}/auxouts/0/value"
            value = daq.getDouble(aux_output_node)
            acquisitions.append(value)
            # Optionally, print each acquired value for debugging:
            # print(f"Acquisition {i+1}: {value}")
        
        # Calculate the average of the 5 acquisitions.
        avg_value = sum(acquisitions) / len(acquisitions)
        return avg_value
    except Exception as e:
        raise Exception(f"An error occurred during data acquisition (Zurich): {e}")
        
def close_detector_connection_zurich():
    global daq, device, props, lock_time_constant, settling_time
    if daq is not None:
        try:
            daq.disconnect()
            print("Connection to Zurich closed.\n------------------------")
        except Exception as cleanup_error:
            print(f"Warning: Failed to properly close Zurich connection: {cleanup_error}")
        finally:
            daq, device, props, lock_time_constant, settling_time = None, None, None, None, None
            

# --- Top-level Functions That Choose the Detector Based on the Global Setting ---
def connect_to_detector(**kwargs):
    if current_detector == "SNSPD":
        return connect_to_snsd(**kwargs)
    elif current_detector == "Zurich":
        return connect_to_zurich()

def data_acquisition():
    if current_detector == "SNSPD":
        return data_acquisition_snsd()
    elif current_detector == "Zurich":
        return data_acquisition_zurich()

def close_detector_connection():
    if current_detector == "SNSPD":
        return close_detector_connection_snsd()
    elif current_detector == "Zurich":
        return close_detector_connection_zurich()
