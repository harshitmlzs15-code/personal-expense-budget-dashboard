"""Build a portable Power BI Project with embedded sample tables from the processed CSVs."""
import base64
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi"
REPORT = OUT / "Expense.Report"
MODEL = OUT / "Expense.SemanticModel"
BASE = "https://developer.microsoft.com/json-schemas/fabric/item/"
MONEY = "₹#,0.00;(₹#,0.00);₹0.00"


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_table(name, filename, fields, measures=()):
    with (ROOT / "data/processed" / filename).open(encoding="utf-8", newline="") as f:
        rows = [[r[key] for _, key, _ in fields] for r in csv.DictReader(f)]
    names = [label for label, _, _ in fields]
    data = base64.b64encode(json.dumps(rows, ensure_ascii=False).encode()).decode()
    types = {"string": "type text", "decimal": "Currency.Type", "int64": "Int64.Type"}
    pairs = ", ".join('{"%s", %s}' % (label, types[kind]) for label, _, kind in fields)
    expr = [f'let Raw = Json.Document(Binary.FromText("{data}", BinaryEncoding.Base64)),',
            'Rows = Table.FromRows(Raw, {' + ', '.join(json.dumps(label) for label in names) + '}),',
            'Typed = Table.TransformColumnTypes(Rows, {' + pairs + '}, "en-US") in Typed']
    cols = [dict(name=label, sourceColumn=label, dataType=kind, summarizeBy="none")
            for label, _, kind in fields]
    return dict(name=name, columns=cols, partitions=[dict(name=name, mode="import",
                source=dict(type="m", expression=expr))], measures=[
                    dict(name=m, expression=d, formatString=fmt) for m, d, fmt in measures])


def projection(table, name, measure=False, active=None):
    kind = "Measure" if measure else "Column"
    item = dict(field={kind: dict(Expression=dict(SourceRef=dict(Entity=table)), Property=name)},
                queryRef=f"{table}.{name}", nativeQueryRef=name)
    if active is not None:
        item["active"] = active
    return item


def main():
    spend = load_table("Spend", "fact_expense.csv", [
        ("ID","txn_id","string"), ("Date","txn_date","string"), ("Category","category_name","string"),
        ("Type","txn_type","string"), ("Description","description","string"), ("Payment","payment_mode","string"),
        ("Signed INR","signed_amount","decimal"), ("Amount INR","amount","decimal")], [
            ("Net spend","SUM(Spend[Signed INR])",MONEY), ("Transactions","COUNTROWS(Spend)","#,0"),
            ("Refunds",'CALCULATE(SUM(Spend[Amount INR]), Spend[Type]="REFUND")',MONEY)])
    for label,expr in [("Month","LEFT(Spend[Date],7)"),("Year","LEFT(Spend[Date],4)")]:
        spend["columns"].append(dict(name=label,type="calculated",expression=expr,dataType="string",summarizeBy="none"))
    alerts = load_table("Expected alerts","expected_budget_alerts.csv",[
        ("Month starting","month_start","string"),("Scope","scope","string"),("Category","category_name","string"),
        ("Budget INR","budget_amount","decimal"),("Actual INR","actual_spend","decimal"),
        ("Over budget INR","overspend_amount","decimal"),("Status","status","string")])
    save(MODEL/"model.bim",dict(name="Expense",compatibilityLevel=1600,model=dict(culture="en-US",
         defaultPowerBIDataSourceVersion="powerBI_V3", sourceQueryCulture="en-US",tables=[spend,alerts])))
    save(MODEL/"definition.pbism",dict(version="1.0",settings={}))
    save(OUT/"Expense.pbip",dict(version="1.0",artifacts=[dict(report=dict(path="Expense.Report"))],settings=dict(enableAutoRecovery=True)))
    save(REPORT/"definition.pbir",dict(version="4.0",datasetReference=dict(byPath=dict(path="../Expense.SemanticModel"))))
    definition = REPORT/"definition"
    def item(path, schema, **props):
        save(definition/path,{"$schema":BASE+"report/definition/"+schema+"/schema.json",**props})
    item(Path("version.json"),"versionMetadata/1.0.0",version="2.0.0")
    item(Path("report.json"),"report/2.1.0",themeCollection={"baseTheme":{
        "name":"CY24SU06","reportVersionAtImport":"5.55","type":"SharedResources"}})
    pages=["spend","budgets","transactions"]
    item(Path("pages/pages.json"),"pagesMetadata/1.0.0",pageOrder=pages,activePageName=pages[0])
    for page,title in zip(pages,["Monthly spending","Expected budget alerts","Transaction detail"]):
        item(Path("pages")/page/"page.json","page/2.0.0",name=page,displayName=title,
             displayOption="FitToPage",width=1280,height=720)
    def visual(page,name,kind,box,roles,title,drill=False):
        x,y,w,h=box
        literal=lambda v: {"expr":{"Literal":{"Value":v}}}
        config=dict(visualType=kind,query=dict(queryState={role:dict(projections=fields) for role,fields in roles.items()}),
                    visualContainerObjects=dict(title=[dict(properties=dict(show=literal("true"),text=literal("'"+title+"'")))]))
        if drill:
            config["drillFilterOtherVisuals"]=True
        item(Path("pages")/page/"visuals"/name/"visual.json","visualContainer/2.1.0",name=name,
             position=dict(x=x,y=y,z=y+x,width=w,height=h,tabOrder=y+x),visual=config)
    def field(name,**kw):
        return projection("Spend",name,**kw)
    for i,metric in enumerate(["Net spend","Refunds","Transactions"]):
        visual("spend","metric"+str(i),"card",(18+i*255,15,245,115),{"Values":[field(metric,measure=True)]},metric)
    for i,name in enumerate(["Month","Category"]):
        visual("spend","filter"+name,"slicer",(795+i*235,15,225,220),{"Values":[field(name)]},name)
    visual("spend","trend","lineChart",(18,245,690,445),
        {"Category":[field("Month",active=True),field("Date",active=False)],"Y":[field("Net spend",measure=True)]},
        "Net spend by month and day",True)
    visual("spend","mix","pieChart",(725,245,535,445),{"Category":[field("Category")],"Y":[field("Net spend",measure=True)]},"Net spend by category")
    for page,table,filters,columns in [
        ("budgets","Expected alerts",["Month starting","Status"],[c["name"] for c in alerts["columns"]]),
        ("transactions","Spend",["Month","Category"],["ID","Date","Category","Description","Type","Payment","Signed INR"])]:
        for i,name in enumerate(filters):
            visual(page,"filter"+str(i),"slicer",(20+350*i,15,330,185),{"Values":[projection(table,name)]},name)
        visual(page,"details","tableEx",(20,215,1240,480),{"Values":[projection(table,n) for n in columns]},
               "Expected monthly exceptions" if page=="budgets" else "Cleaned transactions")


if __name__ == "__main__":
    main()
