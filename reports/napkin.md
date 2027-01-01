# Napkin test log - every run, pass or fail (20 events vs 20 controls,
# first 75% of history only, pass = >=12/20 + median net after fees > 0).

## Run 2027-01-01T10:45:04.273762+00:00 - NO ELIGIBLE CARDS
- ideas/inbox.md real cards: 0 (template only). STOP.flag present, scanning locked, 2 BTC/ETH funding_reset observe cards NOT written. Napkin test not run on any idea; no pass/fail invented.

## funding_reset_drift - FAIL
- score 9/12, wins 9/20, median net -0.0367%, control median -0.0005%

## macro_release_continuation - FAIL
- score 10/12, wins 9/20, median net -0.1488%, control median 0.2376%

## session_open_range_break - FAIL
- score 10/12, wins 11/20, median net 0.2257%, control median -0.1416%
