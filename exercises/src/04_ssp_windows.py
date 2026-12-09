# %% [markdown]
# # 04 · Risk #4: room around RF and ADC (SSP packets)
#
# On GE, the RF amplifier, the receiver and the start and end of each segment
# are driven by control packets on one serial bus, the SSP. Packets cannot
# overlap, so pge2 reserves a window before and after each RF and ADC event,
# and at the start and end of each segment (`pge2.opts` defaults):
#
# | window | default |
# |---|---|
# | `rf_dead_time` (before RF) | 72 µs |
# | `rf_ringdown_time` (after RF) | 56 µs |
# | `adc_dead_time` (before ADC) | 40 µs |
# | `segment_dead_time` (segment start) | 12 µs |
# | `segment_ringdown_time` (segment end) | 105 µs |
#
# These are not the dead and ringdown times of `pp.Opts`. In Pulseq those are
# gaps inside each block; we set them to 0 so that Pulseq does not pad every
# block. The room is still needed: we leave it ourselves when we assemble the
# blocks. RF and ADC also play later than their block time, by `psd_rf_wait`
# and `psd_grd_wait` (here 100 µs, scanner dependent).
#
# This notebook uses the MPRAGE of notebook 03b.

# %%
#INCLUDE _setup.py

#
# %% [markdown]
# Events and delays as in notebook 03b.

# %%
system = pp.Opts(
    max_grad=50 / np.sqrt(3),
    grad_unit="mT/m",
    max_slew=120 / np.sqrt(3),
    slew_unit="T/m/s",
    rf_dead_time=0,
    rf_ringdown_time=0,
    adc_dead_time=0,
    rf_raster_time=2e-6,
    adc_raster_time=2e-6,
    grad_raster_time=4e-6,
    block_duration_raster=4e-6,
    B0=3.0,
)

fov = (256e-3, 256e-3, 192e-3)
nx, ny, nz = 64, 64, 4
dwell = 16e-6
ti = 0.9        # inversion time (s), inversion to centre of the readout train
shot_tr = 2.3   # (s)

rf_inv = pp.make_block_pulse(np.pi, duration=1e-3, system=system, use="inversion")
gz_inv_spoil = pp.make_trapezoid("z", area=8 / (fov[2] / nz), system=system)

rf = pp.make_block_pulse(np.deg2rad(8), duration=100e-6, system=system, use="excitation")
dk = 1 / np.asarray(fov)
gx = pp.make_trapezoid("x", flat_area=nx * dk[0], flat_time=nx * dwell, system=system)
adc = pp.make_adc(nx, duration=gx.flat_time, delay=gx.rise_time, system=system)
gx_pre = pp.make_trapezoid("x", area=-gx.area / 2, duration=1e-3, system=system)
gx_spoil = pp.make_trapezoid("x", area=2 * nx * dk[0], system=system)

ky = (np.arange(ny) - ny / 2) * dk[1]
kz = (np.arange(nz) - nz / 2) * dk[2]
gy_pe = pp.make_trapezoid("y", area=np.max(np.abs(ky)), duration=1e-3, system=system)
gz_pe = pp.make_trapezoid("z", area=np.max(np.abs(kz)), duration=1e-3, system=system)

readout_tr = (
    pp.calc_duration(rf)
    + pp.calc_duration(gx_pre, gy_pe, gz_pe)
    + pp.calc_duration(gx)
    + pp.calc_duration(gx_spoil, gy_pe, gz_pe)
)
inv_time = pp.calc_duration(rf_inv) + pp.calc_duration(gz_inv_spoil)
grid = system.block_duration_raster
ti_delay = np.round((ti - inv_time - ny * readout_tr / 2) / grid) * grid
rec_delay = np.round((shot_tr - inv_time - ti_delay - ny * readout_tr) / grid) * grid

TRID = [pp.make_label(type="SET", label="TRID", value=v) for v in (1, 2, 3, 4)]

