"""Create the self-contained browser preview using the same CSVs as Power BI."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
tables = {}
for label, name in [('facts', 'fact_expense'), ('alerts', 'expected_budget_alerts')]:
    with (ROOT / 'data/processed' / (name + '.csv')).open(encoding='utf-8', newline='') as source:
        tables[label] = list(csv.DictReader(source))
template = Path(__file__).with_name('preview_template.html').read_text(encoding='utf-8')
(ROOT / 'demo/dashboard.html').write_text(template.replace('__PROJECT_DATA__', json.dumps(tables).replace('<',r'\u003c')), encoding='utf-8')
