"""Small integration tests. Run after preparing the models."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf
from PIL import Image

from src.config import ROOT
from src.core.library import catalog, connect, index, search
from src.core.organize import organize, topics, undo
from src.web.webapp import create_app


def pdf(path, text):
    with pymupdf.open() as doc:
        doc.new_page()
        doc.new_page().insert_text((40, 80), text)
        doc.save(path)


class TestLibrary(unittest.TestCase):
    def setUp(self):
        cache = ROOT / ".cache"
        cache.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=cache)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root/"store"
        self.db = connect(self.home)
        self.addCleanup(self.db.close)

    def test_page_and_increment(self):
        p = self.root/"论文.PDF"
        pdf(p, "Neural machine translation with self attention.")
        (self.root/"bad.pdf").write_bytes(b"bad")
        r = index(self.db,self.root,"paper")
        self.assertEqual((r["indexed"],len(r["errors"])),(1,1))
        self.assertEqual(index(self.db,self.root,"paper")["skipped"],1)
        self.assertEqual(search(self.db,"paper","机器翻译")[0]["page"],2)
        p.unlink()
        self.assertEqual(search(self.db,"paper","翻译"),[])

    def test_move_collision_and_undo(self):
        p = self.root/"example.pdf"
        pdf(p,"A new algorithm for object detection in computer vision")
        (self.root/"CV").mkdir()
        existing = self.root/"CV"/p.name
        existing.write_bytes(b"keep")
        r = organize(self.db,p,"CV",True,True)
        self.assertTrue(p.exists())
        self.assertTrue(r["files"][0]["dest"].endswith("(1).pdf"))
        r = organize(self.db,p,"CV",False,True)
        dst = Path(r["files"][0]["dest"])
        self.assertEqual(catalog(self.db,"paper")[0]["path"],str(dst))
        self.assertEqual(existing.read_bytes(),b"keep")
        p.write_bytes(b"occupied")
        self.assertEqual(undo(self.db,r["batch"])["restored"],0)
        self.assertEqual(p.read_bytes(),b"occupied")
        p.unlink()
        self.assertEqual(undo(self.db)["restored"],1)
        self.assertTrue(p.exists())
        self.assertFalse(dst.exists())

    def test_invalid_topics(self):
        for raw in ("..","a/b","CON","foo\\bar",",","C:","abc."):
            with self.assertRaises(ValueError):
                topics(raw)

    def test_web_demo_uses_copies(self):
        data = self.root / "data"
        demo = data / "demo"
        original = data / "papers" / "1706.03762 Example.pdf"
        original.parent.mkdir(parents=True)
        pdf(original, "Machine translation with self attention.")
        client = create_app(self.home).test_client()
        html = client.get("/").get_data(as_text=True)
        token = re.search(r'name="local-token" content="([^"]+)"', html).group(1)
        for url in ("/static/style.css", "/static/app.js"):
            self.assertIn(url, html)
            with client.get(url) as response:
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.data)

        def request_demo(mode):
            response = client.post("/api/demo", json={"mode": mode, "topics": "NLP"},
                                   headers={"X-Local-Token": token})
            self.assertEqual(response.status_code, 200)
            return response.get_json()["tree"]

        with (patch("src.utils.demo.DATA", data), patch("src.utils.demo.DEMO", demo),
              patch("src.web.webapp.DEMO", demo)):
            self.assertEqual(request_demo("preview"), [original.name])
            self.assertEqual(request_demo("apply"), ["NLP/" + original.name])
            self.assertEqual(request_demo("undo"), [original.name])
        self.assertEqual(original.read_bytes(), (demo / original.name).read_bytes())
        self.assertEqual(catalog(self.db, "paper"), [])

    def test_image_and_web(self):
        for color in ("red","blue"):
            Image.new("RGB",(150,100),color).save(self.root/(color+".png"))
        self.assertEqual(index(self.db,self.root,"image")["indexed"],2)
        results = search(self.db,"image","a red square")
        self.assertEqual(len(results),2)
        self.assertEqual(len(search(self.db,"image","红色",similar=results[0]["id"])),1)
        c = create_app(self.home).test_client()
        self.assertEqual(c.get("/").status_code,200)
        self.assertEqual(c.get(f"/asset/{results[0]['id']}?thumb=1").status_code,200)
        self.assertEqual(c.post("/api/refresh",json={}).status_code,403)


if __name__=="__main__":
    unittest.main()
