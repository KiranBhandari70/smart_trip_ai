# Internal itinerary HTTP service

Install its dependencies once from the `ai_agent` directory, then run the AI
service from its project-local environment so the interpreter has the required
data science packages and the existing processed datasets resolve correctly:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -u -m http_service
```

Keep this process running in its own terminal while Express is running. Avoid
starting it with the global Windows `python` alias, which may target a different
Python installation without the required packages.

It listens on `127.0.0.1:8001` by default. `AI_AGENT_HOST` and `AI_AGENT_PORT`
can override the bind address and port. Keep the service on a private interface.

The authenticated Express endpoint is `POST /api/trips/generate`. Set
`PYTHON_AI_BASE_URL` and optionally `PYTHON_AI_TIMEOUT_MS` in the backend
environment; see `backend/.env.example`. The destination's coordinates can be
provided as `user_latitude` and `user_longitude`; if omitted, Express resolves
them through its existing geocoding service and fails explicitly if resolution
is unavailable.

Required request fields are `origin`, `destination`, `number_of_days`,
`travelers`, `budget` (NPR), `interests`, and `season`. `fare_type` defaults to
the existing Python service default (`normal`); optional room, activity-distance,
duration, and top-k controls are passed through when supplied.

Install the AI agent's declared dependencies from `ai_agent/requirements.txt`
before starting the service. The Python process executes the existing
`ItineraryService.generate_full_itinerary()` pipeline without moving its
recommendation, scheduling, transportation, accommodation, or budget logic.

Express may call the internal `POST /validate-destination` endpoint with
`{"destination":"Sandakpur"}` before collecting the remaining trip choices.
It resolves the name using the same trained destination/district catalog as the
recommendation ranker. A place that cannot be mapped to a trained district gets
a controlled `422`; this prevents an unknown destination from falling through
to unfiltered recommendations.
