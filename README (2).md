# SONIQ foundation
Needs an NVIDIA GPU, Python 3.10+, Node 20+, and a Hugging Face account that has accepted the
licence for stabilityai/stable-audio-open-1.0 (`huggingface-cli login`).

    cd backend && pip install -r requirements.txt && uvicorn main:app
    cd frontend && npm install && npm run dev      # http://localhost:3000

Local development only: no sign-in, rate limits or per-user privacy yet. SQLite and one in-process
worker stand in for PostgreSQL and Redis. Run a single server process.
Test: `cd backend && python test_core.py`

## Public website
`web/index.html` is the full interface with no build step. Upload the `web` folder to Cloudflare Pages
or Netlify. `frontend/` (Next.js, never built or run) is kept for later.

## Remote GPU (Modal, untested)
See the comments in `backend/modal_app.py`. Set SONIQ_ORIGINS to your site address, then enter the
server address and access key on the site under Connection.

## Status
- Browser-tested against a fake server: `web/index.html`.
- Tested: job failure handling in `backend/core.py`.
- Never run: `backend/main.py`, `backend/modal_app.py`, the model call, `frontend/`.
- Not built: sign-in, vocal separation, audio analysis, stems, MIDI.
