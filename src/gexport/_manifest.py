from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum, auto, unique
from pathlib import Path
from typing import Final, Protocol, final, override

from gexport import models
from gexport._util import if_none


@final
@unique
class Action(Enum):
    SHOW = auto()
    HIDE = auto()
    LEAVE = auto()


@final
@dataclass(frozen=True, slots=True)
class CropContent:
    pass


@final
@dataclass(frozen=True, slots=True)
class CropLayer:
    name: Final[str]


@final
@dataclass(frozen=True, slots=True)
class CropLayers:
    pass


type Crop = CropContent | CropLayer | CropLayers


@final
@dataclass(frozen=True, slots=True)
class Scale:
    factor: float


@final
@dataclass(frozen=True, slots=True)
class ScaleFrom:
    id: str


@final
@dataclass(frozen=True, slots=True)
class WidthHeight:
    width: int | None = None
    height: int | None = None
    allow_scale_up: bool = False

    def __post_init__(self) -> None:
        if self.width is None and self.height is None:
            raise ValueError("Either width or height must be given.")


type Resize = Scale | ScaleFrom | WidthHeight


class _SupportsParent(Protocol):
    @property
    def default_action(self) -> Action: ...

    @property
    def default_crops(self) -> tuple[Crop, ...] | None: ...

    @property
    def default_mask(self) -> Action: ...

    @property
    def default_refresh(self) -> bool: ...

    @property
    def default_resize(self) -> Resize | None: ...


@final
class Layer:
    def __init__(
        self,
        parent: _SupportsParent,
        *,
        action: Action | None = None,
        mask: Action | None = None,
        refresh: bool | None = None,
    ) -> None:
        self.parent = parent
        self._action = action
        self._mask = mask
        self._refresh = refresh

    @property
    def action(self) -> Action:
        return if_none(self._action, self.parent.default_action)

    @property
    def mask(self) -> Action:
        return if_none(self._mask, self.parent.default_mask)

    @property
    def refresh(self) -> bool:
        return if_none(self._refresh, self.parent.default_refresh)


class _DefaultsMixin(_SupportsParent):
    @override
    def __init__(
        self,
        parent: _SupportsParent,
        *,
        default_action: Action | None = None,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action | None = None,
        default_refresh: bool | None = None,
        default_resize: Resize | None = None,
    ) -> None:
        self.parent: Final = parent
        self._default_action: Final = default_action
        self._default_crops: Final[tuple[Crop, ...] | None] = default_crops
        self._default_mask: Final = default_mask
        self._default_refresh: Final = default_refresh
        self._default_resize: Final = default_resize

    @property
    @override
    def default_action(self) -> Action:
        return if_none(self._default_action, self.parent.default_action)

    @property
    @override
    def default_crops(self) -> tuple[Crop, ...] | None:
        return if_none(self._default_crops, self.parent.default_crops)

    @property
    @override
    def default_mask(self) -> Action:
        return if_none(self._default_mask, self.parent.default_mask)

    @property
    @override
    def default_refresh(self) -> bool:
        return if_none(self._default_refresh, self.parent.default_refresh)

    @property
    @override
    def default_resize(self) -> Resize | None:
        return if_none(self._default_resize, self.parent.default_resize)


@final
class Group(_DefaultsMixin, _SupportsParent):
    @override
    def __init__(
        self,
        parent: _SupportsParent,
        default_action: Action | None = None,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action | None = None,
        default_refresh: bool | None = None,
        default_resize: Resize | None = None,
    ) -> None:
        super().__init__(
            parent,
            default_action=default_action,
            default_crops=default_crops,
            default_mask=default_mask,
            default_refresh=default_refresh,
            default_resize=default_resize,
        )
        self._default_layer: Final = Layer(self)
        self.layers: Final[dict[str, Layer]] = {}
        self.groups: Final[dict[str, Group]] = {}

    def add_layer(
        self,
        name: str,
        action: Action | None = None,
        mask: Action | None = None,
        refresh: bool | None = None,
    ) -> None:
        self.layers[name] = Layer(
            self, action=action, mask=mask, refresh=refresh
        )

    def add_group(
        self,
        name: str,
        default_action: Action | None = None,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action | None = None,
        default_refresh: bool | None = None,
        default_resize: Resize | None = None,
    ) -> Group:
        group = self.groups.get(name)

        if group is not None:
            raise KeyError(f"A group named {name!r} already exists")

        group = Group(
            self,
            default_action=default_action,
            default_crops=default_crops,
            default_mask=default_mask,
            default_refresh=default_refresh,
            default_resize=default_resize,
        )
        self.groups[name] = group
        return group

    def get_layer(self, path: Iterable[str]) -> Layer:
        head, *tail = path

        if not tail:
            return self.layers.get(head, self._default_layer)

        group = self.groups.get(head)
        return self._default_layer if group is None else group.get_layer(tail)


