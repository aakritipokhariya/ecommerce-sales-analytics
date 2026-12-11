"""Writes the Power BI semantic model (model.bim, TMSL JSON) for the Sales dashboard.

Usage:  python powerbi/build_model.py  [data folder]
The data folder defaults to this project's data/processed/. In Power BI you can change it later
under Transform data > Edit parameters > DataFolder.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "processed") + "\\"
if not DATA.endswith(("\\", "/")):
    DATA += "\\"

# column name -> (TMSL dataType, M type)
T = {"str": ("string", "type text"), "int": ("int64", "Int64.Type"),
     "dec": ("double", "type number"), "date": ("dateTime", "type date")}

TABLES = {
    "customers": ("customers.csv", [("customer_id", "str"), ("customer_name", "str"), ("segment", "str")]),
    "products": ("products.csv", [("product_id", "str"), ("product_name", "str"), ("category", "str"),
                                  ("sub_category", "str")]),
    "regional_managers": ("regional_managers.csv", [("regional_manager", "str"), ("region", "str")]),
    "orders": ("orders.csv", [("order_id", "str"), ("order_date", "date"), ("ship_date", "date"),
                              ("ship_mode", "str"), ("customer_id", "str"), ("country", "str"), ("city", "str"),
                              ("state", "str"), ("postal_code", "str"), ("region", "str"), ("city_state", "str"),
                              ("days_to_ship", "int"), ("is_returned", "int")]),
    "Sales": ("order_items.csv", [("row_id", "int"), ("order_id", "str"), ("product_id", "str"),
                                  ("quantity", "int"), ("sales", "dec"), ("discount", "dec"), ("profit", "dec"),
                                  ("cost", "dec")]),
}

USD0, USD2, PCT = "\\$#,0;(\\$#,0);\\$#,0", "\\$#,0.00;(\\$#,0.00);\\$#,0.00", "0.0%;-0.0%;0.0%"
MEASURES = [
    ("Revenue", "SUM ( Sales[sales] )", USD0),
    ("Profit", "SUM ( Sales[profit] )", USD0),
    ("Profit Margin %", "DIVIDE ( [Profit], [Revenue] )", PCT),
    ("Orders", "DISTINCTCOUNT ( Sales[order_id] )", "#,0"),
    ("Customers", "DISTINCTCOUNT ( Sales[Customer ID] )", "#,0"),
    ("Units Sold", "SUM ( Sales[quantity] )", "#,0"),
    ("Avg Order Value", "DIVIDE ( [Revenue], [Orders] )", USD2),
    ("Returned Orders", "CALCULATE ( [Orders], orders[is_returned] = 1 )", "#,0"),
    ("Return Rate %", "DIVIDE ( [Returned Orders], [Orders] )", PCT),
    ("Revenue LY", "CALCULATE ( [Revenue], SAMEPERIODLASTYEAR ( DimDate[Date] ) )", USD0),
    ("Revenue YoY %", "DIVIDE ( [Revenue] - [Revenue LY], [Revenue LY] )", PCT),
    ("Profit LY", "CALCULATE ( [Profit], SAMEPERIODLASTYEAR ( DimDate[Date] ) )", USD0),
    ("Profit YoY %", "DIVIDE ( [Profit] - [Profit LY], [Profit LY] )", PCT),
    ("Avg Discount %", "AVERAGE ( Sales[discount] )", PCT),
]


def csv_m(file: str, cols) -> list[str]:
    types = ", ".join(f'{{"{c}", {T[t][1]}}}' for c, t in cols)
    return [
        "let",
        f'    Source = Csv.Document(File.Contents(DataFolder & "{file}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        f'    Typed = Table.TransformColumnTypes(Promoted, {{{types}}}, "en-US")',
        "in",
        "    Typed",
    ]


def column(name, t, **extra):
    c = {"name": name, "dataType": T[t][0], "sourceColumn": name, "summarizeBy": "none"}
    if t == "date":
        c["formatString"] = "yyyy-mm-dd"
    c.update(extra)
    return c


tables = []
for name, (file, cols) in TABLES.items():
    tbl = {"name": name,
           "columns": [column(c, t, **({"summarizeBy": "sum"} if t in ("dec",) or c == "quantity" else {}))
                       for c, t in cols],
           "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": csv_m(file, cols)}}]}
    if name == "orders":
        for col in tbl["columns"]:
            if col["name"] == "city_state":
                col["dataCategory"] = "City"
    if name == "Sales":
        tbl["columns"] += [
            {"type": "calculated", "name": "Customer ID", "dataType": "string",
             "expression": "RELATED ( orders[customer_id] )", "summarizeBy": "none"},
            {"type": "calculated", "name": "Discount Band", "dataType": "string", "summarizeBy": "none",
             "expression": ["SWITCH (", "    TRUE (),", "    Sales[discount] = 0, \"1. None\",",
                            "    Sales[discount] <= 0.2, \"2. 1-20%\",", "    Sales[discount] <= 0.4, \"3. 21-40%\",",
                            "    \"4. Over 40%\"", ")"]},
        ]
    tables.append(tbl)

# measures live in their own table (a measure can't share a name with a column of its table)
tables.append({
    "name": "_Measures",
    "columns": [{"name": "Value", "dataType": "int64", "sourceColumn": "Value", "isHidden": True, "summarizeBy": "none"}],
    "measures": [{"name": n, "expression": e, "formatString": f} for n, e, f in MEASURES],
    "partitions": [{"name": "_Measures", "mode": "import",
                    "source": {"type": "m", "expression": ["let", "    Source = #table(type table [Value = Int64.Type], {})", "in", "    Source"]}}],
})

tables.append({
    "name": "DimDate", "dataCategory": "Time",
    "columns": [
        {"name": "Date", "dataType": "dateTime", "sourceColumn": "Date", "isKey": True, "formatString": "yyyy-mm-dd",
         "summarizeBy": "none"},
        {"name": "Year", "dataType": "int64", "sourceColumn": "Year", "summarizeBy": "none"},
        {"name": "Month No", "dataType": "int64", "sourceColumn": "Month No", "summarizeBy": "none", "isHidden": True},
        {"name": "Month", "dataType": "string", "sourceColumn": "Month", "sortByColumn": "Month No", "summarizeBy": "none"},
        {"name": "Year-Month", "dataType": "string", "sourceColumn": "Year-Month", "summarizeBy": "none"},
        {"name": "Quarter", "dataType": "string", "sourceColumn": "Quarter", "summarizeBy": "none"},
    ],
    "partitions": [{"name": "DimDate", "mode": "import", "source": {"type": "m", "expression": [
        "let",
        "    Start = #date(2014, 1, 1),",
        "    End = #date(2017, 12, 31),",
        "    Dates = List.Dates(Start, Duration.Days(End - Start) + 1, #duration(1, 0, 0, 0)),",
        '    T = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),',
        '    Typed = Table.TransformColumnTypes(T, {{"Date", type date}}),',
        '    Y = Table.AddColumn(Typed, "Year", each Date.Year([Date]), Int64.Type),',
        '    MN = Table.AddColumn(Y, "Month No", each Date.Month([Date]), Int64.Type),',
        '    M = Table.AddColumn(MN, "Month", each Date.ToText([Date], "MMM", "en-US"), type text),',
        '    YM = Table.AddColumn(M, "Year-Month", each Date.ToText([Date], "yyyy-MM", "en-US"), type text),',
        '    Q = Table.AddColumn(YM, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text)',
        "in",
        "    Q",
    ]}}],
})

rel = lambda n, ft, fc, tt, tc: {"name": n, "fromTable": ft, "fromColumn": fc, "toTable": tt, "toColumn": tc}
model = {
    "compatibilityLevel": 1567,
    "model": {
        "culture": "en-US",
        "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
        "defaultPowerBIDataSourceVersion": "powerBI_V3",
        "sourceQueryCulture": "en-US",
        "tables": tables,
        "relationships": [
            rel("Sales_orders", "Sales", "order_id", "orders", "order_id"),
            rel("Sales_products", "Sales", "product_id", "products", "product_id"),
            rel("orders_customers", "orders", "customer_id", "customers", "customer_id"),
            rel("orders_regions", "orders", "region", "regional_managers", "region"),
            rel("orders_dates", "orders", "order_date", "DimDate", "Date"),
        ],
        "expressions": [{"name": "DataFolder", "kind": "m",
                         "expression": '"' + DATA.replace('"', '""') + '"' + ' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'}],
        "annotations": [{"name": "PBI_QueryOrder",
                         "value": json.dumps(["DataFolder", *TABLES.keys(), "DimDate", "_Measures"])},
                        {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"}],
    },
}

if __name__ == "__main__":
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "powerbi" / "model.bim"
    out.write_text(json.dumps(model, indent=2), encoding="utf-8")
    print(f"wrote {out} (data folder: {DATA})")
