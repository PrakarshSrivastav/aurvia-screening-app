# Aurvia Screening App

A single FastAPI + React app that checks a list of numbers against a max variance.
You give it some values and a limit; it finds the average and tells you if any
value is too far from it (**CRITICAL**) or if they're all fine (**STABLE**).

The backend and the frontend run together from **one command** — no separate
frontend server or build step.

## Project layout

```
aurvia-screening-app/
├── app.py              # FastAPI app: the API + serves the UI
├── templates/
│   └── index.html      # React UI (React + Babel loaded from a CDN)
├── requirements.txt    # Python dependencies
├── README.md           # this file
├── workflow.txt        # step by step walkthrough of how a request flows
└── ai.txt              # how i used AI for this assignment
```

## Requirements

- Python **3.9 or newer**
- Internet access in the browser (React and Babel load from cdnjs)

## Setup

```bash
# 1. make a virtual environment
python -m venv venv

# 2. activate it
# windows
venv\Scripts\activate
# mac / linux
source venv/bin/activate

# 3. install the packages
pip install -r requirements.txt
```

## Run it

```bash
python app.py
```

Then open **http://127.0.0.1:8000** in your browser.

(`uvicorn app:app` also works if you prefer running uvicorn directly.)

## Using the UI

1. Type values separated by commas, e.g. `10, 15, 22, 19, 8`
2. Set the max variance, e.g. `5`
3. Click **Check Metrics**

You'll see the average, then:
- a **green STABLE badge** if every value is within the limit, or
- a **red CRITICAL box** if at least one value is too far off

Below that, every value is shown with how far it is from the average, and the
ones over the limit are highlighted in red.

While a request is running the button is disabled and shows "Checking…", so
double clicking only sends one request.

## API

### `POST /api/threshold`

**Request**

```json
{
  "stream_values": [10, 15, 22, 19, 8],
  "max_variance": 5
}
```

**Response — 200**

```json
{
  "average": 14.8,
  "status": "CRITICAL",
  "values": [
    { "value": 10.0, "deviation": 4.8, "exceeds": false },
    { "value": 15.0, "deviation": 0.2, "exceeds": false },
    { "value": 22.0, "deviation": 7.2, "exceeds": true },
    { "value": 19.0, "deviation": 4.2, "exceeds": false },
    { "value": 8.0,  "deviation": 6.8, "exceeds": true }
  ]
}
```

- `average` — mean of `stream_values`
- `status` — `"CRITICAL"` if any value is more than `max_variance` away from
  the average, otherwise `"STABLE"`
- `values` — (extra) each value with its distance from the average and whether
  it's over the limit

(deviations are rounded in this example — the real response has normal float
noise like `4.800000000000001`; the UI rounds them for display)

**Response — 400 (bad input)**

```json
{
  "detail": "Invalid request payload",
  "errors": [
    { "field": "stream_values", "message": "Value error, stream_values must contain only numbers" }
  ]
}
```

You get a 400 when:
- `stream_values` is empty or missing
- `stream_values` has strings, `true`/`false`, `null`, `NaN` or `Infinity` in it
- `max_variance` is missing, not a number, or negative
- the body isn't valid JSON

FastAPI normally returns 422 for validation errors; this app turns them into
400 as the task asks. Any unexpected server error returns a clean
`{"detail": "Internal server error"}` instead of a Python traceback.

### Try it with curl

```bash
curl -X POST http://127.0.0.1:8000/api/threshold \
  -H "Content-Type: application/json" \
  -d '{"stream_values": [10, 15, 22, 19, 8], "max_variance": 10}'
```

## How the input is handled

**Frontend** (before anything is sent)
- splits on commas and trims spaces
- ignores empty bits, so trailing commas like `1, 2, 3,` are fine
- lists any value that isn't a plain number (like `abc`) and doesn't send the request

**Backend** (Pydantic)
- strict checks on both fields, see the 400 list above
- the average uses `statistics.mean`, which doesn't overflow on very big numbers

## Extra feature

On top of the spec, the API returns a per-value breakdown and the UI highlights
the values that broke the limit, so you can see *why* a result is CRITICAL.

## More docs

- [workflow.txt](workflow.txt) — step by step of what happens from clicking the
  button to seeing the result
- [ai.txt](ai.txt) — how AI was used in this assignment
