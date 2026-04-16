from pymodbus.client.sync import ModbusTcpClient
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich.live import Live
from rich.layout import Layout
from rich.align import Align
import time

PLC_IP = '10.193.14.154'
PORT = 5020
POLL_INTERVAL = 2

SAFE_LIMITS = {
    'spindle_rpm': 12000,
    'feed_rate':   10000,
    'coolant_on':  1,
}

console = Console()
event_log = []

def read_registers():
    try:
        client = ModbusTcpClient(PLC_IP, port=PORT)
        connected = client.connect()
        if not connected:
            return None, 'connection_failed'
        result = client.read_holding_registers(0, 3, unit=1)
        client.close()
        if result.isError():
            return None, 'modbus_error'
        return {
            'spindle_rpm': result.registers[0],
            'feed_rate':   result.registers[1],
            'coolant_on':  result.registers[2],
        }, 'ok'
    except Exception as e:
        return None, str(e)

def is_dangerous(regs):
    if regs is None:
        return False
    return (
        regs['spindle_rpm'] > SAFE_LIMITS['spindle_rpm'] or
        regs['feed_rate']   > SAFE_LIMITS['feed_rate']   or
        regs['coolant_on']  == 0
    )

def bar(value, max_val, width=20):
    pct = min(value / max_val, 1.0) if max_val > 0 else 1.0
    filled = int(pct * width)
    over = value > max_val
    bar_str = '█' * filled + '░' * (width - filled)
    color = 'red' if over else ('yellow' if pct > 0.75 else 'green')
    return Text(f'{bar_str} {value:,}', style=color)

def status_text(regs, err):
    if err != 'ok' or regs is None:
        return Text('● CONNECTION ERROR', style='bold red')
    if is_dangerous(regs):
        return Text('⚠  ATTACK DETECTED', style='bold red')
    return Text('●  NORMAL OPERATION', style='bold green')

def make_layout(regs, err, poll_count):
    now = datetime.now().strftime('%H:%M:%S')
    attacked = is_dangerous(regs) if regs else False

    header_color = 'red' if attacked else 'cyan'
    header = Panel(
        Align.center(
            Text.assemble(
                Text('NovaMFG CNC Security Monitor\n', style=f'bold {header_color}'),
                Text(f'OpenPLC @ {PLC_IP}:{PORT}  |  poll #{poll_count}  |  {now}',
                     style='dim')
            )
        ),
        border_style=header_color,
    )

    status = Panel(
        Align.center(status_text(regs, err)),
        border_style='red' if (attacked or err != 'ok') else 'green',
        padding=(0, 4),
    )

    if regs:
        spindle = regs['spindle_rpm']
        feed    = regs['feed_rate']
        coolant = regs['coolant_on']

        def card(title, value, unit, limit, is_coolant=False):
            if is_coolant:
                val_text = Text('ON', style='bold green') if value == 1 \
                           else Text('OFF  ← DANGER', style='bold red')
                content = Text.assemble(
                    Text(f'{title}\n', style='bold'),
                    val_text,
                    Text(f'\n\nsafe: ON during job', style='dim'),
                )
            else:
                over = value > limit
                val_color = 'bold red' if over else 'bold green'
                content = Text.assemble(
                    Text(f'{title}\n', style='bold'),
                    Text(f'{value:,} {unit}\n', style=val_color),
                    bar(value, limit),
                    Text(f'\n\nsafe max: {limit:,} {unit}', style='dim'),
                )
            border = 'red' if (is_coolant and value == 0) or \
                              (not is_coolant and value > limit) else 'green'
            return Panel(content, border_style=border, padding=(1, 2))

        cards = Columns([
            card('Spindle RPM',    spindle, 'RPM',    12000),
            card('Feed Rate',      feed,    'mm/min', 10000),
            card('Coolant',        coolant, '',       1, is_coolant=True),
        ], equal=True, expand=True)
    else:
        cards = Panel(
            Align.center(Text('No data — check PLC connection', style='dim')),
            border_style='red',
        )

    # ── Event log ───────────────────────────────────────────────────────
    log_table = Table(
        show_header=True, header_style='bold dim',
        border_style='dim', expand=True,
        show_edge=True, padding=(0, 1),
    )
    log_table.add_column('Time',     style='dim',  width=10)
    log_table.add_column('Status',   width=12)
    log_table.add_column('Spindle',  justify='right', width=10)
    log_table.add_column('Feed',     justify='right', width=10)
    log_table.add_column('Coolant',  justify='center', width=10)
    log_table.add_column('Note',     style='dim')

    for entry in reversed(event_log[-8:]):
        alert = entry.get('alert', False)
        s = entry['spindle']
        f = entry['feed']
        c = entry['coolant']
        s_style = 'red' if isinstance(s, int) and s > 12000 else ''
        f_style = 'red' if isinstance(f, int) and f > 10000 else ''
        c_style = 'red' if isinstance(c, int) and c == 0 else 'green'
        c_text  = 'OFF' if isinstance(c, int) and c == 0 else ('ON' if isinstance(c, int) else str(c))
        log_table.add_row(
            entry['time'],
            Text('⚠ ATTACK', style='bold red') if alert
                else Text('● normal', style='green'),
            Text(str(s), style=s_style),
            Text(str(f), style=f_style),
            Text(c_text, style=c_style),
            entry.get('note', ''),
        )

    log_panel = Panel(log_table, title='Event Log', border_style='dim')

    footer = Align.center(
        Text(f'Refreshing every {POLL_INTERVAL}s  |  Ctrl+C to stop',
             style='dim')
    )

    from rich.console import Group
    return Group(header, status, cards, log_panel, footer)


def main():
    poll_count = 0
    prev_regs = None

    console.print('\n[bold cyan]Starting NovaMFG CNC Dashboard...[/bold cyan]')
    time.sleep(0.5)

    with Live(console=console, refresh_per_second=1, screen=True) as live:
        while True:
            poll_count += 1
            regs, err = read_registers()
            now = datetime.now().strftime('%H:%M:%S')

            if regs:
                attacked = is_dangerous(regs)
                note = ''
                if prev_regs:
                    changes = []
                    if regs['spindle_rpm'] != prev_regs['spindle_rpm']:
                        changes.append(f"spindle {prev_regs['spindle_rpm']}→{regs['spindle_rpm']}")
                    if regs['feed_rate'] != prev_regs['feed_rate']:
                        changes.append(f"feed {prev_regs['feed_rate']}→{regs['feed_rate']}")
                    if regs['coolant_on'] != prev_regs['coolant_on']:
                        changes.append(f"coolant {'ON' if regs['coolant_on'] else 'OFF'}")
                    if changes:
                        note = ', '.join(changes)

                event_log.append({
                    'time':    now,
                    'spindle': regs['spindle_rpm'],
                    'feed':    regs['feed_rate'],
                    'coolant': regs['coolant_on'],
                    'alert':   attacked,
                    'note':    note,
                })
                prev_regs = regs
            else:
                event_log.append({
                    'time':    now,
                    'spindle': '-',
                    'feed':    '-',
                    'coolant': '-',
                    'alert':   False,
                    'note':    f'error: {err}',
                })

            live.update(make_layout(regs, err, poll_count))
            time.sleep(POLL_INTERVAL)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        console.print('\n[dim]Dashboard stopped.[/dim]')