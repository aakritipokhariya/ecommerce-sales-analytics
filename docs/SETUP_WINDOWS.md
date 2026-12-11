# Run the project on Windows: step by step

Plan about 1 hour for installs the first time. After that, the whole project rebuilds in under a minute.

## 1. Install the tools (one time)

| Tool | Where | Notes |
|---|---|---|
| **Python 3.12** | python.org/downloads | On the first installer screen, **tick "Add python.exe to PATH"**. |
| **Git** | git-scm.com/download/win | Keep the default options. |
| **VS Code** | code.visualstudio.com | Then install the **Python** and **Jupyter** extensions inside VS Code. |
| **MySQL 8 + Workbench** | dev.mysql.com/downloads/installer | Choose "Custom" → *MySQL Server* and *MySQL Workbench*. Set a **root password** and write it down. |
| **Power BI Desktop** | Microsoft Store | Free. |
| **Excel** | Microsoft 365 | Excel 2016 or later. |

Check the installs: open **PowerShell** (Start menu → type "PowerShell") and run:
```powershell
python --version     # Python 3.12.x
git --version
```
If `python` opens the Microsoft Store instead, reinstall Python with "Add to PATH" ticked, or use `py` instead of `python` in every command below.

## 2. Put the project in a folder

Unzip `ecommerce-sales-analytics.zip` to `C:\projects\` so you have `C:\projects\ecommerce-sales-analytics\`.
(Avoid OneDrive / Desktop folders: OneDrive sync sometimes locks files while Python writes them.)

## 3. Create a virtual environment and install the libraries

In PowerShell:
```powershell
cd C:\projects\ecommerce-sales-analytics
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
If `Activate.ps1` gives a "running scripts is disabled" error, run this once and try again:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
You'll see `(.venv)` at the start of the prompt when it's active. Activate it again each time you open a new PowerShell window.

## 4. Run the pipeline

```powershell
python run_pipeline.py
```
This downloads the dataset, cleans it, prints the KPIs, rebuilds the Excel dashboard, exports the web dashboard data and runs the notebook. You should see:
```
[kpis] Revenue        $2,296,919
[kpis] Profit         $286,409  (12.5% margin)
[kpis] Orders         5,009
[kpis] Customers      793
...
Done in 25s.
```
Then run the tests:
```powershell
pytest -q
```
`9 passed` means the data and KPIs are correct.

## 5. Load MySQL and run the SQL analysis

```powershell
$env:MYSQL_PASSWORD = "your-root-password"
python -m src.load_mysql --run-queries
```
This creates the `ecommerce_analytics` database, loads all 6 tables and prints the results of the 15 queries in `sql/02_kpi_analysis.sql`.

To work in **MySQL Workbench**: open your local connection → *File → Open SQL Script* → `sql/02_kpi_analysis.sql` → run one query at a time with **Ctrl+Enter**, or all of them with **Ctrl+Shift+Enter**.

## 6. Open each part

| Part | How to open it |
|---|---|
| Analysis notebook | In VS Code: *File → Open Folder* → the project → open `notebooks/sales_analysis.ipynb` → pick the `.venv` kernel → *Run All*. Or run `jupyter notebook` in PowerShell. |
| Excel dashboard | Double-click `excel/sales_kpi_dashboard.xlsx`. Change the yellow cells (Region, Category, Year). If Excel shows "Protected View", click *Enable Editing*. |
| Web dashboard | Double-click `dashboard/index.html`. It needs internet (it loads the d3 chart library). |
| Power BI | Follow `powerbi/POWER_BI_GUIDE.md`. Save your file as `powerbi/sales_dashboard.pbix`. |

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'src'` | Run commands from the project folder (`cd C:\projects\ecommerce-sales-analytics`), not from inside `src\`. |
| `ModuleNotFoundError: pandas` (or another library) | The virtual environment isn't active: run `.venv\Scripts\Activate.ps1`. |
| Dataset download fails | Your network blocks GitHub. Download `Sample Database.xlsx` from github.com/afcks/SampleData by hand and save it as `data\raw\Sample - Superstore.xlsx`. |
| `Access denied for user 'root'` | Wrong password in `$env:MYSQL_PASSWORD`. |
| `Can't connect to MySQL server` | Start MySQL: Start menu → *Services* → **MySQL80** → *Start*. |
| `RuntimeError: 'cryptography' package is required` | `pip install cryptography` |
| `PermissionError` when saving the Excel file | Close `sales_kpi_dashboard.xlsx` in Excel, then run again. |
| Notebook step fails with "kernel not found" | `python -m ipykernel install --user --name ecommerce` and run again, or use `python run_pipeline.py --skip-notebook`. |
