"""Compile and link every local shader program, without drawing or dispatching."""
import sys

from programs import programs


def main():
    try:
        import moderngl
    except ImportError as exc:
        print(f'SKIP | ModernGL not available: {exc}')
        return 77

    try:
        ctx = moderngl.create_standalone_context(require=430)
    except Exception as exc:
        print(f'SKIP | no standalone OpenGL 4.3 context: {exc}')
        return 77

    failures = 0
    total = 0
    try:
        print(f'ModernGL {moderngl.__version__} | OpenGL {ctx.version_code}')
        for name, stages in programs():
            total += 1
            try:
                if 'compute_shader' in stages:
                    program = ctx.compute_shader(stages['compute_shader'])
                else:
                    program = ctx.program(**stages)
            except moderngl.Error as exc:
                print(f'FAIL | {name} | {exc}', file=sys.stderr)
                failures += 1
                continue
            program.release()
            print(f'PASS | {name}')
    finally:
        ctx.release()

    print(f'Compiled and linked {total - failures}/{total} programs.')
    return int(failures != 0 or total != 16)


if __name__ == '__main__':
    sys.exit(main())
