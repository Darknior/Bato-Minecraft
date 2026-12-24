"""Device login for the TEST launcher. Only refresh tokens survive a restart."""
from dataclasses import dataclass, field
import base64
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib import error, parse, request
from uuid import UUID

HOME = Path('/userdata/system/configs/bato-minecraft-test')
MS = 'https://login.microsoftonline.com/consumers/oauth2/v2.0/'
MC = 'https://api.minecraftservices.com/'
SCOPE = 'XboxLive.signin offline_access'
LOGIN_URL = 'https://www.microsoft.com/link'


class Failure(Exception):
    pass


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(url, data=None, bearer=None):
    form = url.startswith(MS)
    headers = {'Accept': 'application/json', 'User-Agent': 'Bato-Minecraft-TEST/0.4'}
    body = None
    if data is not None:
        if form:
            body = parse.urlencode(data).encode()
        else:
            body = json.dumps(data).encode()
            headers['Content-Type'] = 'application/json'
    if bearer:
        headers['Authorization'] = 'Bearer ' + bearer
    req = request.Request(url, body, headers)
    try:
        with request.build_opener(NoRedirect).open(req, timeout=12) as res:
            return json.loads(res.read(512 * 1024))
    except error.HTTPError as exc:
        with exc:
            if form and exc.code == 400:
                return {'error': json.loads(exc.read(65536)).get('error', 'invalid_request')}
            if exc.code == 403 and url.startswith(MC):
                raise Failure('Accès Minecraft refusé') from None
            if exc.code == 404 and url.endswith('/profile'):
                raise Failure('Profil Java introuvable') from None
            if 'xboxlive.com/' in url:
                raise Failure('Connexion Xbox refusée') from None
            raise Failure('Connexion refusée') from None
    except OSError:
        raise Failure('Service indisponible') from None


@dataclass(frozen=True)
class Session:
    name: str
    uid: str
    xuid: str
    client: str
    token: str = field(repr=False)
    skin: str = field(default='', repr=False)


def avatar(profile):
    for skin in profile.get('skins', []):
        url = skin.get('url', '')
        if skin.get('state') != 'ACTIVE' or not re.fullmatch(
                r'https?://textures\.minecraft\.net/texture/[a-f0-9]{32,64}', url):
            continue
        try:
            with request.build_opener(NoRedirect).open(url.replace('http:', 'https:'), timeout=3) as res:
                raw = res.read(65537)
            if (len(raw) <= 65536 and raw.startswith(b'\x89PNG\r\n\x1a\n')
                    and int.from_bytes(raw[16:20],'big') == 64
                    and int.from_bytes(raw[20:24],'big') in (32,64)):
                return base64.b64encode(raw).decode('ascii')
        except OSError:
            pass
    return ''


