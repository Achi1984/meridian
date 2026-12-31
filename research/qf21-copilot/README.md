# QF22 · Synthetic forecast-timing check

This isolated reference checks the RMS20 volatility baseline and the HMM
forecast/update boundary. It uses synthetic returns only; it does not read
TS41 data, select a model, or change any operational behavior.

Run with Python 3:

    python -B -m unittest discover -s research/qf21-copilot -p 'test_*.py'
