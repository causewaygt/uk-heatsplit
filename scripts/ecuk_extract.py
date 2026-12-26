"""Rebuild every ECUK-derived constant in build.py from an End Use workbook.
Proven against ECUK 2025 (calendar 2024); run it on ECUK 2026 for calendar 2025."""
import sys, openpyxl
from collections import OrderedDict

KTOE = 0.01163            # 1 ktoe = 11.63 GWh
PATH, YEAR = sys.argv[1], sys.argv[2]

wb = openpyxl.load_workbook(PATH, read_only=True, data_only=True)

# ---- Table U3: domestic, one row per year, columns "<fuel> - <end use>" ----
r3 = list(wb['Table U3'].iter_rows(values_only=True))
h3 = [' '.join(str(h).split()) if h else '' for h in r3[4]]
row = next(r for r in r3 if r and str(r[0]).strip() == YEAR)
U3 = {h: v * KTOE for h, v in zip(h3, row) if h and isinstance(v, (int, float))}

# ---- Table U5: services, one row per sub-sector per year. The sub-sector
# column carries a 'Total' row: including it doubles every figure. ----------
r5 = list(wb['Table U5'].iter_rows(values_only=True))
h5 = [' '.join(str(h).split()) if h else '' for h in r5[2]]
sub = [r for r in r5 if r and str(r[0]).strip() == YEAR
       and str(r[1]).strip().lower() != 'total']
U5 = OrderedDict()
for r in sub:
    for h, v in zip(h5, r):
        if h and h not in ('Year', 'Sub-sector') and isinstance(v, (int, float)):
            U5[h] = U5.get(h, 0.0) + v * KTOE
chk = next(r for r in r5 if r and str(r[0]).strip() == YEAR
           and str(r[1]).strip().lower() == 'total')
pub = {h: v * KTOE for h, v in zip(h5, chk) if h and isinstance(v, (int, float))}

print('%s  sub-sectors summed: %d' % (PATH.split('/')[-1], len(sub)))
worst = max(abs(U5[k] - pub.get(k, U5[k])) for k in U5)
print('cross-check against the workbook\'s own Total row: max gap %.4f TWh\n' % worst)

G = lambda d, k: d.get(k, 0.0)
out = OrderedDict([
  ('gas_dhw',      G(U3,'Natural gas - water heating')   + G(U5,'Hot water - natural gas')),
  ('elec_space',   G(U3,'Electricity - space heating')   + G(U5,'Heating - electricity')),
  ('elec_dhw',     G(U3,'Electricity - water heating')   + G(U5,'Hot water - electricity')),
  ('oil_space',    G(U3,'Oil - space heating')           + G(U5,'Heating - oil')),
  ('oil_dhw',      G(U3,'Oil - water heating')),
  ('bio_space',    G(U3,'Bioenergy & waste - space heating') + G(U5,'Heating - other')),
  ('bio_dhw',      G(U3,'Bioenergy & waste - water heating')),
  ('heat_networks',G(U3,'Heat - space heating')          + G(U5,'Heating - heat')),
  ('solid',        G(U3,'Solid fuels - total')),
  ('cooling_vent', G(U5,'Cooling and ventilation - electricity')),
])
gas_space = G(U3,'Natural gas - space heating') + G(U5,'Heating - natural gas')

# The "in code" column is READ FROM build.py, never hardcoded here. A second
# copy of these numbers in this file would go stale the moment the constants
# move, and would then quietly report a change of zero on the next re-anchor.
import os, re
_BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.py')
_src = open(_BUILD, encoding='utf-8').read()
CUR = {k: float(v) for k, v in re.findall(
    r'"(\w+)":\s*([\d.]+)', re.search(r'ANNUAL_TWH = \{(.*?)\n\}', _src, re.S).group(1))}
CUR['gas space heat'] = float(re.search(
    r'ECUK_UK_GAS_SPACE_HEAT_TWH_\d{4} = ([\d.]+)', _src).group(1))
print('%-16s %10s %10s %9s' % ('ANNUAL_TWH', 'in code', YEAR, 'change'))
for k, v in out.items():
    c = CUR[k]
    print('%-16s %10.1f %10.1f %+8.1f%%' % (k, c, round(v,1), 100*(v/c-1)))
_g = CUR['gas space heat']
print('%-16s %10.1f %10.1f %+8.1f%%' % ('gas space heat', _g, round(gas_space,1),
                                        100*(gas_space/_g-1)))
