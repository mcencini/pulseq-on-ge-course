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
# blocks.
#
# The catch: **no check sees most of this**. `pge2.check` only tests that the
# RF ringdown ends before the segment ringdown. Overlapping windows between an
# RF and an ADC pass every check. This notebook shows such a case, and a small
# helper to measure the gaps yourself.

# %%
#INCLUDE _setup.py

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

# %% [markdown]
# ## An FID sequence
#
# A non-selective hard pulse, the ADC straight after it (as in FID
# spectroscopy or ultrashort-TE imaging, where every microsecond after the
# pulse counts), a spoiler and a TR delay. One TRID per TR.

# %%
rf = pp.make_block_pulse(np.deg2rad(10), duration=100e-6, system=system, use="excitation")
spoil = pp.make_trapezoid("z", area=2000, system=system)
TRID = pp.make_label(type="SET", label="TRID", value=1)


def fid(adc_delay, n_tr=16):
    seq = pp.Sequence(system)
    adc = pp.make_adc(256, dwell=10e-6, delay=adc_delay, system=system)
    for _ in range(n_tr):
        seq.add_block(rf, TRID)
        seq.add_block(adc)  # starts adc_delay after the end of the pulse
        seq.add_block(spoil)
        seq.add_block(pp.make_delay(5e-3))
    return seq


seq = fid(adc_delay=0)
print("Pulseq timing check passed:", seq.check_timing()[0])
psq = pulseg.fromSeq(seq)
print(psq)
print(pge2.check(psq, sys_ge))
print("pge2.validate:", pge2.validate(psq, sys_ge))

# %% [markdown]
# Every check passes. Yet the ADC starts right where the pulse ends: the 56 µs
# RF ringdown window and the 40 µs ADC dead time window overlap completely.

# %% [markdown]
# ## Measuring the gaps
#
# No check does this, so here is a small helper. It lists the RF and ADC
# events of each segment in the order they are played, and compares the gap
# between two consecutive events with the room their windows need: 56 + 40 µs
# from an RF to an ADC, 56 + 72 µs between two RF pulses, 72 µs from an ADC
# to an RF, 40 µs between two ADCs. RF and ADC are played `psd_rf_wait` and
# `psd_grd_wait` after their block time; with different values the gaps
# shift, so the helper takes both.

# %%
from pgecourse import played_block_starts

WINDOW_BEFORE = {"RF": 72e-6, "ADC": 40e-6}   # rf_dead_time, adc_dead_time
WINDOW_AFTER = {"RF": 56e-6, "ADC": 0.0}      # rf_ringdown_time


def ssp_gaps(seq, psd_rf_wait=100e-6, psd_grd_wait=100e-6, n_segments=1):
    """Print the gaps between consecutive RF/ADC events in the first segment
    instances, and whether their SSP windows fit. Returns True if all fit."""
    starts = played_block_starts(seq)
    keys = list(seq.block_events)
    events, segment = [], -1
    for i, k in enumerate(keys):
        b = seq.get_block(k)
        if any(lab.label == "TRID" for lab in (b.label or {}).values()):
            segment += 1
            if segment == n_segments:
                break
        if b.rf is not None:
            t0 = starts[i] + psd_rf_wait + b.rf.delay
            events.append(("RF", t0, t0 + b.rf.shape_dur, segment))
        if b.adc is not None:
            t0 = starts[i] + psd_grd_wait + b.adc.delay
            events.append(("ADC", t0, t0 + b.adc.num_samples * b.adc.dwell, segment))
    events.sort(key=lambda e: e[1])
    ok = True
    for (k1, _, end1, s1), (k2, start2, _, s2) in zip(events, events[1:]):
        if s1 != s2:
            continue  # different segment instances: the segment gap is in between
        need = WINDOW_AFTER[k1] + WINDOW_BEFORE[k2]
        gap = start2 - end1
        fits = gap >= need - 1e-9
        ok &= fits
        print(f"{k1:>3} -> {k2:<3} gap {gap * 1e6:6.1f} us, needs {need * 1e6:5.1f} us  {'ok' if fits else 'OVERLAP'}")
    return bool(ok)


ssp_gaps(seq)

# %% [markdown]
# ## Your turn
#
# Give the ADC the room it needs after the pulse, without moving the pulse:
# set the ADC delay so that `ssp_gaps` reports no overlap, and check that the
# pge2 checks still pass.

# %% tags=["raises-exception"]
seq = fid(adc_delay=...)  # TODO: delay of the ADC after the end of the pulse (s)
print(ssp_gaps(seq))
psq = pulseg.fromSeq(seq)
print(pge2.check(psq, sys_ge))
print("pge2.validate:", pge2.validate(psq, sys_ge))

# %% cellView="form"
# @title Solution (double-click to show the code)
seq = fid(adc_delay=96e-6)  # rf_ringdown_time + adc_dead_time
print(ssp_gaps(seq))
psq = pulseg.fromSeq(seq)
print(pge2.check(psq, sys_ge))
print("pge2.validate:", pge2.validate(psq, sys_ge))

# %% [markdown]
# The first point of the FID is now 96 µs later: that is the price of the
# windows with pge2.

# %% [markdown]
# ## Take-home
#
# - Set the dead and ringdown times to 0 in `pp.Opts`, but leave room around
#   RF and ADC events yourself: 96 µs from an RF to an ADC, 128 µs between two
#   RF pulses, and room at the segment edges.
# - `pge2.check` only checks the RF ringdown at the segment end. Overlaps
#   between RF and ADC windows pass every check: they must be right by
#   construction.
