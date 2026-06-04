from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from database import init_db
from routers import auth, profile, vacancies, applications, pipeline, dashboard, media, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="CAA Uganda e-Recruitment API",
    description="Full recruitment pipeline — candidates, vacancies, shortlisting, interviews, offers",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        headers={"Access-Control-Allow-Origin": "*"},
        content={"detail": str(exc)},
    )


app.include_router(auth.router,         prefix="/auth")
app.include_router(profile.router,      prefix="/profile")
app.include_router(vacancies.router,    prefix="/vacancies")
app.include_router(applications.router, prefix="/applications")
app.include_router(pipeline.router,     prefix="/pipeline")
app.include_router(dashboard.router,    prefix="/dashboard")
app.include_router(media.router,        prefix="/media")
app.include_router(admin.router,        prefix="/admin")


@app.get("/")
async def root():
    return {
        "status": "ok",
        "message": "CAA Uganda e-Recruitment API 🚀",
        "version": "1.0.0",
        "docs": "/docs"
    }
