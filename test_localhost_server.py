import time
import threading
import urllib.request
import uvicorn
from app.main import app

def run_probe():
    config = uvicorn.Config(app, host="localhost", port=8000, log_level="warning")
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run)
    t.daemon = True
    t.start()
    time.sleep(2)

    urls = [
        "http://localhost:8000/",
        "http://localhost:8000/health",
        "http://localhost:8000/api/status",
        "http://localhost:8000/docs",
        "http://localhost:8000/api/internships/",
    ]

    print("--- Probing Localhost Endpoints ---")
    all_passed = True
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"Host": "localhost", "User-Agent": "Mozilla/5.0", "Accept": "text/html,application/json"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                status = resp.status
                ctype = resp.headers.get("content-type", "")
                print(f"✓ {url} -> Status {status} [{ctype.split(';')[0]}]")
        except Exception as e:
            print(f"✗ {url} -> FAILED: {e}")
            all_passed = False

    server.should_exit = True
    t.join(timeout=3)
    if all_passed:
        print("\nAll localhost server endpoints verified successfully without errors!")
    else:
        print("\nSome endpoints failed.")

if __name__ == "__main__":
    run_probe()
