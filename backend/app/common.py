"""Schemas shared across modules."""

from typing import ClassVar, Literal

from pydantic import BaseModel, computed_field, model_validator

from app.storage import media_url

VIDEO_EXTENSIONS = (".mp4", ".webm", ".mov")


def media_kind(path: str) -> Literal["photo", "video"]:
    return "video" if path.lower().endswith(VIDEO_EXTENSIONS) else "photo"


class PhotoOut(BaseModel):
    """A gallery item: a photo or a video, told apart by the file extension."""

    path: str

    @computed_field
    @property
    def url(self) -> str:
        return media_url(self.path) or ""

    @computed_field
    @property
    def kind(self) -> Literal["photo", "video"]:
        return media_kind(self.path)


class PhotosIn(BaseModel):
    paths: list[str]


class PatchModel(BaseModel):
    """Partial update: omitted fields stay as they are; `null` is allowed only for nullable ones."""

    non_nullable: ClassVar[frozenset[str]] = frozenset()

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs) -> None:
        super().__pydantic_init_subclass__(**kwargs)
        # A typo here would silently let `null` through, so fail at import time.
        unknown = cls.non_nullable - cls.model_fields.keys()
        if unknown:
            raise TypeError(f"{cls.__name__}.non_nullable: unknown fields {sorted(unknown)}")

    @model_validator(mode="after")
    def _reject_nulls(self):
        bad = sorted(
            f for f in self.model_fields_set if f in self.non_nullable and getattr(self, f) is None
        )
        if bad:
            raise ValueError(f"null is not allowed for: {', '.join(bad)}")
        return self