def login(client, refresh, notify, cancel):
    if refresh:
        grant = api(MS+'token', dict(client_id=client, grant_type='refresh_token',
                                     refresh_token=refresh, scope=SCOPE))
    else:
        device = api(MS+'devicecode', dict(client_id=client, scope=SCOPE))
        if 'error' in device:
            raise Failure('Application Microsoft non configurée')
        code = device['user_code']
        if not re.fullmatch('[A-Za-z0-9-]{4,24}', code):
            raise Failure('Connexion refusée')
        # Never render an arbitrary URL supplied by a network response.
        url = device['verification_uri'].rstrip('/')
        if url not in ('https://microsoft.com/devicelogin','https://www.microsoft.com/devicelogin',
                       'https://microsoft.com/link', LOGIN_URL):
            raise Failure('Connexion refusée')
        notify((url, code))
        deadline = time.monotonic() + min(int(device['expires_in']), 1800)
        delay = max(1, int(device.get('interval', 5)))
        while not cancel.wait(delay):
            if time.monotonic() >= deadline:
                raise Failure('Code expiré')
            grant = api(MS+'token', dict(client_id=client, device_code=device['device_code'],
                        grant_type='urn:ietf:params:oauth:grant-type:device_code'))
            problem = grant.get('error')
            if problem == 'slow_down':
                delay += 5
            elif problem != 'authorization_pending':
                break
        else:
            raise Failure('Annuler')
    if grant.get('error') in ('expired_token','invalid_grant'):
        raise Failure('Code expiré')
    if not grant.get('access_token') or cancel.is_set():
        raise Failure('Connexion refusée')
    notify(None)
    xbox = api('https://user.auth.xboxlive.com/user/authenticate', {
        'Properties': {'AuthMethod':'RPS', 'SiteName':'user.auth.xboxlive.com',
                       'RpsTicket':'d='+grant['access_token']},
        'RelyingParty':'http://auth.xboxlive.com', 'TokenType':'JWT'})
    xsts = api('https://xsts.auth.xboxlive.com/xsts/authorize', {
        'Properties': {'SandboxId':'RETAIL', 'UserTokens':[xbox['Token']]},
        'RelyingParty':'rp://api.minecraftservices.com/', 'TokenType':'JWT'})
    claims = xsts['DisplayClaims']['xui'][0]
    token = api(MC+'authentication/login_with_xbox', {
        'identityToken':'XBL3.0 x='+claims['uhs']+';'+xsts['Token']})['access_token']
    items = api(MC+'entitlements/mcstore', bearer=token)['items']
    if not any(i.get('name') in ('product_minecraft','game_minecraft') for i in items):
        raise Failure('Licence Java requise')
    profile = api(MC+'minecraft/profile', bearer=token)
    uid = UUID(profile['id']).hex
    if not re.fullmatch('[A-Za-z0-9_]{1,16}', profile['name']) or not token:
        raise Failure('Profil Java introuvable')
    xuid = str(claims.get('xid',''))
    if xuid and not xuid.isdecimal():
        raise Failure('Connexion Xbox refusée')
    session = Session(profile['name'], uid, xuid, client, token, '' if refresh else avatar(profile))
    return session, grant.get('refresh_token') or refresh


def private_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


class Profiles:
    def __init__(self, folder=HOME):
        self.folder = folder
        self.active = ''
        self.saved = {}
        self.problem = ''
        self.auto = True
        try:
            if folder == HOME:
                mounts = [line.split() for line in Path('/proc/mounts').read_text().splitlines()]
                fs = max((x for x in mounts if folder.resolve().is_relative_to(x[1])),
                         key=lambda x:len(x[1]))[2]
                if fs not in ('ext4','btrfs','xfs','f2fs','ext3') or folder.resolve()!=folder:
                    raise ValueError()
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            if folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
                raise ValueError()
            if (folder/'profiles.bin').exists():
                info = json.loads(self.cipher().decrypt((folder/'profiles.bin').read_bytes()))
                self.saved = info['profiles']
                self.auto = info.get('auto', True)
                self.active = info['active'] if self.auto and info['active'] in self.saved else ''
        except Exception:
            self.problem = 'Stockage local indisponible'

    def cipher(self):
        from cryptography.fernet import Fernet
        key = self.folder/'device.key'
        if not key.exists() and not (self.folder/'profiles.bin').exists():
            private_write(key, Fernet.generate_key())
        return Fernet(key.read_bytes())

    def client(self):
        try:
            return str(UUID((self.folder/'client-id.txt').read_text().strip()))
        except (ValueError, OSError):
            raise Failure('Application Microsoft non configurée') from None

    def commit(self, active='', add=None, remove='', auto=None):
        if self.problem:
            raise Failure(self.problem)
        saved = self.saved.copy()
        saved.pop(remove, None)
        if add:
            session, refresh = add
            if not refresh:
                raise Failure('Connexion refusée')
            skin = session.skin or saved.get(session.uid, {}).get('skin', '')
            saved[session.uid] = dict(name=session.name, refresh=refresh, client=session.client, skin=skin)
        auto = self.auto if auto is None else auto
        data = json.dumps(dict(profiles=saved, active=active, auto=auto)).encode()
        try:
            private_write(self.folder/'profiles.bin', self.cipher().encrypt(data))
        except Exception:
            raise Failure('Stockage local indisponible') from None
        self.saved, self.active, self.auto = saved, active, auto

    def authenticate(self, uid, notify, cancel):
        if self.problem:
            raise Failure(self.problem)
        client = self.client()
        previous = self.saved.get(uid, {})
        if uid and previous.get('client') != client:
            raise Failure('Code expiré')
        result = login(client, previous.get('refresh'), notify, cancel)
        if uid and result[0].uid != uid:
            raise Failure('Connexion refusée')
        return result
