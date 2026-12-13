"""Read curated ACCAD, 100STYLE and CMU sources, then fit a supplied rig in centimetres."""
from pathlib import Path
from zipfile import ZipFile
from types import SimpleNamespace
from scipy.interpolate import CubicSpline
from scipy.ndimage import minimum_filter1d, maximum_filter1d
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.ndimage import gaussian_filter1d

G = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])
I = np.eye(3)
X, Y, Z = I


def norm(x):
    return np.linalg.norm(x, axis=-1)


def dot(a, b):
    return np.sum(a * b, axis=-1)


def unit(x):
    return x / np.maximum(1e-10, norm(x))[..., None]


def mv(m, v):
    return (m @ v[..., None])[..., 0]


def tr(m):
    return m.swapaxes(-2, -1)


def euler(seq, q):
    if len(seq) == 1 and np.ndim(q) == 1:
        q = np.asarray(q)[:, None]
    return Rot.from_euler(seq, q, degrees=True).as_matrix()


def smooth(x, s):
    return gaussian_filter1d(x, s, axis=0, mode="nearest") if s > 0 else x


def frame(x, z):
    z = unit(z)
    y = unit(np.cross(z, x))
    return np.stack([np.cross(y, z), y, z], axis=-1)


def orient(a, b):
    u, v = unit(a), unit(b)
    a, b = np.broadcast_arrays(u, v)
    q = np.concatenate((np.cross(a, b), (1 + dot(a, b))[..., None]), axis=-1)
    if np.any(norm(a) < 1e-9) or np.any(norm(b) < 1e-9):
        raise ValueError("Cannot align a zero vector")
    # Antiparallel rays have no unique axis. Pick a stable perpendicular.
    opposite = norm(q) < 1e-10
    if np.any(opposite):
        perp = unit(np.cross(a, I[np.argmin(abs(a), axis=-1)]))
        q = np.where(
            opposite[..., None], np.concatenate([perp, np.zeros_like(q[..., 3:])], axis=-1), q
        )
    return Rot.from_quat(q).as_matrix()


def matclean(x, s):
    a = smooth(x, s)
    return frame(a[..., 0], a[..., 2])


def arm0(d, axis):
    return frame(-axis, -d)


def _read_asf(code, folder):
    f = (Path(folder) / (code.split("_")[0] + ".asf")).read_text()
    data, hie = f.split(":hierarchy")
    parents = {}
    for line in hie.splitlines():
        s = line.split()
        if len(s) > 1:
            for child in s[1:]:
                parents[child] = s[0]
    dof = {}
    lengths = {}
    axes = {}
    dirs = {}
    for chunk in data.split(":bonedata")[1].split("begin")[1:]:
        props = {t[0]: t[1:] for line in chunk.strip().splitlines() if (t := line.split())}
        n = props["name"][0]
        if props["axis"][3] != "XYZ":
            raise ValueError("Expected XYZ ASF joint axes")
        dof[n] = "".join(t[-1] for t in props.get("dof", []))
        lengths[n] = float(props["length"][0]) * (2.54 / 0.45)
        axes[n] = euler("xyz", np.array(props["axis"][:3], float))
        dirs[n] = unit(np.array(props["direction"], float))
    a = (Path(folder) / (code + ".amc")).read_text()
    # Split only joint lines. Frame numbers and version headers carry no joint channels.
    rows = {}
    for line in a.splitlines():
        if line and line[0].isalpha():
            key, *vals = line.split()
            rows.setdefault(key, []).append(vals)
    vals = {k: np.asarray(v, float) for k, v in rows.items()}
    m = {"root": G @ euler("xyz", vals["root"][:, 3:])}
    p = {"root": (vals["root"][:, :3] @ G.T) * (2.54 / 0.45)}
    for n, par in parents.items():
        c = axes[n]
        if not dof[n]:
            m[n] = m[par]
        else:
            if len(vals[n]) != len(m["root"]):
                raise ValueError("Missing AMC channels")
            m[n] = m[par] @ c @ euler(dof[n], vals[n]) @ c.T
        p[n] = p[par] + (m[n] @ dirs[n]) * lengths[n]
    r = {
        "pelvis": m["root"] @ G.T,
        "spine": m["upperback"] @ G.T,
        "chest": m["thorax"] @ G.T,
        "neck": m["upperneck"] @ G.T,
        "head": m["head"] @ G.T,
    }
    for side in "lr":
        s = "." + side.upper()
        for joint, name in zip(["femur", "tibia", "foot"], ["thigh", "shin", "foot"]):
            r[name + s] = m[side + joint] @ axes[side + "femur"] @ G.T
        r["clav" + s] = m[side + "clavicle"] @ G.T
        base = arm0(dirs[side + "humerus"], axes[side + "radius"][:, 0])
        for joint, name in zip(
            ["humerus", "radius", "wrist", "hand"], ["upper_arm", "forearm", "wrist", "hand"]
        ):
            r[name + s] = m[side + joint] @ base
    hip = (p["lhipjoint"] + p["rhipjoint"]) / 2
    leg = (lengths["lfemur"] + lengths["ltibia"] + lengths["rfemur"] + lengths["rtibia"]) / 2
    return r, hip, leg, 60 if code in ("80_46", "33_01") else 120, p


