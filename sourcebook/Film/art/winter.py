"""POWDER SNOW — opaque animation backgrounds for the Skia film compositor."""
import math
import skia
import winter_filter as wf
from winter_ink import reset_cache, cache_mib
from winter_city import street,phone,roofs

from winter_rail import rails,platform,platform_empty
from winter_glass import carriage,window,ward
from winter_walk import memory,avenue
from winter_river import bridge,bridge_empty
from winter_records import records,showcase,screen_quad

SCENES = {
    "records": records, "showcase": showcase,
    "rails": rails, "platform": platform, "platform_empty": platform_empty,
    "carriage": carriage, "ward": ward, "window": window,
    "street": street, "phone": phone, "roofs": roofs,
    "bridge": bridge, "bridge_empty": bridge_empty,
    "avenue": avenue, "memory": memory,
}


def draw(canvas,scene,u,t,pan=0.0,zoom=1.0):
    """Draw into a 1920x1080 logical canvas, respecting caller scaling and clips."""
    output=canvas
    canvas=wf.staging(output) or output
    render=SCENES[scene]
    m=canvas.getTotalMatrix()
    res=2.25 if math.hypot(m.getScaleX(),m.getSkewY())>1.35 else 1.5
    save=canvas.save()
    try:
        canvas.clipRect(skia.Rect.MakeWH(1920,1080))
        canvas.drawColor(skia.ColorWHITE)
        canvas.translate(960,540)
        canvas.scale(zoom,zoom)
        canvas.translate(-960,-540)
        render(canvas,u,t,pan,res)
    finally:
        canvas.restoreToCount(save)

    if output is not canvas and not wf.submit(output):raise RuntimeError('writePixels failed')
