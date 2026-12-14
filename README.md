# Strata (`strataofficial`)

Open-source local and cloud database migration engine and Windows desktop studio.

- **Stage 1 (Active):** Full MySQL-to-MySQL migration (Local, Aiven, Railway, Render, AWS RDS, Docker).
- **Stage 2 (Planned):** Cross-RDBMS migration (MySQL, PostgreSQL, SQLite).
- **Stage 3 (Planned):** AI-assisted Relational-to-NoSQL schema planning and migration (MongoDB).

## Windows App Download

Download `Strata-Setup-0.1.0.exe` from the [GitHub Releases](https://github.com/Naveenkumar30838/Strata/releases/latest) page.

## Install as a Python Package

```bash
# Core library + CLI
pip install strataofficial

# With browser Web UI
pip install "strataofficial[ui]"

# With native desktop window
pip install "strataofficial[desktop]"