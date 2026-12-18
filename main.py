"""Offline, deterministic purchasing review receipt."""
import json
import sys
from pathlib import Path


def keys(obj, fields):
    if not isinstance(obj, dict) or set(obj) != set(fields.split()):
        raise ValueError(f"Expected fields: {fields}")


def integer(n, *, low=0):
    if type(n) is not int or not low <= n <= 10**12:
        raise ValueError(f"Expected an integer from {low} to 10^12.")
    return n


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON object key.")
    return obj


def receipt(doc):
    keys(doc, "on_hand demand inbound case_pack unit_cents approval_cents")
    stock = integer(doc["on_hand"])
    pack = integer(doc["case_pack"], low=1)
    price = integer(doc["unit_cents"], low=1)
    limit = integer(doc["approval_cents"])
    demand = doc["demand"]
    if not isinstance(demand, list) or not 1 <= len(demand) <= 366:
        raise ValueError("Expected 1 to 366 daily demand entries.")
    if not isinstance(doc["inbound"], list):
        raise ValueError("Inbound must be a list.")
    inbound = [0] * len(demand)
    excluded = 0
    seen = set()
    for order in doc["inbound"]:
        keys(order, "id day units confirmed")
        oid = order["id"]
        if not isinstance(oid, str) or not oid or oid.strip() != oid or oid in seen:
            raise ValueError("Expected unique, non-empty inbound IDs.")
        seen.add(oid)
        day = integer(order["day"], low=1)
        units = integer(order["units"], low=1)
        if type(order["confirmed"]) is not bool:
            raise ValueError("Expected a boolean confirmation flag.")
        if order["confirmed"] and day <= len(demand):
            inbound[day - 1] += units
        else:
            excluded += units
    first = None
    deficit = 0
    rows = []
    for day, (arriving, consumption) in enumerate(zip(inbound, demand), 1):
        stock += arriving - integer(consumption)
        if stock < 0:
            if first is None:
                first = day
            deficit = max(deficit, -stock)
        rows.append(dict(day=day, arrivals=arriving, demand=consumption, net=stock))
    order = ((deficit + pack - 1) // pack) * pack
    cost = order * price
    return dict(status="HOLD" if cost > limit else "REVIEW" if order else "NO_REORDER",
                first_shortfall_day=first, minimum_units=deficit,
                rounded_units=order, order_cents=cost, approval_cents=limit,
                excluded_inbound_units=excluded, timeline=rows)


def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py INPUT.json", file=sys.stderr)
        return 2
    try:
        with Path(sys.argv[1]).open("rb") as f:
            data = f.read(1_000_001)
        if len(data) > 1_000_000:
            raise ValueError("Input exceeds 1 MB.")
        result = receipt(json.loads(data.decode("utf-8"), object_pairs_hook=unique))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(result["status"] == "HOLD")


if __name__ == "__main__":
    sys.exit(main())
