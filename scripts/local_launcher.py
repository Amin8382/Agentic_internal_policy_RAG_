"""Start and supervise PolicyDesk's two local services from one terminal."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def mcp_address(value: str) -> tuple[str, int]:
    """The bundled server only binds IPv4 loopback; honor a configured local port."""
    parsed = urlparse(value)
    if (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost")
            or parsed.path.rstrip("/") != "/mcp" or parsed.query or parsed.fragment
            or parsed.username or parsed.password):
        raise ValueError("For this local launcher, MCP_URL must be http://127.0.0.1:PORT/mcp (localhost is also accepted).")
    port = parsed.port or 80
    if not 1 <= port <= 65535:
        raise ValueError("MCP_URL contains an invalid port.")
    return f"http://127.0.0.1:{port}/mcp", port


def require_free_port(port: int, label: str) -> None:
    # Connecting detects a running listener without mistaking TIME_WAIT sockets
    # from a previous, already stopped run for an occupied service port.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            raise RuntimeError(
                f"{label} port {port} is already in use. Close the other application or choose a different port. No process was stopped."
            )


def start(command: list[str], env: dict[str, str]) -> subprocess.Popen:
    options: dict = {"cwd": ROOT, "env": env, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    return subprocess.Popen([sys.executable, *command], **options)


def stop(process: subprocess.Popen | None) -> None:
    """Only signal a child started by this launcher."""
    if process is None or process.poll() is not None:
        return
    try:
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            process.terminate()
        process.wait(timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)


def mcp_healthy(url: str) -> bool:
    """Initialize a real MCP session and verify the two expected tools."""
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    session_id = None

    def post(payload: dict) -> dict:
        nonlocal session_id
        request = Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
        with urlopen(request, timeout=2) as response:
            session_id = response.headers.get("Mcp-Session-Id", session_id)
            if session_id:
                headers["Mcp-Session-Id"] = session_id
            body = response.read()
            return json.loads(body) if body else {}

    try:
        initialized = post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "PolicyDeskLauncher", "version": "1.0"},
        }})
        if initialized.get("result", {}).get("serverInfo", {}).get("name") != "PolicyDesk":
            return False
        headers["MCP-Protocol-Version"] = initialized["result"]["protocolVersion"]
        post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        listed = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {item.get("name") for item in listed.get("result", {}).get("tools", [])}
        return {"search_policies", "get_policy_metadata"}.issubset(names)
    except (OSError, HTTPError, URLError, ValueError, KeyError):
        return False
    finally:
        if session_id:
            try:
                with urlopen(Request(url, headers=headers, method="DELETE"), timeout=2):
                    pass
            except (OSError, HTTPError, URLError):
                pass


def wait_for_mcp(process: subprocess.Popen, url: str, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    next_notice = time.monotonic() + 20
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        if mcp_healthy(url):
            return True
        if time.monotonic() >= next_notice:
            print("Still starting the policy server. Model download progress/errors appear above.", flush=True)
            next_notice = time.monotonic() + 20
        time.sleep(1)
    return False


def wait_for_ui(process: subprocess.Popen, url: str, timeout: float = 60) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urlopen(url + "/_stcore/health", timeout=2) as response:
                if response.status == 200 and response.read().strip() == b"ok":
                    return True
        except (OSError, HTTPError, URLError):
            pass
        time.sleep(0.5)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=("bm25", "dense", "hybrid"), help="Override .env retrieval mode for this run")
    parser.add_argument("--bm25", action="store_true", help="Start keyword search immediately, without a model download")
    parser.add_argument("--no-browser", action="store_true", help="Print the address without opening a browser")
    parser.add_argument("--ui-port", type=int, default=8501, help="Local web interface port (default: 8501)")
    parser.add_argument("--startup-timeout", type=float, default=600, help="Seconds allowed for first semantic startup")
    args = parser.parse_args()
    if not 1 <= args.ui_port <= 65535 or args.startup_timeout <= 0:
        parser.error("Use a valid UI port and a positive startup timeout.")
    if args.bm25 and args.method not in (None, "bm25"):
        parser.error("Use either --bm25 or --method, or choose --method bm25.")
    os.chdir(ROOT)
    try:
        from dotenv import load_dotenv
    except ImportError:
        print("Project dependencies are missing. Run 1-SETUP.cmd first.", flush=True)
        return 1
    load_dotenv(ROOT / ".env")
    mcp_url, port = mcp_address(os.getenv("MCP_URL", "http://127.0.0.1:8000/mcp"))
    if port == args.ui_port:
        raise ValueError("The policy server and web interface need different ports.")
    require_free_port(port, "Policy server")
    require_free_port(args.ui_port, "Web interface")
    method = "bm25" if args.bm25 else (args.method or os.getenv("RETRIEVAL_METHOD", "dense").strip().lower())
    if method not in ("bm25", "dense", "hybrid"):
        raise ValueError("RETRIEVAL_METHOD must be bm25, dense, or hybrid in .env.")
    env = os.environ.copy()
    env.update({"MCP_URL": mcp_url, "RETRIEVAL_METHOD": method, "PYTHONUNBUFFERED": "1"})
    server = ui = None
    try:
        print(f"Starting PolicyDesk with {method} retrieval...", flush=True)
        if method != "bm25":
            print("The first launch downloads MiniLM. If it fails, this launcher will try BM25 keyword search.", flush=True)
        command = ["-m", "policydesk.server", "--port", str(port)]
        server = start(command + (["--dense"] if method != "bm25" else []), env)
        ready = wait_for_mcp(server, mcp_url, args.startup_timeout if method != "bm25" else 60)
        if not ready and method != "bm25":
            stop(server)
            print("\nSemantic startup failed or timed out. Starting BM25 keyword search instead.", flush=True)
            print("The interface will select BM25. Dense/hybrid are unavailable in this run.", flush=True)
            print("Check the error above, then restart after resolving it. Your .env has not been changed.\n", flush=True)
            method = "bm25"
            env["RETRIEVAL_METHOD"] = method
            server = start(command, env)
            ready = wait_for_mcp(server, mcp_url, 60)
        if not ready:
            raise RuntimeError("The policy server could not start. See the error above; rerun 1-SETUP.cmd if dependencies are missing.")
        print("Policy server ready; both MCP tools are available.", flush=True)
        ui_url = f"http://127.0.0.1:{args.ui_port}"
        ui = start(["-m", "streamlit", "run", "app.py", "--server.address=127.0.0.1",
                    f"--server.port={args.ui_port}", "--server.headless=true", "--browser.gatherUsageStats=false"], env)
        if not wait_for_ui(ui, ui_url):
            raise RuntimeError("The web interface could not start. See the Streamlit error above.")
        print(f"\nPolicyDesk is ready: {ui_url}", flush=True)
        print(f"Retrieval mode: {method}. Keep this window open; Ctrl+C stops both services.", flush=True)
        if not os.getenv("GROQ_API_KEY", "").strip():
            print("No Groq key is configured. Search passages only is enabled by default.", flush=True)
        if not args.no_browser:
            try:
                webbrowser.open(ui_url)
            except webbrowser.Error:
                print("Open the address above in your browser.", flush=True)
        while True:
            if server.poll() is not None or ui.poll() is not None:
                raise RuntimeError("A PolicyDesk service stopped. See the error above, then restart 2-START.cmd.")
            time.sleep(1)
    finally:
        stop(ui)
        stop(server)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nPolicyDesk stopped.", flush=True)
        raise SystemExit(0)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"\n{exc}", flush=True)
        raise SystemExit(1)
