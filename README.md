# Reorder Window Receipt

An independent, offline simulation inspired by distributor purchasing workflows described by [Lark](https://www.ycombinator.com/companies/lark-2). Lark already supports reorder recommendations, buyer review and approval limits. This project demonstrates a compact explanation format, not a claim about missing functionality.

Run with Python 3.9+ and no dependencies:

    python main.py demo.json
    python -B -m unittest -v

The fictional horizon ends with three units available, but day 3 hits a seven-unit shortfall before a 20-unit delivery on day 4. The receipt makes that temporary deficit visible. An early top-up would need seven units; one 12-unit case at $7/unit costs $84, above a $75 approval limit. Exit 1 is the expected demo result.

Supply an opening on-hand unit count, ordered list of integer daily demand, inbound deliveries (unique IDs, positive 1-indexed days, units, confirmed flag), a positive case pack and unit price in cents, and an approval limit in cents. Confirmed deliveries arrive before same-day demand. Negative inventory represents backorders; later supply does not erase prior shortfalls in the report. Unconfirmed/out-of-horizon inbound is excluded. The hypothetical top-up must arrive by the first shortfall; the receipt does not validate lead times, compute a forecast, optimize a purchase, or place an order.

Exit 0: no top-up or under/equal ceiling for buyer review. Exit 1: rounded cost above ceiling. Exit 2: invalid input (stderr).
