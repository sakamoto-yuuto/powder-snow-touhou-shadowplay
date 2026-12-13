"""Straight RGBA reference math. Floating-point colors and opacity use [0, 1]."""


def smooth(t):
    t = max(0., min(1., t))
    return t*t*(3 - 2*t)


def straight_rgba(data: bytes) -> bytes:
    """Unassociate tightly packed premultiplied RGBA8, rounding half up."""
    if len(data) % 4:
        raise ValueError("Expected complete RGBA pixels")
    out = bytearray(data)
    for i in range(0, len(out), 4):
        a = out[i+3]
        if a == 255:
            continue
        for j in range(i, i+3):
            if out[j] > a:
                raise ValueError("Premultiplied component exceeds alpha")
            if a:
                out[j] = (out[j]*255 + a//2)//a
    return bytes(out)


def video_luma(y):
    """Normalize studio-range 8-bit luma before compositing."""
    return max(0., min(1., (y - 16)/219))


def compose(text, samples, *, lower=(0, 0, 0, 0), coast=0., shade=0., dark=None):
    """Straight RGBA over optional lower text, shadow and stroke support.

    samples = background luma at center and four diagonals. The center is
    sampled before lower, the four neighbors after their own lower layers.
    """
    if (len(text) != 4 or len(lower) != 4 or len(samples) != 5 or
            any(not 0 <= n <= 1 for n in (*text, *lower, *samples, coast, shade)) or
            (dark is not None and not 0 <= dark <= 1)):
        raise ValueError("Expected RGBA, five luma samples and controls in [0, 1]")
    a, la = text[3], lower[3]
    blank = (1 - a)*(1 - coast)
    opacity = 1 - blank*(1 - shade)*(1 - la)
    if opacity < .5/255:
        return (0., 0., 0., 0.)
    if dark is None:
        center = (1 - la)*samples[0] + la*sum(
            c*w for c, w in zip(lower[:3], (.2126, .7152, .0722)))
        level = .32*center*(1 - shade) + .17*sum(samples[1:])
        dark = 1 - smooth((level - .4)/.11)
    lift = dark*(1 - max(text[:3]))
    support = (1 - dark)*(1 - a)*coast
    rgb = tuple(((c + lift)*a + support + base*la*(1 - shade)*blank)/opacity
                for c, base in zip(text[:3], lower[:3]))
    return (*rgb, opacity)
