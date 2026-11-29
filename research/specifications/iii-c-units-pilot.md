# III-C pilot · one exact physical-units fixture

This public synthetic engineering exercise supports the implementation workflow. It is separate from the ENERGIA scenario archive and registers no research outcome.

Given nameplate kW × PUE × hours / 1,000, report facility electricity in MWh. The approved input file lists zero exposure, a fractional PUE case, and a multi-rack example. Use exact reduced fractions encoded as strings, with an integer encoded without a slash. The local test recomputes each result with exact fractions and checks correspondence to the fixed input IDs. The only candidate output is the stated JSON file. Test output, proof of who computed the result and the change fingerprint go into the review record. This data-only task requires no filesystem or shell tool on the model side.
