from fastapi import FastAPI

from app.common.exception_handlers import register_exception_handlers
from app.common.module_loader import import_all_models, register_routers
from app.core.database import Base, engine

# Import every module's models.py so Base.metadata knows about all tables,
# then create them. (Adding a new module needs no changes here.)
import_all_models()
Base.metadata.create_all(bind=engine)

app = FastAPI(title="LMS API", version="0.2.0")

register_exception_handlers(app)
register_routers(app)


@app.get("/health")
def health_check():
    return {"status": "ok"}
