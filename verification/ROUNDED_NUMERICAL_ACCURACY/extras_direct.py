#!/usr/bin/env python3
import extras,direct_run
from direct_build import build_direct
extras.execute=direct_run.execute
extras.build.build=build_direct
if __name__=="__main__":extras.main()
