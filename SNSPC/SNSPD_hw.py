from __future__ import division, absolute_import, print_function
from ScopeFoundry import HardwareComponent
try:
    from .WebSQControl import WebSQControl

except Exception as err:
    print("Cannot load required modules for Thorlabs Power meter: {}".format( err))

class SNSPDHW(HardwareComponent):
    
    def setup(self):
        self.name = 'SQ_snspd'
        self.debug = True
        
        #create logged quantities
        self.measurement_period = self.add_logged_quantity(name='measurement_period', dtype=float, unit = "ms", ro=False,  si=True)
        self.counts = self.add_logged_quantity(name='counts', dtype=int, ro=True)
        self.count_rate = self.add_logged_quantity(name='count_rate', dtype=float, unit = "kHz", ro=True)
        
        #self.detector_temp = self.add_logged_quantity(name='detector temp', dtype=float, unit = "K", ro=True)
            #The value of the set dark counts will determine the settings of the voltage and current bias. 
        self.set_dark_counts = self.add_logged_quantity(name='set_dark_counts', dtype=int, initial=3000, unit = "Hz", ro=False,  si=True)
            
        
        self.bias_current = self.add_logged_quantity(name='bias_current', dtype=float, unit = "uA", ro=True)
        self.bias_voltage = self.add_logged_quantity(name='bias_voltage', dtype=float, unit = "uV", ro=True)
        self.trigger_level = self.add_logged_quantity(name='trigger_level', dtype=float, initial=100.0, unit = "mV", ro=False)
        
            #TCP IP Address of your system (default 192.168.1.1)
        self.tcp_ip_address = self.add_logged_quantity(name= 'tcp_ip_address', dtype=str, initial = '192.168.1.1')
            #The control port (default 12000)
        self.control_port = self.add_logged_quantity(name= 'control_port', dtype=int, initial = '12000')
            #and the port emitting the photon Counts (default 12345)
        self.counts_port = self.add_logged_quantity(name= 'counts_port', dtype=int, initial = '12345')
        
        
        #added by Marvin (20-09-2018)
        ###Logging the Temperature
        self.temperature = self.add_logged_quantity(name ='temperature' , dtype=float, initial = '0' , ro=True)
        ###
        
        #operations
        self.add_operation("run_zero", self.run_zero)
        #Activate a function that automatically sets the bias current to the corresponding set_dark_counts
        self.add_operation("auto_bias", self.auto_bias)
        #Click this one to update temperature
        #self.add_operation("update temp" , self.Temperature_readout)
        
    def connect(self):
        if self.debug:  print( "Connecting to: " +  self.name)
        
        # Open connection to hardware                        
        self.snspd = WebSQControl(TCP_IP_ADR = self.tcp_ip_address.val, CONTROL_PORT = self.control_port.val, COUNTS_PORT = self.counts_port.val)
        self.snspd.connect()
        if self.debug: print("Connected to: " + self.name)
      
        #Connect lq
            #This one is a bit trick
        #self.set_dark_counts.hardware_read_func = self.snspd  
        
        self.bias_current.hardware_read_func = self.snspd.aquire_bias_current  
        self.bias_voltage.hardware_read_func  = self.snspd.aquire_bias_voltage
        
        
        self.trigger_level.hardware_read_func = self.snspd.aquire_trigger_level
        self.trigger_level.hardware_set_func = self.snspd.set_trigger_level 
        
        self.measurement_period.hardware_read_func = self.snspd.get_measurement_period
        self.measurement_period.hardware_set_func = self.snspd.set_measurement_period
        
        self.counts.hardware_read_func = self.snspd.aquire_counts
        self.count_rate.hardware_read_func = self.snspd.aquire_count_rate
        
        self.temperature.hardware_read_func = self.snspd.aquire_temperature

        
        self.read_from_hardware()
        if self.debug: print("Read bias current:  " + str(self.bias_current) + "\n" + "Read bias voltage:  " + str(self.bias_voltage))


    def disconnect(self):
        #disconnect logged quantities from hardware
        for lq in self.settings.as_list():
            lq.hardware_read_func = None
            lq.hardware_set_func = None
        
        if hasattr(self, 'SQ_snspd'):
            #disconnect hardware
            self.SQ_snspd.close()
            
            # clean up hardware object
            del self.SQ_snspd

    def run_zero(self):
        self.SQ_snspd.run_zero()
        
    def auto_bias(self):
        print("Auto Bias activated")
        DarkCounts = [self.set_dark_counts.value(), self.set_dark_counts.value(), self.set_dark_counts.value(), self.set_dark_counts.value(), ]
        self.snspd.auto_bias_calibration(state=True, DarkCounts=DarkCounts)
        self.read_from_hardware()
        
    def Temperature_readout(self):
        #sqdcontrol().read_sys_temp()
        sqdcontrol()
        T=sqdcontrol().temp
        self.temperature.hardware_read_func = T
        print(float(T))
        