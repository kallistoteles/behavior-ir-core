# Ordered Sum results and first failures

The public read matrix checks general decimal, fixed-scale Money and integer sums through real admission and evaluation. Under the admitted addition rules, a sum over general Decimal produces an Exact result. Three cases return values that are too large or have too many digits for Decimal conversion. The general Decimal cases also check lazy default evaluation and omission of filtered rows.

Fixed-scale sums check the range after every term. Integer sums use checked signed addition at every term. An independent rational and integer oracle predicts where evaluation stops, including when a later row would bring the total back into range. The full records preserve the error message and location, include every query member, and include only the fields read before the failure. Two controls reverse the incoming row order and preserve the complete record.

All 18 public read observations produce byte-identical records on the two preceding Rust builds and both isolated Sum refactoring trials. The packet verifier independently checks values, types, representation verdicts and bounds, query membership, and observed fields. The trials remain unselected.

Direct extraction of the evaluator method reached the unsupported dynamic facts type. Moving the existing Sum branch into a generic closure helper reached a signature limitation. A named reader adapter passed signature translation and reached two narrower failures in the helper body, at the borrowed finalization branches and the integer error-formatting closure. The extraction receipts preserve these results. The actual loop correspondence and full production qualification remain open.

The measured runtime tree remains `f991097c41674442399c5141b2b660d536ddb47b`, and the readiness ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/fold-order687/archive-index.json) · [Packet verifier](evidence/fold-order687/verify_packet.py)
