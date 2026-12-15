"""Project constants shared by the data, model and engine code. Changing one changes the results."""

# Sample (dates are inclusive)
START, END = "2015-12-01", "2026-11-30"  # FRED download range
TRIM = "2016-01-04"  # first row kept in the final frame
FFILL_LIMIT = 3  # longest run of missing WTI or dollar prices filled forward, in trading days

# Forecasting design
W = 1000  # rolling training window, trading days
P_MAX = 820  # largest number of evaluation targets per horizon
P_DEFAULT = 680  # evaluation targets shown by default
P_MIN = 250  # smallest number of evaluation targets offered in the app
HORIZONS = (1, 5)  # forecast horizons, trading days ahead
LAMBDA = 0.94  # EWMA decay

# Pre-registered sensitivity: Winter Storm Fern, first and last excluded target date
FERN = ("2026-01-20", "2026-02-06")
