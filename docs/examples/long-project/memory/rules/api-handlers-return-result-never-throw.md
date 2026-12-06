# API handlers return Result, never throw

- Kind: rule
- Rule: Handlers in packages/api/handlers return a Result from packages/api/result.js (ok(value) or err(code, message)) and never throw.
- Why: The router turns a thrown error into a blank 500, and the mobile app needs the error code.
- Said by: the person working in this session; they gave no name in their message, and git has no user.name set for this project
- Said on: 2026-12-06
- Source: session 103cc960-0adf-451e-8e94-aeec644caa1b, turn 1; the person said it and the agent recorded it
- Applies: packages/api/handlers
- Triggers: handler, throw, exception, error handling, Result, ok, err, 500, error code, mobile app, router
- Ends: never
- Status: active
- Checked: 2026-12-06
