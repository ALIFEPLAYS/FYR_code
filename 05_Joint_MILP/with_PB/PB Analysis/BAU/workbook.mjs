import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';

const require = createRequire(import.meta.url);
const modules = path.join(os.homedir(), '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules');
const lib = require.resolve('@oai/artifact-tool', {paths: [modules]});
const {Workbook, SpreadsheetFile, FileBlob} = await import(pathToFileURL(lib));
const [input, output, existing] = process.argv.slice(2);
const data = JSON.parse(await fs.readFile(input, 'utf8'));
const {records, methods, world, anchor} = data;
const names = Object.keys(world);
const bau = records.find(r => r.id === 'R1');
const cost = records.find(r => r.id === 'R2');
const titles = ['BAU', 'Cost minimisation', 'SOS constrained', 'SOS cap sweep', ...names,
                'Minimum transgression', 'Peak SOS utilisation'];
const reductionTitle = 'PB reduction to zero';
const wb = existing ? await SpreadsheetFile.importXlsx(await FileBlob.load(existing)) : Workbook.create();
if (existing && wb.worksheets.items.some(s=>s.name===reductionTitle)) wb.worksheets.getItem(reductionTitle).delete();
const pages = existing ? [] : titles;
const sheets = new Map(pages.map(name => [name, wb.worksheets.add(name)]));
const pct = '0.00%;[Red](0.00%);0.00%';
const money = '"£"#,##0.00;[Red]("£"#,##0.00);"-"';
const sci = '0.000000E+00';
const fmt = (value, format) => ({value, format});
const formula = (formula, format) => ({formula, format});
const col = index => (index>=26 ? col(Math.floor(index/26)-1) : '') + String.fromCharCode(65 + index%26);
const allocationColumn = {'GVA':'D', 'GVA/SQ':'H', 'SQ':'F'};
const usageColumn = {'GVA':'D', 'GVA/SQ':'E', 'SQ':'F'};
const calRow = name => 12 + names.indexOf(name);
const allocation = (method, name) => "'BAU'!$" + allocationColumn[method] + '$' + calRow(name);
const ratio = (cell, method, name) => formula('=' + cell + '/' + allocation(method, name), pct);

class Page {
  constructor(name, widths) {
    this.sheet = sheets.get(name);
    this.widths = widths;
    this.rows = [];
    this.styles = [];
    this.add([name], 'title');
  }
  add(values = [], style = null) {
    this.rows.push(values);
    if (style) this.styles.push([this.rows.length, style]);
    return this.rows.length;
  }
  finish() {
    const s = this.sheet;
    const width = this.widths.length;
    const n = this.rows.length;
    const cells = this.rows.map(row => Array.from({length:width}, (_, i) => {
      const entry = row[i];
      return typeof entry === 'object' && entry !== null ? entry.value ?? null : entry ?? null;
    }));
    s.getRangeByIndexes(0,0,n,width).values = cells;
    for (let r = 0; r < n; r++) {
      const row = this.rows[r];
      for (let c = 0; c < row.length; c++) {
        if (!row[c]?.formula) continue;
        const start = c;
        const formulas = [row[c].formula];
        while (row[c+1]?.formula) formulas.push(row[++c].formula);
        s.getRangeByIndexes(r,start,1,formulas.length).formulas = [formulas];
      }
      for (let c = 0; c < row.length; c++) {
        if (!row[c]?.format) continue;
        const start = c, nf = row[c].format;
        while (row[c+1]?.format === nf) c++;
        s.getRangeByIndexes(r,start,1,c-start+1).setNumberFormat(nf);
      }
    }
    s.showGridLines = false;
    s.freezePanes.freezeRows(1);
    s.tabColor = names.includes(s.name) ? '#299681' : '#234561';
    for (let c=0; c<width; c++) s.getRangeByIndexes(0,c,n,1).format.columnWidth = this.widths[c];
    for (const [row, kind] of this.styles) {
      const range = s.getRangeByIndexes(row-1,0,1,width);
      const title = kind === 'title', section = kind === 'section';
      range.format.fill = title ? '#193C50' : section ? '#177564' : '#E2EFEB';
      range.format.font.bold = true;
      range.format.font.color = title || section ? '#FFFFFF' : '#163E42';
      range.format.rowHeight = title ? 29 : 23;
      if (title) range.format.font.size = 16;
      if (kind === 'wideHeader') { range.format.wrapText = true; range.format.rowHeight = 47; }
    }
  }
}

