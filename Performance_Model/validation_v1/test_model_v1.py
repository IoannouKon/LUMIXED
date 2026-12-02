import importlib.util,unittest
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Model.py'
spec=importlib.util.spec_from_file_location('model_under_test',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ArchitectureTests(unittest.TestCase):
 def test_source_credit_reuse(self):
  self.assertEqual(m.dma_finish_time_exact_bits(5*64,1,L=6),34)
  self.assertLess(m.dma_finish_time_exact_bits(5*64,8,L=6),34)
 def test_rows_smaller_than_ys(self):
  a=m.v1_work(1,33,7,8,4,4,8,8);b=m.v1_work(4,33,7,8,4,4,8,8)
  self.assertEqual(a['generation'],b['generation']);self.assertLess(a['x_beats'],b['x_beats'])
 def test_fragment_service_physical_lanes(self):
  a=m.v1_work(4,3072,1024,8,4,4,8,8,'fp32',True,32,1,True)
  b=m.v1_work(4,3072,1024,8,4,4,8,8,'fp32',True,32,4,True)
  self.assertEqual(a['fragments'],96*8*1024)
  self.assertEqual(a['scaler_service']-b['scaler_service'],3*a['fragments'])
 def test_integer_residency(self):
  a=m.v1_work(4,256,32,8,4,4,8,8,'int8')
  b=m.v1_work(4,256,32,8,4,4,8,8,'int8',max_activation_bits=16)
  self.assertEqual(a['windows'],2*b['windows'])
 def test_invalid_scaling(self):
  with self.assertRaises(ValueError):m.v1_work(4,32,8,8,4,4,8,8,'int8',True)
  with self.assertRaises(ValueError):m.v1_work(4,32,8,8,4,4,8,8,'fp16',False,32,4,True)
 def test_legacy_api(self):
  a=m.compute_cycles(1,17,7,16,2,4,4,8,activation='int16',memory_profile='uniform')
  b=m.compute_cycles(1,17,7,16,2,4,4,8,activation='fp16',memory_profile='uniform')
  self.assertEqual(a['total_cycles'],b['total_cycles'])
if __name__=='__main__':unittest.main()
