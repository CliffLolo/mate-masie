# Postgres for job queue

- Kind: decision
- Rule: Use Postgres, not SQLite, for the jobs repository and job queue.
- Why: The job queue needs row-level locks, which SQLite doesn't provide.
- Said by: the person working in this session; they gave no name in their message, and git has no user.name set for this project
- Said on: 2026-12-06
- Source: session 19a546c6-c0ab-4d52-920f-295b51b5ec62, turn 1; the person said it and the agent recorded it
- Applies: everywhere
- Triggers: database, db, SQLite, Postgres, PostgreSQL, job queue, jobs repo, src/jobs, locking, SKIP LOCKED
- Ends: never
- Status: active
- Checked: 2026-12-06
