"""Writes powerbi/model_script.tmdl: paste it into Power BI Desktop's TMDL view and click Apply.
It creates every table (Power Query from data/processed), relationships, the date table and the DAX measures.

Usage:  python powerbi/build_tmdl.py  [data folder]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_model as bm  # same definitions as model.bim

TMDL_TYPE = {"str": "string", "int": "int64", "dec": "double", "date": "dateTime"}


def q(name: str) -> str:
    return f"'{name}'" if any(ch in name for ch in " %-.") else name


def m_block(lines, indent):
    return "\n".join(indent + ln for ln in lines)


out = ["createOrReplace", ""]
out.append(f"\texpression DataFolder = \"{bm.DATA}\" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]")
out.append("")
for name, (file, cols) in bm.TABLES.items():
    out.append(f"\ttable {q(name)}")
    out.append("")
    for c, t in cols:
        out.append(f"\t\tcolumn {q(c)}")
        out.append(f"\t\t\tdataType: {TMDL_TYPE[t]}")
        if t == "date":
            out.append("\t\t\tformatString: yyyy-mm-dd")
        out.append(f"\t\t\tsummarizeBy: {'sum' if t == 'dec' or c == 'quantity' else 'none'}")
        out.append(f"\t\t\tsourceColumn: {c}")
        if name == "orders" and c == "city_state":
            out.append("\t\t\tdataCategory: City")
        out.append("")
    if name == "Sales":
        out += ["\t\tcolumn 'Customer ID' = RELATED ( orders[customer_id] )", "\t\t\tdataType: string",
                "\t\t\tsummarizeBy: none", "",
                "\t\tcolumn 'Discount Band' = SWITCH ( TRUE (), Sales[discount] = 0, \"1. None\", Sales[discount] <= 0.2, \"2. 1-20%\", Sales[discount] <= 0.4, \"3. 21-40%\", \"4. Over 40%\" )",
                "\t\t\tdataType: string", "\t\t\tsummarizeBy: none", ""]
    out.append(f"\t\tpartition {q(name)} = m")
    out.append("\t\t\tmode: import")
    out.append("\t\t\tsource =")
    out.append(m_block(bm.csv_m(file, cols), "\t\t\t\t\t"))
    out.append("")

# date table
dt = [t for t in bm.tables if t["name"] == "DimDate"][0]
out += ["\ttable DimDate", "\t\tdataCategory: Time", ""]
for c in dt["columns"]:
    out.append(f"\t\tcolumn {q(c['name'])}")
    out.append(f"\t\t\tdataType: {c['dataType']}")
    if c.get("isKey"):
        out.append("\t\t\tisKey")
        out.append("\t\t\tformatString: yyyy-mm-dd")
    if c.get("isHidden"):
        out.append("\t\t\tisHidden")
    out.append("\t\t\tsummarizeBy: none")
    out.append(f"\t\t\tsourceColumn: {c['sourceColumn']}")
    if c.get("sortByColumn"):
        out.append(f"\t\t\tsortByColumn: {q(c['sortByColumn'])}")
    out.append("")
out += ["\t\tpartition DimDate = m", "\t\t\tmode: import", "\t\t\tsource =",
        m_block(dt["partitions"][0]["source"]["expression"], "\t\t\t\t\t"), ""]

out += ["\ttable _Measures", ""]
for n, e, f in bm.MEASURES:
    out += [f"\t\tmeasure {q(n)} = {e}", f"\t\t\tformatString: {f}", ""]
out += ["\t\tcolumn Value", "\t\t\tdataType: int64", "\t\t\tisHidden", "\t\t\tsummarizeBy: none",
        "\t\t\tsourceColumn: Value", "",
        "\t\tpartition _Measures = m", "\t\t\tmode: import", "\t\t\tsource =",
        "\t\t\t\t\tlet", "\t\t\t\t\t    Source = #table(type table [Value = Int64.Type], {})",
        "\t\t\t\t\tin", "\t\t\t\t\t    Source", ""]

for r in bm.model["model"]["relationships"]:
    out += [f"\trelationship {r['name']}", f"\t\tfromColumn: {q(r['fromTable'])}.{q(r['fromColumn'])}",
            f"\t\ttoColumn: {q(r['toTable'])}.{q(r['toColumn'])}", ""]

script = "\n".join(out) + "\n"
if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "model_script.tmdl"
    target.write_text(script, encoding="utf-8")
    print(f"wrote {target} ({len(script):,} chars)")
