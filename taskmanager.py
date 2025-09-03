
# =============================
# CLI-Only Task Manager (pure Python)
# =============================
# No web, no HTML. 100% Python standard library.
# Features:
# - SQLite storage (built into Python)
# - Add / list / mark-done / edit / delete
# - Filters: active/completed, category, search, due date
# Usage examples:
#   python task_cli.py add --title "Study DS" --category school --due 2025-09-10
#   python task_cli.py list --show active --category school
#   python task_cli.py done 3
#   python task_cli.py edit 3 --title "Study Data Structures"
#   python task_cli.py delete 3

import argparse
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional

DB_PATH = Path(__file__).with_name("taskmanager_cli.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT DEFAULT '',
            due_date TEXT DEFAULT NULL,
            is_done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def add_task(title: str, category: str = "", due: Optional[str] = None):
    conn = get_db()
    conn.execute(
        "INSERT INTO tasks (title, category, due_date, is_done, created_at) VALUES (?, ?, ?, 0, ?)",
        (title.strip(), category.strip(), due if due else None, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    print("✓ Added:", title)


def list_tasks(show: str = "all", category: str = "", search: str = ""):
    where = []
    params: list = []
    if show == "active":
        where.append("is_done = 0")
    elif show == "completed":
        where.append("is_done = 1")
    if category:
        where.append("category = ?")
        params.append(category)
    if search:
        where.append("title LIKE ?")
        params.append(f"%{search}%")
    where_sql = (" WHERE " + " AND ".join(where)) if where else ""

    conn = get_db()
    rows = conn.execute(
        f"""
        SELECT id, title, category, due_date, is_done, created_at
        FROM tasks{where_sql}
        ORDER BY is_done ASC, due_date IS NULL, due_date ASC, created_at DESC
        """,
        params,
    ).fetchall()
    conn.close()

    if not rows:
        print("(no tasks)")
        return

    # Simple pretty print
    print(f"{'ID':<4} {'TITLE':<40} {'CAT':<12} {'DUE':<12} STATUS")
    print("-" * 80)
    for r in rows:
        status = "done" if r["is_done"] else "active"
        title = (r["title"][:37] + "...") if len(r["title"]) > 40 else r["title"]
        cat = (r["category"][:11] + "...") if len(r["category"]) > 12 else r["category"]
        due = r["due_date"] or "-"
        print(f"{r['id']:<4} {title:<40} {cat:<12} {due:<12} {status}")


def mark_done(task_id: int):
    conn = get_db()
    cur = conn.execute("UPDATE tasks SET is_done = 1 WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    if cur.rowcount:
        print(f"✓ Task {task_id} marked done")
    else:
        print(f"Task {task_id} not found")


def edit_task(task_id: int, title: Optional[str], category: Optional[str], due: Optional[str]):
    sets = []
    params: list = []
    if title is not None:
        sets.append("title = ?")
        params.append(title)
    if category is not None:
        sets.append("category = ?")
        params.append(category)
    if due is not None:
        sets.append("due_date = ?")
        params.append(due or None)
    if not sets:
        print("Nothing to update.")
        return
    params.extend([task_id])

    conn = get_db()
    cur = conn.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id = ?", params)
    conn.commit()
    conn.close()
    if cur.rowcount:
        print(f"✓ Task {task_id} updated")
    else:
        print(f"Task {task_id} not found")


def delete_task(task_id: int):
    conn = get_db()
    cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    if cur.rowcount:
        print(f"✓ Task {task_id} deleted")
    else:
        print(f"Task {task_id} not found")


def parse_args():
    p = argparse.ArgumentParser(description="CLI Task Manager (SQLite)")
    sub = p.add_subparsers(dest="cmd", required=True)

    # add
    p_add = sub.add_parser("add", help="Add a new task")
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--category", default="")
    p_add.add_argument("--due", default=None, help="YYYY-MM-DD or leave blank")

    # list
    p_list = sub.add_parser("list", help="List tasks")
    p_list.add_argument("--show", choices=["all", "active", "completed"], default="all")
    p_list.add_argument("--category", default="")
    p_list.add_argument("--search", default="")

    # done
    p_done = sub.add_parser("done", help="Mark a task as done")
    p_done.add_argument("id", type=int)

    # edit
    p_edit = sub.add_parser("edit", help="Edit a task")
    p_edit.add_argument("id", type=int)
    p_edit.add_argument("--title")
    p_edit.add_argument("--category")
    p_edit.add_argument("--due")

    # delete
    p_del = sub.add_parser("delete", help="Delete a task")
    p_del.add_argument("id", type=int)

    return p.parse_args()


def main():
    init_db()
    args = parse_args()
    if args.cmd == "add":
        add_task(args.title, args.category, args.due)
    elif args.cmd == "list":
        list_tasks(args.show, args.category, args.search)
    elif args.cmd == "done":
        mark_done(args.id)
    elif args.cmd == "edit":
        edit_task(args.id, args.title, args.category, args.due)
    elif args.cmd == "delete":
        delete_task(args.id)


if __name__ == "__main__":
    main()