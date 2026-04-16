from pymodbus.client.sync import ModbusTcpClient

PLC_IP = '172.24.222.154'

client = ModbusTcpClient(PLC_IP, port=5020)
connection = client.connect()

print(f'Connected: {connection}')  

if not connection:
    print('ERROR: Could not connect to PLC. Check IP and network.')
else:
    result = client.read_holding_registers(0, 10, unit=1)
    
    if result.isError():
        print(f'ERROR: PLC responded with error: {result}')
    else:
        print('CNC Register Map:')
        labels = ['Spindle RPM', 'Feed rate mm/min', 'Coolant ON/OFF',
                  'Tool number', 'X position', 'Y position',
                  'Z depth', 'Spindle load %', 'Vibration', 'Job ID']
        for i, val in enumerate(result.registers):
            print(f'  Reg {i} ({labels[i]}): {val}')

client.close()