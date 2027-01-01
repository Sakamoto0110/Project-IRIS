"""Private, loopback-only launcher for the procedural character workshop."""
import argparse
import json
import os
import re
import shutil
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path
from recipe import ROOT, ART, check_id, load, validate
from generate import generate
from bundle import pack
import pixie_export
import sunburst_source

STUDIO = ROOT/'studio'
TYPES = {'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8',
         '.js':'text/javascript; charset=utf-8','.png':'image/png',
         '.glb':'model/gltf-binary','.blend':'application/octet-stream','.zip':'application/zip'}
FILES = {'preview':'preview.png','viewer':'pose.html','glb':'actor.glb','blend':'pose.blend'}

class Library:
    def __init__(self,root):
        self.root=root.resolve()
        self.root.mkdir(exist_ok=True,parents=True)
        self.lock=threading.RLock()
        self.status={'busy':False,'stage':'','id':'','error':''}

    def items(self):
        result=[]
        for actor in self.root.iterdir():
            if not actor.is_dir() or actor.name.startswith('.') or actor.is_symlink() or os.path.isjunction(actor):continue
            try:
                ident=check_id(actor.name)
                spec=load(actor/'recipe.json')
            except (ValueError,OSError):continue
            if spec['id']!=ident or not all((actor/k).is_file() for k in FILES.values()):continue
            urls={key:'files/'+ident+'/'+name for key,name in FILES.items()}
            urls['pack']='files/'+ident+'/'+ident+'.zip' if (actor/(ident+'.zip')).is_file() else None
            profiles={}
            for profile in pixie_export.PROFILES:
                path=actor/pixie_export.archive_name(ident, profile)
                if path.is_file() and not path.is_symlink():
                    profiles[profile]='files/'+ident+'/'+path.name
            urls['pixie']=profiles.get('original')
            urls['profiles']=profiles
            result.append(dict(id=ident,recipe=spec,**urls))
        return sorted(result,key=lambda r:(r['id']!='violeta-api',r['id']!='violeta',r['id']))

    def pixie(self, ident, profile='original'):
        folder = self.root/check_id(ident)
        if profile not in pixie_export.PROFILES:
            raise ValueError('Perfil de exportação inválido.')
        if folder.is_symlink() or os.path.isjunction(folder) or folder.resolve()!=folder or not folder.is_dir():
            raise ValueError('Personagem indisponível.')
        for name in ('recipe.json', 'actor.glb', ident+'.zip'):
            path = folder/name
            if path.is_symlink() or not path.is_file():
                raise ValueError('A personagem precisa de uma geração completa para exportar.')
        with self.lock:
            if self.status['busy']:raise RuntimeError('O estúdio está ocupado.')
            self.status={'busy':True,'stage':'Exportando para Pixie','id':ident,'error':''}
        try:
            archive = pixie_export.export(folder, profile)
            facts = pixie_export.verify(archive)['runtime']
            return dict(id=ident,url='files/'+ident+'/'+archive.name,bytes=archive.stat().st_size,
                        joints=facts['joints'],clips=facts['clips'])
        finally:
            with self.lock:self.status.update(busy=False,stage='')

    def start(self,spec):
        ident=spec['id']
        if spec.get('reference'):
            if not sunburst_source.SOURCE.is_file():
                raise ValueError('Missing local Sunburst texture. Choose a procedural outfit.')
            sunburst_source.source()
        with self.lock:
            if self.status['busy']:raise RuntimeError('Uma geração está em andamento.')
            if (self.root/ident).exists():raise RuntimeError('Esse identificador já existe.')
            self.status={'busy':True,'stage':'Preparando o Blender','id':ident,'error':''}
            threading.Thread(target=self.worker,args=(spec,),daemon=False).start()

    def worker(self,spec):
        def stage(text):
            with self.lock:self.status['stage']=text
        error=''
        try:
            actor=generate(spec,root=self.root,progress=stage)
            stage('Compactando e conferindo o modelo')
            pack(actor)
        except Exception as exc:
            traceback.print_exc()
            error='Falha ao gerar. Consulte a janela do estúdio. '+str(exc)[:160]
        finally:
            with self.lock:self.status.update(busy=False,stage='',error=error)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def headers_for(self,code,mime,length):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(length))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
    def reply(self,obj,code=200):
        data=json.dumps(obj,ensure_ascii=False).encode()
        self.headers_for(code,'application/json; charset=utf-8',len(data))
        self.end_headers()
        self.wfile.write(data)
    def trusted(self):
        host='127.0.0.1:'+str(self.server.server_port)
        return self.headers.get('Host')==host and self.headers.get('Origin','http://'+host)=='http://'+host
    def do_GET(self):
        if not self.trusted():return self.send_error(403)
        key=urlsplit(self.path).path
        library=self.server.library
        if key=='/api/library':
            available = sunburst_source.SOURCE.is_file()
            default = 'violeta-api.json' if available else 'iris.json'
            return self.reply({'items':library.items(),'busy':library.status['busy'],
                               'sunburst':available, 'defaultRecipe':load(ROOT/'recipes'/default)})
        if key=='/sunburst.png':
            try:
                image=sunburst_source.source()
            except (OSError, ValueError):
                return self.send_error(404)
            self.headers_for(200,'image/png',image.stat().st_size)
            self.end_headers()
            self.wfile.write(image.read_bytes())
            return
        if key=='/api/status':
            with library.lock:return self.reply(dict(library.status))
        if key in ('/','/index.html','/style.css','/app.js'):
            path=STUDIO/(key[1:] or 'index.html')
        elif (m:=re.fullmatch(r'/files/([a-z][a-z0-9-]{1,30})/([a-z0-9.-]+)',key)):
            ident,name=m.groups()
            path=library.root/ident/name
            try:
                archives={pixie_export.archive_name(ident,p) for p in pixie_export.PROFILES}
            except ValueError:
                return self.send_error(404)
            if (name not in (*FILES.values(),ident+'.zip',*archives) or path.is_symlink() or
                    path.resolve().parent!=library.root/ident):
                return self.send_error(404)
        else:return self.send_error(404)
        if not path.is_file():return self.send_error(404)
        with path.open('rb') as f:
            self.headers_for(200,TYPES[path.suffix],path.stat().st_size)
            if path.suffix in ('.glb','.blend','.zip'):
                name=path.name if path.suffix=='.zip' else path.parent.name+path.suffix
                self.send_header('Content-Disposition',f'attachment; filename="{name}"')
            self.end_headers()
            try:shutil.copyfileobj(f,self.wfile)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
    def do_POST(self):
        if self.path not in ('/api/generate','/api/pixie'):return self.send_error(404)
        if not self.trusted() or self.headers.get_content_type()!='application/json':return self.send_error(403)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 1<=length<=8192:raise ValueError('Invalid request size')
            data=json.loads(self.rfile.read(length))
            if self.path=='/api/pixie':
                if not isinstance(data,dict) or set(data) not in ({'id'}, {'id','profile'}):
                    raise ValueError('Selecione uma personagem salva.')
                try:
                    result=self.server.library.pixie(check_id(data['id']),data.get('profile','original'))
                except (ValueError,RecursionError):
                    raise
                except Exception as exc:
                    traceback.print_exc()
                    return self.reply({'error':'Falha na exportação para Pixie. Consulte a janela do estúdio.'},
                                      409 if isinstance(exc,RuntimeError) else 500)
                return self.reply(result)
            spec=validate(data)
            self.server.library.start(spec)
        except (ValueError,RuntimeError,RecursionError) as exc:
            return self.reply({'error':str(exc)},409 if isinstance(exc,RuntimeError) else 400)
        self.reply({'id':spec['id']},202)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--headless',action='store_true')
    parser.add_argument('--root',type=Path,default=ART)
    args=parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        server.library=Library(args.root)
        url='http://127.0.0.1:'+str(server.server_port)+'/'
        print(url,flush=True)
        print('Iris | Mantenha esta janela aberta. Ctrl+C para encerrar.',flush=True)
        if not args.headless:webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
