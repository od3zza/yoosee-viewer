# Reservado para implementacao futura (v0.2+)
import base64, socket
CODIGOS_PTZ = {"up": 0, "down": 1, "left": 2, "right": 3, "stop": 4}

def enviar_ptz(ip, direcao, senha, usuario="admin", caminho="/onvif1"):
    if direcao not in CODIGOS_PTZ:
        return False
    auth = base64.b64encode(f"{usuario}:{senha}".encode()).decode()
    corpo = f"ptz_ctrl: {CODIGOS_PTZ[direcao]}\r\n"
    pacote = (
        f"USER_CMD_SET rtsp://{ip}:554{caminho} RTSP/1.0\r\nCSeq: 1\r\n"
        f"Authorization: Basic {auth}\r\nContent-Type: text/parameters\r\n"
        f"Content-Length: {len(corpo)}\r\n\r\n{corpo}"
    )
    try:
        with socket.create_connection((ip, 554), timeout=2.0) as s:
            s.sendall(pacote.encode())
            return "200 OK" in s.recv(512).decode(errors="ignore")
    except Exception:
        return False
