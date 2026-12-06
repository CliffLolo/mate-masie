# Postgres for the job queue database

- Kind: decision
- Rule: Use Postgres, not SQLite, for job storage and the job queue.
- Why: The job queue needs row-level locks, which SQLite does not provide.
- Said by: the person working in this session; they gave no name in their message, and git has no user.name set for this project
- Said on: 2026-12-06
- Source: session 4292a448-d97e-40aa-8840-4f0363b2fd06, turn 1; the person said it and the agent recorded it
- Applies: everywhere
- Triggers: database, db, SQLite, sqlite3, Postgres, PostgreSQL, pg, job queue, jobs repo, row locks, FOR UPDATE, SKIP LOCKED
- Ends: never
- Status: active
- Instead: Use Postgres with row-level locking (SELECT ... FOR UPDATE SKIP LOCKED).
- Checked: 2026-12-06
