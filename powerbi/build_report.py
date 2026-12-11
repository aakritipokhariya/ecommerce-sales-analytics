"""Writes the 3 report pages (PBIR format) into powerbi/SalesDashboard.Report/definition/pages/.

Pages: Sales Overview, Customers & Regions, Products & Discounts.
Every page has the same slicers (city, category, year, month, customer), synced across pages.

Usage:  python powerbi/build_report.py  [output folder for 'pages']
"""
import json
import sys
from pathlib import Path

VIS_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
PAGES_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def measure(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def column(table, name):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def proj(field):
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    return {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}


def visual(name, vtype, x, y, w, h, roles, title=None, sort=None, objects=None, extra=None, z=0):
    v = {"visualType": vtype,
         "query": {"queryState": {role: {"projections": [proj(f) for f in fields]} for role, fields in roles.items()}},
         "drillFilterOtherVisuals": True}
    if sort:
        field, direction = sort
        v["query"]["sortDefinition"] = {"sort": [{"field": field, "direction": direction}], "isDefaultSort": True}
    if objects:
        v["objects"] = objects
    if title:
        v["visualContainerObjects"] = {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{title}'")}}]}
    if extra:
        v.update(extra)
    return {"$schema": VIS_SCHEMA, "name": name,
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": v}


SLICERS = [  # (key, table, column, title, mode)
    ("city", "orders", "city_state", "City", "Dropdown"),
    ("category", "products", "category", "Category", "Dropdown"),
    ("year", "DimDate", "Year", "Year", "Dropdown"),
    ("month", "DimDate", "Month", "Month", "Dropdown"),
    ("customer", "customers", "customer_name", "Customer", "Dropdown"),
]


def slicers(prefix):
    out, w, gap = [], 370, 12
    for i, (key, table, col, title, mode) in enumerate(SLICERS):
        out.append(visual(
            f"{prefix}slicer{key}", "slicer", 10 + i * (w + gap), 10, w, 90,
            {"Values": [column(table, col)]}, title=title, z=100 + i,
            objects={"data": [{"properties": {"mode": lit(f"'{mode}'")}}]},
            extra={"syncGroup": {"groupName": f"sync_{key}", "fieldChanges": True, "filterChanges": True}}))
    return out


def kpi_cards(prefix, y=112, h=130):
    names = ["Revenue", "Profit", "Profit Margin %", "Orders", "Customers", "Avg Order Value", "Return Rate %"]
    gap = 12
    w = (1900 - gap * (len(names) - 1)) // len(names)
    return [visual(f"{prefix}card{i}", "card", 10 + i * (w + gap), y, w, h, {"Values": [measure(n)]}, z=200 + i)
            for i, n in enumerate(names)]


def page_overview():
    p = "ov"
    vis = slicers(p) + kpi_cards(p)
    vis += [
        visual(f"{p}monthly", "lineChart", 10, 254, 1130, 410,
               {"Category": [column("DimDate", "Year-Month")], "Y": [measure("Revenue"), measure("Profit")]},
               title="Monthly revenue and profit", sort=(column("DimDate", "Year-Month"), "Ascending"), z=1),
        visual(f"{p}category", "clusteredBarChart", 1152, 254, 758, 410,
               {"Category": [column("products", "category")], "Y": [measure("Revenue")],
                "Tooltips": [measure("Profit Margin %")]},
               title="Revenue by category", sort=(measure("Revenue"), "Descending"), z=2),
        visual(f"{p}cities", "clusteredBarChart", 10, 676, 940, 394,
               {"Category": [column("orders", "city_state")], "Y": [measure("Revenue")],
                "Tooltips": [measure("Profit")]},
               title="Revenue by city", sort=(measure("Revenue"), "Descending"), z=3),
        visual(f"{p}regionreturns", "clusteredBarChart", 962, 676, 948, 394,
               {"Category": [column("orders", "region")], "Y": [measure("Return Rate %")]},
               title="Return rate by region", sort=(measure("Return Rate %"), "Descending"), z=4),
    ]
    return "Sales Overview", vis


def page_customers():
    p = "cu"
    vis = slicers(p) + kpi_cards(p)
    vis += [
        visual(f"{p}table", "tableEx", 10, 254, 940, 816,
               {"Values": [column("customers", "customer_name"), column("customers", "segment"),
                           measure("Orders"), measure("Revenue"), measure("Profit")]},
               title="Customers by revenue", sort=(measure("Revenue"), "Descending"), z=1),
        visual(f"{p}segment", "clusteredColumnChart", 962, 254, 948, 260,
               {"Category": [column("customers", "segment")], "Y": [measure("Revenue")],
                "Tooltips": [measure("Customers")]},
               title="Revenue by segment", sort=(measure("Revenue"), "Descending"), z=2),
        visual(f"{p}regions", "clusteredBarChart", 962, 526, 948, 260,
               {"Category": [column("regional_managers", "regional_manager")], "Y": [measure("Revenue")],
                "Tooltips": [measure("Return Rate %")]},
               title="Revenue by regional manager", sort=(measure("Revenue"), "Descending"), z=3),
        visual(f"{p}custyear", "lineChart", 962, 798, 948, 272,
               {"Category": [column("DimDate", "Year")], "Y": [measure("Customers")]},
               title="Active customers by year", sort=(column("DimDate", "Year"), "Ascending"), z=4),
    ]
    return "Customers & Regions", vis


def page_products():
    p = "pr"
    vis = slicers(p) + kpi_cards(p)
    vis += [
        visual(f"{p}matrix", "pivotTable", 10, 254, 940, 816,
               {"Rows": [column("products", "category"), column("products", "sub_category")],
                "Values": [measure("Revenue"), measure("Profit"), measure("Profit Margin %"),
                           measure("Avg Discount %")]},
               title="Category and sub-category profitability", z=1),
        visual(f"{p}discount", "clusteredColumnChart", 962, 254, 948, 260,
               {"Category": [column("Sales", "Discount Band")], "Y": [measure("Profit Margin %")]},
               title="Profit margin by discount level", sort=(column("Sales", "Discount Band"), "Ascending"), z=2),
        visual(f"{p}worstcities", "clusteredBarChart", 962, 526, 948, 260,
               {"Category": [column("orders", "city_state")], "Y": [measure("Profit")]},
               title="Profit by city (least profitable first)", sort=(measure("Profit"), "Ascending"), z=3),
        visual(f"{p}scatter", "scatterChart", 962, 798, 948, 272,
               {"Category": [column("products", "sub_category")], "X": [measure("Avg Discount %")],
                "Y": [measure("Profit Margin %")]},
               title="Discount vs margin by sub-category", z=4),
    ]
    return "Products & Discounts", vis


# the first page keeps the folder name Power BI created; the first visual reuses its template's name
PAGE_IDS = ["99e122545aea052abc62", "a1c0ffee0000000000b2", "a1c0ffee0000000000c3"]


def build(pages_dir: Path) -> list[Path]:
    written = []
    pages = [page_overview(), page_customers(), page_products()]
    for pid, (display, visuals) in zip(PAGE_IDS, pages):
        pdir = pages_dir / pid
        (pdir / "visuals").mkdir(parents=True, exist_ok=True)
        page = {"$schema": PAGE_SCHEMA, "name": pid, "displayName": display, "displayOption": "FitToPage",
                "height": 1080, "width": 1920}
        (pdir / "page.json").write_text(json.dumps(page, indent=2), encoding="utf-8")
        written.append(pdir / "page.json")
        for v in visuals:
            if pid == PAGE_IDS[0] and v["name"] == "ovmonthly":
                v["name"] = "05fb1a267504b4ac7f74"  # overwrite the template visual Power BI made
            vdir = pdir / "visuals" / v["name"]
            vdir.mkdir(parents=True, exist_ok=True)
            (vdir / "visual.json").write_text(json.dumps(v, indent=2), encoding="utf-8")
            written.append(vdir / "visual.json")
    meta = {"$schema": PAGES_SCHEMA, "pageOrder": PAGE_IDS, "activePageName": PAGE_IDS[0]}
    (pages_dir / "pages.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    written.append(pages_dir / "pages.json")
    return written


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        Path(__file__).resolve().parent / "SalesDashboard.Report" / "definition" / "pages"
    files = build(target)
    print(f"wrote {len(files)} files to {target}")
