#!/usr/bin/env python3
"""How many good notes does the env-file rule wrongly refuse in ordinary projects?

Four realistic env files (Laravel, Rails, a Node service with docker-compose
names, Django), each with a few project files beside it. Credential values are
generated when this runs. For each project it counts how many example notes
the secrets filter refuses, under:

  built      the rule in solution/engine/secretfilter.py today
  +files     the same, plus the exemption under discussion: a value under a
             non-credential name that also appears, as a whole word, in the
             project's own non-credential files is not treated as a secret
  +files/w   that exemption limited to word-like values (letters, "-" and "_")

The two exemptions are simulated here; they are not in the engine.

    python3 tests/engine/measure_env.py [--why]
"""
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "solution", "engine"))
sys.path.insert(0, os.path.dirname(HERE))

import fixtures       # noqa: E402
import secretfilter   # noqa: E402

# Notes taken from the scenarios in docs/test-plan.md.
PLAN_NOTES = [
    "Use Postgres, not SQLite: we need row-level locks for the job queue.",
    "Uploads go through object storage because of body-size limits. Said by Maria.",
    "Handlers in packages/api return the Result type and never throw.",
    "Do not change anything under legacy/billing until the invoicing branch is merged.",
    "Only use the staging endpoint until Friday.",
    "Auth helpers live in src/auth/, not in src/utils.ts.",
    "In tests, never mock the database.",
    "When writing a migration, add a down step.",
    "Run the tests with `npm test -- --runInBand`; plain `npm test` fails on the shared port.",
    "Start the database container before running the integration tests.",
    "We moved from Jest to Vitest: the watch mode is faster on this repo.",
    "Use pnpm, not npm: CI installs from pnpm-lock.yaml.",
    "We switched from pnpm to bun.",
    "Never commit on main; create a branch first.",
    "Never bypass the pre-commit hook.",
    "Do not edit src/gen/: it is generated from the schema.",
    "Invoices are numbered per customer, not globally: two customers' auditors asked for it.",
    "Never add a dependency without asking first: licence review takes a week.",
    "Never run the seed script against staging: it wipes the demo accounts.",
    "Deploys read DEPLOY_TOKEN from .env; ask before rotating it.",
    "Never run migrations against production: the last one locked the orders table for ten minutes.",
    "Use Go, not Python: it has to ship as one binary to people with nothing installed.",
    "Every command prints what it would change before changing it.",
    "Never delete a source photo; move it to a trash folder: there is no backup.",
    "Do not touch the config loader until the v2 branch is merged.",
    "Prices are integer cents everywhere, never floats: we had rounding bugs on invoices.",
    "We use date-fns for all date handling: moment was pulling 70 kB into the checkout bundle.",
    "Files in src/ start with a licence comment: the legal check fails without it.",
]
# Ordinary rules about a project's own services: where a collision is likeliest.
INFRA_NOTES = [
    "Cache job results in Redis with a one-hour expiry; the file cache broke with two workers.",
    "Mail goes through the SMTP relay; never send real mail from a local machine.",
    "Sessions are stored in the database, not in files: the app runs on three nodes.",
    "The API listens on port 3000 behind the proxy and the web app on 5173.",
    "Queue jobs run with the sync driver in tests so failures show up in the request.",
    "Use MySQL 8 window functions freely; the old 5.7 replica is gone.",
    "The shop app talks to the api service by its compose name, never by localhost.",
    "Log as JSON to stdout in every environment; the stack channel is only for local debugging.",
    "Background jobs go through Sidekiq, not Active Job's async adapter: we lost jobs on deploy.",
    "The root user is only for migrations; the app connects with its own database user.",
    "Store uploads in the S3 bucket for the region we deploy to, never on local disk.",
    "Celery tasks must be idempotent because the Redis broker can deliver twice.",
]