function calibration(p) {
  p.add(['Demand', '800 kg per zone per year across five zones. Every solve fixes shortage to zero. Batch sizes permit delivery above demand.']);
  p.add(['BAU choices', 'Landfill by diesel articulated HGV, '+(data.bau_wind?'100% wind electricity':'grid electricity')+', gas-supply AD and direct water discharge. Sites, line assignments and batch counts are free.']);
  p.add(['LCIA inputs', '4_Joint_MILP/without_LCA/testjoint_PB.py with SuperPro inventory and 2a_PB-LCIA/PB_LCIA_perkg.xlsx.']);
  p.add(['Coverage', 'Shared reporter excludes transport and SUT fabrication. External-steam digestion uses the biomethane/digestate proxy.']);
  p.add(['GVA allocation', '2a_PB-LCIA/FYR_Economic_Allocation.xlsx, PB budgets, high Total GVA. Allocations use the impact units in column B.']);
  p.add(['SQ allocation', (data.bau_wind?'Wind BAU':'BAU')+' impact divided by the global utilisation supplied in PB_test_instructions.txt. Zero impact gives zero utilisation.']);
  p.add(['GVA/SQ allocation', 'Every GVA allocation is multiplied by the common anchor factor in C9. Allocation denominators stay fixed across solves.']);
  const ar = calRow(anchor);
  p.add(['GVA anchor and scale', anchor, formula('=G'+ar+'/E'+ar, '0.00000000')]);
  p.add(['Fixed annual allocations'], 'section');
  p.add(['Indicator','Impact unit','BAU impact','GVA allocation','Global use (SQ)','SQ allocation','BAU GVA use','GVA/SQ allocation'],'header');
  for (const name of names) {
    const r = calRow(name);
    p.add([name,bau.units[name],fmt(bau.impact[name],sci),fmt(bau.gva[name],sci),fmt(world[name],pct),
      formula('=C'+r+'/E'+r,sci),formula('=C'+r+'/D'+r,pct),formula('=D'+r+'*$C$9',sci)]);
  }
  p.add();
  p.add(['Other inventory gaps','The shared inventory flags brine makeup, compressed air, PP/PS labware and effluent nutrient, COD and BOD loads as unresolved.']);
  p.add(['Numerical checks','Shared GAMS/CPLEX relative MIP gap 1E-9, decision and feasibility tolerance 1E-5, and usage cap tolerance 1E-7 in ratio units.']);
  p.add();
}

function caseBlock(p, r) {
  p.add([r.method ?? r.kind, r.id, r.status], 'section');
  p.add(['Run ID','Method','Cap','Solver status','Annual cost (GBP 2026)','Delivered (kg/year)','Relative MIP gap'], 'header');
  p.add([r.id,r.method,r.cap == null ? null : fmt(r.cap,pct),r.status,
    r.cost == null ? null : fmt(r.cost,money),r.sales && Object.values(r.sales).reduce((a,b)=>a+b,0),
    r.gap == null ? null : fmt(r.gap,'0.00E+00')]);
  if (r.audit || r.reason) p.add(['Solver check', r.audit || r.reason]);
  if (r.reference_cost != null) p.add(['Historical cost (GBP/year)',fmt(r.reference_cost,money),
    'Current less historical',fmt(r.cost-r.reference_cost,money)]);
  const t = r.kind === 'transgression', peak = r.kind === 'peak';
  p.add(['Indicator','Impact unit','Annual impact',...methods, t?'Excess (pp)':peak?'Selector':null,
    peak?'Lower bound':null,peak?'Upper bound':null], 'header');
  const first = p.rows.length+1;
  for (const name of names) {
    const row = p.rows.length+1, u = usageColumn[r.method]+row;
    const values = [name,bau.units[name]];
    if (r.impact) {
      const impact = r.id === 'R1' ? formula('=C'+calRow(name),sci) : fmt(r.impact[name],sci);
      values.push(impact,...methods.map(m=>ratio('C'+row,m,name)));
      if (t) values.push(formula('=100*MAX(0,'+u+'-1)','0.000000'));
      if (peak) values.push(Number(name===r.selected),...r.bounds[name].map(v=>fmt(v,pct)));
    }
    p.add(values);
  }
  const last = p.rows.length;
  if ((t || peak) && r.impact) {
    const uc = usageColumn[r.method], nf = t?'0.000000':pct;
    p.add([t?'Transgression (pp)':'Peak utilisation', 'Solver objective',fmt(r.obj,nf),'Excel calculation',
      formula(t?'=SUM(G'+first+':G'+last+')':'=MAX('+uc+first+':'+uc+last+')',nf),
      'Excel less solver',formula('=E'+(last+1)+'-C'+(last+1),nf)],'header');
    if (peak) p.add(['Selected boundary',r.selected,'All peak ties',r.ties.join(', '),'Active selectors',
      formula('=SUM(G'+first+':G'+last+')','0')]);
  }
  p.add();
}

