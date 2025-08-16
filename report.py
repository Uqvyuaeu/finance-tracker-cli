import sqlite3
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from datetime import date

DB = "finance.db"

def _month_bounds():
    today = date.today()
    y, m = today.year, today.month
    start = f"{y}-{m:02d}-01 00:00:00"
    end = f"{y+1}-01-01 00:00:00" if m == 12 else f"{y}-{m+1:02d}-01 00:00:00"
    label = f"{y}-{m:02d}"
    return start, end, label

def df_current_month():
    if not Path(DB).exists():
        return None
    start, end, _ = _month_bounds()
    conn = sqlite3.connect(DB)
    df = pd.read_sql_query("""
        SELECT id, amount, category, description, date
        FROM expenses
        WHERE date >= ? AND date < ?
        ORDER BY date
    """, conn, params=(start, end))
    conn.close()
    if df.empty:
        return None
    df["date"] = pd.to_datetime(df["date"])
    return df

def export_current_month_csv(path="expenses_current_month.csv"):
    df = df_current_month()
    if df is None:
        print("No data to export for current month.")
        return None
    df.to_csv(path, index=False)
    print(f"Saved CSV → {path}")
    return path

def export_current_month_excel(path="expenses_current_month.xlsx"):
    df = df_current_month()
    if df is None:
        print("No data to export for current month.")
        return None
    df.to_excel(path, index=False)
    print(f"Saved Excel → {path}")
    return path

def charts_current_month():
    df = df_current_month()
    if df is None:
        print("No data for current month.")
        return

    by_cat = df.groupby("category")["amount"].sum().sort_values(ascending=False)

    # Bar
    plt.figure()
    by_cat.plot(kind="bar")
    plt.title("Spend by Category (This Month)")
    plt.xlabel("Category")
    plt.ylabel("Amount (£)")
    plt.tight_layout()

    # Pie
    plt.figure()
    by_cat.plot(kind="pie", autopct="%1.1f%%")
    plt.title("Category Share (This Month)")
    plt.ylabel("")
    plt.tight_layout()

    plt.show()

if __name__ == "__main__":
    charts_current_month()
