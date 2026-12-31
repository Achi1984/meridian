"""Independent QF22 reference forecasts for synthetic timing tests only."""
import math


LOW_SIGMA = 0.01
HIGH_SIGMA = 0.03
RMS_WINDOW = 20
HIGH_RMS_THRESHOLD = 0.02
P_STAY = 0.95
WARMUP = 60


def _validate_returns(returns, minimum):
    values = tuple(float(value) for value in returns)
    if (len(values) < minimum or
            any(not math.isfinite(value) or value <= -1 for value in values)):
        raise ValueError("invalid or insufficient returns")
    return values


def _normal_logpdf(value, sigma):
    return -0.5 * (value / sigma) ** 2 - math.log(sigma * math.sqrt(2 * math.pi))


def _logaddexp(left, right):
    high, low = max(left, right), min(left, right)
    return high + math.log1p(math.exp(low - high))


def rms20_forecasts(returns):
    """Score after 60 warmup returns using only the preceding 20 returns."""
    values = _validate_returns(returns, WARMUP + 1)
    rows = []
    for index in range(WARMUP, len(values)):
        history = values[index - RMS_WINDOW:index]
        rms20 = math.sqrt(math.fsum(value * value for value in history) / RMS_WINDOW)
        sigma = HIGH_SIGMA if rms20 >= HIGH_RMS_THRESHOLD else LOW_SIGMA
        observed = values[index]
        selected_nll = -_normal_logpdf(observed, sigma)
        mixture_log_density = _logaddexp(
            math.log(0.5) + _normal_logpdf(observed, LOW_SIGMA),
            math.log(0.5) + _normal_logpdf(observed, HIGH_SIGMA),
        )
        rows.append({
            "index": index,
            "rms20": rms20,
            "sigma": sigma,
            "selected_nll": selected_nll,
            "mixture_nll": -mixture_log_density,
        })
    return rows


def hmm_forecasts(returns):
    """Filter 60 warmup returns, then score before observing each return."""
    values = _validate_returns(returns, WARMUP + 1)
    prior_high = 0.5
    rows = []
    for index, observed in enumerate(values):
        low_log_joint = (math.log1p(-prior_high) +
                         _normal_logpdf(observed, LOW_SIGMA))
        high_log_joint = (math.log(prior_high) +
                          _normal_logpdf(observed, HIGH_SIGMA))
        log_density = _logaddexp(low_log_joint, high_log_joint)
        filtered_high = math.exp(high_log_joint - log_density)
        if index >= WARMUP:
            rows.append({
                "index": index,
                "prior_high": prior_high,
                "filtered_high": filtered_high,
                "nll": -log_density,
            })
        prior_high = (1 - P_STAY) * (1 - filtered_high) + P_STAY * filtered_high
    return rows
