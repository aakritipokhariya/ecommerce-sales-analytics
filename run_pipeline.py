"""Run the whole project with one command:

    python run_pipeline.py            # download -> clean -> KPIs -> Excel -> notebook -> dashboard data
    python run_pipeline.py --mysql    # ...and also load MySQL and print every SQL query result
    python run_pipeline.py --skip-notebook

Each step can also be run on its own, e.g.  python -m src.clean
"""
import argparse
import subprocess
import sys
import time

from src import build_dashboard_data, build_excel, build_notebook, clean, download_data, kpis
from src.config import ROOT


def step(title: str) -> None:
    print(f"\n{'=' * 60}\n{title}\n{'=' * 60}")


def main() -> None:
    p = argparse.ArgumentParser(description="E-Commerce Customer & Sales Analytics pipeline")
    p.add_argument("--mysql", action="store_true", help="also load MySQL and run sql/02_kpi_analysis.sql")
    p.add_argument("--skip-notebook", action="store_true", help="do not execute the Jupyter notebook")
    args = p.parse_args()
    start = time.time()

    step("1. Download dataset")
    download_data.download()

    step("2. Clean data and build tables")
    clean.run()

    step("3. KPIs")
    kpis.print_summary(kpis.load_master())

    step("4. Excel dashboard")
    build_excel.build()

    step("5. Web dashboard data")
    build_dashboard_data.build()

    if not args.skip_notebook:
        step("6. Analysis notebook")
        build_notebook.build()
        nb = ROOT / "notebooks" / "sales_analysis.ipynb"
        subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute",
                        "--inplace", str(nb)], check=True)
        print("[notebook] executed; charts saved to images/")

    if args.mysql:
        step("7. MySQL")
        from src import load_mysql
        sys.argv = [sys.argv[0], "--run-queries"]
        load_mysql.main()

    print(f"\nDone in {time.time() - start:.0f}s. Next: open excel/sales_kpi_dashboard.xlsx, "
          "dashboard/index.html, or build the Power BI report (powerbi/POWER_BI_GUIDE.md).")


if __name__ == "__main__":
    main()
