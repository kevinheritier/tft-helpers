from fastapi import APIRouter, Depends, Query
from sqlalchemy import Integer,case, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from db.engine import get_db
from db.models import Match, MatchPlayer, PlayerTrait, PlayerUnit

router = APIRouter(prefix="/api")


@router.get("/patches")
async def list_patches(db: AsyncSession = Depends(get_db)):
    """List all available patches, most recent first."""
    result = await db.execute(
        select(Match.patch, func.count(Match.id).label("match_count"))
        .group_by(Match.patch)
        .order_by(Match.patch.desc())
    )
    return [{"patch": row.patch, "match_count": row.match_count} for row in result]


@router.get("/comps")
async def top_comps(
    patch: str = Query(..., description="Patch version, e.g. '16.6'"),
    min_games: int = Query(50, description="Minimum games to include a comp"),
    limit: int = Query(30),
    db: AsyncSession = Depends(get_db),
):
    """Top compositions ranked by average placement.

    Comps are identified by carry_unit + active_traits.
    """
    result = await db.execute(
        select(
            MatchPlayer.carry_unit,
            MatchPlayer.active_traits,
            func.avg(MatchPlayer.placement).label("avg_placement"),
            func.count(MatchPlayer.id).label("games"),
            (func.sum(case((MatchPlayer.placement <= 4, 1), else_=0)) * 100.0 / func.count(MatchPlayer.id)).label("top4_rate"),
        )
        .where(MatchPlayer.patch == patch)
        .group_by(MatchPlayer.carry_unit, MatchPlayer.active_traits)
        .having(func.count(MatchPlayer.id) >= min_games)
        .order_by(text("avg_placement ASC"))
        .limit(limit)
    )
    return [
        {
            "carry_unit": row.carry_unit,
            "active_traits": row.active_traits,
            "avg_placement": round(float(row.avg_placement), 2),
            "games": row.games,
            "top4_rate": round(float(row.top4_rate), 1),
        }
        for row in result
    ]


@router.get("/comps/{carry_unit}/variants")
async def comp_variants(
    carry_unit: str,
    traits: str = Query(..., description="Active traits string"),
    patch: str = Query(...),
    limit: int = Query(10),
    db: AsyncSession = Depends(get_db),
):
    """Get unit-level variants for a specific comp (carry + traits combo)."""
    # Find all match_player IDs for this comp
    mp_ids_q = (
        select(MatchPlayer.id)
        .where(
            MatchPlayer.patch == patch,
            MatchPlayer.carry_unit == carry_unit,
            MatchPlayer.active_traits == traits,
        )
    )

    # For each match_player, get their full unit list
    result = await db.execute(
        select(
            MatchPlayer.id,
            MatchPlayer.placement,
            func.array_agg(PlayerUnit.character_id).label("units"),
        )
        .join(PlayerUnit, PlayerUnit.match_player_id == MatchPlayer.id)
        .where(MatchPlayer.id.in_(mp_ids_q))
        .group_by(MatchPlayer.id, MatchPlayer.placement)
    )

    # Group by sorted unit list to find variants
    variant_map: dict[str, list] = {}
    for row in result:
        key = ",".join(sorted(row.units))
        if key not in variant_map:
            variant_map[key] = {"units": sorted(row.units), "placements": []}
        variant_map[key]["placements"].append(row.placement)

    variants = []
    for key, data in variant_map.items():
        placements = data["placements"]
        variants.append({
            "units": data["units"],
            "games": len(placements),
            "avg_placement": round(sum(placements) / len(placements), 2),
            "top4_rate": round(sum(1 for p in placements if p <= 4) / len(placements) * 100, 1),
        })

    variants.sort(key=lambda v: v["avg_placement"])
    return variants[:limit]


@router.get("/units/{character_id}/items")
async def unit_items(
    character_id: str,
    patch: str = Query(...),
    min_games: int = Query(10),
    db: AsyncSession = Depends(get_db),
):
    """Best items for a specific unit, ranked by average placement."""
    result = await db.execute(
        select(
            PlayerUnit.items,
            func.avg(MatchPlayer.placement).label("avg_placement"),
            func.count(PlayerUnit.id).label("games"),
        )
        .join(MatchPlayer, MatchPlayer.id == PlayerUnit.match_player_id)
        .where(
            PlayerUnit.character_id == character_id,
            PlayerUnit.patch == patch,
            func.array_length(PlayerUnit.items, 1) > 0,
        )
        .group_by(PlayerUnit.items)
        .having(func.count(PlayerUnit.id) >= min_games)
        .order_by(text("avg_placement ASC"))
        .limit(20)
    )
    return [
        {
            "items": list(row.items),
            "avg_placement": round(float(row.avg_placement), 2),
            "games": row.games,
        }
        for row in result
    ]


@router.get("/suggest")
async def suggest_comp(
    patch: str = Query(...),
    units: str = Query("", description="Comma-separated unit IDs"),
    items: str = Query("", description="Comma-separated item IDs"),
    min_games: int = Query(5),
    limit: int = Query(10),
    db: AsyncSession = Depends(get_db),
):
    """Suggest best compositions containing the given units and/or items.

    Finds all comps where the specified units appear, optionally with specific items.
    """
    unit_list = [u.strip() for u in units.split(",") if u.strip()] if units else []
    item_list = [i.strip() for i in items.split(",") if i.strip()] if items else []

    # Start with all match_players in this patch
    base_query = select(MatchPlayer.id).where(MatchPlayer.patch == patch)

    # Filter: must contain each specified unit
    for unit_id in unit_list:
        unit_subq = (
            select(PlayerUnit.match_player_id)
            .where(PlayerUnit.character_id == unit_id)
        )
        # If items are specified for this unit, also filter by item
        if item_list:
            for item_id in item_list:
                unit_subq = unit_subq.where(
                    PlayerUnit.items.any(item_id)
                )
        base_query = base_query.where(MatchPlayer.id.in_(unit_subq))

    # Get comp stats for matching players
    result = await db.execute(
        select(
            MatchPlayer.carry_unit,
            MatchPlayer.active_traits,
            func.avg(MatchPlayer.placement).label("avg_placement"),
            func.count(MatchPlayer.id).label("games"),
            (func.sum(case((MatchPlayer.placement <= 4, 1), else_=0)) * 100.0 / func.count(MatchPlayer.id)).label("top4_rate"),
        )
        .where(MatchPlayer.id.in_(base_query))
        .group_by(MatchPlayer.carry_unit, MatchPlayer.active_traits)
        .having(func.count(MatchPlayer.id) >= min_games)
        .order_by(text("avg_placement ASC"))
        .limit(limit)
    )

    return [
        {
            "carry_unit": row.carry_unit,
            "active_traits": row.active_traits,
            "avg_placement": round(float(row.avg_placement), 2),
            "games": row.games,
            "top4_rate": round(float(row.top4_rate), 1),
        }
        for row in result
    ]


@router.get("/units")
async def list_units(
    patch: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """List all units seen in matches for a given patch."""
    result = await db.execute(
        select(
            PlayerUnit.character_id,
            func.count(PlayerUnit.id).label("appearances"),
        )
        .where(PlayerUnit.patch == patch)
        .group_by(PlayerUnit.character_id)
        .order_by(PlayerUnit.character_id)
    )
    return [{"character_id": row.character_id, "appearances": row.appearances} for row in result]
