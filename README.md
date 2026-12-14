# Strata (`strataofficial`)

**Strata** is an open-source local and cloud database migration engine, CLI, Python library, and Windows desktop studio. It performs clean full-database migrations (schema + data + views + triggers) across local and managed cloud servers without requiring external CLI dump tools.

[![PyPI version](https://img.shields.io/pypi/v/strataofficial.svg)](https://pypi.org/project/strataofficial/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6.svg)](https://github.com/Naveenkumar30838/Strata/releases/latest)

---

## Key Features

- **Clean Full-Database Writes:** Drops existing destination tables and views (optional), recreates exact schemas, streams rows in configurable batches, and verifies row counts on every table.
- **Local & Cloud Ready:** Switch between **Local** (`127.0.0.1`, XAMPP, WAMP, Docker) and **Cloud** (Aiven, Railway, Render, AWS RDS, PlanetScale) with one click.
- **One-Click URI Parser:** Paste a `mysql://user:pass@host:port/db?ssl-mode=REQUIRED` connection string to auto-fill host, port, credentials, database name, and SSL mode.
- **Managed-Cloud Safe:**
  - Automatically normalizes `ANSI_QUOTES` session modes so DDL exported from strict cloud hosts (such as Aiven) imports cleanly onto standard MySQL instances.
  - Strips `DEFINER=...` clauses from views and triggers to prevent `SUPER` privilege errors on managed hosts.
  - Resolves view-on-view dependencies via multi-pass creation and skips `GENERATED` columns automatically during row inserts.
- **Low Memory Footprint:** Streams source tables using unbuffered server-side cursors (`SSCursor`) so large tables transfer without loading everything into RAM.
- **Three Ways to Run:** Use it as a **Windows Desktop App**, a **Browser Web Studio**, a **CLI tool**, or an **importable Python library**.

---

## Roadmap

- **Stage 1 (Current):** MySQL → MySQL full schema and data migration (Local & Cloud).
- **Stage 2 (Planned):** Cross-RDBMS migrations across MySQL, PostgreSQL, and SQLite with interactive column-type mapping.
- **Stage 3 (Planned):** AI-assisted Relational → NoSQL schema planning and document transformation (MongoDB).

---

## Installation

### Option 1: Windows Desktop App (No Python Required)

1. Download **`Strata-Setup-0.1.1.exe`** from the [GitHub Releases](https://github.com/Naveenkumar30838/Strata/releases/latest) page.
2. Run the installer and launch **Strata** from the Start Menu or Desktop shortcut.

> **Windows SmartScreen Note:** Because this open-source build is not yet code-signed, Windows may display *"Windows protected your PC"* on first launch. Click **More info** → **Run anyway** to continue.

### Option 2: Python Package (`pip`)

Install the package from PyPI according to how you want to use it:

```bash
# Core Python library + CLI only (lightweight, ideal for servers & CI scripts)
pip install strataofficial

# With browser-based Web UI
pip install "strataofficial[ui]"

# With native Windows desktop window (Edge WebView2)
pip install "strataofficial[desktop]"
```

---

## Demo Code

### Python Library (`import stratadb`)

```python
import stratadb

# 1. Test source and destination connections
print(stratadb.test_connection("mysql://avnadmin:password@src-host.aivencloud.com:17478/defaultdb?ssl-mode=REQUIRED"))
print(stratadb.test_connection("mysql://root:password@127.0.0.1:3306/local_backup"))

# 2. Configure migration options
options = stratadb.MigrationOptions(
    drop_existing=True,   # Drop existing tables/views on destination before writing
    copy_views=True,      # Migrate SQL views
    copy_triggers=True,   # Migrate triggers
    batch_size=1000,      # Rows inserted per batch
)

# 3. Move the entire database
stratadb.migrate(
    source="mysql://avnadmin:password@src-host.aivencloud.com:17478/defaultdb?ssl-mode=REQUIRED",
    destination="mysql://root:password@127.0.0.1:3306/local_backup",
    options=options,
    on_log=print,
    on_progress=lambda pct, msg: print(f"[{int(pct * 100)}%] {msg}"),
)
```

### CLI Commands

```bash
# Test a database connection URI
strata test --uri "mysql://root:password@127.0.0.1:3306/local_backup"

# Migrate a full database from terminal
strata migrate \
  --from "mysql://avnadmin:password@src-host:17478/defaultdb?ssl-mode=REQUIRED" \
  --to "mysql://root:password@dst-host:3306/target_db" \
  --batch-size 1000

# Launch Browser UI or Native Desktop Window
strata web
strata desktop
```

---

## License

Released under the [MIT License](LICENSE) © 2026 Naveen Kumar.