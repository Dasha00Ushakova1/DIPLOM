import ipaddress, socket
from urllib.parse import urlparse

ALLOWED_SCHEMES = {"http", "https"}

def validate_url(url: str) -> str:
    p = urlparse(url.strip())
    if p.scheme not in ALLOWED_SCHEMES or not p.hostname:
        raise ValueError("Некорректный URL (только http/https)")
    # резолвим все IP хоста и проверяем, что ни один не приватный
    try:
        infos = socket.getaddrinfo(p.hostname, None)
    except socket.gaierror:
        raise ValueError("Хост не резолвится")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast):
            raise ValueError("Запрещённый адрес (внутренняя сеть)")
    return p.geturl()
