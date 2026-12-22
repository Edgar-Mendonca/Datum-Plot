"""Datum Plot's numeric engine: statistics (numpy, scipy) and graphs (matplotlib)."""
import os

# 0.6.22: macOS's Accelerate (numpy's linear algebra there) splits sums over threads differently from run to run, so a
# neural network's training gave different numbers for the same seed. One thread makes it repeat; the variable is read
# when numpy loads, so it is set before any part of the engine imports it (threadpoolctl cannot reach Accelerate).
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