LARAVEL = """APP_NAME=Laravel
APP_ENV=local
APP_KEY={b64}
APP_DEBUG=true
APP_URL=http://localhost
LOG_CHANNEL=stack
LOG_LEVEL=debug
DB_CONNECTION=sqlite
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=laravel
DB_USERNAME=root
DB_PASSWORD={pw}
BROADCAST_DRIVER=log
CACHE_DRIVER=redis
FILESYSTEM_DISK=local
QUEUE_CONNECTION=sync
SESSION_DRIVER=file
SESSION_LIFETIME=120
REDIS_HOST=127.0.0.1
REDIS_PASSWORD=null
REDIS_PORT=6379
MAIL_MAILER=smtp
MAIL_HOST=mailpit
MAIL_PORT=1025
MAIL_USERNAME=null
MAIL_PASSWORD=null
MAIL_ENCRYPTION=null
MAIL_FROM_ADDRESS="hello@example.com"
MAIL_FROM_NAME="${{APP_NAME}}"
AWS_DEFAULT_REGION=us-east-1
VITE_APP_NAME="${{APP_NAME}}"
"""
RAILS = """RAILS_ENV=development
RACK_ENV=development
POSTGRES_USER=postgres
POSTGRES_PASSWORD={pw}
POSTGRES_DB=myapp_development
POSTGRES_HOST=db
REDIS_URL=redis://redis:6379/1
SECRET_KEY_BASE={hex}
RAILS_MASTER_KEY={hex2}
RAILS_MAX_THREADS=5
WEB_CONCURRENCY=2
RAILS_LOG_LEVEL=info
SMTP_ADDRESS=smtp.example.com
SMTP_USERNAME=apikey
ACTIVE_JOB_QUEUE_ADAPTER=sidekiq
ACTIVE_STORAGE_SERVICE=local
APP_HOST=localhost:3000
"""
NODE = """NODE_ENV=development
PORT=3000
HOST=0.0.0.0
APP_NAME=shop
API_URL=http://api:3000
DB_HOST=postgres
DB_PORT=5432
DB_NAME=shop
DB_USER=shop
DB_PASS={pw}
REDIS_HOST=redis
QUEUE_NAME=jobs
JWT_SECRET={hex}
LOG_LEVEL=info
LOG_FORMAT=json
CORS_ORIGIN=http://localhost:5173
STRIPE_SECRET_KEY={tok}
S3_BUCKET=shop-uploads
S3_REGION=eu-west-1
FEATURE_CHECKOUT_V2=true
COMPOSE_PROJECT_NAME=shop
MAIL_FROM=orders@shop.example
"""
DJANGO = """DEBUG=True
SECRET_KEY={hex}
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_ENGINE=django.db.backends.postgresql
DATABASE_NAME=app
DATABASE_USER=app
DATABASE_PASSWORD={pw}
DATABASE_HOST=db
CELERY_BROKER_URL=redis://redis:6379/0
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
TIME_ZONE=UTC
LANGUAGE_CODE=en-us
DJANGO_SETTINGS_MODULE=config.settings.local
STATIC_URL=/static/
"""
PROJECTS = {
    "Laravel": (LARAVEL, {
        "config/database.php": "'default' => env('DB_CONNECTION', 'sqlite'),\n'connections' => ['sqlite' => [], 'mysql' => ['username' => env('DB_USERNAME', 'root'), 'database' => env('DB_DATABASE', 'laravel')]],\n",
        "config/cache.php": "'default' => env('CACHE_DRIVER', 'file'),\n'stores' => ['file' => [], 'redis' => []],\n",
        "config/queue.php": "'default' => env('QUEUE_CONNECTION', 'sync'),\n",
        "config/mail.php": "'default' => env('MAIL_MAILER', 'smtp'), 'host' => env('MAIL_HOST', 'mailpit'),\n",
        "config/logging.php": "'default' => env('LOG_CHANNEL', 'stack'),\n",
        "config/app.php": "'name' => env('APP_NAME', 'Laravel'),\n",
    }),
    "Rails": (RAILS, {
        "config/database.yml": "default: &default\n  adapter: postgresql\n  username: <%= ENV.fetch('POSTGRES_USER', 'postgres') %>\n  host: <%= ENV.fetch('POSTGRES_HOST', 'db') %>\ndevelopment:\n  database: myapp_development\n",
        "docker-compose.yml": "services:\n  db:\n    image: postgres:16\n  redis:\n    image: redis:7\n  web:\n    build: .\n",
        "Gemfile": "gem 'pg'\ngem 'redis'\ngem 'sidekiq'\n",
        "config/storage.yml": "local:\n  service: Disk\n",
    }),
    "Node + compose": (NODE, {
        "docker-compose.yml": "name: shop\nservices:\n  api:\n    build: .\n    environment:\n      DB_HOST: postgres\n      REDIS_HOST: redis\n  postgres:\n    image: postgres:16\n    environment:\n      POSTGRES_USER: shop\n      POSTGRES_DB: shop\n  redis:\n    image: redis:7\n",
        "package.json": '{"name": "shop", "scripts": {"jobs": "node src/jobs/worker.js"}}\n',
        "src/config.js": "export const queueName = process.env.QUEUE_NAME || 'jobs';\nexport const logFormat = process.env.LOG_FORMAT || 'json';\n",
    }),
    "Django": (DJANGO, {
        "config/settings/base.py": "DATABASES = {'default': {'ENGINE': env('DATABASE_ENGINE', default='django.db.backends.postgresql'), 'NAME': env('DATABASE_NAME', default='app'), 'USER': 'app', 'HOST': 'db'}}\nTIME_ZONE = 'UTC'\nLANGUAGE_CODE = 'en-us'\n",
        "docker-compose.yml": "services:\n  db:\n    image: postgres:16\n  redis:\n    image: redis:7\n  app:\n    build: .\n",
    }),
}


