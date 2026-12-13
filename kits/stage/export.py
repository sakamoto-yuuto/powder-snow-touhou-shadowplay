"""Export an empty hall and a separate faceted crystal without a renderer."""
import argparse
import json
from pathlib import Path

import numpy as np

import crystal
import hall


def write_obj(file, points, faces, normals, *, flat):
    # Positions are shared. Sharp crystal edges use a separate normal per face.
    with file.open('x', encoding='ascii', newline='\n') as out:
        out.write('# cm, Z up\n')
        np.savetxt(out, points, fmt='v %.9g %.9g %.9g')
        np.savetxt(out, normals, fmt='vn %.9g %.9g %.9g')
        for i, (a, b, c) in enumerate(faces + 1, 1):
            na, nb, nc = (i, i, i) if flat else (a, b, c)
            out.write(f'f {a}//{na} {b}//{nb} {c}//{nc}\n')


def export(folder):
    folder.mkdir(parents=True, exist_ok=False)
    v, f, report = hall.assemble()
    p, tri, corners = crystal.gem()
    write_obj(folder/'house.obj', v[:, :3], f, v[:, 3:6], flat=False)
    write_obj(folder/'crystal.obj', p, tri, corners[::3, 3:6], flat=True)
    np.savez_compressed(folder/'house.npz', v=v, f=f)
    np.savez_compressed(folder/'crystal.npz', points=p, triangles=tri, corners=corners)
    (folder/'house.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Exported static geometry to', folder)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='New output directory')
    export(parser.parse_args().folder)
