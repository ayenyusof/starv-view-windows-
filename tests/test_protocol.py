import math, struct, unittest
from starv.protocol import decode, Tracker, stream_command, frequency_query

def sample(n, gyro=(0.,0.,0.), accel=(0.,0.,9.81)):
    p=bytearray(64); p[0]=0x42; p[3:8]=bytes([0x27,3,2,n%256,3]); p[40]=255
    struct.pack_into('<6f',p,8,*accel,*gyro)
    t=n*2000; struct.pack_into('<II',p,32,t%1_000_000,t//1_000_000)
    p[1:3]=(p[0]+sum(p[3:40])).to_bytes(2,'big'); return bytes(p)

class ProtocolTests(unittest.TestCase):
    def test_decode(self):
        s=decode(sample(10)); self.assertEqual(s.timestamp_us,20000); self.assertAlmostEqual(s.accel[2],9.81,places=5)
        self.assertEqual(s,decode(b'\0'+sample(10)))
    def test_checksum(self):
        p=bytearray(sample(1)); p[8]^=1; self.assertIsNone(decode(p))
    def test_commands(self):
        for enable,imu,prefix in [(True,True,'4200463e0301010003'),(False,True,'4200453e0301000003'),(True,False,'42001106030701ff'),(False,False,'42001006030700ff')]:
            p=stream_command(enable,imu); self.assertEqual(len(p),64); self.assertTrue(p.hex().startswith(prefix))
        self.assertEqual(frequency_query()[:8].hex(),'42000f06030600ff')
    def test_stationary_and_rotation(self):
        t=Tracker()
        for n in range(1000): self.assertTrue(t.accept(sample(n)))
        self.assertTrue(t.ready); self.assertAlmostEqual(t.hz,500); self.assertEqual(t.gaps,0)
        for n in range(1000,1250): t.accept(sample(n,gyro=(0,0,math.pi)))
        self.assertAlmostEqual(t.euler[0],90,places=3)
    def test_gap_and_duplicate(self):
        t=Tracker(); t.accept(sample(255)); t.accept(sample(257)); self.assertEqual(t.gaps,1)
        self.assertFalse(t.accept(sample(257))); self.assertEqual(t.rejected,1)
    def test_invalid_float(self): self.assertIsNone(decode(sample(1,gyro=(math.nan,0,0))))
if __name__=='__main__': unittest.main()
