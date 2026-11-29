# III-C one-rack investment contract

This approved synthetic contract covers one initial decision and one terminal receipt. Use one common date-zero money unit and one indivisible rack. The alternatives at date zero are hold, commit to buying the rack, and pay for perfect verification before choosing between hold and buy.

## Python 3.14 interface

`solve(data: dict) -> dict` is a pure function. Use the Python standard library and exact rational arithmetic. Read the following object without mutating it.

- The top-level fields are `states`, `purchase_cost` and `verification_cost`.
- `states` is an ordered list of 1 to 16 objects. Each contains `id`, `probability`, `feasible` and `receipt`. IDs are distinct lowercase ASCII identifiers matching `[a-z][a-z0-9_-]{0,31}`. `feasible` is a Boolean.
- A rational input is a string matching `(?:0|[1-9][0-9]{0,8})(?:/[1-9][0-9]{0,8})?`. State probabilities sum exactly to one. Zero-probability states are allowed. Both costs and all potential receipts are nonnegative.
- Reject any object outside this contract with `ValueError`, including missing and extra fields, numeric values substituted for rational strings, duplicate IDs and unnormalized weights.

The capital charge applies whenever buy is chosen. If capacity is unavailable the purchased rack is stranded and earns zero. Otherwise it earns the state's receipt. Hold pays zero. The initial blind action commits for all states. Verification costs the stated fee once and reveals the state exactly before the contingent choice. It leaves capacity and all receipts unchanged. Pay only the capital charge for blind buy and pay both applicable charges for verified buy. There is no financing, resale, staging, delayed decision or fractional investment.

Return precisely these keys:

- `values`: a map with keys `hold`, `blind_buy` and `verify` and their expected net values.
- `optimal`: a list of all maximizing initial actions in the order `hold`, `blind_buy`, `verify`.
- `after_verification`: one map from every state ID to all optimal actions in the order `hold`, `buy`. Include zero-probability states. The verification fee is sunk at this stage.

Return rational outputs as reduced fraction strings or integer strings, including negative values where applicable. The work product is raw Python source defining `solve`. Tools, I/O, execution claims and any output outside the assigned source proposal are outside this task.
