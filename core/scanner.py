from concurrent.futures import ThreadPoolExecutor
import socket

def obter_subrede_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip_local = s.getsockname()[0]
        s.close()
        return ".".join(ip_local.split(".")[:3])
    except Exception:
        return "192.168.100"

def verificar_camera_yoosee(ip):
    try:
        with socket.create_connection((ip, 554), timeout=0.7) as s:
            s.settimeout(0.8)
            s.sendall(f"OPTIONS rtsp://{ip}:554/onvif1 RTSP/1.0\r\nCSeq: 1\r\n\r\n".encode())
            resp = s.recv(512).decode(errors="ignore")
            if "USER_CMD_SET" in resp or "RTSP/1.0" in resp:
                return ip
    except Exception:
        pass
    return None

def escanear_rede_local():
    prefixo = obter_subrede_local()
    candidatos = [f"{prefixo}.{i}" for i in range(1, 255)]
    with ThreadPoolExecutor(max_workers=64) as ex:
        encontrados = [res for res in ex.map(verificar_camera_yoosee, candidatos) if res]
    return sorted(encontrados, key=lambda x: int(x.split(".")[-1]))
