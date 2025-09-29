from __future__ import annotations

import enum
from dataclasses import dataclass
from datetime import datetime
from typing import List
from typing import Optional

# SQL metadata
from sqlalchemy import Column
from sqlalchemy import Table
from sqlalchemy import ForeignKey
from sqlalchemy import Enum
# SQL commands
from sqlalchemy import asc
from sqlalchemy import insert
from sqlalchemy import select
from sqlalchemy import update
# SQLAlchemy AsyncIO requirements
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine
# SQLAlchemy ORM requirements
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship
# SQLAlchemy custom types
from sqlalchemy.types import DateTime


class Database():

    def __init__(self, db_url):
        # setup db engine and session maker
        self.engine = create_async_engine(db_url, echo=True)
        self.async_session = async_sessionmaker(self.engine, expire_on_commit=False)

    async def begin(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def close(self) -> None:
        await self.engine.dispose()

    # ********** Access Helpers **********

    async def get_all_users(self, session):
        result = await session.execute(
            select(User)
        )
        result = result.scalars()
        if result is not None:
            return result

    async def get_user(self, session, user_id):
        result = await session.execute(
            select(User)
            .where(User.id == user_id)
        )
        result = result.scalar()
        if result is not None:
            return result

    async def update_user(self, session, user_id, **kwargs):
        result = await session.execute(
            select(User)
            .where(User.id == user_id)
        )
        result = result.scalar()
        if result is None:
            return False
        await session.execute(
            update(User)
            .where(User.id == user_id)
            .values(**kwargs)
        )

    async def get_messages(self, session, user_id):
        results = await session.execute(
            select(Message)
            .where(Message.user_id == user_id)
            .order_by(asc("timestamp"))
        )
        results = results.scalars()
        return results

    async def add_message(self, session, user_id: str, content: str, role: str, timestamp: datetime):
        new_message = Message(
            id=f"{user_id}_{timestamp.isoformat()}",
            user_id=user_id,
            content=content,
            role=role,
            timestamp=timestamp,
        )
        session.add(new_message)

    async def get_eft_cues(self, session, user_id: str):
        results = await session.execute(
            select(Cue)
            .where(Cue.user_id == user_id)
        )
        results = results.scalars()
        return results

    async def add_eft_cue(self, session, user_id: str, content: str, timeframe: str):
        new_eft_cue = Cue(
            id=f"{user_id}_{str(hash(content))}",
            user_id=user_id,
            content=content,
            timeframe=timeframe,
        )
        session.add(new_eft_cue)

    async def upsert_eft_cue(self, session, user_id: str, content: str, timeframe: str):
        # Find existing cues with same timeframe
        results = await session.execute(
            select(Cue)
            .where(Cue.user_id == user_id)
            .where(Cue.timeframe == timeframe)
        )
        results = results.scalars().all()

        if len(results) > 0 :
            # Replace existing cue content
            results[-1].content = content
            await session.commit()
        else:
            # Add new cue to database
            await self.add_eft_cue(session, user_id, content, timeframe)

    async def record_user_event(self, user_id: str, action: str, timestamp: datetime):
        async with self.async_session() as session, session.begin():
            new_event = Event(
                id=f"{user_id}_{timestamp.isoformat()}",
                user_id=user_id,
                action=action,
                timestamp=timestamp,
            )
            session.add(new_event)

    async def get_events(self, session, user_id: str):
        results = await session.execute(
            select(Event)
            .where(Event.user_id == user_id)
        )
        results = results.scalars()
        return results


class Base(AsyncAttrs, DeclarativeBase):
    pass


@dataclass
class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(primary_key=True)
    password_hash: Mapped[str]
    # Qualtrics survey response ID, empty if incomplete
    survey_id: Mapped[Optional[str]]
    # Chatbot conversations and extracted data
    messages: Mapped[List[Message]] = relationship()
    eft_cues: Mapped[List[Cue]] = relationship()
    ratings: Mapped[Optional[str]]
    # Usability assessment responses
    usability_assessment: Mapped[Optional[str]]

    def to_dict(self):
        return {
            "id": self.id,
            "survey_id": self.survey_id,
        }


@dataclass
class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    content: Mapped[str]
    role: Mapped[str]
    timestamp: Mapped[datetime] = mapped_column(DateTime)

    def to_dict(self):
        return {
            "content": self.content,
            "role": self.role,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class Cue(Base):
    __tablename__ = "cues"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    content: Mapped[str]
    timeframe: Mapped[str]

    def to_dict(self):
        return {
            "content": self.content,
            "timeframe": self.timeframe,
        }


@dataclass
class Event(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str]
    timestamp: Mapped[datetime] = mapped_column(DateTime)

    def to_dict(self):
        return {
            "action": self.action,
            "timestamp": self.timestamp.isoformat(),
        }
