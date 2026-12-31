import io
import secrets
import threading
from pathlib import Path

import pymupdf
from flask import Flask, abort, g, jsonify, render_template, request, send_file
from PIL import Image, ImageOps

from src.config import DATA, DEMO
from src.core.library import catalog, connect, index, search, stats
from src.core.organize import DEFAULT, organize, undo
from src.utils.demo import demo_files


def create_app(home):
    app = Flask(__name__)
    token = secrets.token_urlsafe(24)
    lock = threading.Lock()

    @app.before_request
    def guard():
        if request.host.split(":")[0] not in ("localhost","127.0.0.1"):
            abort(403)
        if request.method == "POST" and request.headers.get("X-Local-Token") != token:
            abort(403)
        g.db = connect(home)

    @app.teardown_request
    def close(_):
        if "db" in g:
            g.db.close()

    @app.get("/")
    def start():
        return render_template("index.html", token=token, topics=DEFAULT)

    @app.errorhandler(ValueError)
    def bad_request(exc):
        return jsonify(error=str(exc)),400

    @app.post("/api/<action>")
    def api(action):
        d = request.get_json()
        db = g.db
        kind = d.get("kind","paper")
        if kind not in ("paper","image"):
            abort(400)
        with lock:
            if action=="stats":
                return stats(db)
            if action=="find":
                q = str(d.get("query","")).strip()[:500]
                k = min(128,max(1,int(d.get("k",6))))
                fav = bool(d.get("fav"))
                ref = d.get("similar") if kind=="image" else None
                rows = search(db,kind,q,k,fav,ref) if q or ref else catalog(db,kind,fav)
                for row in rows:
                    row["filename"] = Path(row.pop("path")).name
                return jsonify(rows)
            if action=="star":
                with db:
                    db.execute("UPDATE files SET favorite=1-favorite WHERE id=?", (d["id"],))
                return stats(db)
            if action=="refresh":
                folder = DATA / (kind+"s")
                folder.mkdir(exist_ok=True,parents=True)
                return index(db,folder,kind)
            if action=="demo":
                folder = DEMO
                demo_db = connect(home/"demo")
                try:
                    mode = d.get("mode")
                    result = {}
                    if mode=="undo":
                        result = undo(demo_db)
                    if mode in ("preview","apply"):
                        demo_files()
                        result = organize(demo_db,folder,d.get("topics",DEFAULT),mode=="preview",add_to_index=False)
                    result["tree"] = [p.relative_to(folder).as_posix() for p in sorted(folder.rglob("*.pdf"))]
                    return result
                finally:
                    demo_db.close()
        abort(404)

    @app.get("/asset/<int:fid>")
    def asset(fid):
        row = g.db.execute("SELECT path,kind FROM files WHERE id=?",(fid,)).fetchone()
        if not row or not Path(row["path"]).is_file():
            abort(404)
        p = Path(row["path"])
        if "thumb" not in request.args:
            return send_file(p)
        if row["kind"]=="image":
            buf = io.BytesIO()
            with Image.open(p) as src:
                im = ImageOps.exif_transpose(src).convert("RGB")
                im.thumbnail((650,500))
                im.save(buf,format="JPEG",quality=87)
            buf.seek(0)
            return send_file(buf,mimetype="image/jpeg",max_age=600)
        with lock, pymupdf.open(p) as doc:
            page = doc[0]
            pix = page.get_pixmap(matrix=pymupdf.Matrix(240/page.rect.width,240/page.rect.width))
            return send_file(io.BytesIO(pix.tobytes("png")),mimetype="image/png",max_age=600)

    return app