@final
class Export(_DefaultsMixin, _SupportsParent):
    @override
    def __init__(
        self,
        parent: XCF,
        path: Path,
        id: str | None = None,
        origin: str | None = None,
        default_action: Action | None = None,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action | None = None,
        default_refresh: bool | None = None,
        default_resize: Resize | None = None,
    ) -> None:
        super().__init__(
            parent,
            default_action=default_action,
            default_crops=default_crops,
            default_mask=default_mask,
            default_refresh=default_refresh,
            default_resize=default_resize,
        )
        self.xcf: Final = parent
        self._path: Final = path
        self.id: Final = id
        self.origin: Final = origin
        self.root: Final = Group(self, default_action=default_action)

    @property
    def path(self) -> Path:
        stem = self._path.stem.replace("$stem", self.xcf.path.stem)
        return self._path.with_stem(stem)

    @property
    def crops(self) -> tuple[Crop, ...]:
        return self.default_crops or ()

    @property
    def resize(self) -> Resize | None:
        return self.default_resize

    def add_layer(
        self,
        name: str,
        action: Action | None,
        mask: Action | None = None,
        refresh: bool | None = None,
    ) -> None:
        self.root.add_layer(name, action, mask=mask, refresh=refresh)

    def add_group(self, name: str, default_action: Action | None = None):
        return self.root.add_group(name, default_action=default_action)

    def get_layer(self, path: Iterable[str]) -> Layer:
        return self.root.get_layer(path)


@final
class XCF(_DefaultsMixin, _SupportsParent):
    def __init__(
        self,
        parent: _SupportsParent,
        path: Path,
        default_action: Action | None = None,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action | None = None,
        default_refresh: bool | None = None,
        default_resize: Resize | None = None,
    ) -> None:
        super().__init__(
            parent,
            default_action=default_action,
            default_crops=default_crops,
            default_mask=default_mask,
            default_refresh=default_refresh,
            default_resize=default_resize,
        )
        self.path = path
        self.exports: Final[dict[Path, Export]] = {}

    def add_export(
        self,
        path: Path,
        id: str | None = None,
        origin: str | None = None,
        default_action: Action | None = None,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action | None = None,
        default_refresh: bool | None = None,
        default_resize: Resize | None = None,
    ) -> Export:
        export = Export(
            self,
            path,
            id=id,
            origin=origin,
            default_action=default_action,
            default_crops=default_crops,
            default_mask=default_mask,
            default_refresh=default_refresh,
            default_resize=default_resize,
        )

        self.exports[path] = export
        return export


@final
class Manifest(_SupportsParent):
    def __init__(
        self,
        database_path: Path,
        *,
        default_action: Action = Action.LEAVE,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action = Action.LEAVE,
        default_refresh: bool = False,
        default_resize: Resize | None = None,
    ) -> None:
        self.database_path = database_path
        self._default_action = default_action
        self._default_crops = default_crops
        self._default_mask = default_mask
        self._default_refresh = default_refresh
        self._default_resize = default_resize
        self.xcfs: Final[dict[Path, XCF]] = {}

    @property
    @override
    def default_crops(self) -> tuple[Crop, ...] | None:
        return self._default_crops

    @property
    @override
    def default_action(self) -> Action:
        return self._default_action

    @property
    @override
    def default_mask(self) -> Action:
        return self._default_mask

    @property
    @override
    def default_refresh(self) -> bool:
        return self._default_refresh

    @property
    @override
    def default_resize(self) -> Resize | None:
        return self._default_resize

    def add_xcf(
        self,
        path: Path,
        default_action: Action | None = None,
        default_crops: tuple[Crop, ...] | None = None,
        default_mask: Action | None = None,
        default_refresh: bool | None = None,
        default_resize: Resize | None = None,
    ) -> XCF:
        xcf = XCF(
            self,
            path,
            default_action=default_action,
            default_crops=default_crops,
            default_mask=default_mask,
            default_refresh=default_refresh,
            default_resize=default_resize,
        )
        self.xcfs[xcf.path] = xcf
        return xcf

    def get_export_by_id(self, id_: str) -> Export:
        for xcf in self.xcfs.values():
            for export in xcf.exports.values():
                if export.id == id_:
                    return export
        raise ValueError(f"No export with ID {id_!r}")


def _create_action_from_model(
    action_model: models.VisibilityAction | None,
) -> Action | None:
    match action_model:
        case models.VisibilityAction.SHOW:
            return Action.SHOW
        case models.VisibilityAction.HIDE:
            return Action.HIDE
        case models.VisibilityAction.LEAVE:
            return Action.LEAVE
        case None:
            return None


