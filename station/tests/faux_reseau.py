"""De faux appareils pour les essais, sur cet ordinateur seulement (127.0.0.2) : un téléphone, une caméra ONVIF motorisée avec son mot de passe, un film RTSP."""
import base64, hashlib, json, re, socket, struct, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
import cv2, numpy as np

def image(n=0, l=640, h=480):
    """Une image qui change : son numéro est écrit en gros carrés, pour savoir laquelle est arrivée."""
    i = np.full((h, l, 3), (120, 90, 60), np.uint8); i[::8] += 20
    for k in range(8): i[20:60, 20 + 40 * k:52 + 40 * k] = 255 if n >> k & 1 else 0
    return i
def numero(i): return sum(1 << k for k in range(8) if i[40, 36 + 40 * k].mean() > 128)
def jpg(n=0, l=640, h=480): return cv2.imencode(".jpg", image(n, l, h), [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()

class Serveur:
    """Un serveur web sur un port libre. repondre(requête) rend (code, entêtes, octets), ou écrit lui-même un film."""
    def __init__(self, repondre, port=0, hote="127.0.0.2"):
        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(s, *a): pass
            def do_GET(s, corps=b""):
                r = repondre(s, corps)
                if r is None: s.close_connection = True; return
                code, e, o = r; s.send_response(code)
                for k, v in e: s.send_header(k, v)
                s.send_header("Content-Length", str(len(o))); s.end_headers(); s.wfile.write(o)
            def do_POST(s): s.do_GET(s.rfile.read(int(s.headers.get("Content-Length") or 0)))
        class Discret(ThreadingHTTPServer):
            daemon_threads = True
            def handle_error(s, *a): pass  # une station qui coupe le film n'est pas une panne
        self.s = Discret((hote, port), H); self.port = self.s.server_address[1]; threading.Thread(target=self.s.serve_forever, args=(.05,), daemon=True).start()
    def fermer(self): self.s.shutdown(); self.s.server_close()

def film(s, borne="Ba4oTvQMY8ew04N8dcnM", taille=True, ips=30, vie=lambda: True):
    """Un film MJPEG, avec ou sans la taille de chaque image."""
    s.send_response(200); s.send_header("Content-Type", f"multipart/x-mixed-replace;boundary={borne}"); s.end_headers(); n = 0
    try:
        while vie():
            o = jpg(n % 256); s.wfile.write(f"--{borne}\r\nContent-Type: image/jpeg\r\n{f'Content-Length: {len(o)}{chr(13)}{chr(10)}' if taille else ''}\r\n".encode() + o + b"\r\n"); s.wfile.flush(); n += 1; time.sleep(1 / ips)
    except OSError: pass

class Telephone:
    """L'application IP Webcam : film, photo, état et réglages. Avec un mot de passe si on veut."""
    def __init__(self, nom="", secret="", port=0, hote="127.0.0.2"): self.nom, self.secret, self.demandes, self.v, self.vivant, self.refus = nom, secret, [], dict(torch="off", ffc="off", quality="50", focusmode="continuous-video", video_size="1920x1080", exposure="0", whitebalance="auto", zoom="0", night_vision="off", ftp_password="rien"), True, 0; self.s = Serveur(self.repondre, port, hote); self.port = self.s.port
    def repondre(self, s, corps):
        if self.nom and s.headers.get("Authorization") != "Basic " + base64.b64encode(f"{self.nom}:{self.secret}".encode()).decode(): self.refus += 1; return 401, [("WWW-Authenticate", 'Basic realm="IP Webcam"')], b""
        u = urlsplit(s.path); q = parse_qs(u.query); self.demandes.append(s.path)
        if u.path == "/video": return film(s, vie=lambda: self.vivant)
        if u.path in ("/shot.jpg", "/photo.jpg"): return 200, [("Content-Type", "image/jpeg")], jpg(7)
        if u.path == "/status.json": return 200, [("Content-Type", "application/json")], json.dumps(dict(video_connections=0, curvals=self.v) | (dict(avail=dict(focusmode=["auto", "macro", "continuous-video"], video_size=["1920x1080", "1280x720", "640x480"], exposure=[str(k) for k in range(-4, 5)], whitebalance=["auto", "daylight"])) if "show_avail" in q else {})).encode()
        if u.path in ("/enabletorch", "/disabletorch"): self.v["torch"] = "on" if u.path[1] == "e" else "off"; return 200, [], b"Ok"
        if u.path == "/ptz": self.v["zoom"] = q["zoom"][0]; return 200, [], b"Ok"
        if u.path.startswith("/settings/"): k = u.path[10:]; self.v[k] = q["set"][0]; return 200, [], b"Ok"
        return 404, [], b"rien"
    def fermer(self): self.vivant = False; self.s.fermer()

class Onvif:
    """Une caméra ONVIF : deux films, réglages d'image, zoom et mouvement. Son horloge est en retard d'une heure, comme souvent, et elle donne une adresse intérieure."""
    def __init__(self, nom="admin", secret="Essai-1", rtsp=554, port=0): self.nom, self.secret, self.rtsp, self.ordres, self.refus, self.image = nom, secret, rtsp, [], 0, dict(Brightness="50", Mode="AUTO", IrCutFilter="AUTO"); self.s = Serveur(self.repondre, port); self.port = self.s.port
    def fermer(self): self.s.fermer()
    def repondre(self, s, corps):
        t = corps.decode(); r = lambda x, code=200: (code, [("Content-Type", "application/soap+xml")], f'<?xml version="1.0"?><SOAP-ENV:Envelope xmlns:SOAP-ENV="http://www.w3.org/2003/05/soap-envelope" xmlns:tt="http://www.onvif.org/ver10/schema" xmlns:t="x"><SOAP-ENV:Body>{x}</SOAP-ENV:Body></SOAP-ENV:Envelope>'.encode())
        if not s.path.startswith("/onvif/"): return 404, [], b"page de la camera"
        if "GetSystemDateAndTime" in t:
            g = time.gmtime(time.time() - 3600); return r(f"<t:GetSystemDateAndTimeResponse><t:SystemDateAndTime><tt:UTCDateTime><tt:Time><tt:Hour>{g.tm_hour}</tt:Hour><tt:Minute>{g.tm_min}</tt:Minute><tt:Second>{g.tm_sec}</tt:Second></tt:Time><tt:Date><tt:Year>{g.tm_year}</tt:Year><tt:Month>{g.tm_mon}</tt:Month><tt:Day>{g.tm_mday}</tt:Day></tt:Date></tt:UTCDateTime></t:SystemDateAndTime></t:GetSystemDateAndTimeResponse>")
        k = lambda n: (m := re.search(rf"<{n}[^>]*>([^<]*)</{n}>", t)) and m[1]; d = k("Created") or ""
        bon = k("Username") == self.nom and k("Password") == base64.b64encode(hashlib.sha1(base64.b64decode(k("Nonce") or "") + d.encode() + self.secret.encode()).digest()).decode() and abs(time.mktime(time.strptime(d, "%Y-%m-%dT%H:%M:%SZ")) - time.mktime(time.gmtime(time.time() - 3600))) < 30
        if not bon: self.refus += 1; return r("<SOAP-ENV:Fault><SOAP-ENV:Code><SOAP-ENV:Value>SOAP-ENV:Sender</SOAP-ENV:Value><SOAP-ENV:Subcode><SOAP-ENV:Value>ter:NotAuthorized</SOAP-ENV:Value></SOAP-ENV:Subcode></SOAP-ENV:Code></SOAP-ENV:Fault>", 400)
        ici = "http://10.99.99.99:" + str(self.port)
        if "GetCapabilities" in t: return r("<t:R><t:Capabilities>" + "".join(f"<tt:{x}><tt:XAddr>{ici}/onvif/{x}</tt:XAddr></tt:{x}>" for x in ("Media", "PTZ", "Imaging")) + "</t:Capabilities></t:R>")
        if "GetDeviceInformation" in t: return r("<t:R><t:Manufacturer>Essai</t:Manufacturer><t:Model>PTZ-4K</t:Model></t:R>")
        if "GetProfiles" in t: return r("<t:R>" + "".join(f'<t:Profiles token="{a}"><tt:Name>{n}</tt:Name><tt:VideoSourceConfiguration><tt:SourceToken>src0</tt:SourceToken></tt:VideoSourceConfiguration><tt:VideoEncoderConfiguration><tt:Encoding>JPEG</tt:Encoding><tt:Resolution><tt:Width>{l}</tt:Width><tt:Height>{h}</tt:Height></tt:Resolution></tt:VideoEncoderConfiguration><tt:PTZConfiguration token="p"/></t:Profiles>' for a, n, l, h in (("petit", "Petit", 320, 240), ("grand", "Grand", 640, 480))) + "</t:R>")
        if "GetStreamUri" in t: return r(f"<t:R><t:MediaUri><tt:Uri>rtsp://10.99.99.99:{self.rtsp}/{k('ProfileToken')}</tt:Uri></t:MediaUri></t:R>")
        if "GetImagingSettings" in t: return r(f"<t:R><t:ImagingSettings><tt:Brightness>{self.image['Brightness']}</tt:Brightness><tt:Exposure><tt:Mode>{self.image['Mode']}</tt:Mode></tt:Exposure><tt:IrCutFilter>{self.image['IrCutFilter']}</tt:IrCutFilter></t:ImagingSettings></t:R>")
        if "GetOptions" in t: return r("<t:R><t:ImagingOptions><tt:Brightness><tt:Min>0</tt:Min><tt:Max>100</tt:Max></tt:Brightness><tt:Exposure><tt:Mode>AUTO</tt:Mode><tt:Mode>MANUAL</tt:Mode></tt:Exposure><tt:IrCutFilterModes>ON</tt:IrCutFilterModes><tt:IrCutFilterModes>OFF</tt:IrCutFilterModes><tt:IrCutFilterModes>AUTO</tt:IrCutFilterModes></t:ImagingOptions></t:R>")
        if "SetImagingSettings" in t:
            for x in self.image: self.image[x] = k(x) or self.image[x]
            return r("<t:R/>")
        if "GetPresets" in t: return r('<t:R><t:Preset token="1"><tt:Name>Porte avant</tt:Name></t:Preset></t:R>')
        for x in ("ContinuousMove", "Stop", "GotoPreset"):
            if "<" + x in t: self.ordres.append(x); return r("<t:R/>")
        return r("<SOAP-ENV:Fault><SOAP-ENV:Reason><SOAP-ENV:Text>inconnu</SOAP-ENV:Text></SOAP-ENV:Reason></SOAP-ENV:Fault>", 500)

class Rtsp:
    """Une caméra RTSP : mot de passe en Digest, film JPEG dans la même connexion (RFC 2326 et 2435)."""
    def __init__(self, chemins=("/petit", "/grand"), nom="admin", secret="Essai-1", port=0):
        self.chemins, self.nom, self.secret, self.vivant, self.demandes, self.refus = chemins, nom, secret, True, [], 0; self.s = socket.create_server(("127.0.0.2", port)); self.port = self.s.getsockname()[1]; threading.Thread(target=self._accueil, daemon=True).start()
    def fermer(self): self.vivant = False; self.s.close()
    def _accueil(self):
        while self.vivant:
            try: c, _ = self.s.accept()
            except OSError: return
            threading.Thread(target=self._servir, args=(c,), daemon=True).start()
    def _servir(self, c):
        t, n = b"", secrets_()
        try:
            while self.vivant:
                while b"\r\n\r\n" not in t:
                    if not (m := c.recv(4096)): return
                    t += m
                d, t = t.split(b"\r\n\r\n", 1); d = d.decode(); ordre, uri = d.split()[:2]; cseq = re.search(r"(?i)cseq:\s*(\d+)", d)[1]; ch = "/" + uri.split("//", 1)[-1].partition("/")[2]; self.demandes.append((ordre, ch))
                def rep(code, plus="", corps=""): c.sendall(f"RTSP/1.0 {code} X\r\nCSeq: {cseq}\r\n{plus}{f'Content-Length: {len(corps)}{chr(13)}{chr(10)}' if corps else ''}\r\n{corps}".encode())
                if ordre == "OPTIONS": rep(200, "Public: OPTIONS, DESCRIBE, SETUP, PLAY, TEARDOWN\r\n"); continue
                if self.nom:
                    a = re.search(r'(?i)authorization: digest .*?uri="([^"]*)".*?response="(\w+)"', d); H = lambda x: hashlib.md5(x.encode()).hexdigest()
                    if not a or a[2] != H(f"{H(f'{self.nom}:cam:{self.secret}')}:{n}:{H(f'{ordre}:{a[1]}')}"): self.refus += bool(a); rep(401, f'WWW-Authenticate: Digest realm="cam", nonce="{n}"\r\n'); continue
                if ordre == "DESCRIBE":
                    if ch.rstrip("/") not in self.chemins: rep(404); continue
                    rep(200, f"Content-Type: application/sdp\r\nContent-Base: {uri}/\r\n", "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=essai\r\nc=IN IP4 0.0.0.0\r\nt=0 0\r\nm=video 0 RTP/AVP 26\r\na=rtpmap:26 JPEG/90000\r\na=control:piste\r\n")
                elif ordre == "SETUP": rep(200, "Session: 42;timeout=60\r\nTransport: RTP/AVP/TCP;unicast;interleaved=0-1\r\n")
                elif ordre == "PLAY": rep(200, "Session: 42\r\nRange: npt=0.000-\r\n"); threading.Thread(target=self._film, args=(c, "petit" in ch), daemon=True).start()
                elif ordre == "TEARDOWN": rep(200); return
                else: rep(200, "Session: 42\r\n")
        except OSError: pass
        finally: c.close()
    def _film(self, c, petit):
        n = seq = 0; l, h = (320, 240) if petit else (640, 480)
        try:
            while self.vivant:
                o = jpg(n % 256, l, h); q = b"".join(o[m.start() + 5:m.start() + 69] for m in re.finditer(rb"\xff\xdb\x00\x43", o[:700])); a = o.index(b"\xff\xda"); a += 2 + struct.unpack(">H", o[a + 2:a + 4])[0]; corps, d = o[a:-2], 0
                while d < len(corps):
                    m = corps[d:d + 1300]; e = struct.pack(">B", 0) + struct.pack(">I", d)[1:] + bytes([1, 255, l // 8, h // 8]) + (struct.pack(">BBH", 0, 0, len(q)) + q if not d else b""); fin = d + len(m) >= len(corps)
                    p = struct.pack(">BBHII", 0x80, 26 | (0x80 if fin else 0), seq & 65535, n * 3000, 7) + e + m; c.sendall(b"$\0" + struct.pack(">H", len(p)) + p); d += len(m); seq += 1
                n += 1; time.sleep(1 / 30)
        except OSError: pass

def secrets_():
    import secrets; return secrets.token_hex(8)

class Annonce:
    """Une caméra qui répond à l'appel du réseau (WS-Discovery), sur cet ordinateur seulement."""
    def __init__(self, port):
        self.r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.r.bind(("127.0.0.2", 0)); self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); self.s.bind(("", 3702)); self.s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton("239.255.255.250") + socket.inet_aton("127.0.0.1")); self.port, self.vus = port, 0; threading.Thread(target=self._repondre, daemon=True).start()
    def _repondre(self):
        while True:
            try: d, a = self.s.recvfrom(65536)
            except OSError: return
            if a[0].startswith("127.") and b"NetworkVideoTransmitter" in d: self.vus += 1; self.r.sendto(f'<?xml version="1.0"?><E xmlns:d="d"><d:ProbeMatches><d:ProbeMatch><d:Scopes>onvif://www.onvif.org/name/Camera%20Essai onvif://www.onvif.org/hardware/PTZ-4K</d:Scopes><d:XAddrs>http://127.0.0.2:{self.port}/onvif/device_service</d:XAddrs></d:ProbeMatch></d:ProbeMatches></E>'.encode(), a)
    def fermer(self): self.s.close(); self.r.close()
