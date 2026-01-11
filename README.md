# Description

A vibe-coded (with a lot of hand-guidance) tool for resampling wav files from http://www.pc1500.com/, such that when played with a modern computer, the Sharp PC-1500 will actually receive the file.

# Usage

```
sharp_pc1500_resample.py input_from_www_pc1500_com.wav output.wav
```

Play the output.wav with whatever media player.

# The problem

The Sharp PC-1500 uses FSK, with 0 represented by an 1.25KHz signal, while 1 is a 2.5KHz one. The problem is that the WAV files from http://www.pc1500.com/ are
1. sampled at 5KHz
2. it's off-center

The 5KHz sampling rate puts the 1 bits right on the Niquist frequency. Since it is impossile to create an infinitely sharp filter, any resonable upsampling method will filter out the 1 tone to avoid aliasing. This will prevent the PC-1500 from successfully interpreting the data.

# Operation

1. Highpass filter to fix the off centering
2. Resample to 22KHz: For each sample, compute it's index in the original waveform (interpolate between neighbors)
3. Lowpass filter at > 2.5KHz
