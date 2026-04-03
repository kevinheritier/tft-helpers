import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from api.routes import router
from config import settings
from crawler.crawl import crawl
from db.engine import async_session, engine
from db.models import Base

logger = logging.getLogger(__name__)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    await init_db()

    # Schedule crawler
    scheduler = AsyncIOScheduler()
    scheduler.add_job(crawl, "interval", hours=settings.crawl_interval_hours, id="crawl")
    scheduler.start()
    logger.info("Crawler scheduled every %d hours", settings.crawl_interval_hours)

    yield

    scheduler.shutdown()
    await engine.dispose()


app = FastAPI(title="TFT Helpers", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health():
    async with async_session() as session:
        await session.execute(text("SELECT 1"))
    return {"status": "ok"}
