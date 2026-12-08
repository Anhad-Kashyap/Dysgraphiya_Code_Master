"""Native Python bridge used by the React desktop interface."""
from __future__ import annotations
import ipaddress, json, os, socket, subprocess, sys, threading
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
GAMES = {"game1": "games/Game1_Refined.py", "game2": "games/Game2_Refined.py", "game3": "games/Game3_Refined.py", "game4": "games/Game4_LetterBlaster.py"}

class DesktopBridge:
    def __init__(self):
        self._window = None
        self._pad = None
        self._pad_lock = threading.RLock()
    def bind_window(self, window): self._window = window
    def _status(self, message):
        if self._window:
            try: self._window.evaluate_js(f"window.dispatchEvent(new CustomEvent('python-status', {json.dumps({'detail': message})}))")
            except Exception: pass
    def generate_user_id(self):
        return {"ok": True, "userId": f"user_{datetime.now():%Y%m%d_%H%M%S}"}
    def start_writing_pad(self, options):
        from utils.writing_pad import PadServer
        with self._pad_lock:
            try:
                if self._pad is None:
                    self._pad = PadServer((options or {}).get('userId', ''), BASE_DIR / 'data_collection')
                return {**self._pad.connection_info(), **self._pad.session.snapshot()}
            except (ValueError, OSError) as error:
                return {'ok': False, 'message': f'Could not start writing pad: {error}'}
    def writing_pad_connection(self, options=None):
        with self._pad_lock:
            if not self._pad:
                return {'ok': False, 'message': 'Start a writing session first.'}
            try:
                return self._pad.connection_info((options or {}).get('address'))
            except (ValueError, OSError) as error:
                return {'ok': False, 'message': str(error)}
    def writing_pad_state(self, options=None):
        with self._pad_lock:
            if not self._pad:
                return {'ok': False, 'message': 'No writing session is running.'}
            return self._pad.session.snapshot(int((options or {}).get('after', 0)))
    def start_handwriting_game(self, options=None):
        with self._pad_lock:
            if not self._pad:
                return {'ok': False, 'message': 'Connect your phone or tablet from the dashboard first.'}
            if str((options or {}).get('userId','')).strip() != self._pad.session.metadata['user_id']:
                return {'ok': False, 'message': 'The tablet is paired to a different User ID. Restore that ID or start a new connection.'}
            try:
                return self._pad.session.start_game()
            except (ValueError, OSError, ImportError) as error:
                return {'ok': False, 'message': str(error)}
    def handwriting_result(self):
        with self._pad_lock:
            try:
                if not self._pad:
                    raise ValueError('No handwriting session is open.')
                return self._pad.session.result()
            except (ValueError, OSError) as error:
                return {'ok': False, 'message': str(error)}
    def export_handwriting_image(self):
        result = self.handwriting_result()
        if not result['ok']:
            return result
        if not self._window:
            return {'ok': False, 'message': 'Open the desktop app to save a copy.'}
        try:
            import webview
            import shutil
            chosen = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename=result['filename'], file_types=('PNG image (*.png)',))
            path = chosen[0] if isinstance(chosen,(list,tuple)) else chosen
            if not path:
                return {'ok': True, 'message': 'Save canceled; the original remains in the session folder.'}
            if Path(path).resolve() != Path(result['path']).resolve():
                shutil.copyfile(result['path'], path)
            return {'ok': True, 'message': f'Image saved: {path}'}
        except (OSError, ImportError) as error:
            return {'ok': False, 'message': str(error)}
    def share_handwriting_whatsapp(self):
        result = self.handwriting_result()
        if not result['ok']:
            return result
        import webbrowser
        try:
            if sys.platform == 'win32':
                subprocess.Popen(['explorer', '/select,', result['path']])
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', '-R', result['path']])
            else:
                subprocess.Popen(['xdg-open', str(Path(result['path']).parent)])
            webbrowser.open('https://web.whatsapp.com/')
            return {'ok': True, 'message': 'Select a recipient in WhatsApp, then attach the highlighted handwriting-sheet.png image. Nothing has been sent automatically.'}
        except OSError as error:
            return {'ok': False, 'message': str(error)}
    def stop_writing_pad(self):
        with self._pad_lock:
            if not self._pad:
                return {'ok': True, 'message': 'Writing pad is stopped.'}
            if self._pad.session.game_started and not self._pad.session.finished:
                return {'ok': False, 'message': 'Tap Finish & sync on the phone first so buffered strokes are saved. If the device is unavailable, use End interrupted session.'}
            return self._stop_pad()
    def interrupt_writing_pad(self):
        with self._pad_lock:
            return self._stop_pad()
    def _stop_pad(self):
        if not self._pad:
            return {'ok': True, 'message': 'Writing pad is stopped.'}
        folder = str(self._pad.session.directory)
        self._pad.stop()
        self._pad = None
        return {'ok': True, 'message': f'Received writing data saved to {folder}'}
    def close(self):
        with self._pad_lock:
            self._stop_pad()
    def test_esp32_connection(self, config):
        host = str((config or {}).get("host", "")).strip()
        try:
            ipaddress.ip_address(host); port = int((config or {}).get("port", 8080))
            if not 1 <= port <= 65535: raise ValueError
        except ValueError: return {"ok": False, "message": "Please enter a valid IP address and port number (1-65535)."}
        try:
            with socket.create_connection((host, port), timeout=5): pass
            return {"ok": True, "message": f"ESP32: Connected to {host}"}
        except OSError: return {"ok": False, "message": f"ESP32: Connection failed to {host}"}
    def browse_tutor_video(self):
        if not self._window: return {"ok": False, "path": ""}
        try:
            import webview
            dialog_type = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
            result = self._window.create_file_dialog(dialog_type, allow_multiple=False, file_types=("MP4 files (*.mp4)", "All files (*.*)"))
            path = result[0] if result else ""
            return {"ok": bool(path), "path": path}
        except Exception as error: return {"ok": False, "path": "", "message": str(error)}
    def launch_game(self, options):
        options = options or {}; game_id = str(options.get("gameId", "")); user_id = str(options.get("userId", "")).strip()
        if not user_id: return {"ok": False, "message": "Please enter a User ID or generate one before starting a game."}
        game_file = GAMES.get(game_id)
        if not game_file: return {"ok": False, "message": "Game file not found."}
        command = [sys.executable, str(BASE_DIR / game_file), "--user_id", user_id]
        host, port = str(options.get("esp32Host", "")).strip(), str(options.get("esp32Port", "")).strip()
        if host and game_id != "game4":
            command += ["--esp32_host", host]
            if port: command += ["--esp32_port", port]
        tutor_video = str(options.get("tutorVideo", "")).strip()
        if tutor_video and game_id == "game2": command += ["--tutor_video", tutor_video]
        try: process = subprocess.Popen(command, cwd=str(BASE_DIR))
        except OSError as error: return {"ok": False, "message": f"Failed to launch game: {error}"}
        def watch_game():
            code = process.wait(); self._status(f"Game completed successfully for user {user_id}" if code == 0 else f"Game exited with code {code}")
        threading.Thread(target=watch_game, daemon=True).start()
        return {"ok": True, "message": f"Launching game for user {user_id}..."}
    def open_data_reports(self):
        folder = BASE_DIR / "data_collection"
        if not folder.exists(): return {"ok": False, "message": "No data collection folder found. Run some games first!"}
        try:
            if sys.platform == "win32": os.startfile(folder)
            elif sys.platform == "darwin": subprocess.Popen(["open", str(folder)])
            else: subprocess.Popen(["xdg-open", str(folder)])
            return {"ok": True, "message": "Data reports opened"}
        except OSError as error: return {"ok": False, "message": str(error)}
    def export_data(self):
        try:
            subprocess.Popen([sys.executable, str(BASE_DIR / "utils" / "data_analyzer.py")], cwd=str(BASE_DIR))
            return {"ok": True, "message": "Data analysis tool launched"}
        except OSError: return {"ok": False, "message": "Data analysis tool not found. Check data_collection folder manually."}
