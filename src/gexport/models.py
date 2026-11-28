# pyright: reportUninitializedInstanceVariable=false
from enum import Enum, unique
from pathlib import Path
from typing import Literal, final

import yaml
from pydantic.config import ConfigDict
from pydantic.json_schema import SkipJsonSchema
from pydantic.main import BaseModel


@unique
class VisibilityAction(Enum):
    SHOW = "show"
    HIDE = "hide"
    LEAVE = "leave"


type RefreshField = bool | SkipJsonSchema[None]


@final
class Layer(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    layer: str
    mask: VisibilityAction | SkipJsonSchema[None] = None
    refresh: RefreshField = None


type VisibilityField = (
    list[Group | Layer | str] | Group | Layer | str | SkipJsonSchema[None]
)


@final
class Group(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    group: str
    refresh: RefreshField = None
    default: VisibilityAction | SkipJsonSchema[None] = None
    show: VisibilityField = None
    hide: VisibilityField = None
    leave: VisibilityField = None


type Crop = Literal["<content>", "<layers>"] | str

type CropField = list[Crop] | Crop | SkipJsonSchema[None]


@final
class ScaleFrom(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    scale_from: str


@final
class WidthHeight(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    width: int | SkipJsonSchema[None] = None
    height: int | SkipJsonSchema[None] = None
    allow_scale_up: bool | SkipJsonSchema[None] = None


type ResizeField = ScaleFrom | WidthHeight | float | SkipJsonSchema[None]


@final
class Export(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    id: str | SkipJsonSchema[None] = None
    origin: str | SkipJsonSchema[None] = None
    crop: CropField = None
    refresh: RefreshField = None
    resize: ResizeField = None
    default: VisibilityAction | SkipJsonSchema[None] = None
    show: VisibilityField = None
    hide: VisibilityField = None
    leave: VisibilityField = None


@final
class XCF(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    refresh: RefreshField = None
    resize: ResizeField = None
    default: VisibilityAction | SkipJsonSchema[None] = None
    exports: (
        dict[Path, Export | None] | list[Path] | Path | SkipJsonSchema[None]
    ) = None


@final
class Manifest(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    database: Path
    crop: CropField = None
    refresh: RefreshField = None
    resize: ResizeField = None
    xcfs: dict[Path, XCF] | SkipJsonSchema[None] = None


def load_manifest(path: Path) -> Manifest:
    with open(path) as manifest_file:
        return Manifest.model_validate(yaml.safe_load(manifest_file))