def _read_bvh(code, folder):
    style = code in ("PFW", "PID")
    male = code.startswith("M")
    order = "YXZ" if style else "ZXY"
    if style:
        t = (Path(folder) / ("HandsInPockets_" + code[1:] + ".bvh")).read_text(encoding="ascii")
        for side in ("Left", "Right"):
            for a, b in [
                ("Shoulder", "Arm"),
                ("Collar", "Shoulder"),
                ("Elbow", "ForeArm"),
                ("Wrist", "Hand"),
                ("Hip", "UpLeg"),
                ("Knee", "Leg"),
                ("Ankle", "Foot"),
                ("Toe", "ToeBase"),
            ]:
                t = t.replace(side + a, side + b)
        t = t.replace("Chest4", "Spine1").replace("Chest2", "Spine")
    else:
        label = "Male1" if male else "Female1"
        with ZipFile(Path(folder) / (label + "_bvh.zip")) as z:
            n = next(
                n
                for n in z.namelist()
                if n.startswith(label + "_" + (code[1:] if male else code) + "_")
                and (("T2" in n) == (code == "B02"))
            )
            t = z.read(n).decode("ascii")
    t = t.replace(chr(13), "")
    hierarchy, motion = t.split("MOTION")
    parent = {}
    offsets = {}
    stack = []
    for line in hierarchy.splitlines():
        line = line.split()
        if not line:
            continue
        if line[0] in ("ROOT", "JOINT", "End"):
            name = line[1] if line[0] != "End" else stack[-1] + "End"
            parent[name] = stack[-1] if stack else None
            stack.append(name)
        elif line[0] == "OFFSET":
            offsets[name] = np.asarray(line[1:], float)
        elif line[0] == "CHANNELS" and line[-3:] != [a + "rotation" for a in order]:
            raise ValueError("Unexpected BVH rotation order")
        elif line[0] == "}":
            stack.pop()
    lines = motion.strip().splitlines()
    fps = int(round(1 / float(lines[1].split()[-1])))
    a = np.fromstring(" ".join(lines[2:]), sep=" ").reshape(int(lines[0].split()[-1]), -1)
    p = {}
    m = {}
    j = 3
    for b, par in parent.items():
        if b.endswith("End"):
            m[b] = m[par]
        else:
            m[b] = (G if not par else m[par]) @ euler(order, a[:, j : j + 3])
            j += 3
        p[b] = a[:, :3] @ G.T if not par else p[par] + m[par] @ offsets[b]
    if j != a.shape[1]:
        raise ValueError("Unexpected BVH channel count")
    r = {
        b: m[t] @ G.T
        for b, t in zip(
            ["pelvis", "spine", "chest", "neck", "head"],
            ["Hips", "Spine", "Spine1", "Neck", "Head"],
        )
    }
    if male:
        hip = (p["LeftUpLeg"] + p["RightUpLeg"]) / 2
        line = p["LeftUpLeg"] - p["RightUpLeg"]
        shoulder = p["LeftArm"] - p["RightArm"]
        r["pelvis"] = m["Hips"]
        r["spine"] = frame(line + shoulder, p["Spine1"] - p["Spine"])
        r["chest"] = frame(shoulder, p["Neck"] - p["Spine1"])
        r["neck"] = frame(shoulder, p["Head"] - p["Neck"])
        # Calibrate the nonstandard Male 1 head frame on its actual stand capture.
        if code == "MA1":
            r["head"] = m["Head"]
        else:
            ref = _read_bvh("MA1", folder)[0]
            refmat = Rot.from_matrix(tr(ref["head"]) @ ref["chest"]).mean().as_matrix()
            r["head"] = m["Head"] @ refmat
            neutral = frame(
                ref["pelvis"] @ (offsets["LeftUpLeg"] - offsets["RightUpLeg"]),
                np.broadcast_to(Z, (len(ref["pelvis"]), 3)),
            )
            r["pelvis"] = (
                m["Hips"] @ Rot.from_matrix(tr(ref["pelvis"]) @ neutral).mean().as_matrix()
            )
    for side in ["Left", "Right"]:
        s = "." + side[0]
        for joint, name in zip(
            ["UpLeg", "Leg", "Foot", "Shoulder"], ["thigh", "shin", "foot", "clav"]
        ):
            r[name + s] = m[side + joint] @ G.T
        if male:
            r["clav" + s] = r["chest"]
            # Use the observed segment axes of the male skeleton, which is not
            # delivered with the same neutral orientations as the female skeleton.
            for out, joint, nextjoint in [("thigh", "UpLeg", "Leg"), ("shin", "Leg", "Foot")]:
                ray = p[side + joint] - p[side + nextjoint]
                r[out + s] = frame(0.75 * r["pelvis"][:, :, 0] + 0.25 * r["foot" + s][:, :, 0], ray)
        arm = m[side + "Arm"]
        fore = m[side + "ForeArm"]
        d0 = unit(offsets[side + "ForeArm"])
        d1 = unit(offsets[side + "Hand"])
        # Estimate the hinge from the source, not the target clothing.
        axis = np.cross(d0, (tr(arm) @ fore) @ d1)
        hinge = unit((axis * norm(axis)[:, None]).sum(axis=0))
        base = arm0(d0, hinge)
        base1 = arm0(d1, hinge)
        r["upper_arm" + s] = arm @ base
        r["forearm" + s] = fore @ base1
        r["wrist" + s] = fore @ base1
        r["hand" + s] = m[side + "Hand"] @ base1
    hip = (p["LeftUpLeg"] + p["RightUpLeg"]) / 2
    leg = sum(norm(offsets[b]) for b in ("LeftLeg", "LeftFoot"))
    return r, hip, leg, fps, p


