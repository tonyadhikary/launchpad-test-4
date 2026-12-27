# launchpad-test-4

Created with [Launchpad](https://github.com/tonyadhikary/launchpad). Every merged change is tested, scanned and deployed
by itself.

| Address | Answer |
|---|---|
| `/` | Service name and running version |
| `/healthz` | Whether the service is up |
| `/metrics` | Numbers for Prometheus |

Keep the last two: Launchpad needs them. Add your own code in `app/main.py`.

## Run it

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m uvicorn app.main:app
```

Then open http://localhost:8000.
Second release, to time the rollback.
