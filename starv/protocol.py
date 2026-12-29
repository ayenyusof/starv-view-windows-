"""StarV 2A45:2050 wire protocol, ported from the verified Android observations.
No USB writes occur in this module. Units/axes still require Windows validation.
"""
from dataclasses import dataclass
import math
import struct
VID, PID = 0x2A45, 0x2050

@dataclass(frozen=True)
class Sample:
    seq: int
    accel: tuple
    gyro: tuple
    timestamp_us: int

def decode(report):
    p = bytes(report)
    if len(p) == 65 and p[0] == 0:
        p = p[1:]
    if len(p) != 64 or p[0] != 0x42 or p[3:6] != b'\x27\x03\x02' or p[40] != 0xFF:
        return None
    if int.from_bytes(p[1:3], 'big') != p[0] + sum(p[3:40]):
        return None
    v = struct.unpack_from('<6f', p, 8)
    us, sec = struct.unpack_from('<II', p, 32)
    if us >= 1_000_000 or not all(math.isfinite(x) for x in v):
        return None
    if any(abs(x)>200 for x in v[:3]) or any(abs(x)>100 for x in v[3:]):
        return None
    return Sample(p[6], v[:3], v[3:], sec*1_000_000+us)

def frequency_query():
    return bytes.fromhex('42 00 0F 06 03 06 00 FF').ljust(64,b'\0')

def stream_command(enable, imu):
    """Offline reference only. Do not transmit before verifying Windows HID caps."""
    f = bytearray(64)
    f[0], f[3], f[4], f[5], f[6] = 0x42, 0x3e if imu else 6, 3, 1 if imu else 7, int(enable)
    if imu:
        f[8], f[63] = 3, 0xff
    else:
        f[7] = 0xff
    f[1:3] = sum(f[3:63 if imu else 7]).to_bytes(2,'big')
    return bytes(f)

def norm(v): return math.sqrt(sum(x*x for x in v))
def unit(v):
    n=norm(v)
    return tuple(x/n for x in v) if n>1e-9 else v

def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def qmul(a,b):
    w,x,y,z=a; W,X,Y,Z=b
    return (w*W-x*X-y*Y-z*Z,w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W)
def conj(q): return (q[0],-q[1],-q[2],-q[3])
def rotate(q,v): return qmul(qmul(q,(0,*v)),conj(q))[1:]

class Tracker:
    def __init__(self):
        self.count=self.rejected=self.gaps=0
        self.first=self.last=self.seq=None
        self.cal=[]; self.ready=False
        self.q=(1.,0.,0.,0.); self.bias=(0.,0.,0.); self.gravity=(0.,0.,1.)
    def accept(self,report):
        s=decode(report)
        if s is None:
            self.rejected+=1; return False
        if self.last is not None and s.timestamp_us<=self.last:
            self.rejected+=1; return False
        dt=(s.timestamp_us-self.last)/1e6 if self.last is not None else 0
        if self.seq is not None:
            self.gaps+=max(0,(s.seq-self.seq)%256-1)
        self.last,self.seq=s.timestamp_us,s.seq
        self.count+=1
        if self.first is None: self.first=self.last
        if not self.ready:
            if self.last-self.first>=1_000_000:
                if norm(s.gyro)<.15 and 7<=norm(s.accel)<=12: self.cal.append(s)
                else: self.cal.clear()
                if len(self.cal)>=250:
                    self.bias=tuple(sum(t.gyro[i] for t in self.cal)/len(self.cal) for i in range(3))
                    self.gravity=unit(tuple(sum(t.accel[i] for t in self.cal)/len(self.cal) for i in range(3)))
                    self.cal.clear(); self.ready=True
        elif 0<dt<=.05:
            omega=tuple(g-b for g,b in zip(s.gyro,self.bias))
            if 8<=norm(s.accel)<=11.5:
                correction=cross(unit(s.accel),rotate(conj(self.q),self.gravity))
                omega=tuple(o+.8*c for o,c in zip(omega,correction))
            angle=norm(omega)*dt
            if angle>1e-10:
                self.q=unit(qmul(self.q,(math.cos(angle/2),*(x*math.sin(angle/2) for x in unit(omega)))))
        return True
    @property
    def hz(self): return (self.count-1)*1e6/(self.last-self.first) if self.count>1 else 0
    @property
    def euler(self):
        w,x,y,z=self.q
        return tuple(map(math.degrees,(math.atan2(2*(w*z+x*y),1-2*(y*y+z*z)),math.asin(max(-1,min(1,2*(w*y-z*x)))),math.atan2(2*(w*x+y*z),1-2*(x*x+y*y)))))
    def summary(self):
        yaw,pitch,roll=self.euler
        return f'Decoded={self.count} rejected={self.rejected} sequenceGaps={self.gaps} deviceRate={self.hz:.1f} Hz calibrated={self.ready}\nRelative yaw={yaw:.2f} pitch={pitch:.2f} roll={roll:.2f} deg (provisional)'