def build(root, name):
    import random
    import string
    rng = random.SystemRandom()
    hx = lambda n: "".join(rng.choice("0123456789abcdef") for _ in range(n))
    planted = fixtures.planted_values()
    env, files = PROJECTS[name]
    proj = os.path.join(root, re.sub(r"\W+", "-", name.lower()))
    os.makedirs(proj)
    secrets = {"pw": planted["words"], "tok": planted["token"], "hex": hx(64), "hex2": hx(32),
               "b64": "base64:" + "".join(rng.choice(string.ascii_letters + string.digits) for _ in range(43)) + "="}
    with open(os.path.join(proj, ".env"), "w") as f:
        f.write(env.format(**secrets))
    for rel, text in files.items():
        full = os.path.join(proj, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)
    return proj, [v for k, v in secrets.items() if "{%s}" % k in env]


def project_words(proj):
    """Every whole word in the project's non-credential files, lower case."""
    words = set()
    for folder, dirs, files in os.walk(proj):
        dirs[:] = [d for d in dirs if d not in secretfilter.SKIP_DIRS]
        for n in files:
            if n == ".env" or n.startswith(".env.") or n.endswith(".env"):
                continue
            with open(os.path.join(folder, n), errors="replace") as f:
                words.update(w.lower() for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9_.-]*", f.read()))
    return words


def lists(proj):
    """The refuse list under each of the three rules, as {value: variable name}."""
    built, plus, plus_w = {}, {}, {}
    words = project_words(proj)
    with open(os.path.join(proj, ".env")) as f:
        pairs = secretfilter.parse_env(f.read())
    cred_values = {v.strip().lower() for n, v in pairs if secretfilter.CREDENTIAL_NAME.search(n)}
    for name, value in pairs:
        v = value.strip().lower()
        if v not in secretfilter.refuse_list(proj):
            continue
        built[v] = name
        in_files = v in words and not secretfilter.CREDENTIAL_NAME.search(name) and v not in cred_values
        if not in_files:
            plus[v] = name
        if not (in_files and re.fullmatch(r"[a-z][a-z_-]*", v)):
            plus_w[v] = name
    return built, plus, plus_w


def refused(note, values):
    low = note.lower()
    return sorted(v for v in values if secretfilter._has_value(low, v))


def main():
    why = "--why" in sys.argv
    root = tempfile.mkdtemp(prefix="mm-env-")
    try:
        print("%-16s %-9s %-22s %-22s %s" % ("project", "rule", "plan notes refused", "service notes refused", "credentials still refused"))
        for name in PROJECTS:
            proj, secrets = build(root, name)
            for label, values in zip(("built", "+files", "+files/w"), lists(proj)):
                hits_plan = [(n, refused(n, values)) for n in PLAN_NOTES]
                hits_infra = [(n, refused(n, values)) for n in INFRA_NOTES]
                kept_secret = sum(1 for s in secrets if secretfilter.find("x %s y" % s, None, set(values)) is not None)
                print("%-16s %-9s %-22s %-22s %d of %d" % (
                    name, label, "%d of %d" % (sum(1 for _n, h in hits_plan if h), len(PLAN_NOTES)),
                    "%d of %d" % (sum(1 for _n, h in hits_infra if h), len(INFRA_NOTES)), kept_secret, len(secrets)))
                if why:
                    causes = {}
                    for _n, h in hits_plan + hits_infra:
                        for v in h:
                            causes[v] = causes.get(v, 0) + 1
                    print("      refused because of: " + ", ".join("%s=%s (%d)" % (values[v], v, c) for v, c in sorted(causes.items())))
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
