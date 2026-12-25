"""PiVision8 direct: one NCNN owner thread, bounded admission, persistent HTTP.
Uses unmodified V5 graph conversion and detector. No ROS or motor writes.
"""
import json, os, queue, threading, time, traceback, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import Future
import cv2
import numpy as np
import ncnn
from io import BytesIO
from PIL import Image
from fast_ncnn import Detector
from bundle import load_bundle

BASE = Path(__file__).resolve().parent
HOST = '127.0.0.1:18778'
CLOCK = time.perf_counter
CFG = {'4T-direct': (4, True, False, None), '4T-attente0': (4, True, True, 0),
       '4T': (4, False, True, None), '3T': (3, False, True, None), '3T-attente0': (3, True, True, 0),
       '4T-direct0': (4, True, False, 0), '3T-direct0': (3, True, False, 0), '3T-direct': (3, True, False, None), '2T': (2, False, True, None)}
STATE = {'v': 8, 'ready': False, 'progress': 'Préparation des modèles', 'models': {}, 'configs': list(CFG)}
SLOTS = threading.BoundedSemaphore(2)
JOBS = queue.Queue(maxsize=2)


def ms(t): return (CLOCK()-t)*1000

def temperature():
    try: return int(Path('/sys/class/thermal/thermal_zone0/temp').read_text())/1000
    except (OSError, ValueError): return None


