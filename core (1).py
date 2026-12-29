"""Job store, queue and audio engine. No web framework, so it is testable alone."""
import os, queue, sqlite3, threading, uuid
from pathlib import Path

DATA = Path(os.getenv("SONIQ_DATA", "data"))
MODEL = "stabilityai/stable-audio-open-1.0"  # gated; read its licence before deploying
jobs: "queue.Queue[str]" = queue.Queue()

def db():
    DATA.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DATA / "soniq.db", timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, prompt TEXT, seconds REAL, seed INT,"
              " status TEXT, error TEXT, model TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
    return c

def run(sql, *args):
    c = db()
    with c:
        rows = c.execute(sql, args).fetchall()
    c.close()
    return rows

def create(prompt, seconds, seed):
    job = uuid.uuid4().hex
    run("INSERT INTO jobs(id,prompt,seconds,seed,status,model) VALUES(?,?,?,?,'queued',?)", job, prompt, seconds, seed, MODEL)
    jobs.put(job)
    return job

def get(job):
    rows = run("SELECT * FROM jobs WHERE id=?", job)
    return dict(rows[0]) if rows else None

_pipe = None
def generate(prompt, seconds, seed, path):
    """Real inference only. Raises if the model cannot run."""
    global _pipe
    import torch, soundfile
    from diffusers import StableAudioPipeline
    if not torch.cuda.is_available():
        raise RuntimeError("No CUDA GPU available")
    if _pipe is None:
        _pipe = StableAudioPipeline.from_pretrained(MODEL, torch_dtype=torch.float16).to("cuda")
    audio = _pipe(prompt, negative_prompt="low quality", num_inference_steps=100, audio_end_in_s=seconds,
                  generator=torch.Generator("cuda").manual_seed(seed)).audios[0]
    soundfile.write(path, audio.T.float().cpu().numpy(), _pipe.vae.sampling_rate, subtype="PCM_24")

def process(job, engine=generate):
    j = get(job)
    if not j or j["status"] != "queued":
        return
    run("UPDATE jobs SET status='processing' WHERE id=?", job)
    path = DATA / f"{job}.wav"
    try:
        engine(j["prompt"], j["seconds"], j["seed"], str(path))
        if path.stat().st_size <= 44:
            raise RuntimeError("Model produced an empty file")
        run("UPDATE jobs SET status='completed' WHERE id=?", job)
    except Exception as e:
        path.unlink(missing_ok=True)
        run("UPDATE jobs SET status='failed', error=? WHERE id=?", str(e)[:300], job)

def worker():
    while True:
        process(jobs.get())

def start():
    for r in run("SELECT id FROM jobs WHERE status IN ('queued','processing')"):
        run("UPDATE jobs SET status='queued' WHERE id=?", r["id"])
        jobs.put(r["id"])
    threading.Thread(target=worker, daemon=True).start()
