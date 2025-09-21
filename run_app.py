# run_app.py — programmatic launcher for Streamlit + PyInstaller
import os, sys, webbrowser, socket
from streamlit.web import cli as stcli

def find_free_port(preferred=8501):
    s = socket.socket()
    try:
        s.bind(("", preferred))
        _, port = s.getsockname()
    except OSError:
        s.bind(("", 0))
        _, port = s.getsockname()
    finally:
        s.close()
    return port

ROOT = os.path.dirname(os.path.abspath(__file__))
app_path = os.path.join(ROOT, "app.py")
if not os.path.exists(app_path):
    sys.stderr.write(f"Cannot find app.py next to executable: {app_path}\n")
    sys.exit(1)

port = find_free_port(8501)
url = f"http://localhost:{port}"

# Pre-open browser for better UX; Streamlit 也会尝试自动打开，提前打开更稳
try:
    webbrowser.open(url, new=1, autoraise=True)
except Exception:
    pass

# 等价于: streamlit run app.py --server.port=XXXX --server.headless=true
sys.argv = [
    "streamlit", "run", app_path,
    "--server.port", str(port),
    "--server.headless", "true",
    "--browser.gatherUsageStats", "false",
]
sys.exit(stcli.main())
