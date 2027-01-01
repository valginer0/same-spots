"""Usage: funding.py OUT.json   What 10,000 visits could raise and cost. Every input is listed with where it comes from."""
import json, sys
from pathlib import Path
A = {"visits": 10000,
     "give_rate": {"low": .0025, "middle": .005, "high": .01, "source": "High = the 1% of non-profit site visitors who become donors or subscribers that Fundraise Up attributes to M+R Benchmarks. Low and middle are our cautious cuts, not measurements."},
     "gift_rm": {"value": 15, "source": "Our choice of lowest gift. For scale: a 2026 survey put typical Malaysian donations at RM 200-500."},
     "fees": {"source": "Billplz Basic, as published by its competitor HitPay, checked 5 Dec 2026, plus 8% service tax on the fee", "duitnow_qr": [.015, 0], "fpx": [0, 1.25], "card_auto": [.023, 1.25]},
     "hosting_rm": {"value": 0, "source": "Cloudflare Pages: static files free and unlimited; one file at most 25 MiB, ours is 23.3 MiB"}}
fee = lambda kind, rm: round((A["fees"][kind][0] * rm + A["fees"][kind][1]) * 1.08, 2)
R = {"assumptions": A, "fee_share_of_gift": {}, "raised_per_10000_visits_rm": {}}
for kind in ("duitnow_qr", "fpx", "card_auto"):
    R["fee_share_of_gift"][kind] = {f"RM{g}": round(fee(kind, g) / g, 3) for g in (15, 45, 180)}
for k in ("low", "middle", "high"):
    n = A["visits"] * A["give_rate"][k]; R["raised_per_10000_visits_rm"][k] = {"givers": round(n), "one_gift_after_qr_fee": round(n * (15 - fee("duitnow_qr", 15)))}
p, q = .005, .0075; m = (1.96 * (2 * (p + q) / 2 * (1 - (p + q) / 2)) ** .5 + .84 * (p * (1 - p) + q * (1 - q)) ** .5) ** 2 / (q - p) ** 2
R["test_needed"] = {"question": "does showing look-alikes raise giving from 0.5% to 0.75%?", "visits_per_group": round(m), "note": "80% power, 5% two-sided"}
Path(sys.argv[1]).write_text(json.dumps(R, indent=1)); print(json.dumps(R["fee_share_of_gift"]), R["raised_per_10000_visits_rm"], R["test_needed"])
