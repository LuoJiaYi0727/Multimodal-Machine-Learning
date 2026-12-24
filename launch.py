"""Windows double-click entry. Reuse an existing instance if available."""
import socket
import threading
import webbrowser

from download import ROOT
from webapp import create_app

if __name__ == "__main__":
    url = "http://127.0.0.1:8765/"
    with socket.socket() as sock:
        sock.settimeout(1)
        running = sock.connect_ex(("127.0.0.1",8765)) == 0
    if running:
        webbrowser.open(url)
    else:
        threading.Timer(1,webbrowser.open,args=(url,)).start()
        create_app(ROOT/"library").run(port=8765,host="127.0.0.1",debug=False)
