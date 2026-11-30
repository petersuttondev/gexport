from gexport._export._gi import Gimp
from gexport._manifest import Export, Group


def _validate_group(group: Group, image: Gimp.Image) -> None:
    for name in group.layers:
        if image.get_layer_by_name(name) is None:
            raise ValueError(f"No layer named {name!r}")
    for child_group in group.groups.values():
        _validate_group(child_group, image)


def _validate_origin(export: Export, image: Gimp.Image) -> None:
    origin = export.origin
    if origin is not None and image.get_layer_by_name(origin) is None:
        raise ValueError(f"Cannot find origin layer {export.origin!r}")


def validate(export: Export, image: Gimp.Image):
    _validate_group(export.root, image)
    _validate_origin(export, image)
