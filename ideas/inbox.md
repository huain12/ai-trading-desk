# Ideas Inbox - prediction cards (written BEFORE the event, never rewritten)

Template:
## Card YYYY-MM-DD - <behavior>
- Behavior:
- Why it repeats: (plain English - who is forced to trade, and why again?)
- Trigger:
- Direction:
- Time window:
- Disproof condition: (what result proves this idea wrong?)
- Family: | Symbol:
- Score (0-12): Cause _/3 Timing _/3 History _/3 Room _/3

## Card 2027-01-01 - funding_reset_drift
- Behavior: In the hour before an 8h funding settlement (00/08/16 UTC), price drifts against the crowded funding-paying side as leveraged traders close/reduce to avoid paying funding.
- Why it repeats: Funding is a scheduled cash payment every 8h; paying it is optional if you close first, so closing flow clusters before the timestamp, every day.
- Trigger: BTC funding rate sign known at T-60m; locked trade = enter T-60m against funding-paying side, exit at settlement T. (Snap-back after T is observation only, not the locked trade.)
- Direction: Short if funding > 0 (longs pay), long if funding < 0.
- Time window: T-60m to T, settlements 00/08/16 UTC.
- Disproof condition: Score <9, or napkin <12/20 wins, or median net after fees <= 0, or no better than ordinary-hour controls.
- Family: funding | Symbol: BTC-USDT-SWAP
- Score (0-12): Cause 2/3 Timing 3/3 History 3/3 Room 1/3 = 9/12

## Card 2027-01-01 - macro_release_continuation
- Behavior: After CPI/FOMC releases, the first 15-minute impulse direction continues over the next 2 hours as slower money reprices.
- Why it repeats: Scheduled releases force simultaneous repricing; fast traders move first, funds/allocators adjust after, same sequence at every release.
- Trigger: Confirmed CPI (08:30 ET, BLS schedule) / FOMC decision (14:00 ET second day, Federal Reserve calendar) time; direction = sign of first 15m BTC move; entry at T+15m.
- Direction: With the first-15m impulse, 2h hold.
- Time window: T+15m to T+2h15m.
- Disproof condition: <20 confirmed historical events in research data, or napkin <12/20 continue, or median net after fees <= 0 vs ordinary same-time controls.
- Family: macro | Symbol: BTC-USDT-SWAP
- Score (0-12): Cause 3/3 Timing 3/3 History 2/3 Room 2/3 = 10/12

## Card 2027-01-01 - session_open_range_break
- Behavior: London (08:00 UTC) and New York (13:30 UTC) opens bring scheduled liquidity; a break of the first 30-minute range continues in that direction.
- Why it repeats: Desks start at fixed local times on weekdays; overnight positions get adjusted at the open, creating directional flow that repeats.
- Trigger: Weekday session open; first 30m high/low; 08:30/14:00 UTC 15m candle closes beyond range with volume above prior-24h median 15m volume; entry next candle open.
- Direction: With the range break, 4h timed exit.
- Time window: Entry ~T+45m, exit entry+4h.
- Disproof condition: Napkin <12/20, or median net after fees <= 0, or no better than ordinary-time (03:00/18:00 UTC) range-break controls.
- Family: session | Symbol: BTC-USDT-SWAP
- Score (0-12): Cause 2/3 Timing 3/3 History 3/3 Room 2/3 = 10/12
