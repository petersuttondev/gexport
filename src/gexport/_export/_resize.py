from collections.abc import Callable

from gexport._export._gi import Gimp
from gexport._export._layout import Point, Span
from gexport._manifest import Export, Scale, ScaleFrom, WidthHeight


def _scale_span(factor: float, length: int, offset: int) -> Span:
    start = round(factor * offset)
    end = round(factor * (length + offset))
    return Span(end - start, start)


def _log_scale(
    scaled_image: Gimp.Image,
    offset: Point,
    x_factor: float,
    y_factor: float,
) -> None:
    w = scaled_image.get_width()
    h = scaled_image.get_height()
    x, y = offset
    print(f"Scaled to {w}x{h}+{x}+{y} (x{x_factor}, x{y_factor})")


def _scale(
    image: Gimp.Image,
    x_factor: float,
    y_factor: float,
    offset: Point,
    width: int | None = None,
    height: int | None = None,
) -> Point:
    x_span = _scale_span(x_factor, image.get_width(), offset.x)
    y_span = _scale_span(y_factor, image.get_height(), offset.y)
    # A requested width or height is exact. Spans can be off by one when the
    # scaled offset lands on .5
    if not image.scale(
        x_span.length if width is None else width,
        y_span.length if height is None else height,
    ):
        raise RuntimeError("Scale failed")
    offset = Point(x_span.offset, y_span.offset)
    _log_scale(image, offset, x_factor, y_factor)
    return offset


def resize(
    export: Export,
    image: Gimp.Image,
    offset: Point,
    get_scale_factor: Callable[[str], tuple[float, float]],
) -> Point:
    match export.resize:
        case Scale(factor):
            x_factor = y_factor = factor
            return _scale(image, factor, factor, offset)

        case ScaleFrom(id_):
            x_factor, y_factor = get_scale_factor(id_)
            return _scale(image, x_factor, y_factor, offset)

        case WidthHeight(width, height, allow_scale_up):
            assert width is not None or height is not None
            image_width = image.get_width()
            image_height = image.get_height()
            if width is None:
                assert height is not None
                x_factor = y_factor = height / image_height
            elif height is None:
                x_factor = y_factor = width / image_width
            else:
                x_factor = width / image_width
                y_factor = height / image_height
            if (x_factor < 1 and y_factor < 1) or allow_scale_up:
                return _scale(image, x_factor, y_factor, offset, width, height)
            return offset

        case None:
            return offset
