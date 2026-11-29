# Exact exposure and nonlinear inventory loss

Let V be one of two equiprobable fundamental values and let X_i indicate trader i's binary signal. Set C_i = 1[X_i is correct] and K = sum C_i. Conditional on V the law is exchangeable. A labelled vector with K correct entries has probability w_K / choose(8,K). Under the shared-shock law, with probability 2/5 everyone copies one .70-accurate draw, otherwise the eight correctness bits are independent. Under the beta law the common conditional accuracy has a Beta(21/20,9/20) distribution, followed by eight independent Bernoulli draws given that accuracy. Both have positive mass in all 256 states, E[C_i]=.70, pair correlation .40 and Var(K)=798/125. Their all-correct three-member probabilities are .4858 and .5002. Their all-wrong eight-member probabilities are .120039366 and .0477496436665, respectively.

The conditional mean and variance of signed intended exposure with fixed sizes w are derived from the covariance bilinear form. In particular

`Var(Σ w_i (2C_i−1) | V) = 4q(1−q)[(1−rho)Σ w_i² + rho (Σ w_i)²]`.

Equal sizes give 25.536 lots² under either matched law, and the same total concentrated as (3,3,1,1,0,0,0,0) gives 31.584. Independence gives 6.72 and 16.8. Unconditional covariance also contains the common fundamental component, by the law of total variance. The matched laws have the same conditional means and thus also the same unconditional covariance. These are moment identities. In particular, expectations of quadratic exposure losses with fixed coefficients agree because their only inputs are the first two moments.

## Proposition for the inventory band

At opening skew j and tolerance h, signed dealer sales satisfy e in [j−h,j+h]. After all possible crossing of buy and sell demands, the best fill of residual demand Q under only that band is its projection onto this interval. If the opening inventory is within its band, unfilled lots are

`max(0, Q−(h+j), −Q−(h−j))`.

For a centered dealer this is the stop-loss function (|Q|−h)^+, where |Q| = |2K−8|. For balanced ±j opening skews, expected shortfall in lots averages the centered functions at h+j and h−j. The band arises from a position limit. The output measures genuine unexecuted demand even if the dealer price does not reflect the limit. A band at least as broad as the largest feasible imbalance yields zero under either law.

For the matched laws, the exact centered shared-minus-beta difference is piecewise linear between h=0,2,4,6,8. Its corresponding values are −.0678318, −.0569867, +.0021473, +.0887553 and 0 lots. The root in (2,4) is 176430873688/44923366159 ≈ 3.9273743. So the sign is negative for centered h below that root, positive above it until 8, and zero at or above 8. This follows by summing the five possible absolute imbalances and linearly interpolating adjacent values, not by fitting a parameter grid. At h=4 and equal opening skews ±2, averaging the exact h=2 and h=6 values gives 1508387171/94960937500 ≈ .0158843 lots. The two endpoints of that average have opposite signs. The ranking of unanimous forecast errors therefore does not determine even the sign of this fill-loss comparison.

## Conditional price score and discrete loss tail

With submitted count Kplus and opening skew j, the dealer's valuation m is the conditional mean of V under the correct law. For a price p measurable in those observables,

`E[(p−V)²] = E[(m−V)²] + E[(p−m)²]`.

Expanding the square leaves a cross term with conditional expectation zero. The first part reflects the price information available to the dealer. The second records the distortion from using a reservation price or a preset price. These terms do not rank absolute-error exceedance probabilities, fill losses or welfare. For worst 5% expected absolute error the reference uses q95 + E[(loss−q95)^+]/.05. That includes only the needed fraction of mass at the quantile. Rounded threshold probabilities and worst-tail severity can rank the laws differently.

These are applications of established dependence and risk arguments, with exact market-law comparisons and full funding. The axis of the result is the inventory band. It is a mathematical model of execution rationing and information flow. [Closest literature](financial-v3-literature.md) · [Verification and estimates](reflex-endogenous-liquidity-results.md)
