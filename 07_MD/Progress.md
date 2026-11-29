# Progress and validation

The public collaboration checkout now uses the eight-folder layout. Its model cases, assumptions, data files and saved results retain their original versions. The source tree is based on the PB corrections branch and uses its existing published inputs.

The existing GAMS/CPLEX verifier passed eight post-move solves. It checked BAU, cost-only, and the first stage of peak transgression with Status Quo and GVA budgets for both the original and corrected reference scenarios. All 67 active Python files parsed, and compatibility links resolved. The solver check used locally supplied copies of the licensed master factor workbooks.

Fresh SuperPro extraction, Brightway LCA/LCIA regeneration and full PB sweeps were outside this layout check. See the [PB corrections guide](../05_Joint_MILP/with_PB/PB%20Analysis/v3_corrections/README.md) for the inventory and scenario limitations.