def _add_actions_from_model(
    group: Group,
    group_model: list[models.Group | models.Layer | str]
    | models.Group
    | models.Layer
    | str
    | None,
    action: Action,
) -> None:
    match group_model:
        case list():
            for layer_model in group_model:
                _add_actions_from_model(group, layer_model, action)

        case models.Group():
            group.add_layer(group_model.group, action)
            child_group = group.add_group(
                group_model.group,
                default_action=_create_action_from_model(group_model.default),
                default_refresh=group_model.refresh,
            )
            _add_actions_from_model(child_group, group_model.show, Action.SHOW)
            _add_actions_from_model(child_group, group_model.hide, Action.HIDE)
            _add_actions_from_model(
                child_group, group_model.leave, Action.LEAVE
            )

        case models.Layer(layer=name, mask=mask, refresh=refresh):
            group.add_layer(
                name,
                action=action,
                refresh=refresh,
                mask=_create_action_from_model(mask),
            )

        case str():
            group.add_layer(group_model, action)

        case None:
            pass


def _create_crop_from_model(model: str) -> Crop:
    match model:
        case "<content>":
            return CropContent()
        case "<layers>":
            return CropLayers()
        case str() as name:
            return CropLayer(name)


def _create_crops_from_model(
    model: Iterable[str] | str | None,
) -> tuple[Crop, ...] | None:
    match model:
        case str():
            return (_create_crop_from_model(model),)
        case Iterable():
            return tuple(map(_create_crop_from_model, model))
        case None:
            return None


def _create_resize_from_model(
    model: models.ScaleFrom | models.WidthHeight | float | None,
) -> Resize | None:
    match model:
        case models.ScaleFrom(scale_from=id_):
            return ScaleFrom(id_)
        case models.WidthHeight(
            width=width,
            height=height,
            allow_scale_up=allow_scale_up,
        ):
            return WidthHeight(
                width,
                height,
                allow_scale_up=allow_scale_up or False,
            )
        case float():
            return Scale(model)
        case int():
            raise TypeError
        case None:
            return None


def _expand_export_path(
    root_dir: Path, xcf_path: Path, export_path: Path
) -> Path:
    return (
        Path(xcf_path.parent, *export_path.parts[1:])
        if export_path.parts[0] == "$parent"
        else root_dir / export_path
    )


def _is_export_template(export_path: Path) -> bool:
    parts = export_path.parts
    return bool(parts) and parts[0].startswith("<template>")


def _add_export_from_model(
    root_dir: Path,
    xcf: XCF,
    export_path: Path,
    export_model: models.Export,
) -> Export:
    assert not _is_export_template(export_path)
    export = xcf.add_export(
        _expand_export_path(root_dir, xcf.path, export_path),
        id=export_model.id,
        origin=export_model.origin,
        default_action=_create_action_from_model(export_model.default),
        default_crops=_create_crops_from_model(export_model.crop),
        default_refresh=export_model.refresh,
        default_resize=_create_resize_from_model(export_model.resize),
    )
    _add_actions_from_model(export.root, export_model.show, Action.SHOW)
    _add_actions_from_model(export.root, export_model.hide, Action.HIDE)
    _add_actions_from_model(export.root, export_model.leave, Action.LEAVE)
    return export


def _add_xcf_from_model(
    root_dir: Path,
    manifest: Manifest,
    xcf_path: Path,
    xcf_model: models.XCF,
) -> XCF:
    xcf = manifest.add_xcf(
        root_dir / xcf_path,
        default_action=_create_action_from_model(xcf_model.default),
        default_refresh=xcf_model.refresh,
        default_resize=_create_resize_from_model(xcf_model.resize),
    )

    exports_model = xcf_model.exports

    def add_export_from_path(export_path: Path) -> None:
        if not _is_export_template(export_path):
            xcf.add_export(_expand_export_path(root_dir, xcf.path, export_path))

    match exports_model:
        case dict():
            for export_path, export_model in exports_model.items():
                if export_model is None:
                    add_export_from_path(export_path)
                elif not _is_export_template(export_path):
                    _add_export_from_model(
                        root_dir, xcf, export_path, export_model
                    )
        case list():
            for export_path in exports_model:
                add_export_from_path(export_path)
        case Path() as export_path:
            add_export_from_path(export_path)
        case None:
            pass

    return xcf


def _create_manifest_from_model(
    manifest_path: Path,
    manifest_model: models.Manifest,
) -> Manifest:
    root_dir = manifest_path.resolve(strict=True).parent

    manifest = Manifest(
        root_dir / manifest_model.database,
        default_crops=_create_crops_from_model(manifest_model.crop),
        default_refresh=if_none(manifest_model.refresh, False),
        default_resize=_create_resize_from_model(manifest_model.resize),
    )

    if manifest_model.xcfs is not None:
        for xcf_path, xcf_model in manifest_model.xcfs.items():
            _add_xcf_from_model(root_dir, manifest, xcf_path, xcf_model)

    return manifest


def load_manifest(path: Path) -> Manifest:
    manifest = _create_manifest_from_model(path, models.load_manifest(path))
    export_ids: set[str] = set()
    for xcf in manifest.xcfs.values():
        for export in xcf.exports.values():
            if export.id is not None:
                if export.id in export_ids:
                    raise ValueError(f"Duplicate export ID {export.id!r}")
                export_ids.add(export.id)
    return manifest
