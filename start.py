"""Start the local CRM after installing the documented dependencies."""
import subprocess
import sys
import time
import socket
from pathlib import Path

root = Path(__file__).resolve().parent
vite = root / "frontend/node_modules/vite/bin/vite.js"
if not vite.exists():
    sys.exit("Frontend dependencies missing. Run npm install in frontend first.")

processes = []
try:
    processes.append(subprocess.Popen([
        sys.executable, "-m", "uvicorn", "app.main:app",
        "--host", "127.0.0.1", "--port", "8000"
    ], cwd=root / "backend"))
    deadline = time.monotonic() + 30
    while True:
        if processes[0].poll() is not None:
            raise RuntimeError("Backend stopped before startup completed.")
        try:
            with socket.create_connection(("127.0.0.1", 8000), timeout=1):
                break
        except OSError:
            if time.monotonic() >= deadline:
                raise RuntimeError("Backend did not start within 30 seconds.")
            time.sleep(0.25)
    processes.append(subprocess.Popen(["node", str(vite)], cwd=root / "frontend"))
    processes.append(subprocess.Popen([sys.executable, "-m", "app.worker"], cwd=root / "backend"))
    print("Open http://127.0.0.1:5173 when both servers report ready. Ctrl+C stops them.", flush=True)
    while all(p.poll() is None for p in processes):
        time.sleep(0.5)
    print("A server stopped. Check the output above for the error.", file=sys.stderr)
    sys.exit(1)
except KeyboardInterrupt:
    pass
finally:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
