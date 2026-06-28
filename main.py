from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.db import engine, Base
from app.routes import user, clothing, stylist
from app.core.config import (
    APP_NAME,
    APP_HOST,
    APP_PORT,
    ALLOWED_ORIGINS,
    ALLOWED_HOSTS,
    STATIC_DIR,
    TEMPLATES_DIR,
    UPLOADS_DIR,
)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title=APP_NAME)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

# Static and Templates
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Routing
app.include_router(user.router, prefix="/api/user", tags=["User"])
app.include_router(clothing.router, prefix="/api/clothing", tags=["Clothing"])
app.include_router(stylist.router, prefix="/api/stylist", tags=["Stylist"])

@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/healthz")
def healthcheck():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=APP_HOST, port=APP_PORT)
