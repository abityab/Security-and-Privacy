from pymodbus.client.sync import ModbusTcpClient

PLC_IP = '10.193.14.154'

client = ModbusTcpClient(PLC_IP, port=5020)
client.connect()

client.write_register(0, 3000, unit=1)  
client.write_register(1, 1000, unit=1) 
client.write_register(2, 1,    unit=1)  

print('=== RESTORED ===')
print('  Spindle RPM : 3000')
print('  Feed Rate   : 1000 mm/min')
print('  Coolant     : ON')

client.close()