import socket
import threading
import time

import uvicorn
import webview

from stratadb.server import app


_active_window = None


class BackgroundUvicorn(uvicorn.Server):
    def install_signal_handlers(self):
        pass


class DesktopBridge:
    def pick_ca_cert(self) -> str:
        if _active_window is None:
            return ""
        dialog_type = (
            webview.FileDialog.OPEN
            if hasattr(webview, "FileDialog")
            else webview.OPEN_DIALOG
        )
        result = _active_window.create_file_dialog(
            dialog_type,
            allow_multiple=False,
            file_types=(
                "Certificate Files (*.pem;*.crt;*.cer)",
                "All Files (*.*)",
            ),
        )
        if result and len(result) > 0:
            return str(result[0])
        return ""


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_for_server(port: int, timeout: float = 10.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                return
        except OSError:
            time.sleep(0.05)
    raise RuntimeError("Strata backend server failed to start in time.")


def main() -> None:
    global _active_window

    port = find_free_port()

    config = uvicorn.Config(
        app=app,
        host="127.0.0.1",
        port=port,
        log_config=None,
        access_log=False,
    )
    server = BackgroundUvicorn(config)
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    wait_for_server(port)

    bridge = DesktopBridge()
    _active_window = webview.create_window(
        title="Strata — Database Migration Studio",
        url=f"http://127.0.0.1:{port}",
        width=1240,
        height=840,
        min_size=(960, 700),
        background_color="#0d1117",
        js_api=bridge,
    )

    try:
        webview.start(gui="edgechromium")
    finally:
        _active_window = None
        server.should_exit = True
        server_thread.join(timeout=3.0)