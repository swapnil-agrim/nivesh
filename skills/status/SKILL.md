---
name: status
description: Check Nivesh health and history. Use when the user asks whether data is fresh, how much API quota or model budget is left, what alerts fired, how past Nivesh calls performed, whether its calls can be trusted, or what is on the watchlist.
---
# Nivesh: status and track record

In this file `nivesh` means `"${CLAUDE_PLUGIN_ROOT}/bin/nivesh"`.

    nivesh status
    nivesh quota status
    nivesh alerts
    nivesh watch
    nivesh scorecard
    nivesh calibration

Run only what the question needs. For the track record, report counts with the rates, and repeat "not
enough data" when the engine says it: under 20 scored calls nothing is proven. Calls are scored only
after `nivesh rescore` has run.
Only `ideas` and `review holdings` calls are recorded; single-stock `research` verdicts are not.
