#!/usr/bin/env python3
import sys
import numpy as np
import soundfile as sf
from scipy.signal import firwin, lfilter

TARGET_SR = 48_000

HP_CUTOFF_HZ = 200       # before resampling (at input sample rate)
LP_CUTOFF_HZ = 3_000     # after resampling (at 48 kHz)

FILTER_TAPS = 1025       # linear-phase FIR


def fir_highpass(x: np.ndarray, cutoff_hz: float, sr: int) -> np.ndarray:
    nyq = sr / 2
    if not (0 < cutoff_hz < nyq):
        raise ValueError(f"Highpass cutoff must satisfy 0 < cutoff < Nyquist ({nyq} Hz). Got {cutoff_hz}.")
    taps = firwin(
        FILTER_TAPS,
        cutoff_hz / nyq,
        pass_zero=False,      # high-pass when cutoff is scalar and pass_zero=False
        window="hann",
    )
    return lfilter(taps, 1.0, x)


def fir_lowpass(x: np.ndarray, cutoff_hz: float, sr: int) -> np.ndarray:
    nyq = sr / 2
    if not (0 < cutoff_hz < nyq):
        raise ValueError(f"Lowpass cutoff must satisfy 0 < cutoff < Nyquist ({nyq} Hz). Got {cutoff_hz}.")
    taps = firwin(
        FILTER_TAPS,
        cutoff_hz / nyq,
        pass_zero=True,
        window="hann",
    )
    return lfilter(taps, 1.0, x)


def resample_linear_time_map(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    """
    Time-mapped linear interpolation:
      i_float = (n_out_idx * sr_in) / sr_out
      y = (1-a)*x[floor] + a*x[floor+1]
    """
    if sr_in == sr_out:
        return x

    n_in = x.shape[0]
    duration = n_in / sr_in
    n_out = int(round(duration * sr_out))

    i_float = (np.arange(n_out, dtype=np.float64) * sr_in) / sr_out
    i0 = np.floor(i_float).astype(np.int64)
    a = i_float - i0

    i0 = np.clip(i0, 0, n_in - 1)
    i1 = np.clip(i0 + 1, 0, n_in - 1)

    x0 = x[i0]
    x1 = x[i1]
    y = (1.0 - a) * x0 + a * x1
    return y.astype(np.float64, copy=False)


def process(in_path: str, out_path: str):
    data, sr_in = sf.read(in_path, always_2d=True)
    channels = data.shape[1]

    out_ch = []
    for ch in range(channels):
        x = data[:, ch].astype(np.float64, copy=False)

        # 1) High-pass @ 200 Hz (input rate)
        x_hp = fir_highpass(x, HP_CUTOFF_HZ, sr_in)

        # 2) Resample to 48 kHz via time-mapped linear interpolation
        x_48k = resample_linear_time_map(x_hp, sr_in, TARGET_SR)

        # 3) Low-pass @ 3 kHz (48 kHz rate)
        y = fir_lowpass(x_48k, LP_CUTOFF_HZ, TARGET_SR)
        # y = x_48k  # Bypass low-pass for faster processing/testing

        out_ch.append(y)

    out = np.stack(out_ch, axis=1)
    sf.write(out_path, out, TARGET_SR)

    print(f"High-pass {HP_CUTOFF_HZ} Hz @ {sr_in} Hz -> resample to {TARGET_SR} Hz (linear time-map) -> low-pass {LP_CUTOFF_HZ} Hz.")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} input.wav output.wav")
        sys.exit(1)

    process(sys.argv[1], sys.argv[2])
