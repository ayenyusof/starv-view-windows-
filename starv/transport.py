"""HID enumeration and bounded passive monitoring. No device writes."""
import time
from .protocol import VID, PID, Tracker

def enumerate_starv():
    import hid
    return hid.enumerate(VID, PID)

def describe(dev):
    # Device paths and serial numbers deliberately excluded from copied reports.
    page=int(dev.get('usage_page') or 0)
    usage=int(dev.get('usage') or 0)
    return f"Interface {dev.get('interface_number', -1)} | usage page 0x{page:04X} | usage 0x{usage:04X} | {dev.get('product_string') or 'StarV'}"

def monitor(dev, stop, publish, duration=10):
    import hid
    if (dev.get('vendor_id'),dev.get('product_id')) != (VID,PID):
        raise ValueError('Not verified StarV hardware')
    if int(dev.get('usage_page') or 0)!=0xff00:
        raise ValueError('Select a vendor-defined FF00 HID collection')
    h=hid.device(); tracker=Tracker(); packets=0; start=time.monotonic(); last_update=start
    try:
        h.open_path(dev['path'])
        while not stop.is_set() and time.monotonic()-start<duration:
            report=h.read(65,100)
            if report:
                packets+=1; tracker.accept(report)
            if time.monotonic()-last_update>=.25:
                publish(f'Passive reports={packets}\n'+tracker.summary()); last_update=time.monotonic()
    finally:
        h.close()
    return f'Passive reports={packets}; elapsed={time.monotonic()-start:.1f}s; no output reports sent\n'+tracker.summary()