function decisions(p, rs) {
  if (!rs.some(r=>r.decisions?.length)) return;
  p.add(['Indexed decisions'], 'section');
  p.add(['Run ID','Decision','Indices','Value','Unit'], 'header');
  for (const r of rs) for (const d of r.decisions ?? []) p.add([r.id,...d]);
}

function targetSheet(name) {
  const p = new Page(name,[31,19,18,18,28,23,...names.map(()=>21),...names.map(()=>22)]);
  p.add(['Annual cost minimisation for one target boundary. Each method starts at its own BAU utilisation.']);
  p.add(['All nine usage columns use the enforced method. Raw annual impacts and their units appear to the right.']);
  p.add(['A proven infeasible cap also excludes every tighter cap in the same series.']);
  const changes = [];
  for (const method of methods) {
    p.add([method, 'Target', name], 'section');
    p.add(['Run ID','Method','BAU starting use','Imposed cap','Solver status','Annual cost (GBP 2026)',...names,
      ...names.map(n=>n+' ('+bau.units[n]+')')], 'wideHeader');
    const group = records.filter(r=>r.kind==='single' && r.target===name && r.method===method);
    const start = () => ratio("'BAU'!$C$"+calRow(name),method,name);
    if (!group.length) p.add([null,method,start(),null,'Already below 100%']);
    let prev;
    for (const r of group) {
      const n = p.rows.length+1;
      p.add([r.id,method,start(),fmt(r.cap,pct),r.status,...(r.impact ? [
        fmt(r.cost,money),...names.map((key,i)=>ratio(col(15+i)+n,method,key)),...names.map(key=>fmt(r.impact[key],sci))] : [])]);
      if (r.reason) p.add(['Solver check',r.reason]);
      if (!r.decisions) continue;
      const indexed = new Map(r.decisions.map(d=>[JSON.stringify(d.slice(0,2)),d]));
      if (prev) {
        for (const [key,[decision,idx,value,unit]] of indexed) {
          const old = prev.values.get(key);
          if (!old) throw Error('Missing reference decision '+key);
          if (Math.abs(value-old[2])>1e-5) changes.push([r.id,prev.id,method,decision,idx,old[2],value,unit]);
        }
      }
      prev = {id:r.id, values:indexed};
    }
    p.add();
  }
  p.add(['Decision changes between successive feasible solves'], 'section');
  p.add(['The first feasible solve per method establishes the reference. Integer decisions are rounded by the solver reader. Continuous tolerance is 0.00001.']);
  p.add(['Run ID','Previous run ID','Method','Decision','Indices','Previous value','New value','Unit'], 'header');
  changes.forEach(row=>p.add(row));
  p.finish();
}