RATE = 60
WINDOWS = {
    "pirouette": ("05_11", 0, 4.9, "侧踏后连续双转，右臂扬至斜上"),
    "arabesque": ("05_07", 2.1, 9.85, "小跳、单足后抬、偏轴回旋后定点"),
    "jete": ("05_19", 0.55, 6.5, "交叉步起跳，空中绕转，双臂高举后放下"),
    "unfurl": ("05_02", 2.65, 8.8, "换臂划弧、原地转身后舒展"),
    "fold": ("49_13", 0.85, 4.35, "单足重心，双臂从高位收回，躬身垂首"),
    "balance": ("49_18", 0.8, 5.85, "从高位徐徐平展双臂，右膝提起"),
    "leap": ("49_04", 0.1, 2.05, "助跑，轻跃展臂，单足落地"),
    "reach": ("15_07", 13.65, 16.55, "两臂前上伸展，踮脚，落回脚跟"),
    "pickup": ("137_22", 3.75, 10.8, "小步前移，右手俯身拾取，再捧至胸口"),
    "kneel": ("23_03", 0, 5.8, "右手前探，单膝跪下，再起身"),
    "tears": ("80_46", 0.7, 7.95, "双手靠近下颌，低头掩面"),
    "orbit_a": ("20_09", 0, 5.4, "双人环舞 A，跳步绕圈"),
    "orbit_b": ("21_09", 0, 5.4, "双人环舞 B，跳步绕圈"),
    "pivot_a": ("20_10", 0.55, 4.25, "双人同心转 A，右手牵引，左臂打开"),
    "pivot_b": ("21_10", 0.55, 4.25, "双人同心转 B，右手牵引，左臂打开"),
    "walk": ("B03", 0.15, 7.45, "自然连续直行"),
    "arrive": ("B02", 0, 4.85, "走近后合足停下"),
    "retreat": ("B08", 2.6, 9.7, "退步后停顿，再向前走"),
    "about": ("B15", 2.6, 9.7, "行进间转身折返"),
    "pursue": ("C05", 0.55, 5.1, "由站立起步，迈步加速成跑"),
    "halt": ("C02", 0, 3.1, "急跑后刹步，身体回稳"),
    "look": ("A04", 6.65, 13.8, "女性回首、低头，再抬起"),
    "stride": ("MB3", 0.15, 5.95, "男性平速直行，自然摆臂"),
    "settle": ("MB2", 1.7, 7.45, "男性减速，合步停住"),
    "turnback": ("MB15", 1.95, 8.8, "男性步行中转身折返"),
    "glance": ("MA4", 9.45, 12.1, "男性低头后向左回望，转回正面"),
    "pockets": ("PFW", 100.5, 103.9, "双手揣兜、微低头慢行"),
    "pocket_turn": ("PFW", 75.5, 80.5, "双手揣兜、低头走弧线"),
    "pocket_idle": ("PID", 5.1, 11.45, "手移向口袋，换重心停步低头"),
    "slowstop": ("16_33", 0, 2.35, "缓行收步，视线下垂"),
    "jog": ("16_36", 0.05, 1.55, "轻跑直行"),
    "jogstop": ("104_09", 0, 2.85, "小跑减速，落步停稳"),
    "touch": ("23_04", 0.05, 3.85, "走近，右臂前伸，手停在对方肩旁"),
    "downcast": ("111_14", 0.7, 8.9, "垂首慢行，落肩转向"),
    "medal_throw": ("111_33", 5, 7.82, "右手空掷。CMU 动捕与手工关键姿态"),
    "medal_memory": ("111_33", 4.79, 7.46, "退步、开步、举手、挥出。CMU 动捕与手工关键姿态"),
}


def rx(d):
    return euler("x", d)


def ry(d):
    return euler("y", d)


