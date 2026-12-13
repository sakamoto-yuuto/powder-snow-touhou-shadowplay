"""Anonymous study parameters in centimetres. Colours are sRGB."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Style:
    hair: str
    highlight: str
    cloth: str
    trim: str
    half_width: float
    eye_spacing: float
    nape_length: float
    pleats: int
    hem: float


STYLES = {
    "A": Style("#204D50", "#54A8A0", "#27786D", "#D2CA7A", 8.05, 3.61, 11.0, 8, 52.0),
    "B": Style("#5C243A", "#BA6B74", "#904B30", "#E2AB54", 7.72, 3.51, 6.0, 15, 46.0),
}


def head_sections(style):
    # Height / half-width / front Y / back Y. The eye sockets use local coordinates.
    samples = [
        (138.96, 0.005, -6.1, -6.0),
        (139.5, 0.20, -6.9, -3.9),
        (141, 0.43, -7.7, -0.5),
        (143, 0.66, -8.2, 3.5),
        (146, 0.84, -8.6, 7),
        (149, 0.96, -8.8, 9.1),
        (152, 1, -8.7, 9.5),
        (155, 0.92, -8.1, 8.7),
        (158, 0.72, -6.9, 7.1),
        (160, 0.48, -4.5, 5.2),
        (161, 0.28, -2.5, 3.2),
        (161.48, 0.005, 0.1, 0.2),
    ]
    return [(z, w * style.half_width, front, back) for z, w, front, back in samples]
