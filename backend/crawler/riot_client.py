import asyncio
import logging

import httpx

from config import settings

logger = logging.getLogger(__name__)

PLATFORM_BASE = f"https://{settings.crawl_platform}.api.riotgames.com"
REGION_BASE = f"https://{settings.crawl_region}.api.riotgames.com"


class RateLimiter:
    """Simple token-bucket rate limiter."""

    def __init__(self, calls_per_second: float):
        self._interval = 1.0 / calls_per_second
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = asyncio.get_event_loop().time()
            wait = self._last_call + self._interval - now
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_call = asyncio.get_event_loop().time()


class RiotClient:
    """Async client for Riot TFT API endpoints."""

    def __init__(self):
        self._headers = {"X-Riot-Token": settings.riot_api_key}
        self._client = httpx.AsyncClient(headers=self._headers, timeout=30.0)
        # Dev key: 20 req/s AND 100 req/2min. The 2min cap is the bottleneck.
        # Pacing at 0.8 req/s avoids 429s entirely — faster than bursting + sleeping.
        self._platform_limiter = RateLimiter(0.8)
        self._region_limiter = RateLimiter(0.8)

    async def close(self):
        await self._client.aclose()

    async def _get(self, url: str, limiter: RateLimiter) -> dict | list | None:
        await limiter.acquire()
        resp = await self._client.get(url)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", 5))
            logger.warning("Rate limited, sleeping %ds", retry_after)
            await asyncio.sleep(retry_after)
            return await self._get(url, limiter)
        if resp.status_code == 404:
            return None
        logger.error("API error %d: %s — %s", resp.status_code, url, resp.text[:200])
        return None

    # --- League endpoints (platform routing) ---

    async def get_challenger(self) -> list[dict]:
        data = await self._get(
            f"{PLATFORM_BASE}/tft/league/v1/challenger", self._platform_limiter
        )
        return data.get("entries", []) if data else []

    async def get_grandmaster(self) -> list[dict]:
        data = await self._get(
            f"{PLATFORM_BASE}/tft/league/v1/grandmaster", self._platform_limiter
        )
        return data.get("entries", []) if data else []

    async def get_master(self) -> list[dict]:
        data = await self._get(
            f"{PLATFORM_BASE}/tft/league/v1/master", self._platform_limiter
        )
        return data.get("entries", []) if data else []

    async def get_diamond_page(self, page: int = 1) -> list[dict]:
        data = await self._get(
            f"{PLATFORM_BASE}/tft/league/v1/entries/DIAMOND/I?page={page}",
            self._platform_limiter,
        )
        return data if data else []

    async def get_summoner_by_id(self, summoner_id: str) -> dict | None:
        return await self._get(
            f"{PLATFORM_BASE}/tft/summoner/v1/summoners/{summoner_id}",
            self._platform_limiter,
        )

    # --- Match endpoints (regional routing) ---

    async def get_match_ids(self, puuid: str, count: int = 20) -> list[str]:
        data = await self._get(
            f"{REGION_BASE}/tft/match/v1/matches/by-puuid/{puuid}/ids?count={count}",
            self._region_limiter,
        )
        return data if data else []

    async def get_match(self, match_id: str) -> dict | None:
        return await self._get(
            f"{REGION_BASE}/tft/match/v1/matches/{match_id}",
            self._region_limiter,
        )