const sharedWidths = [36,32,27,30,23,24,22,23,23];
for (const title of pages) {
  if (names.includes(title)) {targetSheet(title); continue;}
  const p = new Page(title,sharedWidths);
  let rs;
  if (title==='BAU') {
    calibration(p);
    rs = [bau];
  } else if (title==='Cost minimisation') {
    p.add(['Free choices with full demand at each zone. Annual cost is the shared supply and industrial symbiosis total in 2026 GBP.']);
    rs = [cost];
  } else if (title==='SOS constrained') {
    p.add(['All nine usages must be at or below 100% under the enforced method. The other two usage columns provide comparisons.']);
    rs = records.filter(r=>r.kind===title);
  } else if (title==='SOS cap sweep') {
    p.add(['Each series reuses its 100% result. Decisions for every feasible cap appear in '+(data.bau_wind?'PBanalysis_BAUchoosewind_decisions.csv':'SOS_cap_sweep_decisions.csv')+'.']);
    p.add(['Method','Reference run','Exact maximum use','Limiting boundary','Additional caps'], 'header');
    for (const m of methods) {
      const [lim, end] = data.endpoints[m];
      p.add([m,cost.id,fmt(end,pct),lim,end>1?'Through exact endpoint':'Skipped (at or below 100%)']);
    }
    p.add();
    rs = methods.flatMap(m=>records.filter(r=>r.method===m && ['SOS constrained','SOS cap sweep'].includes(r.kind)));
  } else {
    const peak = title==='Peak SOS utilisation';
    p.add([peak?'Minimise the highest actual usage. One selector identifies a boundary attaining the maximum.':'Minimise the sum of positive excesses above 100% in percentage points. Each boundary has equal weight.']);
    p.add(['Full demand is enforced. Annual cost is reported for the returned solution. There is no cost tie-break.']);
    if (peak) {
      if (data.bau_wind) p.add(['The GVA and GVA/SQ peak models use a common numerical scale. Results and bounds below are in the selected method’s utilisation units.']);
      p.add(['Usage bounds are signed coefficient intervals from the original variable bounds and fixed allocations.']);
      p.add(['Site water-flow maxima follow the water balances, per-batch water quantities and line batch capacities.']);
      p.add(['Ties use an absolute tolerance of 0.0000001 in ratio units.']);
    }
    rs = records.filter(r=>r.kind===(peak?'peak':'transgression'));
  }
  rs.forEach(r=>caseBlock(p,r));
  if (title!=='SOS cap sweep') decisions(p,rs);
  p.finish();
}
if (data.reductions) {
  sheets.set(reductionTitle,wb.worksheets.add(reductionTitle));
  const p = new Page(reductionTitle,[35,36,18,18,19,18,27,24,22,22,22,...names.map(()=>21),20,...names.map(()=>21)]);
  const precisePct = '0.0000%;[Red](0.0000%);0.0000%';
  p.add(['Each cap equals the starting BAU utilisation multiplied by the fraction remaining. Every feasible run meets annual demand in all five zones.']);
  p.add(['For a single boundary the allocation cancels, giving one physical limit per step. The same CPLEX solve is shown in the units of each allocation method.']);
  p.add(['Raw impacts and limits use the target unit shown in each section. After a proven infeasible step, all tighter limits are inferred infeasible.']);
  const changes = [];
  for (const target of names) {
    const group = data.reductions.filter(r=>r.target===target);
    p.add([target,bau.units[target]],'section');
    p.add(['Run ID','Target','Method','BAU fraction remaining','BAU starting usage','Imposed SOS cap','Solver status','Annual cost (GBP 2026)','Raw target impact','Raw impact limit','Achieved target usage',...names,'Delivered (kg/year)',...names.map(n=>n+' ('+bau.units[n]+')')],'wideHeader');
    for (const method of methods) {
      for (const r of group) {
        const row = p.rows.length+1;
        const base = "'BAU'!$C$"+calRow(target);
        p.add([r.id,target,method,fmt(r.fraction,pct),formula('='+base+'/'+allocation(method,target),precisePct),formula('=D'+row+'*E'+row,precisePct),r.status,
          r.impact?fmt(r.cost,money):null,r.impact?fmt(r.impact[target],sci):null,formula('='+base+'*D'+row,sci),
          r.impact?formula('=I'+row+'/'+allocation(method,target),precisePct):null,...names.map((n,i)=>r.impact?formula('='+col(21+i)+row+'/'+allocation(method,n),precisePct):null),
          r.sales?Object.values(r.sales).reduce((a,b)=>a+b,0):null,...names.map(n=>r.impact?fmt(r.impact[n],sci):null)]);
      }
    }
    let prior;
    for (const r of group.filter(r=>r.decisions)) {
      const indexed = new Map(r.decisions.map(d=>[JSON.stringify(d.slice(0,2)),d]));
      if (prior) for (const [key,[variable,indices,value,unit]] of indexed) {
        const old = prior.indexed.get(key)[2];
        if (Math.abs(value-old)>1e-5) changes.push([r.id,prior.id,target,variable,indices,old,value,unit]);
      }
      prior={id:r.id,indexed};
    }
  }
  p.add(['Changed decisions between successive feasible caps'], 'section');
  p.add(['Run ID','Previous run','Target','Decision','Indices','Previous value','New value','Unit'], 'header');
  changes.forEach(row=>p.add(row));
  p.finish();
}
const result = await SpreadsheetFile.exportXlsx(wb);
await result.save(output);
if (process.env.PB_PREVIEW) {
  const preview = await wb.render({sheetName:existing?reductionTitle:'BAU',range:existing?'C6:K17':'A9:H20',scale:1,format:'png'});
  await fs.writeFile(process.env.PB_PREVIEW,new Uint8Array(await preview.arrayBuffer()));
}

