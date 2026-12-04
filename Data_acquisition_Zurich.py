import zhinst.utils as ziutils
import numpy as np

# Create a global API session to avoid reconnecting every time the function is called.
try:
    apilevel = 6
    daq, device, props = ziutils.create_api_session('dev3830', apilevel)
except Exception as e:
    print(f"Failed to create a global API session: {e}")
    daq, device = None, None

def data_acquisition():
    if daq is None or device is None:
        print("API session is not available. Cannot perform data acquisition.")
        return None

    try:
        # Acquire Aux Output 1 signal value
        aux_output_node = f"/{device}/auxouts/0/value"  # Aux Output 1 corresponds to index 0
        aux_output_signal = daq.getDouble(aux_output_node)
        
        # Return the signal value
        return aux_output_signal

    except Exception as e:
        print(f"An error occurred during data acquisition: {e}")
        return None
