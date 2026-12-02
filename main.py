from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, os, subprocess, threading, webbrowser, webview
from core.config import VERSAO_APP, caminho_recurso, carregar_dados, pasta_base, salvar_dados
from core.scanner import escanear_rede_local
from core.stream_engine import StreamEngine, obter_porta_livre

DADOS = carregar_dados()
ENGINE = StreamEngine()

def sincronizar_streams():
    if not ENGINE.esta_instalado():
        return
    ENGINE.iniciar()
    senha_global = DADOS.get("senha_global", "")
    for ip, cam in DADOS["cameras"].items():
        if cam.get("online"):
            ENGINE.registrar_camera(cam["id"], ip, cam.get("senha") or senha_global, cam.get("caminho") or "/onvif1")

def executar_varredura():
    encontrados = set(escanear_rede_local())
    for ip, cam in DADOS["cameras"].items():
        cam["online"] = ip in encontrados
    for ip in encontrados:
        if ip not in DADOS["cameras"]:
            DADOS["cameras"][ip] = {
                "id": f"cam_{ip.replace('.', '_')}", "ip": ip,
                "nome": f"Câmera (.{ip.split('.')[-1]})", "senha": "",
                "caminho": "/onvif1", "visivel": True, "online": True
            }
    salvar_dados(DADOS)
    sincronizar_streams()

class AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args): pass

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            with open(caminho_recurso(os.path.join("ui", "index.html")), "rb") as f:
                self.wfile.write(f.read())
        elif self.path == "/api/state":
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
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        if self.path == "/api/password":
            DADOS["senha_global"] = body.get("senha", "")
            salvar_dados(DADOS); sincronizar_streams()
        elif self.path == "/api/cam_config":
            ip = body.get("ip")
            if ip in DADOS["cameras"]:
                DADOS["cameras"][ip]["senha"] = body.get("senha", "")
                DADOS["cameras"][ip]["caminho"] = body.get("caminho", "/onvif1")
                salvar_dados(DADOS); sincronizar_streams()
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
        self.send_response(200)
        self.end_headers()

class WindowApi:
    def abrir_link_externo(self, url):
        webbrowser.open(url)

    def abrir_pasta_app(self):
        pasta = pasta_base()
        if os.name == "nt":
            os.startfile(pasta)
        else:
            subprocess.Popen(["xdg-open", pasta])

def main():
    ENGINE.iniciar()
    executar_varredura()
    porta_web = obter_porta_livre()
    servidor = ThreadingHTTPServer(("127.0.0.1", porta_web), AppHandler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    webview.create_window(
        title=f"Yoosee Viewer {VERSAO_APP}", url=f"http://127.0.0.1:{porta_web}/",
        width=1180, height=760, min_size=(760, 520), js_api=WindowApi()
    )
    webview.start()
    ENGINE.encerrar()
    os._exit(0)

if __name__ == "__main__":
    main()
