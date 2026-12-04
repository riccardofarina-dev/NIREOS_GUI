import ctypes
from ctypes import *


lib = ctypes.CDLL('SCU3DControl.dll')     #load C library

def initialization():
    
    ######
    # In case you would like to specify a serial number
    #serial_number = b"usb:id:1839779165"    #substitute this with the serial number on the smaract controller
    #system_locator = ctypes.c_char_p(serial_number)

    #inizializing_option = b"sync"
    #options = ctypes.c_char_p(inizializing_option)

    #lib.SA_OpenSystem.argtypes = [POINTER(ctypes.c_uint), c_char_p, c_char_p]
    #result = lib.SA_OpenSystem(system_index, system_locator, options)

    system_index = ctypes.c_uint(0)



    channel_index = ctypes.c_uint(0)

    direction = ctypes.c_uint(0)
    hold_time = ctypes.c_uint(0)
    auto_zero = ctypes.c_uint(0)

    known = ctypes.c_uint(11)



    #init device
    lib.SA_InitDevices.argtypes = [ctypes.c_uint]
    result = lib.SA_InitDevices(ctypes.c_uint(0))
    if result!=0:
        print('Can not connect to the GEMINI, please power cycle and try again! Error code: ', result)
        return 0,0,1

    
    #get physical position known
    
    lib.SA_GetPhysicalPositionKnown_S.argtypes=[ctypes.c_uint, ctypes.c_uint, POINTER(ctypes.c_uint)]
    result = lib.SA_GetPhysicalPositionKnown_S(system_index, channel_index, known)

    if result != 0:
        print('Can not GetPhysicalPositionKnown! Error code: ', result)
        return 0,0,1

    #find reference mark
    if known.value==0 :
        lib.SA_MoveToReference_S.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint]
        result = lib.SA_MoveToReference_S(system_index, channel_index,  hold_time, auto_zero)

    if result != 0:
        print('Can not FindReferenceMark! Error code: ', result)
        return 0,0,1

            

        
    

    


    while True:
        status = ctypes.c_int()
        
        lib.SA_GetStatus_S.argtypes = [ctypes.c_uint, ctypes.c_uint, POINTER(ctypes.c_int)]
        result = lib.SA_GetStatus_S(system_index, channel_index, status)
        if result != 0:
            print('Can not GetStatus! Error code: ', result)
            return 0,0,1
       
        if status.value != 6:
            break

        
    lib.SA_MovePositionAbsolute_S.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_uint]
    result = lib.SA_MovePositionAbsolute_S(system_index, channel_index, 0, 0)

    if result != 0:
        print('Can not GotoPositionAbsolute! Error code: ', result)
        return 0,0,1
 

    return system_index, channel_index,0

def identify():
    positioner_type='SCU'
    return positioner_type

def move_absolute(system_index, channel_index, movement):

    position = ctypes.c_int(int(movement*10000))

    lib.SA_MovePositionAbsolute_S.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_uint]    #C function call
    result = lib.SA_MovePositionAbsolute_S(system_index, channel_index, position, 60000)
    #print(result)
    return result


def move_relative(system_index, channel_index, movement):

    position = ctypes.c_int(int(movement*10000))

    lib.SA_MovePositionRelative_S.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_uint]
    result = lib.SA_MovePositionRelative_S(system_index, channel_index, position, 0)
    #print(result)
    return result


def get_position(system_index, channel_index):
    position = ctypes.c_int()

    lib.SA_GetPosition_S.argtypes = [ctypes.c_uint, ctypes.c_uint, POINTER(ctypes.c_int)]
    result = lib.SA_GetPosition_S(system_index, channel_index, position)
    #print(position.value)
    return position.value/10000




def get_status(system_index, channel_index):
    
    status = ctypes.c_int()
    lib.SA_GetStatus_S.argtypes = [ctypes.c_uint, ctypes.c_uint, POINTER(ctypes.c_int)]
    result = lib.SA_GetStatus_S(system_index, channel_index, status)
    #print(status.value)
    return status


#def get_scale(system_index, channel_index):
    scale = ctypes.c_int()
    inverted = ctypes.c_uint()

    lib.SA_GetPosition_S.argtypes = [ctypes.c_uint, ctypes.c_uint, POINTER(ctypes.c_int), POINTER(ctypes.c_uint)]
    result = lib.SA_GetPosition_S(system_index, channel_index, scale, inverted)
    # print(position.value)
    return scale.value


def close_system():


    result = lib.SA_ReleaseDevices()  
    return result
