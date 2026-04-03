from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    match_id = Column(String, unique=True, nullable=False, index=True)
    patch = Column(String, nullable=False, index=True)
    set_number = Column(Integer, nullable=False)
    game_datetime = Column(BigInteger, nullable=False)  # epoch ms from Riot
    game_length = Column(Float)
    region = Column(String, nullable=False)

    players = relationship("MatchPlayer", back_populates="match", cascade="all, delete-orphan")


class MatchPlayer(Base):
    __tablename__ = "match_players"

    id = Column(Integer, primary_key=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id", ondelete="CASCADE"), nullable=False)
    puuid = Column(String, nullable=False, index=True)
    placement = Column(Integer, nullable=False)
    level = Column(Integer)
    last_round = Column(Integer)

    # Comp identification
    patch = Column(String, nullable=False, index=True)  # denormalized for fast queries
    carry_unit = Column(String, index=True)  # unit with most items
    active_traits = Column(String)  # sorted comma-separated trait keys, e.g. "Bruiser:6,Marksman:2"

    match = relationship("Match", back_populates="players")
    units = relationship("PlayerUnit", back_populates="match_player", cascade="all, delete-orphan")
    traits = relationship("PlayerTrait", back_populates="match_player", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("match_id", "puuid", name="uq_match_player"),
    )


class PlayerUnit(Base):
    __tablename__ = "player_units"

    id = Column(Integer, primary_key=True, autoincrement=True)
    match_player_id = Column(Integer, ForeignKey("match_players.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String, nullable=False, index=True)
    tier = Column(Integer, nullable=False)  # star level
    items = Column(ARRAY(String), default=[])
    patch = Column(String, nullable=False, index=True)  # denormalized

    match_player = relationship("MatchPlayer", back_populates="units")


class PlayerTrait(Base):
    __tablename__ = "player_traits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    match_player_id = Column(Integer, ForeignKey("match_players.id", ondelete="CASCADE"), nullable=False)
    trait_name = Column(String, nullable=False)
    num_units = Column(Integer, nullable=False)
    tier_current = Column(Integer, nullable=False)  # active tier (0 = not active)
    tier_total = Column(Integer)

    match_player = relationship("MatchPlayer", back_populates="traits")


class Player(Base):
    __tablename__ = "players"

    puuid = Column(String, primary_key=True)
    game_name = Column(String)
    tag_line = Column(String)
    region = Column(String)
    rank_tier = Column(String)  # e.g. "DIAMOND", "MASTER"
    rank_lp = Column(Integer)
    last_crawled = Column(DateTime(timezone=True))
