"""Install verified, private Prism dependencies only on first pairing."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

PRISM = 'https://github.com/PrismLauncher/PrismLauncher/releases/download/12.0.0/PrismLauncher-Linux-x86_64.AppImage'
PACKAGES = {'imlib2-1.13.0-2-x86_64.pkg.tar.zst': ('fdb4534818ee35398691ae57461e3c5bb178335341f8a450d9378afb9f51d1f1',
                                        {'usr/lib/libImlib2.so.1.13.0': 'lib/libImlib2.so.1'}),
 'libunwind-1.8.3-1-x86_64.pkg.tar.zst': ('7a3106a1ec551d3047bfad524b3a7078058234047292a8fdf8cb5cb481bda5af',
                                          {'usr/lib/libunwind.so.8.2.0': 'libunwind.so.8'}),
 'nettle-4.0-1-x86_64.pkg.tar.zst': ('679138a8405ca383aba7836d54fdc282db9394b7dc23c097b8965f70119adf13',
                                     {'usr/lib/libnettle.so.9.0': 'libnettle.so.9'}),
 'openbox-3.6.1-14-x86_64.pkg.tar.zst': ('7c8deb1ac2c05cc3c47cb22c430e8a5ebf2eb9cc5ccfab32760eb126cf946fb1',
                                         {'etc/xdg/openbox/rc.xml': 'etc/xdg/openbox/rc.xml',
                                          'usr/bin/openbox': 'bin/openbox',
                                          'usr/lib/libobrender.so.32.0.0': 'lib/libobrender.so.32',
                                          'usr/lib/libobt.so.2.0.2': 'lib/libobt.so.2',
                                          'usr/share/themes/Clearlooks/openbox-3/themerc': 'share/themes/Clearlooks/openbox-3/themerc'}),
 'startup-notification-0.12-9-x86_64.pkg.tar.zst': ('ead2ea9178863a2477d69db564013eb5123f6381b388ddcd62d73b03018c7b63',
                                                    {'usr/lib/libstartup-notification-1.so.0.0.0': 'lib/libstartup-notification-1.so.0'}),
 'systemd-libs-262.2-1-x86_64.pkg.tar.zst': ('82c6dd9412435fd1df971419554fd1c156cf0dca541cf1d34a7b0017cbf264d3',
                                             {'usr/lib/libsystemd.so.0.45.0': 'libsystemd.so.0'}),
 'xorg-server-xvfb-21.1.24-1-x86_64.pkg.tar.zst': ('7f2116f869aedf51eb899dcfee4cf1f3bf6f9f42c71e089dcdbc0907d529e985',
                                                   {'usr/bin/Xvfb': 'Xvfb'}),
 'xorg-xauth-1.1.5-1-x86_64.pkg.tar.zst': ('df9e0d1f29ae0135a49b17157841a4cc7c97869f9f27fd7480fff64f9afb94b7',
                                           {'usr/bin/xauth': 'bin/xauth'})}


def download(url, digest, path, cancelled):
    with subprocess.Popen(['curl', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
                           '--connect-timeout', '10', '--max-time', '180', '-o', path, url]) as proc:
        while proc.poll() is None:
            if cancelled():
                proc.kill()
                raise InterruptedError()
        if proc.returncode:
            raise OSError('Prism download failed')
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
            raise ValueError('Prism download checksum')


def install(home, digest, cancelled):
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    if home.resolve() != home or home.stat().st_uid != os.getuid() or home.stat().st_mode & 0o077:
        raise ValueError('Unsafe Prism directory')
    app = home / 'Prism.AppImage'
    runtime = home / 'prism-runtime'
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        path = Path(tmp) / 'download'
        if not app.exists():
            download(PRISM, digest, path, cancelled)
            path.chmod(0o700)
            path.replace(app)
        if runtime.is_dir():
            return
        stage = Path(tmp) / 'runtime'
        for name, (checksum, members) in PACKAGES.items():
            package = name.rsplit('-', 3)[0]
            url = f'https://archive.archlinux.org/packages/{name[0]}/{package}/{name}'
            download(url, checksum, path, cancelled)
            raw = subprocess.check_output(['zstd', '-qdc', path])
            with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
                for source, target in members.items():
                    dest = stage / target
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(archive.extractfile(source).read())
                    if source.startswith('usr/bin/'):
                        dest.chmod(0o700)
        stage.rename(runtime)
