"""Build the pinned Watane 0.2.0 host with a delivery counter in its log.

Only the diagnostic log line differs from the release host. The proof uses the
normal release CLI to build and serve all mods, with WATANE_BIN selecting this
host for the preview.
"""
import subprocess
import sys
from pathlib import Path

SOURCE = 'https://github.com/civic-tech-pioneer/watane.git'
COMMIT = '223e217d2cd0096746aff62866ce6735de2377c9'  # v0.2.0
NEEDLE = '            job.deliveries.store(count + 1, Ordering::Relaxed);'
TRACE = ('            eprintln!("s660 trace: delivery {} emitter={} subscriber={}", '
         'count + 1, emitter, m.local);')


def main(path):
    subprocess.run(['git', 'clone', '--depth', '1', '--branch', 'v0.2.0', SOURCE, str(path)],
                   check=True)
    actual = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
    if actual != COMMIT:
        raise SystemExit(f'Watane source changed: {actual}')
    source = path / 'host/src/runtime/call.rs'
    code = source.read_text()
    if code.count(NEEDLE) != 1:
        raise SystemExit('Watane delivery point changed')
    source.write_text(code.replace(NEEDLE, NEEDLE + '\n' + TRACE))
    subprocess.run(['cargo', 'build', '--locked', '--release', '--manifest-path',
                    str(path / 'Cargo.toml'), '-p', 'watane-host', '--bin', 'watane'], check=True)
    print(path / 'target/release/watane')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
