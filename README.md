# Google ADK 1.x to 2.x migration checks

Small scripts that show what really changes when you upgrade [Google's Agent Development Kit (ADK)](https://github.com/google/adk-python) for Python from 1.x to 2.x. They use a fake model, so you don't need an API key.

Tested on ADK 1.40.0 and 2.17.1 with SQLite and Python 3.13.

## What breaks

| Change | Result | Check |
| --- | --- | --- |
| Session timestamps switched to UTC in 2.7.0 | **Old chats load in the wrong order, with no error**, if the server runs ahead of UTC | `check_sessions.py` |
| `except Exception` inside a workflow node | **Turns off retries** | `check_retry.py` |
| Python 3.10 | **Not supported** from 2.12.0 | |
| Sync database URL such as `sqlite:///` in `DatabaseSessionService` | **Raises an error.** Use `sqlite+aiosqlite:///` | |
| Overriding `_run_async_impl` | Still runs, although the 2.0 notes say it is bypassed | `check_agents.py` |
| Appending to `session.events` directly | Event is lost, on 1.40.0 as well | `check_agents.py` |

## Run the checks

You need Python 3.11 or newer.

```bash
python -m venv v1
v1/bin/pip install google-adk==1.40.0 "sqlalchemy[asyncio]" aiosqlite

python -m venv v2
v2/bin/pip install google-adk==2.17.1 "sqlalchemy[asyncio]" aiosqlite

./run_all.sh
```

`run_all.sh` deletes and recreates `sessions.db` in this folder. It doesn't touch any other database.

## Chat history in the wrong order

`DatabaseSessionService` sorts events by a `timestamp` column with no time zone. Up to 2.6.3, ADK stored local time there. From 2.7.0, it stores UTC. This is the output with the time zone set to India:

```text
1.40.0 model sees: ['question on 1.40.0']
2.17.1 model sees: ['question on 1.40.0', 'answer from 1.40.0', 'question on 2.17.1']
2.17.1 model sees: ['question on 2.17.1', 'answer from 2.17.1', 'question on 1.40.0', 'answer from 1.40.0', 'question on 2.17.1']
```

[`fix.sql`](fix.sql) rebuilds the column from the exact time stored in each event's JSON. **Stop the app and back up the database first.** It is tested on SQLite only, so Postgres and MySQL need their own version. See also [google/adk-python#7300](https://github.com/google/adk-python/issues/7300).

## Retries that never run

A retry only starts if the exception leaves the node:

```text
catches  calls: 1  output: error: timeout
raises   calls: 3  output: order found
```

Remove the broad `except`, or raise again at the end of it.

## Not covered

Postgres, MySQL, Vertex AI sessions, live audio and human approval steps. If you test one of these, a pull request with the script and its output is welcome.

## Read more

- [Full write-up of the tests](https://dev.to/himanshu231204/google-adk-1x-to-2x-i-tested-the-breaking-changes-and-one-scrambles-chat-history-560e)
- [Official ADK 2.0 notes for Python](https://adk.dev/2.0/adk-python/)
- My book: [ADK 2.x Notes](https://www.amazon.com/dp/B0HWG4TRFK), a visual guide to building AI agents with ADK (Kindle)

This is an independent project, not affiliated with or endorsed by Google. MIT licensed.