def rz(d):
    return euler("z", d)


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def ramp(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def cliprot(m, degrees, amount=1):
    v = Rot.from_matrix(m).as_rotvec() * amount
    q = np.deg2rad(degrees)
    return Rot.from_rotvec(v * np.minimum(1, q / np.maximum(1e-8, norm(v)))[..., None]).as_matrix()


def blendrot(a, b, t):
    v = Rot.from_matrix(tr(a) @ b).as_rotvec()
    return a @ Rot.from_rotvec(v * np.asarray(t)[..., None]).as_matrix()


def yaw(r):
    return np.unwrap(np.arctan2(r[:, 1, 0], r[:, 0, 0])) * 180 / np.pi


def normalize(slug, folder):
    code, t0, t1, desc = WINDOWS[slug]
    r, hip, leg, fps, p = (_read_asf if "_" in code else _read_bvh)(code, folder)
    time = np.arange(len(hip)) / fps
    if time[-1] + 0.001 < t1 or t0 < 0:
        raise ValueError("Source too short for selected window")
    grid = np.arange(round(t0 * RATE), round(t1 * RATE) + 1) / RATE
    clock = grid - grid[0]
    bvh = "_" not in code
    run = slug in ("pursue", "halt", "leap", "orbit_a", "orbit_b", "jog", "jogstop")
    fast = run or code.startswith(("05", "20", "21")) or slug.startswith("medal_")

    def take(x, width):
        return CubicSpline(time, smooth(x, width * fps), axis=0)(grid)

    for name, x in r.items():
        width = 0.029 if fast else 0.042
        if name.startswith(("wrist", "hand")):
            width = 0.067 if fast else 0.093
        if name.startswith("foot"):
            width = 0.047 if fast else 0.063
        if name.startswith(("thigh", "shin", "pelvis")):
            width = 0.021 if fast else 0.035
        if name.startswith(("upper_arm", "forearm")):
            width = 0.037 if fast else 0.05
        r[name] = matclean(take(x, width), 0)
    hip = take(hip, 0.019 if fast else 0.03)
    shift = yaw(r["chest"])[:8].mean()
    if slug in [
        "walk",
        "arrive",
        "retreat",
        "about",
        "pursue",
        "halt",
        "leap",
        "jog",
        "jogstop",
        "stride",
        "settle",
        "turnback",
        "slowstop",
        "pockets",
    ]:
        dv = (
            hip[
                min(
                    len(hip) - 1,
                    round(
                        dict(about=1.9, retreat=2.3, halt=1, turnback=1.6, jogstop=1.35).get(
                            slug, 3.3
                        )
                        * RATE
                    ),
                )
            ]
            - hip[0]
        )
        if slug == "retreat":
            dv = -dv
        shift = np.degrees(np.arctan2(dv[0], -dv[1]))
    view = rz(-shift)
    hip = hip @ view.T
    for name in r:
        r[name] = view @ r[name]
    ankle = {}
    for side, tag in [("L", "Left"), ("R", "Right")]:
        pt = tag + "Foot" if bvh else side.lower() + "tibia"
        ankle["." + side] = take(p[pt], 0.023 if fast else 0.036) @ view.T
    return SimpleNamespace(
        name=slug,
        code=code,
        bvh=bvh,
        hip=hip,
        ankle=ankle,
        r=r,
        leg=leg,
        fast=fast,
        run=run,
        shift=shift,
        t=clock,
        source_time=grid,
        description=desc,
    )


def rig(names, parents, heads, tails, bases, soles=None):
    """Create a topologically ordered skeleton with world-space rest frames."""
    names = list(names)
    n = len(names)
    heads, tails, bases = [np.asarray(x, float) for x in (heads, tails, bases)]
    if n < 2 or names[0] != "root" or len(set(names)) != n or len(parents) != n or parents[0] != -1:
        raise ValueError("Expected unique names with root first, parent -1")
    if any(
        not isinstance(p, (int, np.integer)) or not 0 <= p < i for i, p in enumerate(parents) if i
    ):
        raise ValueError("Every parent must precede its child")
    if heads.shape != (n, 3) or tails.shape != (n, 3) or bases.shape != (n, 3, 3):
        raise ValueError("Unexpected rest array shape")
    if not all(np.isfinite(x).all() for x in (heads, tails, bases)) or not np.allclose(heads[0], 0):
        raise ValueError("Expected finite arrays with root at origin")
    if not np.allclose(tr(bases) @ bases, I, atol=1e-5) or not np.allclose(np.linalg.det(bases), 1):
        raise ValueError("Expected right-handed rest rotations")
    return SimpleNamespace(
        names=names,
        parent={names[i]: names[p] for i, p in enumerate(parents) if i},
        h=dict(zip(names, heads)),
        d=dict(zip(names, tails - heads)),
        R=dict(zip(names, bases)),
        soles=soles,
    )


def fk(g, m):
    h = {"root": np.zeros(3)}
    for b in g.names[1:]:
        p = g.parent[b]
        h[b] = h[p] + m[p] @ (g.h[b] - g.h[p])
    return h


def bindbasis(g, m):
    n = len(m[g.names[1]])
    if not np.allclose(m["root"], I):
        raise ValueError("Root rotation must be identity. Put heading on pelvis.")
    q = np.zeros((n, len(g.names), 4))
    q[..., 0] = 1
    for i, b in enumerate(g.names[1:], 1):
        k = g.parent[b]
        local = g.R[b].T @ tr(m[k]) @ m[b] @ g.R[b]
        qs = Rot.from_matrix(local).as_quat(scalar_first=True)
        signs = np.sign(dot(qs[:-1], qs[1:]))
        qs[1:] *= np.cumprod(np.where(signs < 0, -1, 1))[:, None]
        q[:, i] = qs
    return q.astype("f4")


def arm(g, a, m, s):
    """Use source directions and elbow plane, with shoulder compensation for a narrower rig."""
    r = a.r
    sgn = 1 if s == ".L" else -1
    T = m["chest"]
    up = "upper_arm" + s
    fore = "forearm" + s
    hand = "hand" + s
    clav = "clav" + s
    du = -(tr(T) @ r[up])[:, :, 2]
    df = -(tr(T) @ r[fore])[:, :, 2]
    # Upper arm separation below waist height, faded completely in front of the torso.
    protect = ramp(-du[:, 2], 0.4, 0.92) * ramp(np.abs(du[:, 1]), 0.67, 0.28)
    protect *= ramp(-df[:, 1], 1.0, 0.45)
    if a.name in ("pickup", "kneel", "tears", "reach"):
        protect *= 0.4
    if a.code in ("PFW", "PID"):
        protect *= 0.025
    corr = np.maximum(0, 0.26 - du[:, 0] * sgn) * protect
    du = unit(du + (corr * sgn)[:, None] * X)
    df = unit(df + (0.37 * corr * sgn)[:, None] * X)
    # Preserve captured collar motion where present, reinforce elevation when lifting.
    shrug = ramp(du[:, 2], -0.72, 0.96)
    C = cliprot(tr(r["chest"]) @ r[clav], 16, 0.66)
    m[clav] = T @ rz(sgn * (du[:, 1] * 14 - 2)) @ ry(-sgn * (28 * shrug)) @ C
    # True elbow hinge and palm twist partially relaxed. The upper arm rotates about
    # the target rest ray, never the forearm or sleeve center.
    for b, d in [(up, du), (fore, df)]:
        basis = orient(g.d[b], -Z)
        target = mv(T, d)
        motion = orient(-r[b][:, :, 2], target) @ r[b]
        if b == fore:
            tw = Rot.from_matrix(tr(r[b]) @ r["wrist" + s]).as_rotvec()[:, 2]
            motion = motion @ rz(np.clip(np.degrees(tw) * 0.32, -25, 25))
        m[b] = motion @ basis
    # Bind palm facing inward. Only include filtered real wrist bend, capped to prevent
    # a noisy hand track from breaking the line of the sleeve.
    palm = tr(r["wrist" + s]) @ r[hand]
    bend = cliprot(palm, 26, 0.53 if not a.bvh else 0.76)
    basis = orient(g.d[hand], -Z)
    twist = Rot.from_matrix(tr(r[fore]) @ r["wrist" + s]).as_rotvec()[:, 2]
    m[hand] = (
        m[fore]
        @ tr(orient(g.d[fore], -Z))
        @ rz(np.clip(np.degrees(twist) * 0.25, -18, 18))
        @ bend
        @ basis
    )
    wrist = tr(m[fore]) @ m[hand]
    # Filter the axial component in the parent's frame separately from reach.
    # This avoids twisting sleeves in a pirouette without smoothing away the gesture.
    for b, limit in [(up, 110), (fore, 88)]:
        parent = m[g.parent[b]]
        local = tr(parent) @ m[b]
        ray = unit(g.d[b])
        swing = orient(ray, local @ ray)
        axial = Rot.from_matrix(tr(swing) @ local).as_rotvec()
        turn = np.unwrap(dot(axial, ray))
        turn -= np.rint(np.median(turn) / (2 * np.pi)) * 2 * np.pi
        cap = np.deg2rad(limit)
        angle = cap * np.tanh(smooth(turn, 3.4 if a.fast else 3.9) / cap)
        m[b] = parent @ swing @ Rot.from_rotvec(angle[:, None] * ray).as_matrix()
    m[hand] = m[fore] @ wrist


def upper(g, a):
    r = a.r
    cmu5 = a.code.startswith("05")
    bias = 19 if cmu5 else 11 if a.code.startswith("49") else -3 if a.bvh else 3
    if a.code.startswith("M"):
        bias = 0
    if a.code.startswith("P"):
        bias = -9
    if a.code.startswith("111"):
        bias = 12
    m = dict(root=I, pelvis=r["pelvis"] @ rx(-bias))
    m["spine"] = blendrot(m["pelvis"], r["spine"], 0.78)
    m["chest"] = r["chest"]
    neck = cliprot(tr(m["chest"]) @ r["neck"], 30, 0.55)
    m["neck"] = m["chest"] @ neck
    head = r["head"] @ rx(-11 if cmu5 else -7 if not a.bvh else -1)
    m["head"] = m["chest"] @ cliprot(tr(m["chest"]) @ head, 64, 0.94)
    for s in [".L", ".R"]:
        arm(g, a, m, s)
    return m


def decode(g, q, loc):
    mats = {}
    p = {}
    for i, n in enumerate(g.names):
        b = Rot.from_quat(q[:, i], scalar_first=True).as_matrix()
        if i == 0:
            p[n] = loc
            mats[n] = g.R[n] @ b
        else:
            k = g.parent[n]
            u = mats[k] @ g.R[k].T
            p[n] = p[k] + u @ (g.h[n] - g.h[k])
            mats[n] = u @ g.R[n] @ b
    m = {n: v @ g.R[n].T for n, v in mats.items()}
    return p, m


def sole(g, s):
    if g.soles is None:
        raise ValueError("Provide ankle-relative shoe points for each side")
    return np.asarray(g.soles[s], float)


def groundpoints(g, m, loc=0):
    h = fk(g, m)
    clouds = [h["foot" + s][:, None, :] + sole(g, s) @ tr(m["foot" + s]) for s in (".L", ".R")]
    points = np.stack(clouds, 1)
    if np.ndim(loc) > 0:
        points += np.asarray(loc)[:, None, None, :]
    return points


def ankle_motion(g, a, m, s):
    k = "foot" + s
    ori = a.r[k]
    ank = a.ankle[s]
    # Level the shoe under load; retain the toe action during a step, balance or leap.
    floor = np.percentile(ank[:, 2], 8)
    low = min(floor, 12.25 if a.bvh else 8.2)
    if a.code.startswith("05"):
        low = min(floor, 7.4)
    w = ramp(ank[:, 2] - low, 3.7, 0.5)
    v = smooth(norm(np.gradient(ank, axis=0)) * RATE, 1.0)
    still = w * ramp(v, 67, 16)
    baseline = np.degrees(np.arcsin(np.clip(ori[:, 2, 1], -1, 1)))
    # Actual calibration frames may cover the full clip or be absent for a lifted foot.
    idx = still > 0.26
    if idx.sum() < 5:
        idx = w > 0.65
    ref = np.clip(np.median(baseline[idx]), -17, 13) if np.any(idx) else 0.0
    foot = ori @ rx(-ref)
    forward = -foot[:, :, 1]
    pitch = np.degrees(-np.arcsin(np.clip(forward[:, 2], -1, 1)))
    roll = -np.degrees(np.arctan2(foot[:, 2, 0], foot[:, 2, 2] + 1e-8))
    roll = np.clip(roll, -23, 23) * (1 - w) * 0.57
    # The early mocap toe joints are noisy. Replace excessive excursions by the measured
    # altitude of the ankle over the metatarsal pad when the toe remains close to ground.

    sh = m["shin" + s] @ tr(orient(g.d["shin" + s], -Z))
    # Relative swing and twist keep the lifted ankle continuous past vertical.
    relative = tr(sh) @ foot
    v = Rot.from_matrix(relative).as_rotvec() * 180 / np.pi
    good = norm(v) < 101
    if np.count_nonzero(good) > 4:
        for dim in range(3):
            v[:, dim] = np.interp(a.t, a.t[good], v[good, dim])
    v[:, 0] = np.clip(v[:, 0], -46, 66)
    v[:, 1] = np.clip(v[:, 1], -14, 14)
    v[:, 2] = np.clip(v[:, 2], -39, 39)
    free = sh @ Rot.from_rotvec(np.deg2rad(smooth(v, 2.7))).as_matrix()
    # Low-pass the azimuth of the shoe axis in ground coordinates.

    aturn = smooth(yaw(foot), 1.85 if a.fast else 3.6)
    pitch = np.clip(pitch, -27, 71)
    dp = ank[:, 2] - low
    expected = np.degrees(np.arcsin(np.clip(dp / 13.0, 0, 0.93)))
    blend = ramp(dp, 1.0, 8.0) * ramp(pitch, 15, 42) * ramp(dp, 22, 11)
    pitch = (1 - blend * 0.62) * pitch + blend * 0.62 * expected
    pitch = smooth(pitch * (1 - still * 0.995) * (1 - w * 0.23), 1.6)
    roll = smooth(roll, 2.0)
    tilt = rz(aturn) @ rx(pitch) @ ry(roll)
    angle = np.degrees(Rot.from_matrix(tr(sh) @ tilt).magnitude())
    load = ramp(dp, 19, 5) * ramp(angle, 91, 55)
    load = smooth(load, 1.6) * ramp(angle, 112, 79)
    m[k] = matclean(blendrot(free, tilt, load), 1.35)


def lower(g, a, m):
    for s in [".L", ".R"]:
        f = a.r["thigh" + s]
        shin = a.r["shin" + s]
        rel = tr(m["pelvis"]) @ f
        swing = orient(Z, rel[:, :, 2])
        raw = (yaw(tr(swing) @ rel) + 180) % 360 - 180
        keep = np.abs(raw) < 81
        if not keep.all() and keep.any():
            raw = np.interp(a.t, a.t[keep], raw[keep])
        twist = smooth(raw, 1.6)
        thigh = m["pelvis"] @ swing @ rz(twist)
        m["thigh" + s] = thigh @ orient(g.d["thigh" + s], -Z)
        if a.bvh:
            full = shin
        else:
            angle = Rot.from_matrix(tr(f) @ shin).as_euler("xyz", degrees=True)[:, 0]
            angle = np.maximum(3, smooth(angle, 1))
            if a.code.startswith("05"):
                angle = np.maximum(4, angle - 6 * ramp(angle, 70, 18))
            full = thigh @ rx(angle)
        m["shin" + s] = full @ orient(g.d["shin" + s], -Z)
        ankle_motion(g, a, m, s)


def steps(points):
    z = points[:, :, :, 2]
    floor = np.min(z, axis=2)
    zone = np.exp(-(z - floor[:, :, None]) / 0.25)
    zone /= zone.sum(axis=2, keepdims=True)
    weights = 0.5 * (zone[1:] + zone[:-1])
    # Velocity of the material points in contact, ignoring the changing pressure center.
    d = (np.diff(points, axis=0) * weights[:, :, :, None]).sum(2)
    return d, floor, zone


def estimate(g, a, m):
    grounded = groundpoints(g, m)
    hip = (a.hip - a.hip[0]) * ((norm(g.d["thigh.L"]) + norm(g.d["shin.L"])) / a.leg)
    pts = grounded + hip[:, None, None, :]
    d, fl, zone = steps(pts)
    # A narrower stance and a higher heel can lower the swing foot below its
    # support mate. Elevate it using its measured tangential speed as evidence.
    v = norm(d[:, :, :2]) * RATE
    vel = smooth(np.vstack([v[:1], v]), 1.5)
    H = fl - fl.min(axis=1, keepdims=True)
    bias = ramp(vel, 24, 147) * 5.0
    gap = np.maximum(0, bias - H)
    gap = smooth(gap, 1.1)
    # Correct the moving leg locally; avoid raising body weight over an airborne toe.
    for i, s in enumerate([".L", ".R"]):
        goal = fk(g, m)["foot" + s] + gap[:, i, None] * Z
        ik(g, m, s, np.zeros_like(hip), goal, np.ones(len(hip)))
    grounded = groundpoints(g, m)
    pts = grounded + hip[:, None, None, :]
    d, fl, zone = steps(pts)
    bottom = fl.min(axis=1)
    # During jumps, preserve the original flight curve. No inferred ballistic motion.
    vz = bottom - np.percentile(bottom, 25)
    if a.name in (
        "arabesque",
        "jete",
        "pursue",
        "leap",
        "halt",
        "orbit_a",
        "orbit_b",
        "jog",
        "jogstop",
    ):
        air = ramp(vz, 2.0, 6.0) * np.maximum(0, vz - 1.8)
        air = smooth(air, 0.85)
    else:
        air = 0 * vz
    # Compensate only the horizontal velocity of the contact patch, preserving travel.
    h = fl - bottom[:, None]
    w = np.exp(-0.5 * (h[:-1] + h[1:]) / 0.48)
    vx = norm(d[:, :, :2]) * RATE
    w *= 0.03 + np.exp(-0.5 * (vx / 34) ** 2)
    w /= w.sum(1, keepdims=True)
    conf = ramp(np.minimum(air[1:], air[:-1]), 3.5, 0.18)
    conf *= ramp(np.sum(vx * w, axis=1), 185, 64)
    dx = np.sum(d[:, :, :2] * w[:, :, None], axis=1) * conf[:, None]
    root = hip.copy()
    root[1:, :2] -= np.cumsum(dx, axis=0)
    root[:, 2] += air - bottom
    return root


def runs(v):
    spans = np.flatnonzero(np.diff(np.r_[0, np.asarray(v, "i4"), 0])).reshape(-1, 2)
    return [(int(l), int(r)) for l, r in spans if r - l >= 6]


def ik(g, m, s, root, goal, weight):
    thigh = "thigh" + s
    shin = "shin" + s
    foot = "foot" + s
    h = fk(g, m)
    hip = h[thigh] + root
    knee = h[shin] + root
    ankle = h[foot] + root
    desired = mix(ankle, goal, weight)
    delta = desired - hip
    axis = np.where((norm(delta) < 1.0e-9)[:, None], unit(knee - hip), unit(delta))
    aa = norm(g.d[thigh])
    bb = norm(g.d[shin])
    d = norm(delta).clip(abs(aa - bb) + 1e-4, aa + bb - 0.001)
    x = (aa * aa - bb * bb + d * d) / (2 * d)
    y = np.sqrt(np.maximum(0, aa * aa - x * x))
    # Reuse the captured bend plane, including knee direction under a turnout.
    old = unit(ankle - hip)
    pole = knee - hip - dot(knee - hip, old)[:, None] * old
    # Near full extension use the captured thigh twist instead of an unstable pole.
    front = m[thigh] @ (-Y)
    pole = mix(front, unit(pole), ramp(norm(pole), 0.22, 1.4))
    pole = unit(pole - dot(pole, axis)[:, None] * axis)
    fallback = unit(np.cross(axis, I[np.argmin(np.abs(axis), axis=-1)]))
    pole = np.where((norm(pole) < 1.0e-6)[:, None], fallback, pole)
    new = x[:, None] * axis + y[:, None] * pole
    for b, fr, to in [(thigh, knee - hip, new), (shin, ankle - knee, d[:, None] * axis - new)]:
        m[b] = orient(fr, to) @ m[b]


def anchor(g, a, m, loc):
    """Remove small residual drift of the unloaded foot during double support."""
    pts = groundpoints(g, m, loc)
    h = fk(g, m)
    N = len(loc)
    index = np.arange(N)
    target = {}
    weight = {}
    minimum = loc[:, 2].copy()
    for j, s in enumerate((".L", ".R")):
        foot = "foot" + s
        pos = h[foot] + loc
        sole_z = pts[:, j, :, 2].min(1)
        flatness = 1 - m[foot][:, 2, 2]
        av = smooth(norm(np.gradient(pos, axis=0)) * RATE, 1)
        turn = smooth(np.abs(np.gradient(yaw(m[foot]))) * RATE, 1.0)
        mask = (sole_z < 1.05) & (flatness < 0.007) & (av < 39.0) & (turn < 78.0)
        mask = minimum_filter1d(maximum_filter1d(mask, 3), 3)
        wt = np.zeros(N)
        goal = pos.copy()
        for l, r in runs(mask):
            span = slice(l, r)
            if np.ptp(pos[span], axis=0).max() > 10:
                continue
            side = m[foot][span, :, 0].mean(axis=0)
            held = rz(np.degrees(np.arctan2(side[1], side[0])))
            lock = np.median(pos[span], axis=0)
            lock[2] = g.h[foot][2]
            fade = ramp(index, l - 5, l) * ramp(index, r + 4, r - 1)
            sel = fade > wt
            m[foot][sel] = blendrot(m[foot][sel], held, fade[sel])
            goal[sel] = lock
            wt[sel] = fade[sel]
        target[s] = goal
        weight[s] = wt
        delta = mix(pos, goal, wt) - h["thigh" + s] - loc
        # If a slight change in leg proportions leaves the straight leg just short,
        # lower the hip by the minimum amount needed to keep the planted foot still.
        d = norm(g.d["thigh" + s]) + norm(g.d["shin" + s]) - 0.018
        zg = np.sqrt(np.maximum(0, d * d - norm(delta[:, :2]) ** 2))
        minimum = np.minimum(
            minimum, loc[:, 2] + np.maximum(-1.9, np.minimum(0, zg + delta[:, 2])) * wt
        )
    loc[:, 2] -= smooth(maximum_filter1d(loc[:, 2] - minimum, 3), 1.1)
    for s in [".L", ".R"]:
        ik(g, m, s, loc, target[s], weight[s])
    pts = groundpoints(g, m, loc)
    dz = pts[..., 2].min(axis=(1, 2))
    loc[:, 2] -= np.minimum(0, dz)
    return loc


def minimize_slip(dx, weight, stiffness=18):
    # y is a correction to the ankle in world space. Penalize large or jittery
    # offsets, with a strong no-slip constraint while the shoe is loaded.
    from scipy.sparse import diags
    from scipy.sparse.linalg import spsolve

    n = len(dx) + 1
    d1 = diags([-1, 1], [0, 1], shape=(n - 1, n), dtype=float)
    d1 = d1.tocsr()
    d2 = d1[1:] - d1[:-1]
    w = diags(weight * 1100)
    system = diags([np.ones(n)], [0]) + stiffness * d2.T @ d2 + d1.T @ w @ d1
    offset = spsolve(system.tocsc(), -d1.T @ w @ dx)
    return offset


def clean_ground(g, a, m, loc):
    h = fk(g, m)
    pts = groundpoints(g, m, loc)
    d, f, _ = steps(pts)
    old = loc.copy()
    loc = smooth(loc, 1.45 if a.fast else 1.95)
    # For the half-kneel the right toe also supports the bent knee. Correct the
    # rear ankle for the lower sole of the shoe and seat the knee above the floor.
    kneeling = np.zeros(len(loc))
    if a.name == "kneel":
        knee0 = h["shin.R"][:, 2] + old[:, 2]
        kneeling = ramp(knee0, 23.0, 12.0)
        loc[:, 2] -= smooth(kneeling * np.minimum(8.0, np.maximum(0, knee0 - 4.25)), 1.2)
    target = {}
    short = np.zeros(len(loc))
    for j, s in enumerate((".L", ".R")):
        remaining = f[:, j] * (1.0 - kneeling) if s == ".R" else f[:, j]
        active = ramp(np.maximum(remaining[:-1], remaining[1:]), 1.15, 0.12)
        offset = minimize_slip(d[:, j, :2], active, 125 if a.name == "pivot_a" else 18)
        target[s] = h["foot" + s] + old
        target[s][:, :2] += offset
        if s == ".R" and a.name == "kneel":
            target[s][:, 2] -= f[:, j] * kneeling
        # Keep the airborne limb close to its captured arc just before impact.
        speed = smooth(norm(np.gradient(target[s], axis=0)) * RATE, 1.25)
        pre = ramp(f[:, j], 0.16, 2.0) * ramp(speed, 110.0, 360.0) if a.name == "pivot_a" else 0.0
        filtered = smooth(target[s], 2.15)
        target[s][:, :2] = mix(target[s][:, :2], filtered[:, :2], pre)
        rel = target[s] - h["thigh" + s] - loc
        leg = norm(g.d["thigh" + s]) + norm(g.d["shin" + s]) - 0.08
        extent = np.sqrt(np.maximum(0, leg * leg - norm(rel[:, :2]) ** 2))
        short = np.maximum(short, np.maximum(0, -rel[:, 2] - extent))
    loc[:, 2] -= smooth(maximum_filter1d(np.minimum(4.0, short), 7), 1.6)
    for s in (".L", ".R"):
        ik(g, m, s, loc, target[s], np.ones(len(loc)))
    if a.name == "kneel":
        # Preserve the captured contact interval while fitting the final knee height.
        for repeat in range(2):
            current = fk(g, m)["shin.R"][:, 2] + loc[:, 2]
            loc[:, 2] -= smooth(np.clip(current - 4.25, -2, 2) * kneeling, 1.6)
            for s in (".L", ".R"):
                ik(g, m, s, loc, target[s], np.ones(len(loc)))
    lowest = groundpoints(g, m, loc)[..., 2].min((1, 2))
    loc[:, 2] -= np.minimum(0, lowest)
    return loc


def solve(g, a):
    """Fit the standard 20-bone layout. Return world rotation deltas and root translation."""
    body = {"root", "pelvis", "spine", "chest", "neck", "head"}
    for side in (".L", ".R"):
        body.update(
            joint + side
            for joint in ("clav", "upper_arm", "forearm", "hand", "thigh", "shin", "foot")
        )
        for joint, child in (("thigh", "shin"), ("shin", "foot")):
            if (
                joint + side not in g.h
                or child + side not in g.h
                or not np.allclose(
                    g.h[joint + side] + g.d[joint + side], g.h[child + side], atol=1.0e-4
                )
            ):
                raise ValueError("Expected a connected thigh, shin and foot")
        v = sole(g, side)
        if v.ndim != 2 or v.shape[1] != 3 or not len(v) or not np.isfinite(v).all():
            raise ValueError("Expected finite ankle-relative shoe points")
    if len(sole(g, ".L")) != len(sole(g, ".R")):
        raise ValueError("Both shoe point sets must have the same size")
    if set(g.names) != body:
        raise ValueError("Expected the standard 20-bone layout")
    m = upper(g, a)
    lower(g, a, m)
    root = estimate(g, a, m)
    root = anchor(g, a, m, root)
    root = clean_ground(g, a, m, root)
    # Remove tiny residual drift introduced by the second leg in double support.
    d, f, _ = steps(groundpoints(g, m, root))
    z = 0.5 * (f[1:] + f[:-1])
    v = norm(d[:, :, :2]) * RATE
    weight = np.exp(-z / 0.32) / (1 + (v / 35.0) ** 4)
    weight /= np.maximum(1e-8, weight.sum(axis=1, keepdims=True))
    trust = ramp(z.min(axis=1), 0.7, 0.12) * ramp((weight * v).sum(1), 137, 57)
    root[1:, :2] -= np.cumsum((weight[:, :, None] * d[:, :, :2]).sum(1) * trust[:, None], axis=0)
    root[:, :2] -= root[:1, :2]
    return m, root


def _shoe(vertices, rotation, ankle):
    v, r, h = [np.asarray(x, float) for x in (vertices, rotation, ankle)]
    n = len(h)
    if (
        n < 2
        or h.shape != (n, 3)
        or r.shape != (n, 3, 3)
        or v.ndim != 2
        or not len(v)
        or v.shape[1] != 3
    ):
        raise ValueError("Expected N×3 ankles, N×3×3 rotations and K×3 sole points with N>=2")
    if not all(np.isfinite(x).all() for x in (v, r, h)):
        raise ValueError("Shoe inputs must be finite")
    return v, r, h


def audit(vertices, rotation, ankle, fps=60.0, eps=0.25):
    """Measure the velocity of a common material point on both sides of each step."""
    v, r, h = _shoe(vertices, rotation, ankle)
    if not np.isfinite(fps) or fps <= 0 or not np.isfinite(eps) or eps <= 0:
        raise ValueError("Expected positive frame rate and contact threshold")
    z = r[:, 2, :] @ v.T + h[:, 2, None]
    floor = z.min(1)
    p = v[z.argmin(1)]
    pivot = 0.5 * (p[1:] + p[:-1])
    speed = norm((mv(np.diff(r, axis=0), pivot) + np.diff(h, axis=0))[:, :2]) * fps
    eligible = (floor[1:] < eps) & (floor[:-1] < eps)
    return dict(
        z_min_cm=float(floor.min()),
        loaded_pairs=int(eligible.sum()),
        loaded_p95_cm_s=float(np.percentile(speed[eligible], 95)) if eligible.any() else None,
    )


def lock_sole(vertices, rotation, ankle):
    """Apply the walk solver's horizontal no-slip term to a single 60 Hz shoe track."""
    v, r, h = _shoe(vertices, rotation, ankle)
    points = v @ tr(r) + h[:, None, :]
    d, f, _ = steps(points[:, None, :, :])
    z = f[:, 0]
    weight = ramp(np.maximum(z[1:], z[:-1]), 0.97, 0.24)
    result = h.copy()
    result[:, :2] += minimize_slip(d[:, 0, :2], weight * 12.0, 16)
    return result