class Engine:
    def __init__(self, models):
        self.models = models
        self.key = None
        self.det = self.blob = self.ws = None
        self.sample = cv2.imread(str(BASE/'exemple.jpg'))
        if self.sample is None: raise ValueError('Image exemple V5 invalide')

    def select(self, key):
        if key == self.key: return 0.0
        start = CLOCK()
        self.key = None
        # Destroy detector before its external allocators.
        self.det = None
        self.blob = self.ws = None
        width, cfg = key
        nt, cache, sgemm, block = CFG[cfg]
        d = Detector(self.models[width], nt, sgemm=sgemm, blocktime=block)
        if cache:
            self.blob = ncnn.UnlockedPoolAllocator()
            self.ws = ncnn.PoolAllocator()
            d.net.opt.blob_allocator = self.blob
            d.net.opt.workspace_allocator = self.ws
        self.det = d
        for _ in range(4): d.predict(self.sample)
        self.key = key
        return ms(start)

    def infer(self, item):
        arrival, body, w, cfg, fmt, jw, jh = item
        begin = CLOCK()
        switch = self.select((w,cfg))
        t = CLOCK()
        if fmt == 'jpeg':
            with Image.open(BytesIO(body)) as im:
                if im.format != 'JPEG' or im.size != (jw,jh): raise ValueError('Dimensions JPEG invalides')
            frame = cv2.imdecode(np.frombuffer(body,np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
            if frame is None or frame.shape[:2] != (jh,jw): raise ValueError('Dimensions JPEG invalides')
        else:
            frame = cv2.cvtColor(np.frombuffer(body,np.uint8).reshape(jh,jw,4),cv2.COLOR_RGBA2BGR)
        decode = ms(t)
        t = CLOCK()
        boxes = self.det.predict(frame)
        compute = ms(t)
        return {'boxes':boxes,'ms':compute,'decode':decode,'queue':(begin-arrival)*1000,
                'switch':switch,'work':decode+compute,'server':ms(arrival), 'width':int(w),
                'height':self.det.h,'name':cfg,'threads':CFG[cfg][0],'workers':1}


def owner(folder):
    try:
        cv2.setNumThreads(1)
        bundle = BASE / 'pivision.zip'
        if bundle.exists():
            models = load_bundle(bundle, folder)
        else:
            from essais import SRC, convert
            from profils import derive
            root = Path(folder)/'rect_ncnn_model'
            convert(SRC,root)
            models = {'320':root}
            for w in (288,256):
                try: models[str(w)] = derive(root,w,folder)
                except (ValueError,OSError) as exc: print('Profil ignoré',w,exc,flush=True)
        engine = Engine(models)
        default = '256' if '256' in models else '320'
        engine.select((default,'4T-direct'))
        STATE.update(models={k:{'width':int(k),'height':{'320':256,'288':224,'256':192}[k]} for k in models},ready=True,progress='Prêt · ZIP PiVision 8' if bundle.exists() else 'Prêt · référence')
        print('PiVision8 prêt :',list(models),flush=True)
        while True:
            job = JOBS.get()
            if job is None: break
            item, fut = job
            try: fut.set_result(engine.infer(item))
            except Exception as exc:
                traceback.print_exc()
                fut.set_exception(exc)
            finally: SLOTS.release()
    except Exception as exc:
        traceback.print_exc()
        STATE.update(ready=False,progress=f'Échec initialisation : {exc}')


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True
    wbufsize = 65536
    timeout = 30
    def log_message(self,*args): pass
    def allowed(self):
        return self.headers.get('Host') == HOST and self.headers.get('Origin','http://'+HOST) == 'http://'+HOST
    def send(self, code, body, mime='application/json'):
        self.send_response(code)
        for k,v in [('Content-Type',mime),('Content-Length',str(len(body))),('Cache-Control','no-store'),
                    ('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),
                    ('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' blob:; media-src 'self' blob:; frame-ancestors 'none'")]:
            self.send_header(k,v)
        if self.close_connection: self.send_header('Connection','close')
        self.end_headers()
        try: self.wfile.write(body); self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError): self.close_connection=True
    def obj(self, code, obj): self.send(code,json.dumps(obj,allow_nan=False).encode())
    def do_GET(self):
        if not self.allowed(): return self.obj(403,{'error':'Accès local uniquement'})
        if self.path=='/status': return self.obj(200,{**STATE,'temp':temperature()})
        if self.path=='/ping': return self.obj(200,{'ok':True})
        files={'/':('index.html','text/html; charset=utf-8'),'/live.js':('live.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/sample.jpg':('exemple.jpg','image/jpeg')}
        if self.path in files:
            name,mime=files[self.path]; return self.send(200,(BASE/name).read_bytes(),mime)
        return self.obj(404,{'error':'Introuvable'})
    def do_POST(self):
        if not self.allowed() or self.path!='/infer' or self.headers.get('X-Vision')!='8':
            self.close_connection=True; return self.obj(403,{'error':'Requête refusée'})
        request_start=CLOCK()
        try:
            n=int(self.headers.get('Content-Length','0')); w=self.headers['X-Profile']; cfg=self.headers['X-Config']
            jw=int(self.headers['X-Width']); jh=int(self.headers['X-Height']); fmt=self.headers['X-Format']
            if not STATE['ready'] or w not in STATE['models'] or cfg not in CFG: raise ValueError('Profil indisponible')
            if not 32<=jw<=960 or not 32<=jh<=960 or not 1<=n<=4_000_000: raise ValueError('Taille invalide')
            if fmt=='rgba':
                if n!=jw*jh*4 or self.headers.get_content_type()!='application/octet-stream': raise ValueError('RGBA invalide')
            elif fmt!='jpeg' or self.headers.get_content_type()!='image/jpeg': raise ValueError('Format invalide')
            body_start=CLOCK()
            body=self.rfile.read(n)
            body_ms=ms(body_start)
            # Linux per-socket ACK hint; no system-wide networking changes.
            if hasattr(socket,"TCP_QUICKACK"):
                try: self.connection.setsockopt(socket.IPPROTO_TCP,socket.TCP_QUICKACK,1)
                except OSError: pass
            if len(body)!=n: raise ValueError('Image incomplète')
        except (ValueError,TypeError,OSError) as exc:
            self.close_connection=True; return self.obj(400,{'error':str(exc)})
        arrival=CLOCK()
        if not SLOTS.acquire(False): return self.obj(503,{'error':'File pleine : image abandonnée'})
        fut=Future()
        try: JOBS.put_nowait(((arrival,body,w,cfg,fmt,jw,jh),fut))
        except queue.Full:
            SLOTS.release(); return self.obj(503,{'error':'File pleine'})
        try: out=fut.result(timeout=30)
        except Exception as exc: return self.obj(502,{'error':str(exc) or 'Calcul indisponible'})
        out.update(body_read=body_ms, handler=ms(request_start), post_worker=ms(arrival)-out['server'])
        return self.obj(200,out)


def main():
    with TemporaryDirectory() as folder, Server(('0.0.0.0',8778),Handler) as server:
        worker=threading.Thread(target=owner,args=(folder,),daemon=True); worker.start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass
        finally:
            # Never enqueue shutdown ahead of admitted work.
            if worker.is_alive():
                try: JOBS.put(None,timeout=2)
                except queue.Full: pass
                worker.join(timeout=3)

if __name__=='__main__': main()
