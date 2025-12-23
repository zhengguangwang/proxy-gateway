import multiprocessing
import os
import uvicorn

from .proxy_server import create_proxy_app
from .admin_server import create_admin_app
from .storage import RuleStore


def run_proxy(rules_path: str):
    store = RuleStore(rules_path)
    app = create_proxy_app(store)
    uvicorn.run(app, host="0.0.0.0", port=8080)


def run_admin(rules_path: str, templates_dir: str, static_dir: str):
    store = RuleStore(rules_path)
    app = create_admin_app(store, templates_dir, static_dir)
    host = os.getenv("ADMIN_BIND", "127.0.0.1")
    uvicorn.run(app, host=host, port=7000)


def main():
    base = os.path.dirname(os.path.dirname(__file__))
    rules_path = os.path.join(base, "rules.json")
    templates_dir = os.path.join(base, "templates")
    static_dir = os.path.join(base, "static")
    p1 = multiprocessing.Process(target=run_proxy, args=(rules_path,), daemon=True)
    p2 = multiprocessing.Process(target=run_admin, args=(rules_path, templates_dir, static_dir), daemon=True)
    p1.start()
    p2.start()
    p1.join()
    p2.join()


if __name__ == "__main__":
    main()
