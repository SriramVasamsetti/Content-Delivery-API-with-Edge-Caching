import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Asset(Base):
    __tablename__ = "assets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    object_storage_key = Column(String, unique=True, nullable=False)
    filename = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    etag = Column(String, nullable=False)

    current_version_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "asset_versions.id",
            name="fk_assets_current_version",
        ),
        nullable=True,
    )

    is_private = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    versions = relationship(
        "AssetVersion",
        back_populates="asset",
        foreign_keys="AssetVersion.asset_id",
        cascade="all, delete-orphan",
    )

    current_version = relationship(
        "AssetVersion",
        foreign_keys=[current_version_id],
        post_update=True,
    )

    access_tokens = relationship(
        "AccessToken",
        back_populates="asset",
        cascade="all, delete-orphan",
    )


class AssetVersion(Base):
    __tablename__ = "asset_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    asset_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "assets.id",
            name="fk_asset_versions_asset",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    object_storage_key = Column(String, unique=True, nullable=False)
    etag = Column(String, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    asset = relationship(
        "Asset",
        back_populates="versions",
        foreign_keys=[asset_id],
    )


class AccessToken(Base):
    __tablename__ = "access_tokens"

    token = Column(String, primary_key=True)

    asset_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "assets.id",
            name="fk_access_tokens_asset",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    expires_at = Column(DateTime(timezone=True), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    asset = relationship(
        "Asset",
        back_populates="access_tokens",
    )