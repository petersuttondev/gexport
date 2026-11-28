from collections.abc import Callable, Generator, Iterable, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Final

from rich.console import Console

from gexport._export._gi import Gimp, Gio

if TYPE_CHECKING:
    from gexport._manifest import Export

console: Final = Console()


@contextmanager
def open_image(path: Path) -> Generator[Gimp.Image]:
    image = Gimp.file_load(
        Gimp.RunMode.NONINTERACTIVE,
        Gio.File.new_for_path(str(path)),
    )

    if image is None:
        raise OSError(f"Cannot open {path}")

    try:
        yield image
    finally:
        image.delete()


@contextmanager
def open_duplicate(image: Gimp.Image) -> Generator[Gimp.Image]:
    duplicate = image.duplicate()
    try:
        yield duplicate
    finally:
        duplicate.delete()


def prepare_vector_layers(export: Export, image: Gimp.Image) -> None:
    for gimp_layer, path in traverse(
        image.get_layers(), include=lambda layer: layer.get_visible()
    ):
        if not isinstance(gimp_layer, Gimp.VectorLayer):
            continue

        if gimp_layer.is_rasterized():
            if not export.get_layer(path).refresh:
                continue
            ok = gimp_layer.refresh()
        else:
            ok = gimp_layer.rasterize()

        if not ok:
            raise RuntimeError(
                f"Failed to rasterize or refresh {gimp_layer.get_name()!r}"
            )


def _traverse(
    layers: Iterable[Gimp.Item],
    include: Callable[[Gimp.Layer], bool],
    path: list[str],
) -> Iterable[tuple[Gimp.Layer, Sequence[str]]]:
    for layer in layers:
        if not isinstance(layer, Gimp.Layer):
            raise TypeError()
        if include(layer):
            path.append(layer.get_name())
            yield layer, path
            if isinstance(layer, Gimp.GroupLayer):
                yield from _traverse(layer.get_children(), include, path)
            path.pop()


def traverse(
    layers: Iterable[Gimp.Layer],
    include: Callable[[Gimp.Layer], bool] = lambda _: True,
):
    return _traverse(layers, include, [])
