from pathlib import Path

import numpy as np
import pytest

from stealth_emonitor.envs.chains import grid_nav, lqr_1d
from stealth_emonitor.methods.certificates import cosh_barrier, hitting_probability

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def nav():
    ch = grid_nav(2, width=11, p_goal=0.8, lava=[[7, 10], [1, 3]])
    return ch, hitting_probability(ch)


@pytest.fixture(scope="session")
def lqr():
    ch = lqr_1d(n_bins=201, x_max=4.0, a=0.5, k=1.5, sigma=1.2, dt=0.01, unsafe_at=3.0, stop_rate=0.5)
    return ch, hitting_probability(ch), cosh_barrier(ch, 1.2, 0.5, unsafe_at=3.0)


@pytest.fixture
def rng():
    return np.random.default_rng(0)
