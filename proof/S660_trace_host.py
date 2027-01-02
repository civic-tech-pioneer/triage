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
CALL_BEGIN = '            let result = host.async_instances.invoke(\n'
CALL_END = '                commit_async_frame,\n            )?;'
TIMED_CALL = ('            if s660_call_started.elapsed().as_millis() >= 80 {\n'
              '                eprintln!("s660 trace: duration mod={} function={} ms={:.2}", '
              'm.local, function.name, s660_call_started.elapsed().as_secs_f64() * 1000.0);\n'
              '            }')


def main(path):
    subprocess.run(['git', 'clone', '--depth', '1', '--branch', 'v0.2.0', SOURCE, str(path)],
                   check=True)
    actual = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
    if actual != COMMIT:
        raise SystemExit(f'Watane source changed: {actual}')
    source = path / 'host/src/runtime/call.rs'
    code = source.read_text()
    if any(code.count(needle) != 1 for needle in (NEEDLE, CALL_BEGIN, CALL_END)):
        raise SystemExit('Watane trace points changed')
    code = code.replace(NEEDLE, NEEDLE + '\n' + TRACE)
    code = code.replace(CALL_BEGIN, '            let s660_call_started = std::time::Instant::now();\n' + CALL_BEGIN)
    source.write_text(code.replace(CALL_END, CALL_END + '\n' + TIMED_CALL))
    subprocess.run(['cargo', 'build', '--locked', '--release', '--manifest-path',
                    str(path / 'Cargo.toml'), '-p', 'watane-host', '--bin', 'watane'], check=True)
    print(path / 'target/release/watane')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
