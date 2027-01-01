"""Synthetic, causal two-state HMM reference; no market data or trading.

Run ``python research/qf-copilot/hmm_reference.py`` to emit the seeded
observations and per-step predictions, filtered probabilities and log losses.
Run ``python -m unittest discover -s research/qf-copilot -p 'test_*.py'`` for
the independent path-enumeration checks. Output includes the observations so
other implementations can use the same series even across Python versions.

The prior is available before the current observation; the posterior includes
it. Log losses are negative log *densities* and can be negative. The static
comparison uses a fresh 50:50 mixture at every step. One synthetic realization
does not establish model superiority or operational suitability.
The separately developed QF implementation must still be compared with this
output; agreement of the reference with its own tests is not that comparison.
"""

import json
import math
import random


SIGMAS = (0.01, 0.03)
STAY = 0.95
SEED = 3261


def _log_sum_exp(values):
    largest = max(values)
    return largest + math.log(sum(math.exp(value - largest) for value in values))


def filter_observations(observations):
    """Return one-step predictions and filtered probabilities in sigma order."""
    posterior = (0.5, 0.5)
    rows = []
    for index, value in enumerate(observations):
        if not math.isfinite(value):
            raise ValueError("observations must be finite")
        prior = posterior if index == 0 else (
            STAY * posterior[0] + (1 - STAY) * posterior[1],
            (1 - STAY) * posterior[0] + STAY * posterior[1],
        )
        try:
            log_emissions = tuple(
                -0.5 * (value / sigma) ** 2 - math.log(sigma * math.sqrt(2 * math.pi))
                for sigma in SIGMAS
            )
        except OverflowError as exc:
            raise ValueError("observation is outside the numerical range") from exc
        if not all(math.isfinite(log_density) for log_density in log_emissions):
            raise ValueError("observation is outside the numerical range")
        weighted = tuple(math.log(probability) + density for probability, density in zip(prior, log_emissions))
        predictive_log_density = _log_sum_exp(weighted)
        posterior = tuple(math.exp(weight - predictive_log_density) for weight in weighted)
        static_log_density = _log_sum_exp(tuple(math.log(0.5) + density for density in log_emissions))
        rows.append({
            "observation": value,
            "prior": prior,
            "posterior": posterior,
            "hmm_log_loss": -predictive_log_density,
            "static_log_loss": -static_log_density,
        })
    return rows


def synthetic_observations(length=365):
    rng = random.Random(SEED)
    state = int(rng.random() >= 0.5)
    observations = []
    for index in range(length):
        if index and rng.random() >= STAY:
            state = 1 - state
        observations.append(rng.gauss(0, SIGMAS[state]))
    return observations


if __name__ == "__main__":
    print(json.dumps({
        "seed": SEED,
        "initial_probabilities": [0.5, 0.5],
        "transition": [[STAY, 1 - STAY], [1 - STAY, STAY]],
        "means": [0, 0],
        "sigmas": SIGMAS,
        "rows": filter_observations(synthetic_observations()),
    }, indent=2, allow_nan=False))
