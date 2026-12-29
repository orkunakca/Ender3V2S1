from pathlib import Path
import itertools, unittest

# Verify the pulse-only portion of ENC-R1; the real sensor and LCD must be tested on hardware.
def run(pulses, fixed=True, threshold=4):
    remainder=0
    result=[]
    for delta in pulses:
        if fixed and ((remainder>0 and delta<0) or (remainder<0 and delta>0)):
            remainder=0
        remainder += delta
        if abs(remainder)>=threshold:
            result.append(1 if remainder>0 else -1)
            remainder=0
    return result

class Encoder(unittest.TestCase):
    def test_clean_right_left(self):
        self.assertEqual(run([1]*4+[-1]*4),[1,-1])
    def test_clean_left_right(self):
        self.assertEqual(run([-1]*4+[1]*4),[-1,1])
    def test_residual_each_direction(self):
        for d,r in itertools.product([-1,1],range(1,4)):
            seq=[d]*(4+r)+[-d]*4
            self.assertEqual(run(seq,False),[d])
            self.assertEqual(run(seq),[d,-d])
    def test_no_movement_on_idle(self):
        self.assertEqual(run([0]*200),[])
    def test_substep_bounce(self):
        self.assertEqual(run([1,-1,0]*100),[])
    def test_substep_reversal(self):
        self.assertEqual(run([1,1,1,-1,-1,-1]),[])
    def test_regular_multiple_steps(self):
        self.assertEqual(run([1]*16+[-1]*16),[1]*4+[-1]*4)
    def test_paired_deltas(self):
        self.assertEqual(run([2,2,1,-2,-2]),[1,-1])
    def test_threshold(self):
        for d in (-1,1):
            self.assertEqual(run([d]*3),[])
            self.assertEqual(run([d]*4),[d])
if __name__=='__main__':
    unittest.main(verbosity=2)
