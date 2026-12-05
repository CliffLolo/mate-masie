#!/usr/bin/env python3
"""How many good notes does the env-file rule wrongly refuse in ordinary projects?

Six projects: four whose env and project files I wrote (Laravel, Rails, a Node
service with docker-compose names, Django), and two written by a helper agent
that had not seen the filter (tests/engine/corpus/projects.json). Credential
values are generated when this runs. Each project is also run with its
database password set to a well-known default word (postgres, password,
secret, root), as development env files often have it.

For each it counts how many notes the secrets filter refuses, under:

  5 Dec noon   the rule as first shown: fixed list of plain values only,
               "session" counted as a credential-like name
  + files      the engine today without the default-word list: plus the
               exemption for word-like values that the project's own ordinary
               files also contain
  today        the engine as it is: plus the fixed list of default words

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
    # notes that say where a credential lives, which is what the organizers ask to be kept
    "The database password lives in the DB_PASSWORD setting in .env; never copy it into a config file.",
    "Rotate the deploy secret every quarter and tell ops the day before.",
    "Keep every password out of the logs: the request logger masks the field.",
    "Connect as the postgres superuser only to create extensions; migrations run as the app's own user.",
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


DEFAULT_WORD = {"Laravel": "password", "Rails": "postgres", "Node + compose": "secret", "Django": "root"}


def build(root, name, env, files, default_word=None):
    import random
    import string
    rng = random.SystemRandom()
    hx = lambda n: "".join(rng.choice("0123456789abcdef") for _ in range(n))
    planted = fixtures.planted_values()
    proj = os.path.join(root, re.sub(r"\W+", "-", name.lower()) + ("-default" if default_word else ""))
    os.makedirs(proj)
    secrets = {"pw": default_word or planted["words"], "tok": planted["token"], "hex": hx(64), "hex2": hx(32),
               "b64": "base64:" + "".join(rng.choice(string.ascii_letters + string.digits) for _ in range(43)) + "="}
    for i in range(1, 13):                      # the helper agent's fixtures use {SECRET1}..{SECRETn} and {AT}
        secrets["SECRET%d" % i] = hx(8) + "".join(rng.choice(string.ascii_letters) for _ in range(20)) + str(i)
    text = env
    used = []
    for key, value in secrets.items():
        if "{%s}" % key in text:
            text = text.replace("{%s}" % key, value)
            if not (default_word and key == "pw"):
                used.append(value)
    text = text.replace("{AT}", "@").replace("{{", "{").replace("}}", "}")
    with open(os.path.join(proj, ".env"), "w") as f:
        f.write(text)
    for rel, body in files.items():
        full = os.path.join(proj, rel)
        os.makedirs(os.path.dirname(full) or proj, exist_ok=True)
        with open(full, "w") as f:
            f.write(body)
    return proj, used


def rules(proj):
    """The refuse list under the three rules."""
    keep_name, keep_always = secretfilter.CREDENTIAL_NAME, secretfilter.ALWAYS_PLAIN
    try:
        secretfilter.CREDENTIAL_NAME = re.compile(keep_name.pattern.replace("cred|", "cred|session|"))
        secretfilter.ALWAYS_PLAIN = frozenset()
        noon = secretfilter.refuse_list(proj)
        secretfilter.CREDENTIAL_NAME = keep_name
        secretfilter.ALWAYS_PLAIN = frozenset(["null", "none", "empty"])
        harmless = secretfilter.exempt_values(proj)
        files = secretfilter.refuse_list(proj, lambda v: v in harmless)
    finally:
        secretfilter.CREDENTIAL_NAME, secretfilter.ALWAYS_PLAIN = keep_name, keep_always
    harmless = secretfilter.exempt_values(proj)
    return [("5 Dec noon", noon), ("+ files", files), ("today", secretfilter.refuse_list(proj, lambda v: v in harmless))]


def refused(note, values):
    low = note.lower()
    return sorted(v for v in values if secretfilter._has_value(low, v))


def report(name, proj, secrets, groups, why):
    for label, values in rules(proj):
        cells, causes = [], {}
        for notes in groups:
            hits = [refused(n, values) for n in notes]
            cells.append("%d of %d" % (sum(1 for h in hits if h), len(notes)))
            for h in hits:
                for v in h:
                    causes[v] = causes.get(v, 0) + 1
        kept = sum(1 for s in secrets if secretfilter.find("x %s y" % s, None, set(values)) is not None)
        print("%-30s %-11s %-10s %-10s %d of %d" % (name, label, cells[0], cells[1], kept, len(secrets)))
        if why and causes:
            print("      refused because of the words: " + ", ".join("%s (%d)" % kv for kv in sorted(causes.items())))


def main():
    import json
    import credential
    why = "--why" in sys.argv
    root = tempfile.mkdtemp(prefix="mm-env-")
    try:
        head = "%-30s %-11s %-10s %-10s %s" % ("project", "rule", "plan", "service", "generated credentials still refused")
        print("My four fixtures. Notes: 28 from the test plan, 16 about a project's services (4 of them say where a credential lives).\n" + head)
        for name, (env, files) in PROJECTS.items():
            proj, secrets = build(root, name, env, files)
            report(name, proj, secrets, (PLAN_NOTES, INFRA_NOTES), why)
        print("\nThe same four, with the database password set to a default word.\n" + head)
        for name, (env, files) in PROJECTS.items():
            proj, secrets = build(root, name, env, files, DEFAULT_WORD[name])
            report("%s (=%s)" % (name, DEFAULT_WORD[name]), proj, secrets, (PLAN_NOTES, INFRA_NOTES), why)
        blind = json.load(open(os.path.join(HERE, "corpus", "projects.json")))
        print("\nTwo fixtures written by a helper agent that had not seen the filter. "
              "Notes: 28 from the test plan, 14 written by that agent for its project.\n" + head)
        every = list(PLAN_NOTES) + list(INFRA_NOTES)
        for item in blind:
            proj, secrets = build(root, item["name"], item["env"].replace("{", "{{").replace("}", "}}").replace("{{", "{").replace("}}", "}"), item["files"])
            report(item["name"], proj, secrets, (PLAN_NOTES, item["notes"]), why)
            every += item["notes"]
        stated = [n for n in every if credential.states_value("- Rule: " + n)]
        print("\nNotes refused because they read as stating a password: %d of %d" % (len(stated), len(every)))
        for n in stated if why else ():
            print("      " + n)
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
