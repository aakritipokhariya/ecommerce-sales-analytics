"""Step 4: build excel/sales_kpi_dashboard.xlsx from data/processed/sales_master.csv.

Every KPI is a live Excel formula (SUMIFS / COUNTIFS) driven by Region, Category and Year
dropdowns, so the workbook keeps working if you change the data.
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula

from src.config import EXCEL_DIR, PROCESSED_DIR

OUT = EXCEL_DIR / "sales_kpi_dashboard.xlsx"
F = "Arial"
HEAD = Font(name=F, bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
BODY, BOLD = Font(name=F), Font(name=F, bold=True)
INPUT_FONT, INPUT_FILL = Font(name=F, bold=True, color="0000FF"), PatternFill("solid", fgColor="FFFF00")
LINE = Border(bottom=Side(style="thin", color="BFBFBF"))
USD = '$#,##0;($#,##0);"-"'

COLS = ["order_date", "order_month", "year", "order_id", "customer_id", "customer_name", "segment",
        "city_state", "region", "category", "sub_category", "quantity", "sales", "discount", "profit",
        "is_returned", "order_num", "customer_num"]


def prepare() -> pd.DataFrame:
    d = pd.read_csv(PROCESSED_DIR / "sales_master.csv", parse_dates=["order_date"])
    d["year"] = d["year"].astype(str)  # text, so the "*" wildcard in SUMIFS matches every year
    # whole-number ids let FREQUENCY count DISTINCT orders / customers under any filter
    d["order_num"] = d["order_id"].astype("category").cat.codes + 1
    d["customer_num"] = d["customer_id"].astype("category").cat.codes + 1
    return d[COLS]


def header(cells) -> None:
    for c in cells:
        c.font, c.fill = HEAD, HEAD_FILL


def build() -> None:
    d = prepare()
    wb = Workbook()

    # ---------------------------------------------------------------- Data
    ws = wb.active
    ws.title = "Data"
    ws.append(COLS)
    for r in d.itertuples(index=False):
        ws.append([r[0].date(), *r[1:]])
    header(ws[1])
    n = ws.max_row
    for row in ws.iter_rows(min_row=2, max_row=n):
        row[0].number_format = "dd-mmm-yyyy"
        row[12].number_format = row[14].number_format = "#,##0.00"
        row[13].number_format = "0%"
    widths = [12, 10, 7, 16, 11, 20, 12, 26, 9, 15, 13, 9, 11, 9, 11, 11, 11, 13]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}{n}"

    col = {c: get_column_letter(i) for i, c in enumerate(COLS, 1)}
    rng = lambda c: f"Data!${col[c]}$2:${col[c]}${n}"

    # ---------------------------------------------------------------- Lists (hidden)
    ls = wb.create_sheet("Lists")
    lists = {"Region": ["All"] + sorted(d["region"].unique()),
             "Category": ["All"] + sorted(d["category"].unique()),
             "Year": ["All"] + sorted(d["year"].unique())}
    for j, (name, values) in enumerate(lists.items(), 1):
        ls.cell(1, j, name)
        for i, v in enumerate(values, 2):
            ls.cell(i, j, v)
    n_orders, n_cust = int(d["order_num"].max()), int(d["customer_num"].max())
    ls.cell(1, 4, "Bins")
    for i in range(1, max(n_orders, n_cust) + 1):
        ls.cell(i + 1, 4, i)
    bins = {"order_num": f"Lists!$D$2:$D${n_orders + 1}", "customer_num": f"Lists!$D$2:$D${n_cust + 1}"}
    ls.sheet_state = "hidden"

    # ---------------------------------------------------------------- Dashboard
    db = wb.create_sheet("Dashboard", 0)
    db.sheet_view.showGridLines = False
    db["B1"] = "E-Commerce Customer & Sales Analytics: KPI Dashboard"
    db["B1"].font = Font(name=F, bold=True, size=16, color="1F3864")
    db["B2"] = ("Data: Tableau Sample Superstore, 2014-2017. Pick filters in the yellow cells; "
                "every number is a formula on the Data sheet.")
    db["B2"].font = Font(name=F, italic=True, color="595959")

    # filters in C4:C6, wildcard helpers in E4:E6 (white text)
    for i, name in enumerate(lists, 4):
        db[f"B{i}"], db[f"C{i}"] = name, "All"
        db[f"B{i}"].font, db[f"C{i}"].font, db[f"C{i}"].fill = BOLD, INPUT_FONT, INPUT_FILL
        db[f"E{i}"] = f'=IF(C{i}="All","*",C{i})'
        db[f"E{i}"].font = Font(name=F, color="FFFFFF")
        dv = DataValidation(type="list", formula1=f"=Lists!${get_column_letter(i - 3)}$2:"
                                                  f"${get_column_letter(i - 3)}${len(lists[name]) + 1}")
        db.add_data_validation(dv)
        dv.add(f"C{i}")

    filt = f'{rng("region")},$E$4,{rng("category")},$E$5,{rng("year")},$E$6'
    # array condition for the same filters ("All" matches every row)
    cond = (f'(({rng("region")}=$C$4)+($C$4="All"))*(({rng("category")}=$C$5)+($C$5="All"))'
            f'*(({rng("year")}=$C$6)+($C$6="All"))')

    def distinct(cell: str, key: str, extra: str = "") -> ArrayFormula:
        """Count distinct order_num / customer_num among rows matching the filters (+ an extra condition)."""
        c = cond + (f"*({extra})" if extra else "")
        return ArrayFormula(cell, f"=IFERROR(SUM(--(FREQUENCY(IF({c}>0,{rng(key)}),{bins[key]})>0)),0)")
    kpis = [
        ("Revenue", f"=SUMIFS({rng('sales')},{filt})", USD),
        ("Profit", f"=SUMIFS({rng('profit')},{filt})", USD),
        ("Profit Margin", "=IFERROR(C10/C9,0)", "0.0%"),
        ("Orders", distinct("C12", "order_num"), "#,##0"),
        ("Customers", distinct("C13", "customer_num"), "#,##0"),
        ("Units Sold", f"=SUMIFS({rng('quantity')},{filt})", "#,##0"),
        ("Avg Order Value", "=IFERROR(C9/C12,0)", '$#,##0.00'),
        ("Returned Orders", distinct("C16", "order_num", f"{rng('is_returned')}=1"), "#,##0"),
        ("Return Rate (orders)", "=IFERROR(C16/C12,0)", "0.0%"),
    ]
    db["B8"], db["C8"] = "KPI", "Value"
    header([db["B8"], db["C8"]])
    for i, (label, formula, fmt) in enumerate(kpis, 9):
        db[f"B{i}"], db[f"C{i}"] = label, formula
        db[f"B{i}"].font, db[f"C{i}"].font, db[f"C{i}"].number_format = BOLD, BODY, fmt
        db[f"B{i}"].border = db[f"C{i}"].border = LINE
    notes = ["Orders, Customers and Returned Orders are DISTINCT counts (FREQUENCY on the order_num / customer_num columns).",
             "An order with lines in several categories counts once under each category it contains."]
    for i, t in enumerate(notes, 19):
        db[f"B{i}"] = t
        db[f"B{i}"].font = Font(name=F, italic=True, size=8, color="808080")

    # monthly table (E8:H..)
    months = sorted(d["order_month"].unique())
    for c, h in zip("EFGH", ["Month", "Revenue", "Profit", "Orders"]):
        db[f"{c}8"] = h
    header([db[f"{c}8"] for c in "EFGH"])
    for i, m in enumerate(months, 9):
        db[f"E{i}"] = m
        db[f"F{i}"] = f"=SUMIFS({rng('sales')},{rng('order_month')},$E{i},{filt})"
        db[f"G{i}"] = f"=SUMIFS({rng('profit')},{rng('order_month')},$E{i},{filt})"
        db[f"H{i}"] = distinct(f"H{i}", "order_num", f"{rng('order_month')}=$E{i}")
        for c in "EFGH":
            db[f"{c}{i}"].font = BODY
        db[f"F{i}"].number_format = db[f"G{i}"].number_format = USD
        db[f"H{i}"].number_format = "#,##0"
    last_month = 8 + len(months)

    # sub-category table (J8:N..)
    subs = d.groupby("sub_category")["sales"].sum().sort_values(ascending=False).index
    for c, h in zip("JKLMN", ["Sub-Category", "Revenue", "Profit", "Margin", "Avg Discount"]):
        db[f"{c}8"] = h
    header([db[f"{c}8"] for c in "JKLMN"])
    for i, s in enumerate(subs, 9):
        db[f"J{i}"] = s
        db[f"K{i}"] = f"=SUMIFS({rng('sales')},{rng('sub_category')},$J{i},{filt})"
        db[f"L{i}"] = f"=SUMIFS({rng('profit')},{rng('sub_category')},$J{i},{filt})"
        db[f"M{i}"] = f"=IFERROR(L{i}/K{i},0)"
        db[f"N{i}"] = (f"=IFERROR(AVERAGEIFS({rng('discount')},{rng('sub_category')},$J{i},{filt}),0)")
        for c in "JKLMN":
            db[f"{c}{i}"].font = BODY
        db[f"K{i}"].number_format = db[f"L{i}"].number_format = USD
        db[f"M{i}"].number_format = db[f"N{i}"].number_format = "0.0%"
    last_sub = 8 + len(subs)

    for c, w in {"A": 2, "B": 24, "C": 15, "D": 3, "E": 10, "F": 13, "G": 13, "H": 9, "I": 3,
                 "J": 15, "K": 13, "L": 13, "M": 9, "N": 12}.items():
        db.column_dimensions[c].width = w

    line = LineChart()
    line.title, line.height, line.width = "Monthly Revenue & Profit", 8, 20
    line.add_data(Reference(db, min_col=6, max_col=7, min_row=8, max_row=last_month), titles_from_data=True)
    line.set_categories(Reference(db, min_col=5, min_row=9, max_row=last_month))
    line.y_axis.numFmt = "$#,##0"
    bar = BarChart()
    bar.type, bar.title, bar.height, bar.width = "bar", "Profit by Sub-Category", 9, 14
    bar.add_data(Reference(db, min_col=12, min_row=8, max_row=last_sub), titles_from_data=True)
    bar.set_categories(Reference(db, min_col=10, min_row=9, max_row=last_sub))
    bar.legend = None
    bar.y_axis.numFmt = "$#,##0"
    for ch in (line, bar):
        ch.roundedCorners = False
        ch.title.overlay = False
        ch.x_axis.delete = ch.y_axis.delete = False
    line.legend.overlay, line.legend.position = False, "b"
    db.add_chart(line, "P8")
    db.add_chart(bar, "P26")

    # ---------------------------------------------------------------- Notes
    nt = wb.create_sheet("Notes")
    lines = [
        "How this workbook works",
        "Data sheet: one row per order line from data/processed/sales_master.csv (built by the Python pipeline).",
        "sales is revenue after discount; profit comes from the dataset; is_returned = 1 if the whole order was returned.",
        "order_num / customer_num are whole-number ids (1..N) for order_id / customer_id. The Dashboard counts",
        "distinct orders and customers with =SUM(--(FREQUENCY(IF(filters, order_num), bins)>0)), an array formula.",
        "Filters: yellow cells on the Dashboard (Region, Category, Year). 'All' means no filter.",
        "Practice idea: Insert > PivotTable on the Data sheet and add Slicers for city_state, category, order_month and customer_name.",
        "Rebuild this file at any time with:  python run_pipeline.py",
    ]
    for i, t in enumerate(lines, 1):
        nt.cell(i, 1, t).font = BOLD if i == 1 else BODY
    nt.column_dimensions["A"].width = 115

    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"[excel] saved {OUT.name} ({n - 1:,} data rows, {len(kpis)} KPIs)")


if __name__ == "__main__":
    build()
