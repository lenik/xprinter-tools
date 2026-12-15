project(
    'xprinter-tools',
    version: run_command(
        'sh',
        '-c', '''
        v=$(
            command -v zfr >/dev/null 2>&1 && zfr version 2>/dev/null || true
        )
        if [ -z "$v" ] && [ -f VERSION ]; then
            v=$(head -n1 VERSION | tr -d '\r')
            v=${v#v}
        fi
        if [ -z "$v" ]; then
            v="0.0.0" # FIXED TO 0.0.0, DO NOT MODIFY
        fi
        printf '%s' "$v"
        ''',
        check: false,
    ).stdout().strip(),
    license: 'AGPL-3.0-or-later',
)

project_author = 'Lenik'
project_email = 'xprinter-tools@bodz.net'
project_year = 2026

py = import('python').find_installation('python3')
fs = import('fs')
asciidoctor = find_program('asciidoctor', required: true)

prefix = get_option('prefix')
bindir = prefix / get_option('bindir')
datadir = prefix / get_option('datadir')
localedir = prefix / get_option('localedir')
mandir = prefix / get_option('mandir')
pkgdocdir = datadir / 'doc' / meson.project_name()

subdir('po')

xprinter_exe = custom_target(
    'xprinter',
    input: 'src/xprinter.py',
    output: 'xprinter',
    command: [
        py,
        '-c',
        'import os, shutil, sys; shutil.copyfile(sys.argv[1], sys.argv[2]); os.chmod(sys.argv[2], 0o755)',
        '@INPUT@',
        '@OUTPUT@',
    ],
    build_by_default: true,
    install: true,
    install_dir: bindir,
)

# Library package for imports (installed + copied into builddir for /build/xprinter).
install_subdir(
    'src/xplib',
    install_dir: py.get_install_dir(),
    exclude_directories: ['__pycache__'],
    exclude_files: ['*.pyc'],
)

xplib_sources = files(
    'src/xplib/__init__.py',
    'src/xplib/allconfig.py',
    'src/xplib/cache.py',
    'src/xplib/cli.py',
    'src/xplib/commands.py',
    'src/xplib/device.py',
    'src/xplib/docprint.py',
    'src/xplib/format.py',
    'src/xplib/imageprint.py',
    'src/xplib/ops.py',
    'src/xplib/plugin.py',
    'src/xplib/tspl.py',
    'src/xplib/tspl_backend.py',
    'src/xplib/versioninfo.py',
    'src/xplib/models/__init__.py',
    'src/xplib/models/base.py',
    'src/xplib/models/t461.py',
)

xplib_build = custom_target(
    'xplib-builddir',
    input: xplib_sources,
    output: 'xplib.stamp',
    command: [
        'sh',
        '-c',
        'rm -rf "$2/xplib" && cp -a "$1" "$2/xplib" && touch "$3"',
        'sh',
        meson.project_source_root() / 'src' / 'xplib',
        meson.project_build_root(),
        '@OUTPUT@',
    ],
    build_by_default: true,
)

install_data(
    'xprinter.bash',
    install_dir: datadir / 'bash-completion' / 'completions',
    rename: 'xprinter',
)

install_data(
    [
        'LICENSE',
        'README.md',
        'README-zh_CN.md',
    ],
    install_dir: pkgdocdir,
)

custom_target(
    'xprinter-man',
    input: 'man/xprinter.adoc',
    output: 'xprinter.1',
    command: [
        asciidoctor,
        '-b', 'manpage',
        '-a', 'project-version=' + meson.project_version(),
        '-a', 'project-year=@0@'.format(project_year),
        '-a', 'project-author=' + project_author,
        '-a', 'project-email=' + project_email,
        '-o', '@OUTPUT@',
        '@INPUT@',
    ],
    build_by_default: true,
    install: true,
    install_dir: mandir / 'man1',
)

# HTML + GNU info (AsciiDoc → html → texinfo → info via scripts/build-docs.sh)
custom_target(
    'xprinter-docs',
    input: ['docs/guide.adoc', 'man/xprinter.adoc', 'scripts/build-docs.sh'],
    output: ['guide.html', 'xprinter.info'],
    command: [
        'bash',
        '-c',
        # Avoid "\" line-continuations: Meson/Python eat them and break the recipe.
        'set -euo pipefail; outdir="$1"; script="$2"; mkdir -p "$outdir"; '
        + 'env PROJECT_VERSION="$3" PROJECT_YEAR="$4" PROJECT_AUTHOR="$5" PROJECT_EMAIL="$6" '
        + 'bash "$script" "$outdir"; '
        + 'cp -f "$outdir/guide.html" "$outdir/../guide.html"; '
        + 'cp -f "$outdir/xprinter.info" "$outdir/../xprinter.info"',
        'bash',
        meson.project_build_root() / 'docs',
        meson.project_source_root() / 'scripts' / 'build-docs.sh',
        meson.project_version(),
        '@0@'.format(project_year),
        project_author,
        project_email,
    ],
    build_by_default: true,
    install: true,
    install_dir: pkgdocdir,
)

# Prefer an in-tree sibling labelutils/src for local builds; packaged installs
# resolve python3-labelutils via the system path when that directory is absent.
_test_pythonpath = (
    (meson.project_source_root() / 'src')
    + ':'
    + (meson.project_source_root() / '..' / 'labelutils' / 'src')
)

test(
    'python-unit',
    py,
    args: ['-m', 'unittest', 'discover', '-s', (meson.project_source_root() / 'tests'), '-p', 'test_*.py'],
    env: [
        'PYTHONPATH=' + _test_pythonpath,
        'XPRINTER_TOOLS_LOCALEDIR=' + (meson.project_build_root() / 'po'),
    ],
    timeout: 120,
)

# Optional developer helpers. Packaging/CI images intentionally omit zfr.
zfr = find_program('zfr', required: false)
if zfr.found()
    run_target(
        'posync',
        command: [
            zfr,
            'translate',
            '--sync',
            '-C', meson.project_source_root(),
        ],
    )

    run_target(
        'look',
        command: [
            zfr,
            'build',
            '--look',
            '-C', meson.project_source_root(),
            '-b', meson.project_build_root(),
        ],
    )
endif

run_target(
    'install-symlinks',
    command: [
        'bash',
        '-euc', '''
            prefix="@0@"
            bindir="@1@"
            datadir="@2@"
            mandir="@3@"
            mkdir -p "$bindir" "$datadir/bash-completion/completions" "$mandir/man1"
            sudo ln -sfn "@BUILD_ROOT@/xprinter" "$bindir/xprinter"
            sudo ln -sfn "@BUILD_ROOT@/xprinter.1" "$mandir/man1/xprinter.1"
            sudo ln -sfn "@SOURCE_ROOT@/xprinter.bash" "$datadir/bash-completion/completions/xprinter"
            printf "Symlinks installed under %s\n" "$prefix"
        '''.format(get_option('prefix'), bindir, datadir, mandir),
    ],
)

run_target(
    'uninstall-symlinks',
    command: [
        'bash',
        '-euc', '''
            prefix="@0@"
            bindir="@1@"
            datadir="@2@"
            mandir="@3@"
            for p in "$bindir/xprinter" "$mandir/man1/xprinter.1" "$datadir/bash-completion/completions/xprinter"
            do
                if [ -L "$p" ]; then
                    sudo rm -f "$p"
                    printf "Removed %s\n" "$p"
                else
                    printf "Skipped (not a symlink): %s\n" "$p"
                fi
            done
        '''.format(get_option('prefix'), bindir, datadir, mandir),
    ],
)
