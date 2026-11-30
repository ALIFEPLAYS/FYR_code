# Progress and validation

The default branch uses the eight-folder project layout. The migration preserves the default branch's existing formulations, input values and saved results. The PB corrections remain in their separate pull request.

The existing workbook verifier passed after the move. It checked 15 sheets, 25 sweep points and 10,392 saved CSV decisions. All 62 Python files in the eight folders parsed, and the compatibility links resolved. This check did not rerun the optimisation sweeps, SuperPro extraction or Brightway LCA.
