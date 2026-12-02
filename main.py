from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, os, shutil, subprocess, threading, time, webbrowser
from core.config import VERSAO_APP, caminho_recurso, carregar_dados, pasta_base, salvar_dados
from core.scanner import escanear_rede_local
from core.stream_engine import StreamEngine, obter_porta_livre

DADOS = carregar_dados()
ENGINE = StreamEngine()
ULTIMO_PING = time.time()


def sincronizar_streams():
    if not ENGINE.esta_instalado():
        return
    ENGINE.iniciar()
    senha_global = DADOS.get("senha_global", "")
    for ip, cam in DADOS["cameras"].items():
        if cam.get("online"):
            ENGINE.registrar_camera(
                cam["id"], ip, cam.get("senha") or senha_global, cam.get("caminho") or "/onvif1"
            )


def executar_varredura():
    encontrados = set(escanear_rede_local())
    for ip, cam in DADOS["cameras"].items():
        cam["online"] = ip in encontrados
    for ip in encontrados:
        if ip not in DADOS["cameras"]:
            DADOS["cameras"][ip] = {
                "id": f"cam_{ip.replace('.', '_')}",
                "ip": ip,
                "nome": f"Câmera (.{ip.split('.')[-1]})",
                "senha": "",
                "caminho": "/onvif1",
                "visivel": True,
                "online": True,
            }
    salvar_dados(DADOS)
    sincronizar_streams()


class AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        global ULTIMO_PING
        if self.path == "/":
            ULTIMO_PING = time.time()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            with open(caminho_recurso(os.path.join("ui", "index.html")), "rb") as f:
                self.wfile.write(f.read())
        elif self.path == "/api/state":
            ULTIMO_PING = time.time()
            pronto = ENGINE.esta_instalado()
            if pronto and not ENGINE.processo:
                sincronizar_streams()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            payload = {
                "versao": VERSAO_APP,
                "go2rtc_port": ENGINE.porta,
                "go2rtc_pronto": pronto,
                "dados": DADOS,
            }
            self.wfile.write(json.dumps(payload).encode("utf-8"))
        elif self.path == "/api/ping":
            ULTIMO_PING = time.time()
            self.send_response(200)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        global ULTIMO_PING
        ULTIMO_PING = time.time()
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        if self.path == "/api/password":
            DADOS["senha_global"] = body.get("senha", "")
            salvar_dados(DADOS)
            sincronizar_streams()
        elif self.path == "/api/cam_config":
            ip = body.get("ip")
            if ip in DADOS["cameras"]:
                DADOS["cameras"][ip]["senha"] = body.get("senha", "")
                DADOS["cameras"][ip]["caminho"] = body.get("caminho", "/onvif1")
                salvar_dados(DADOS)
                sincronizar_streams()
        elif self.path == "/api/toggle":
            ip = body.get("ip")
            if ip in DADOS["cameras"]:
                DADOS["cameras"][ip]["visivel"] = bool(body.get("visivel", True))
                salvar_dados(DADOS)
        elif self.path == "/api/rename":
            ip = body.get("ip")
            nome = body.get("nome", "").strip()
            if ip in DADOS["cameras"] and nome:
                DADOS["cameras"][ip]["nome"] = nome
                salvar_dados(DADOS)
        elif self.path == "/api/scan":
            executar_varredura()
        elif self.path == "/api/open_folder":
            pasta = pasta_base()
            if os.name == "nt":
                os.startfile(pasta)
            else:
                subprocess.Popen(["xdg-open", pasta])
        elif self.path == "/api/shutdown":
            self.send_response(200)
            self.end_headers()
            ENGINE.encerrar()
            os._exit(0)
        self.send_response(200)
        self.end_headers()


def abrir_janela_app(url):
    candidatos = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge"),
        shutil.which("chrome"),
    ]
    for exe in candidatos:
        if exe and os.path.exists(exe):
            subprocess.Popen([exe, f"--app={url}", "--window-size=1180,760"])
            return
    webbrowser.open(url)


def vigiar_fechamento():
    while True:
        time.sleep(3)
        if time.time() - ULTIMO_PING > 12:
            ENGINE.encerrar()
            os._exit(0)


def main():
    ENGINE.iniciar()
    executar_varredura()
    porta_web = obter_porta_livre()
    servidor = ThreadingHTTPServer(("127.0.0.1", porta_web), AppHandler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()

    url = f"http://127.0.0.1:{porta_web}/"
    abrir_janela_app(url)
    threading.Thread(target=vigiar_fechamento, daemon=True).start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        ENGINE.encerrar()


if __name__ == "__main__":
    main()
