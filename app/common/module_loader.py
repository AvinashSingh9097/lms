"""
Convention-based module discovery.

Every business module lives at app/modules/<name>/ and may define:
  - models.py   SQLAlchemy models (imported so Base.metadata sees them)
  - router.py   a module-level `router: APIRouter` (auto-included in the app)

Adding a new module is then just: create the folder, add router.py/models.py.
Nothing in main.py has to change.
"""
import importlib
import pkgutil

from fastapi import FastAPI

import app.modules as modules_pkg


def _iter_module_names():
    for _, name, is_pkg in pkgutil.iter_modules(modules_pkg.__path__):
        if is_pkg:
            yield name


def import_all_models() -> None:
    """Import every module's models.py so all tables register on Base.metadata."""
    for name in _iter_module_names():
        try:
            importlib.import_module(f"app.modules.{name}.models")
        except ModuleNotFoundError:
            continue  # this module has no models (e.g. a pure-routing module like auth)


def register_routers(app: FastAPI) -> None:
    """Import every module's router.py and include its `router` on the app."""
    for name in _iter_module_names():
        try:
            router_module = importlib.import_module(f"app.modules.{name}.router")
        except ModuleNotFoundError:
            continue  # this module has no router

        router = getattr(router_module, "router", None)
        if router is not None:
            app.include_router(router)
