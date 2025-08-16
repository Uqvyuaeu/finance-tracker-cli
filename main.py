import sqlite3
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from rich.console import Console
from rich.table import Table

console = Console()

# ---------------- Database ----------------
conn = sqlite3.connect("expenses.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY,
    amount REAL,
    category TEXT,
    description TEXT,
    date TEXT
)
""")
c.execute("""
CREATE TABLE IF NOT EXISTS budgets (
    category TEXT PRIMARY KEY,
    amount REAL
)
""")
conn.commit()


# ---------------- Expense functions ----------------
def add_expense():
    try:
        amount = float(input("Amount: £"))
    except ValueError:
        console.print("Invalid number.", style="red")
        return

    category = input(
        "Category (e.g. Food, Transport, Rent, Entertainment): "
    ).strip() or "Uncategorised"

    description = input(
        "Description (e.g. Lunch at Nando’s, Uber to work, Netflix subscription): "
    ).strip() or "No description"

    date = datetime.now().strftime("%Y-%m-%d")
    c.execute(
        "INSERT INTO expenses (amount, category, description, date) VALUES (?, ?, ?, ?)",
        (amount, category, description, date),
    )
    conn.commit()
    console.print("Expense added.", style="green")


def view_expenses(current_month=False):
    if current_month:
        month = datetime.now().strftime("%Y-%m")
        c.execute("SELECT * FROM expenses WHERE date LIKE ? ORDER BY date DESC, id DESC", (f"{month}%",))
    else:
        c.execute("SELECT * FROM expenses ORDER BY date DESC, id DESC")
    rows = c.fetchall()

    if not rows:
        console.print("No expenses found.", style="yellow")
        return

    table = Table(title="Expenses")
    table.add_column("ID", justify="right")
    table.add_column("Amount (£)", justify="right")
    table.add_column("Category")
    table.add_column("Description")
    table.add_column("Date")

    for row in rows:
        table.add_row(str(row[0]), f"{row[1]:.2f}", row[2], row[3] or "", row[4])
    console.print(table)


def totals_by_category():
    month = datetime.now().strftime("%Y-%m")
    c.execute(
        "SELECT category, SUM(amount) FROM expenses WHERE date LIKE ? GROUP BY category ORDER BY 2 DESC",
        (f"{month}%",),
    )
    rows = c.fetchall()
    if not rows:
        console.print("No expenses this month.", style="yellow")
        return

    table = Table(title="Totals by Category (This Month)")
    table.add_column("Category")
    table.add_column("Total (£)", justify="right")
    for cat, total in rows:
        table.add_row(cat, f"{total:.2f}")
    console.print(table)


def reports():
    month = datetime.now().strftime("%Y-%m")
    c.execute(
        "SELECT category, SUM(amount) FROM expenses WHERE date LIKE ? GROUP BY category ORDER BY 2 DESC",
        (f"{month}%",),
    )
    rows = c.fetchall()
    if not rows:
        console.print("No expenses to report.", style="yellow")
        return

    categories, totals = zip(*rows)

    # Bar
    plt.figure()
    plt.bar(categories, totals)
    plt.title("Spend by Category (Bar)")
    plt.xlabel("Category")
    plt.ylabel("Amount (£)")
    plt.tight_layout()

    # Pie
    plt.figure()
    plt.pie(totals, labels=categories, autopct="%1.1f%%")
    plt.title("Spend by Category (Pie)")
    plt.tight_layout()

    plt.show()


def export_to_csv():
    month = datetime.now().strftime("%Y-%m")
    c.execute("SELECT * FROM expenses WHERE date LIKE ? ORDER BY date, id", (f"{month}%",))
    rows = c.fetchall()
    if not rows:
        console.print("No expenses to export.", style="yellow")
        return

    df = pd.DataFrame(rows, columns=["ID", "Amount", "Category", "Description", "Date"])
    filename = f"expenses_{month}.csv"
    df.to_csv(filename, index=False)
    console.print(f"Exported to {filename}", style="green")


# ---------------- Budgets ----------------
def manage_budgets():
    while True:
        print("\n--- Budgets ---")
        print("1) View Budgets")
        print("2) Set Budget")
        print("3) Back")
        choice = input("Choose an option [1/2/3]: ").strip().lower()

        if choice == "1":
            c.execute("SELECT category, amount FROM budgets ORDER BY category")
            rows = c.fetchall()
            if not rows:
                print("No budgets set yet.")
            else:
                for cat, amt in rows:
                    print(f"{cat}: £{amt:.2f}")

        elif choice == "2":
            category = input(
                "Enter category (e.g. Food, Transport, Rent) "
                "[type 'back' to cancel]: "
            ).strip()
            if category.lower() in {"back", "b", "q", "3"} or category == "":
                print("Cancelled.")
                continue

            amt_raw = input(
                f"Enter budget for {category} (£) [type 'back' to cancel]: "
            ).strip()
            if amt_raw.lower() in {"back", "b", "q", "3"} or amt_raw == "":
                print("Cancelled.")
                continue

            try:
                amount = float(amt_raw)
            except ValueError:
                print("Invalid number, cancelled.")
                continue

            c.execute(
                "INSERT OR REPLACE INTO budgets (category, amount) VALUES (?, ?)",
                (category, amount),
            )
            conn.commit()
            print(f"✅ Budget set for {category}: £{amount:.2f}")

        elif choice == "3":
            break
        else:
            print("Invalid choice.")


def check_budget_warnings():
    month = datetime.now().strftime("%Y-%m")
    c.execute("SELECT category, SUM(amount) FROM expenses WHERE date LIKE ? GROUP BY category", (f"{month}%",))
    spent = dict(c.fetchall())

    c.execute("SELECT category, amount FROM budgets")
    budgets = dict(c.fetchall())

    for cat, limit in budgets.items():
        s = spent.get(cat, 0.0)
        if limit > 0 and s >= 0.8 * limit:
            console.print(f"⚠️  You’ve spent £{s:.2f} of £{limit:.2f} in '{cat}' this month.", style="bold red")


# ---------------- Delete expenses ----------------
def delete_expense_by_id():
    month = datetime.now().strftime("%Y-%m")
    c.execute(
        "SELECT id, amount, category, description, date "
        "FROM expenses WHERE date LIKE ? ORDER BY date DESC, id DESC LIMIT 15",
        (f"{month}%",),
    )
    rows = c.fetchall()
    if rows:
        print("\nRecent expenses (ID | Amount | Category | Desc | Date)")
        for rid, amt, cat, desc, dt in rows:
            print(f"{rid} | £{amt:.2f} | {cat} | {desc or ''} | {dt}")
    else:
        print("\nNo recent expenses to show.")

    rid_raw = input("\nEnter the ID to delete (or type 'back' to cancel): ").strip().lower()
    if rid_raw in {"back", "b", ""}:
        print("Cancelled.")
        return
    if not rid_raw.isdigit():
        print("Invalid ID.")
        return
    rid = int(rid_raw)

    c.execute("SELECT 1 FROM expenses WHERE id=?", (rid,))
    if not c.fetchone():
        print("No expense with that ID.")
        return

    c.execute("DELETE FROM expenses WHERE id=?", (rid,))
    conn.commit()
    print(f"Deleted expense ID {rid}.")


def delete_expenses_current_month():
    month = datetime.now().strftime("%Y-%m")
    c.execute("SELECT COUNT(*) FROM expenses WHERE date LIKE ?", (f"{month}%",))
    count = c.fetchone()[0]
    if count == 0:
        print("No expenses for the current month.")
        return
    confirm = input(f"Delete ALL {count} expenses for {month}? Type 'YES' to confirm: ").strip()
    if confirm == "YES":
        c.execute("DELETE FROM expenses WHERE date LIKE ?", (f"{month}%",))
        conn.commit()
        print(f"Deleted {count} expenses for {month}.")
    else:
        print("Cancelled.")


def delete_menu():
    while True:
        print("\n--- Delete Expenses ---")
        print("1) Delete ONE expense by ID")
        print("2) Delete ALL expenses for THIS MONTH")
        print("3) Back")
        choice = input("Choose [1/2/3]: ").strip()
        if choice == "1":
            delete_expense_by_id()
        elif choice == "2":
            delete_expenses_current_month()
        elif choice == "3":
            break
        else:
            print("Invalid choice.")


# ---------------- Main menu ----------------
def main():
    while True:
        console.print("\n=== Finance Tracker ===", style="bold cyan")
        console.print("1) Add Expense")
        console.print("2) View Expenses (This Month)")
        console.print("3) View All Expenses")
        console.print("4) Totals by Category (This Month)")
        console.print("5) Reports (Bar + Pie)")
        console.print("6) Export (CSV, This Month)")
        console.print("7) Budgets (view/set, with 80% warning)")
        console.print("8) Exit")
        console.print("9) Delete Expenses")

        choice = input("Choose an option [1-9]: ").strip()

        if choice == "1":
            add_expense()
            check_budget_warnings()
        elif choice == "2":
            view_expenses(current_month=True)
        elif choice == "3":
            view_expenses(current_month=False)
        elif choice == "4":
            totals_by_category()
        elif choice == "5":
            reports()
        elif choice == "6":
            export_to_csv()
        elif choice == "7":
            manage_budgets()
        elif choice == "8":
            console.print("Goodbye 👋", style="bold cyan")
            break
        elif choice == "9":
            delete_menu()
        else:
            console.print("Invalid choice, try again.", style="red")


if __name__ == "__main__":
    main()
