import atexit, os, socket, subprocess, tempfile, time, urllib.parse, urllib.request
from core.config import pasta_base

def obter_porta_livre():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

class StreamEngine:
    def __init__(self):
        self.porta = obter_porta_livre()
        self.processo = None

    def caminho_executavel(self):
        return os.path.join(pasta_base(), "go2rtc_win64.exe")

    def esta_instalado(self):
        return os.path.exists(self.caminho_executavel())

    def iniciar(self):
        if self.processo and self.processo.poll() is None:
            return True
        exe_path = self.caminho_executavel()
        if not os.path.exists(exe_path):
            return False
        cfg_path = os.path.join(tempfile.gettempdir(), f"go2rtc_yv_{self.porta}.yaml")
        with open(cfg_path, "w", encoding="utf-8") as f:
            f.write(f'api:\n  listen: "127.0.0.1:{self.porta}"\n  origin: "*"\n')
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.processo = subprocess.Popen(
            [exe_path, "-config", cfg_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags
        )
        atexit.register(self.encerrar)
        time.sleep(1.0)
        return True

    def registrar_camera(self, cam_id, ip, senha, caminho="/onvif1"):
        if not self.esta_instalado():
            return False
        senha_cod = urllib.parse.quote(senha, safe="")
        rtsp_url = f"rtsp://admin:{senha_cod}@{ip}:554{caminho}"
        api_url = f"http://127.0.0.1:{self.porta}/api/streams?name={urllib.parse.quote(cam_id)}&src={urllib.parse.quote(rtsp_url)}"
        try:
            with urllib.request.urlopen(urllib.request.Request(api_url, method="PUT"), timeout=3):
                return True
        except Exception:
            return False

    def encerrar(self):
        if self.processo and self.processo.poll() is None:
            self.processo.terminate()
