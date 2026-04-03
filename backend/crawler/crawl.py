import logging
import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.engine import async_session
from db.models import Match, MatchPlayer, Player, PlayerTrait, PlayerUnit

from .riot_client import RiotClient

logger = logging.getLogger(__name__)

PATCH_PATTERN = re.compile(r"<Releases/(\d+\.\d+)")


def extract_patch(game_version: str) -> str:
    """Extract patch like '16.6' from game_version string."""
    m = PATCH_PATTERN.search(game_version)
    return m.group(1) if m else game_version


def detect_carry(units: list[dict]) -> str | None:
    """Detect the carry unit (most completed items)."""
    if not units:
        return None
    best = max(units, key=lambda u: len(u.get("itemNames", u.get("items", []))))
    return best.get("character_id")


def build_active_traits(traits: list[dict]) -> str:
    """Build a sorted trait string like 'Bruiser:6,Marksman:2' from active traits."""
    active = []
    for t in traits:
        if t.get("tier_current", 0) > 0:
            active.append(f"{t['name']}:{t['num_units']}")
    active.sort()
    return ",".join(active)


async def get_existing_match_ids(session: AsyncSession, match_ids: list[str]) -> set[str]:
    """Return which match_ids already exist in the database."""
    if not match_ids:
        return set()
    result = await session.execute(
        select(Match.match_id).where(Match.match_id.in_(match_ids))
    )
    return {row[0] for row in result}


async def store_match(session: AsyncSession, match_data: dict) -> bool:
    """Parse and store a match + all participants. Returns True if stored."""
    info = match_data.get("info", {})
    metadata = match_data.get("metadata", {})

    match_id = metadata.get("match_id")
    if not match_id:
        return False

    patch = extract_patch(info.get("game_version", ""))
    set_number = info.get("tft_set_number", 0)

    match = Match(
        match_id=match_id,
        patch=patch,
        set_number=set_number,
        game_datetime=info.get("game_datetime", 0),
        game_length=info.get("game_length"),
        region="euw1",
    )
    session.add(match)
    await session.flush()  # get match.id

    for participant in info.get("participants", []):
        puuid = participant.get("puuid")
        if not puuid or puuid == "BOT":
            continue

        units_data = participant.get("units", [])
        traits_data = participant.get("traits", [])

        carry = detect_carry(units_data)
        active_traits_str = build_active_traits(traits_data)

        mp = MatchPlayer(
            match_id=match.id,
            puuid=puuid,
            placement=participant.get("placement", 0),
            level=participant.get("level"),
            last_round=participant.get("last_round"),
            patch=patch,
            carry_unit=carry,
            active_traits=active_traits_str,
        )
        session.add(mp)
        await session.flush()

        for unit in units_data:
            items = unit.get("itemNames", unit.get("items", []))
            pu = PlayerUnit(
                match_player_id=mp.id,
                character_id=unit.get("character_id", ""),
                tier=unit.get("tier", 1),
                items=items if items else [],
                patch=patch,
            )
            session.add(pu)

        for trait in traits_data:
            pt = PlayerTrait(
                match_player_id=mp.id,
                trait_name=trait.get("name", ""),
                num_units=trait.get("num_units", 0),
                tier_current=trait.get("tier_current", 0),
                tier_total=trait.get("tier_total", 0),
            )
            session.add(pt)

    return True


async def collect_puuids(client: RiotClient) -> list[tuple[str, str]]:
    """Collect (puuid, tier) pairs from Challenger → Diamond.

    League entries already include puuid directly, no summoner lookup needed.
    """
    puuids = []

    logger.info("Fetching Challenger players...")
    for entry in await client.get_challenger():
        puuids.append((entry["puuid"], "CHALLENGER"))

    logger.info("Fetching Grandmaster players...")
    for entry in await client.get_grandmaster():
        puuids.append((entry["puuid"], "GRANDMASTER"))

    logger.info("Fetching Master players...")
    for entry in await client.get_master():
        puuids.append((entry["puuid"], "MASTER"))

    logger.info("Fetching Diamond players...")
    page = 1
    while True:
        entries = await client.get_diamond_page(page)
        if not entries:
            break
        for entry in entries:
            puuids.append((entry["puuid"], "DIAMOND"))
        page += 1
        if page > 5:  # limit pages to avoid huge crawl on first run
            break

    logger.info("Collected %d player PUUIDs", len(puuids))
    return puuids


async def crawl():
    """Main crawl loop: collect players, fetch their matches, store new ones."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logger.info("Starting crawl...")

    client = RiotClient()
    try:
        puuids = await collect_puuids(client)

        total_new = 0
        seen_match_ids: set[str] = set()  # track across players to avoid redundant API calls

        for i, (puuid, tier) in enumerate(puuids):
            match_ids = await client.get_match_ids(puuid, count=20)
            if not match_ids:
                continue

            # Skip match IDs we already fetched from another player this crawl
            candidate_ids = [mid for mid in match_ids if mid not in seen_match_ids]
            seen_match_ids.update(match_ids)

            if not candidate_ids:
                continue

            async with async_session() as session:
                existing = await get_existing_match_ids(session, candidate_ids)
                new_ids = [mid for mid in candidate_ids if mid not in existing]

                for mid in new_ids:
                    match_data = await client.get_match(mid)
                    if not match_data:
                        continue
                    stored = await store_match(session, match_data)
                    if stored:
                        total_new += 1

                await session.commit()

            # Update player record
            async with async_session() as session:
                player = await session.get(Player, puuid)
                if not player:
                    player = Player(puuid=puuid, region="euw1")
                    session.add(player)
                player.rank_tier = tier
                player.last_crawled = datetime.now(timezone.utc)
                await session.commit()

            if (i + 1) % 50 == 0:
                logger.info("Progress: %d/%d players, %d new matches", i + 1, len(puuids), total_new)

        logger.info("Crawl complete. Stored %d new matches.", total_new)
    finally:
        await client.close()


if __name__ == "__main__":
    import asyncio
    asyncio.run(crawl())
