import sqlite3
from pathlib import Path

DB_NAME = Path(__file__).with_name("airdesk.db")


# Create database and table
def initialize_database():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            x INTEGER DEFAULT 30,
            y INTEGER DEFAULT 100,
            completed INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


# Add new task
def add_task(title, description):

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO tasks (title, description)
        VALUES (?, ?)
    """, (title, description))

    conn.commit()
    conn.close()


# Retrieve all tasks
def get_tasks():

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY id")

    tasks = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return tasks


# Edit a task
def edit_task(task_id, title, description):

    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        UPDATE tasks
        SET title = ?, description = ?
        WHERE id = ?
    """, (title, description, task_id))

    conn.commit()
    conn.close()


# Update task position
def update_position(task_id, x, y):

    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        UPDATE tasks
        SET x = ?, y = ?
        WHERE id = ?
    """, (x, y, task_id))

    conn.commit()
    conn.close()


# Mark task as completed or pending
def update_status(task_id, completed):

    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        UPDATE tasks
        SET completed = ?
        WHERE id = ?
    """, (int(completed), task_id))

    conn.commit()
    conn.close()


# Delete task
def delete_task(task_id):

    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        DELETE FROM tasks WHERE id = ?
    """, (task_id,))

    conn.commit()
    conn.close()


if __name__ == "__main__":

    initialize_database()

    print("AirDesk database created successfully!")