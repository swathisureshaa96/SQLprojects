# Company Database Management System

A local Flask + SQLite application for the Company-1 relational database.

## What is included
- Login and new-user registration (passwords are stored as salted hashes).
- Company data browser for EMPLOYEE, DEPARTMENT, DEPT_LOCATIONS, PROJECT, WORKS_ON and DEPENDENT.
- CSV export for the selected table.
- Clear view action (clears the current table from the screen; it does not delete database records).
- SQL console with result display.
- SQLite database is created automatically and seeded with the 8 employees, 3 departments, 5 department-location rows, 6 projects, 16 WORKS_ON rows and 7 dependents from the supplied Navathe Company-1 reference.

## Important note about the uploaded `.sqbpro`
The uploaded `company RDBMS2.sqbpro` is a DB Browser for SQLite project/settings file. It points to a separate database file named `company RDBMS.db`, but that `.db` file was not included in the upload. The project file does contain saved SQL statements and table-browser preferences. This app therefore creates a working SQLite database from the Company-1 sample data in the supplied Navathe PDF. To use your own complete database, set `COMPANY_DB_PATH` to the full path of your `.db` file before launching the app.

## Requirements
- Python 3.9 or later
- Flask 3.x

## Windows setup
1. Extract the ZIP file to a folder.
2. Install Python 3.9+ from https://www.python.org/downloads/ (select **Add Python to PATH**).
3. Open Command Prompt in the extracted `company_database_system` folder.
4. Create a virtual environment:
   `python -m venv .venv`
5. Activate it:
   `.venv\Scripts\activate`
6. Install dependencies:
   `pip install -r requirements.txt`
7. Start the system:
   `python app.py`
8. Open this address in your browser:
   `http://127.0.0.1:5000`

## First use
- On the first page, create a username and password (minimum 3 and 8 characters).
- Sign in with the account you created.
- Select a table from the left menu to view its contents.
- Click **Save as CSV** to download the selected table.
- Click **Clear view** to remove the displayed table from the page.
- Use **Query database** to run SQL and view the result below the editor.

## SQL console safety
The query console accepts one read-only `SELECT`, `WITH`, `PRAGMA` or `EXPLAIN` statement. It does not allow INSERT, UPDATE, DELETE, DROP or multiple statements, so a user cannot accidentally damage the company data through the query screen. Results are capped at 1,000 rows. If you need controlled data editing, it should be implemented as a separate administrator-only feature.

## Connect the original SQLite database
If you later receive `company RDBMS.db`, put it in this folder and run:
- Windows Command Prompt:
  `set COMPANY_DB_PATH=%CD%\company RDBMS.db`
  `python app.py`

The database must contain the expected Company-1 tables. The app adds the `APP_USERS` table to the selected database for user accounts. Back up the original DB before connecting it.

## Deployment/security
This is a development build intended for local use. Before exposing it to a network or the internet, set a long random `SECRET_KEY`, disable Flask debug mode, use a production WSGI server, enable HTTPS, and add role-based access controls and backups.
