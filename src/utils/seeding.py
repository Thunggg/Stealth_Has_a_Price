"""Seeding of every random source used by the package."""
from __future__ import annotations

import os
import random

import numpy as np


def seed_everything(seed: int) -> np.random.Generator:
    """Seed Python, numpy (legacy global state) and, if present, torch.

    Returns a fresh ``numpy.random.Generator``; all samplers in the package
    take an explicit Generator, so this is the only source of randomness."""
    random.seed(seed)
    np.random.seed(seed % (2**32))
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:  # torch is an optional extra (RQ6 only)
        import torch  # type: ignore

        torch.manual_seed(seed)
    except ImportError:
        pass
    return np.random.default_rng(seed)
