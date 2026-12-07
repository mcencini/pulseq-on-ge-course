# %%
import numpy as np
import pypulseq as pp

import pge2py as pge2
from pge2py import pulseg

# scanner description: psd_rf_wait, psd_grd_wait (s), b1_max (G),
# g_max (G/cm), slew_max (G/cm/ms), gradient coil (notebook 00)
sys_ge = pge2.opts(100e-6, 100e-6, 0.25, 5, 20, "xrm")
