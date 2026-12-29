"""Windows desktop diagnostic UI. Python 3.12 / Tk; no device write commands."""
import threading, queue, tkinter as tk
from tkinter import ttk, messagebox
from starv import __version__
from starv.transport import enumerate_starv, describe, monitor

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title(f'StarV Space for Windows — {__version__}'); self.geometry('900x650'); self.minsize(620,460)
        self.configure(bg='#101923'); self.devices=[]; self.stop=threading.Event(); self.events=queue.Queue(); self.worker=None; self.closing=False
        self.protocol('WM_DELETE_WINDOW',self.close)
        frame=ttk.Frame(self,padding=16); frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='StarV Space for Windows',font=('Segoe UI',20,'bold')).pack(anchor='w')
        ttk.Label(frame,text='0.1.0 — HID and display diagnostics · read-only').pack(anchor='w',pady=(0,14))
        bar=ttk.Frame(frame); bar.pack(fill='x')
        self.scan_btn=ttk.Button(bar,text='Scan StarV',command=self.scan); self.scan_btn.pack(side='left')
        self.display_btn=ttk.Button(bar,text='List monitors',command=self.displays); self.display_btn.pack(side='left',padx=6)
        self.run_btn=ttk.Button(bar,text='Passive IMU test (10s)',command=self.run); self.run_btn.pack(side='left')
        self.stop_btn=ttk.Button(bar,text='Stop',command=self.stop.set,state='disabled'); self.stop_btn.pack(side='left',padx=6)
        ttk.Button(bar,text='Copy report',command=self.copy).pack(side='right')
        self.listbox=tk.Listbox(frame,height=5,background='#192a38',foreground='#e7eef6',selectbackground='#35638a',font=('Consolas',11)); self.listbox.pack(fill='x',pady=12)
        self.status=ttk.Label(frame,text='Connect glasses using a data/video capable USB-C connection.'); self.status.pack(anchor='w')
        self.log=tk.Text(frame,wrap='word',bg='#101923',fg='#e7eef6',font=('Consolas',11),padx=12,pady=12); self.log.pack(fill='both',expand=True,pady=(8,0))
        self.append('No output reports, firmware changes, driver installation or screen capture in this build.\nScan the verified hardware (VID 2A45, PID 2050), list displays, then optionally test a vendor HID collection. Zero passive packets are expected if streaming is disabled.')
        self.after(100,self.drain)
    def append(self,s): self.log.insert('end',s+'\n\n'); self.log.see('end')
    def scan(self):
        if self.worker and self.worker.is_alive(): return
        self.listbox.delete(0,'end'); self.devices=[]
        try:
            self.devices=enumerate_starv()
            for d in self.devices: self.listbox.insert('end',describe(d))
            self.append(f'StarV HID collections: {len(self.devices)}\n'+'\n'.join(map(describe,self.devices)))
        except Exception as e: self.append(f'HID scan failed: {type(e).__name__}: {e}')
    def displays(self):
        try:
            from screeninfo import get_monitors
            monitors=get_monitors()
            self.append('Windows monitors:\n'+'\n'.join(f'{m.name or "Monitor"} — {m.width}x{m.height}, origin=({m.x},{m.y}), primary={m.is_primary}' for m in monitors))
        except Exception as e: self.append(f'Monitor enumeration failed: {type(e).__name__}: {e}')
    def run(self):
        if self.worker and self.worker.is_alive(): return
        sel=self.listbox.curselection()
        if not sel: messagebox.showinfo('StarV','Scan and select a vendor HID collection first.'); return
        dev=self.devices[sel[0]]; self.stop.clear()
        for b in (self.scan_btn,self.run_btn): b.configure(state='disabled')
        self.stop_btn.configure(state='normal'); self.status.configure(text='Passive monitoring…')
        def job():
            try: self.events.put(('done',monitor(dev,self.stop,lambda s:self.events.put(('status',s)))))
            except Exception as e: self.events.put(('done',f'Passive read failed: {type(e).__name__}: {e}'))
        self.worker=threading.Thread(target=job,daemon=True); self.worker.start()
    def drain(self):
        while True:
            try: kind,msg=self.events.get_nowait()
            except queue.Empty: break
            if kind=='status': self.status.configure(text=msg)
            else:
                self.append(msg); self.status.configure(text='Test finished'); self.stop_btn.configure(state='disabled')
                for b in (self.scan_btn,self.run_btn): b.configure(state='normal')
        if self.closing and (not self.worker or not self.worker.is_alive()): self.destroy(); return
        self.after(100,self.drain)
    def copy(self): self.clipboard_clear(); self.clipboard_append(self.log.get('1.0','end')); self.status.configure(text='Report copied')
    def close(self): self.closing=True; self.stop.set(); self.status.configure(text='Closing HID session…')

if __name__=='__main__': App().mainloop()
