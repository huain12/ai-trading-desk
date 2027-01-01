# Graveyard - every failed idea, with its cause of death.
# Buried ideas never return, not even under a new name. Renamed duplicates
# of anything below are rejected at scoring.

## funding_extreme_fade
- Cause of death: backtest 2027-01-01, 0 trades - funding never reached the 0.03% extreme in the tested period (OKX public, 5 coins, ~4.2 months 1h data). No evidence, no strategy.

## round_number_fade
- Cause of death: backtest 2027-01-01, 736 trades, PF 0.608, drawdown 58.8%, total -173.5%, hidden PF 0.712, fake twins better. Loses after fees.

## weekend_momentum
- Cause of death: backtest 2027-01-01, 55 trades (<120), research PF 1.446 but hidden PF 0.463, twins beat real (+1.25% vs +0.38% avg). Overfit - good in research, dead in hidden data.

## liquidation_proxy_rebound
- Cause of death: backtest 2027-01-01, 294 trades, PF 0.576, drawdown 36.1%, total -88.5%, hidden PF 0.184. Loses after fees.
