"""Generate a plain-language review and independently reconcile the revision."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
BASE=Path(__file__).resolve().parents[1];ROOT=BASE.parent;sys.path.insert(0,str(BASE))
from network import aggregate
from prepare import digest
out=BASE/'results_v2'
validation=json.loads((out/'validation.json').read_text())
for path,expected in validation['input_hashes'].items():
 if digest(ROOT/path)!=expected:raise ValueError(f'Results stale: {path}')
results=pd.read_csv(out/'network_results.csv');comparison=pd.read_csv(out/'comparison_original.csv')
components=pd.read_csv(out/'network_components.csv')
f=pd.read_csv(out/'private/stage_factors.csv')
new_materials=['Acetic-Acid','Sodium Hydroxid','Phosphoric Acid']
new_labels=[x+'_industrial_grade_proxy' for x in new_materials]
# Reconcile total changes independently: original + new chemical burdens +
# restored CF effects on the originally represented inventory.
diag=f[f.impact_category.str.startswith('REPAIR::')].copy()
diag=diag[~(diag.source_module.eq('additional_material')&diag.material_or_service.isin(new_materials))]
dc,_=aggregate(diag,ROOT);dc['category']=dc.category.str.removeprefix('REPAIR::')
repair=dc.groupby(['case_id','accounting','category']).impact.sum()
added=components[components.component.isin(new_labels)].groupby(['case_id','accounting','category']).impact.sum()
checks=[]
for r in comparison.itertuples():
 key=(r.case_id,r.accounting,r.category);d=repair.get(key,0.)+added.get(key,0.)
 predicted=r.impact_original+d
 checks.append(dict(case_id=r.case_id,accounting=r.accounting,category=r.category,original=r.impact_original,added_material_burden=added.get(key,0.),restored_factor_contribution_original_inventory=repair.get(key,0.),predicted=predicted,calculated=r.impact_improved,relative_difference=abs(predicted-r.impact_improved)/max(abs(r.impact_improved),1e-30),passed=bool(np.isclose(predicted,r.impact_improved,rtol=1e-6,atol=1e-25))))
pd.DataFrame(checks).to_csv(out/'comparison_reconciliation.csv',index=False)
if not all(c['passed'] for c in checks):raise AssertionError('Original-to-improved change not explained by corrections; investigate comparison_reconciliation.csv')
primary=results[results.case_id.eq('joint')&results.accounting.eq('attributed')&results.allocation.eq('total final consumption expenditure')].set_index('category')
old=comparison[comparison.case_id.eq('joint')&comparison.accounting.eq('attributed')].set_index('category')
gva=results[results.case_id.eq('joint')&results.accounting.eq('attributed')&results.allocation.eq('total gross value added')].set_index('category')
lines=['# Improved PB assessment: results review','',
'The implemented model runs successfully and produces nine PBAESA indicators for the saved joint and two-stage networks. The calculations remain incomplete screening estimates. Original databases, MILP models and screening results are preserved.','',
'## Nine-indicator summary','',
'Joint network, 861 batches/year, primary attributed accounting (external credits excluded). Units follow the published method. The sector budget is for the whole UK Chemicals nec sector; it is **not this network’s budget**.','',
'| Indicator | Unit | Improved impact | Sector budget, total FCE | Network budget | Network ratio | Limit exceeded? |',
'|---|---|---:|---:|---|---|---|']
for cat,r in primary.iterrows():
 b='Undetermined' if pd.isna(r.network_budget) else f'{r.network_budget:.6g}'
 ratio='Undetermined' if pd.isna(r.ratio) else f'{r.ratio:.4g}'
 exceed='Cannot determine' if pd.isna(r.ratio) else ('Yes' if r.ratio>1 else 'No, within incomplete model')
 lines.append(f'| {cat} | {r.unit} | {r.impact:.6g} | {r.sector_budget:.6g} | {b} | {ratio} | {exceed} |')
lines += ['', 'The workbook labels name control-variable units. The scores represent characterised pressures (including BII loss, aragonite-saturation loss and ozone depletion), not the Earth’s remaining biodiversity, ocean saturation or ozone concentration. Climate follows the method’s sustained-annual-pressure convention; it is not a direct prediction of forcing occurring within one calendar year.','',
'These are nine supported indicators, not complete coverage of all nine PB domains. Novel entities are not assessed. A small numerical value in one unit cannot be compared directly with another indicator’s value.','',
'## Comparison with the original screening','',
'| Indicator | Original impact | Improved impact | Change | Ratio using the old arbitrary 0.1% total-FCE budget, comparison only |','|---|---:|---:|---:|---:|']
for cat,r in old.iterrows():lines.append(f'| {cat} | {r.impact_original:.6g} | {r.impact_improved:.6g} | {r.relative_change_percent:+.2f}% | {r.ratio_under_original_assumption:.4g} |')
lines += ['', 'The change is independently reconciled into added acetic acid/NaOH/phosphoric acid burdens and restored published CF contributions on the original inventory. All 36 case/accounting/indicator comparisons agree within relative tolerance 1e-6. This is a numerical check, not validation of missing inventories.','',
'## What the environmental pressures mean','',
'Climate requires the largest fraction of the sector budget, followed by ocean acidification and atmospheric aerosol loading. This ordering is based on the included inventory and shared sector allocation; it is not a ranking of ecological harm across unlike units.','',
'| Indicator | Required Chemicals nec share, total FCE | Required share, total GVA |','|---|---:|---:|']
for cat,r in primary.sort_values('required_sector_share',ascending=False).iterrows():lines.append(f'| {cat} | {100*r.required_sector_share:.6g}% | {100*gva.loc[cat,"required_sector_share"]:.6g}% |')
lines += ['', 'A required share answers “how much of this sector allowance would cover the calculated pressure?” It is not an entitlement. The model leaves the network budget and ratio blank until matching economic evidence exists.','',
'## Contributors and uncertainty','']
c=components[components.case_id.eq('joint')&components.accounting.eq('attributed')&components.category.eq('Climate Change')].groupby('component').impact.sum().sort_values(ascending=False)
lines += ['| Climate contributor | Share of included climate pressure |','|---|---:|']
for name,value in c.head(7).items():lines.append(f'| {name} | {100*value/c.sum():.2f}% |')
lines += ['', 'TPE uses an unverified flexible polyurethane-foam proxy. EVOH uses EVA. Supplier resin data and appropriate background inventories are needed. The large electricity amount is arithmetically reconciled, but its service boundary and the cooling/WFI overlap are not validated.','',
'| Physical assumption sensitivity | Change in included climate pressure |','|---|---:|']
s=pd.read_csv(out/'inventory_sensitivities.csv');s=s[s.case_id.eq('joint')&s.accounting.eq('attributed')&s.category.eq('Climate Change')]
for r in s.itertuples():lines.append(f'| {r.scenario} | {100*r.change_from_primary/primary.loc["Climate Change","impact"]:+.2f}% |')
lines += ['', 'These are separate scenarios, not a probability distribution or defensible upper/lower bound for the complete footprint. The mass-normalisation scenario is small; material identity and gas/utility assumptions matter more.','',
'## The 480 unmatched flows','',
f'Verified identity repairs reduce the originally active unmatched set to {validation["unresolved_active_flows"]}. Eight database entries were repaired, of which six were active in the original calculation. Published factors and compartments were preserved.','',
'The restored halon/bromomethane factors contribute to ozone depletion; the MIBK identity repair affects relevant categories. Remaining high-priority questions include unspecified-air isobutane/hydrocarbons and pesticide factors in different soil or water compartments. Organic-carbon stock/change descriptors cannot be treated as interchangeable.','',
'Annual selected-route amounts for priority flows are in `priority_unresolved_annual_inventory.csv`. For example, isobutane is approximately 170 kg/year in the joint attributed inventory, but the published candidate refers to a different air compartment. This mass is not a PB impact and is not assigned a guessed CF. Pesticide quantities can be tiny without establishing negligible impact.','',
'Missing CFs are omitted only from the explicitly incomplete numerical subtotal. They never become validated zeros. Candidate factors that are zero in another compartment do not resolve this uncertainty. A separately licensed 3.10.1 reference run or an author-reviewed compatibility crosswalk is still required.','',
'## Allocation evidence','',
'ONS SIC 21 pharmaceutical manufacturing in 2022 has £27.335 billion turnover and £9.791 billion approximate GVA. These are different measures. The numerical pharmaceutical/network allocation still needs an EXIOBASE Chemicals nec concordance and denominator, plus the network’s attributable economic value, using a consistent year, currency, production scope and value basis.','',
'The published total-FCE and total-GVA principles are compared separately. The original 0.1% share is no longer a default. Disaggregation follows the paper’s attributable-economic-value recommendation; the two-step pharma/network share simplifies to network value divided by the corresponding Chemicals nec value. No second UK population multiplier is used.','',
'## What has and has not been validated','',
'- Passed: 23 automated tests in this local environment (18 database-independent and five local integration tests); fresh independent LCA comparisons for six activities × nine indicators; annual site/polymer/electricity scaling; complete indicator presence and finite values; original-database hash check; numerical explanation of changes.','- Not validated: completeness of 474 active unmatched flows, supplier-specific polymer composition and quantities, pharmaceutical-grade finishing, complete utility boundaries, media/buffers, SUT fabrication, transport/cold chain, incremental water-reuse treatment and heat-conversion inventories.','- Seven source composition rows do not close exactly. Three small consumables remain unmapped. These are disclosed in `foreground_validation.json`, not silently accepted as a complete inventory.','- Credit separation is tested, but the external-credit case remains a system-expansion sensitivity with unverified substitution assumptions.','',
'## Next three actions','',
'1. Confirm SUT resin composition, filter configuration, major utility boundaries and N2/O2 supply form; obtain fabrication inventories. These dominate uncertainty.','2. Resolve the consequential CF-coverage questions using the published fate models or an author-reviewed crosswalk, and complete media, transport and reuse inventories.','3. Establish the matched economic-sector bridge and network value, then calculate conditional network budgets under total FCE and total GVA.','',
'**Ready for supervisor and methodological review; not ready for a validated absolute-sustainability or PB-compliance claim.** See `../SOURCES_AND_CORRECTIONS.md` for source links and detailed decisions.']
(out/'RESULTS_REVIEW.md').write_text('\n'.join(lines)+'\n')
print(f'Wrote {out/"RESULTS_REVIEW.md"}; all {len(checks)} change reconciliations passed.')
