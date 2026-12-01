import importlib.util,sys
from pathlib import Path
path=Path(__file__).resolve().parent/"reference_sources/prepare_test_vectors.py"
spec=importlib.util.spec_from_file_location("frozen_prepare_test_vectors",path)
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
Vectors=module.Vectors
verify_rounded_log=module.verify_rounded_log
fp_fixed=module.fp_fixed
fp16_fixed24=module.fp16_fixed24
fixed_to_fp32_bits=module.fixed_to_fp32_bits