def mprage(inversion_trids):
    """MPRAGE as in notebook 03b. ``inversion_trids`` gives the TRID labels of
    the inversion pulse and of its spoiler (None for no label)."""
    t_inv, t_spoil = inversion_trids
    seq = pp.Sequence(system)
    rf_phase = rf_increment = 0.0
    for iz in range(nz):
        seq.add_block(rf_inv, *([t_inv] if t_inv else []))
        seq.add_block(gz_inv_spoil, *([t_spoil] if t_spoil else []))
        seq.add_block(pp.make_delay(ti_delay))
        for iy in range(ny):
            rf.phase_offset = adc.phase_offset = np.deg2rad(rf_phase)
            rf_increment = (rf_increment + 117) % 360
            rf_phase = (rf_phase + rf_increment) % 360
            sy, sz = ky[iy] / gy_pe.area, kz[iz] / gz_pe.area
            seq.add_block(rf, TRID[2])
            seq.add_block(gx_pre, pp.scale_grad(gy_pe, sy), pp.scale_grad(gz_pe, sz))
            seq.add_block(gx, adc)
            seq.add_block(gx_spoil, pp.scale_grad(gy_pe, -sy), pp.scale_grad(gz_pe, -sz))
        seq.add_block(pp.make_delay(rec_delay), TRID[3])
    return seq


# %% [markdown]
# ## The inversion pulse alone in its segment
#
# A TRID on the inversion pulse, and another on its spoiler: the inversion
# pulse is now a segment of one block, and the block ends where the pulse
# ends.

# %%
psq = pulseg.fromSeq(mprage((TRID[0], TRID[1])))
print(psq)
try:
    pge2.check(psq, sys_ge)
except pge2.PGE2Error as err:
    print("pge2.check:", err)

# %% [markdown]
# ## What happened
#
# The pulse plays `psd_rf_wait` (100 µs) after its block starts, and the
# segment starts with its 12 µs dead time. Its 56 µs ringdown then has to end
# before the 105 µs segment ringdown starts:

# %%
us = 1e-6
seg_dead, seg_ringdown, rf_ringdown, psd_rf_wait = 12 * us, 105 * us, 56 * us, 100 * us
block = pp.calc_duration(rf_inv)
rf_end = seg_dead + psd_rf_wait + rf_inv.delay + rf_inv.shape_dur
segment_end = seg_dead + block + seg_ringdown
print(f"RF ends at                {rf_end / us:7.1f} us")
print(f"RF ringdown ends at       {(rf_end + rf_ringdown) / us:7.1f} us")
print(f"segment ringdown starts at {(segment_end - seg_ringdown) / us:6.1f} us")

# %% [markdown]
# The ringdown runs 156 µs past the start of the segment ringdown.
# Pulseq raised no error: with dead and ringdown times set to 0 in `pp.Opts`,
# it leaves no room after the pulse.
#
# The start of the segment is not a problem here: the pulse plays 100 µs into
# its block, which leaves room for the 72 µs window before it. `pge2.check`
# does not check that window, nor the windows around the ADC, nor overlaps
# between events: it checks only that the RF ringdown ends before the segment
# ringdown.

# %% [markdown]
# ## Your turn
#
# Give the inversion pulse room after it, without changing any event: keep
# the spoiler (and the TI delay that follows it) in the inversion's segment.
# Check that `pge2.check` and `pge2.validate` pass.

# %% tags=["raises-exception"]
psq = pulseg.fromSeq(mprage((TRID[0], ...)))  # TODO: label of the spoiler block
print(psq)
print(pge2.check(psq, sys_ge))
print("pge2.validate:", pge2.validate(psq, sys_ge))

# %% cellView="form"
# @title Solution (double-click to show the code)
psq = pulseg.fromSeq(mprage((TRID[0], None)))  # no label: the spoiler joins the inversion
print(psq)
print(pge2.check(psq, sys_ge))
print("pge2.validate:", pge2.validate(psq, sys_ge))

# %% [markdown]
# The inversion segment now holds the pulse, its spoiler and the TI delay
# (3 blocks), and the RF ringdown falls inside the spoiler block.

# %% [markdown]
# ## Take-home
#
# - Set the dead and ringdown times to 0 in `pp.Opts`, but leave room around
#   RF and ADC events yourself, at segment edges and between events.
# - A segment should not end with an RF pulse: end it with a gradient or a
#   delay that covers the RF ringdown and the segment ringdown.
# - `pge2.check` only checks the RF ringdown at the segment end.
