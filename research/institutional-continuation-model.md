# The two-buyer continuation game

Buyer 1 funds an initial order and controls the public verification opportunity. Buyer 2 can place a distinct final order. No buyer displaces the other from supply. The admitted supplier can satisfy both final orders with separate capacity, paid for in advance by each buyer. The price of buyer 2's order equals its real fulfillment cost, giving the supplier zero incremental margin. Fulfillment at that price is a standing obligation accepted with the full first package. Buyer 1's final order pays 3 for real cost 1. The supplier's increment is 2 when called. These mechanisms deliberately separate shared-information benefits from additional incentives through buyer 2.

## Information sets and event order

```text
Date 1  Public prior and rule for choosing the single verification slot
        → Fixed initial offer, stated renewal terms and any announcement
        → Supplier accepts the bundle or takes outside value zero
        → Advance and optional buyer escrow settle before inputs
        → Supplier chooses hidden effort using only the public offer and announcement
        → Nature draws persistent hidden transit state and then delivery conditional on effort
        → An unannounced slot, if used, is allocated by the stipulated rule after effort,
          before any public observation. In the matched control the slot is announced up front.
        → Delivery and at most one signal are observed by both buyers
        → Buyers update and delivery balance clears
Date 2  Binding renewal triggers if promised, otherwise buyer 1 can decline
        → Buyer 2 elects its own at-cost order using the same public history
        → Prepaid orders settle, certain units are consumed, accounts close
```

The hidden transit state is drawn independently of the supplier's action. Drawing it earlier without revealing it gives the same law. No actor privately observes the state or learns a hidden message about it before either final action. The supplier knows its effort. The two final purchase commands are simultaneous functions of public data. Observing either later adds zero state information conditional on that history. No ordinary audit observation arrives in the no-verification arm. Its absence is fixed by policy and has unit likelihood in both states. A copied signal shares the original event identifier and arrives as the same observation.

The broker charges a real opportunity cost (k=1/4) to buyer 1 when it uses its sole opportunity. No cash changes hands for that cost. There is no monetary value for an unused token beyond avoiding the cost. The supplier has no information about a concealed diagnostic decision at its effort choice. At the reference terms no possible buyer 1 discretionary action can link this diagnostic to positive seller continuation margin, and buyer 2's order carries zero margin. Thus even the matched announcement leaves effort unchanged. With announced effort verification, a published enforceable promise to take a final order if the report is positive enters the supplier's effort calculation. The discretion control retains the promise's wording but computes actual privately optimal orders.

## Payoff and emissions

Transit is low or high with equal true prior probability. The work and shirk delivery probabilities in low/high states are ((1/2,1)) and ((1/4,3/4)). An initial item is produced in either case and destroyed if delivery fails. Work consumes a separate real input costing 1. A guaranteed base service from initial inventory is provided on acceptance and is worth 3 to buyer 1. The uncertain initial unit is worth 7 if delivered. The advance is 1, with 2 more payable on delivery. Buyer 1 starts with 12 tokens, buyer 2 with 16 and the supplier with zero. In the escrow control, the buyer's reserved delivery funds are unavailable to the supplier while it chooses effort. Final production is certain, and the persistent condition determines buyers' use values. Buyer 1's low/high values are (0,14/5) and buyer 2's are (0,34). All utilities are risk neutral, with common final-period discount (3/4) unless changed explicitly. Initial package participation requires nonnegative expected payoff for buyer 1 and the supplier. Outside utilities are zero. Buyer 2 can simply decline any order whose expected utility is nonpositive.

Conditional on the transit state, channel T gives its true label with probability (9/10). Conditional on effort, E gives the true action label with probability (3/4). Sensor noise is independent of delivery and the other latent variable conditional on its target. The only source of E's causal effect on effort is the seller's expectation of a known, applicable renewal rule. When E is collected under pure effort, its report gives no incremental information on transit after delivery. When effort mixes, delivery can link effort to transit in the posterior, and this conclusion need not hold.

The allocation comparison uses a restricted menu of fixed public policies. Discretionary continuation is checked by backward optimal actions in the evaluated cases, equivalent here across the permitted effort conjectures for buyer 1. The registered tie rule selects shirk at supplier indifference and declines zero-surplus discretionary orders. All pure best responses are retained and mixed indifference is addressed separately. The analysis does not infer privately renegotiation-proof commitments or unrestricted equilibrium.
