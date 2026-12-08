#!/usr/bin/env python3
"""Autopilot-hub release contract entry points for agent-relay."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

RELEASE_URL = 'https://github.com/haigeerlab/agent-relay/releases/tag/v{version}'
VERSION_RE = re.compile(r'^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$')
SHA_RE = re.compile(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$', re.IGNORECASE | re.ASCII)

CLAUDE_MANIFEST = Path('plugins/agent-relay/.claude-plugin/plugin.json')
CODEX_MANIFEST = Path('plugins/agent-relay/.codex-plugin/plugin.json')
AGY_MANIFEST = Path('plugins/agent-relay/.antigravity-plugin/plugin.json')
INTERFACE_JSON = Path('plugins/agent-relay/interface.json')

TOML_SECTION_RE = re.compile(r'^\s*\[([^\]]+)\]\s*(?:#.*)?$')
TOML_KV_RE = re.compile(r'^\s*([A-Za-z0-9_]+)\s*=\s*(["\'])([^"\']*)\2\s*(?:#.*)?$')
TOML_REF_RE = re.compile(r'^(\s*ref\s*=\s*)(["\'])([^"\']*)\2(\s*(?:#.*)?)$')


class ReleaseError(Exception):
    """Stop with an explicit diagnostic message."""


def home_dir():
    override = os.environ.get('AGENT_RELAY_RELEASE_HOME', '').strip()
    return Path(override).expanduser() if override else Path.home()


def run_git(repo, *args, check=True):
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', LANG='C', LC_ALL='C')
    proc = subprocess.run(
        ['git', '-C', str(repo), *args],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=env,
    )
    if check and proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f'exit {proc.returncode}'
        raise ReleaseError(f'git {" ".join(args)} failed: {detail}')
    return proc.stdout.strip() if check else proc


def read_json(path, label):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ReleaseError(f'failed to read {label}: {exc}') from None
    if not isinstance(data, dict):
        raise ReleaseError(f'{label} must be a JSON object')
    return data


def validate_pinned(repo):
    version = os.environ.get('AUTOPILOT_RELEASE_VERSION', '').strip()
    target = os.environ.get('AUTOPILOT_RELEASE_TARGET', '').strip()
    if not version or not target:
        raise ReleaseError('AUTOPILOT_RELEASE_VERSION and AUTOPILOT_RELEASE_TARGET are required')
    if not VERSION_RE.fullmatch(version):
        raise ReleaseError(f'invalid release version: {version!r}')
    if not SHA_RE.fullmatch(target):
        raise ReleaseError(f'invalid release target SHA: {target!r}')
    target = target.lower()

    head = run_git(repo, 'rev-parse', 'HEAD').lower()
    if head != target:
        raise ReleaseError(f'checkout HEAD {head} does not match AUTOPILOT_RELEASE_TARGET {target}')

    for manifest in (CLAUDE_MANIFEST, CODEX_MANIFEST, AGY_MANIFEST):
        data = read_json(repo / manifest, str(manifest))
        if data.get('version') != version:
            raise ReleaseError(f'{manifest} version {data.get("version")!r} != {version!r}')

    iface_data = read_json(repo / INTERFACE_JSON, str(INTERFACE_JSON))
    interface = iface_data.get('interface')
    if not isinstance(interface, str) or not interface.strip():
        raise ReleaseError(f'{INTERFACE_JSON} missing valid interface version')

    return version, target, interface


def extract_changelog_section(repo, version):
    changelog_path = Path(repo) / 'CHANGELOG.md'
    if not changelog_path.is_file():
        raise ReleaseError('missing CHANGELOG.md')
    heading = re.compile(r'^## \[' + re.escape(version) + r'\](?:\s.*)?$')
    lines = changelog_path.read_text(encoding='utf-8').splitlines()
    start = next((idx for idx, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        raise ReleaseError(f'CHANGELOG.md missing section for {version}')
    collected = [lines[start]]
    for line in lines[start + 1:]:
        if line.startswith('## ['):
            break
        collected.append(line)
    while collected and not collected[-1].strip():
        collected.pop()
    if not any(line.strip() for line in collected[1:]):
        raise ReleaseError(f'CHANGELOG.md section for {version} has no notes body')
    return '\n'.join(collected) + '\n'


def find_cli(name, home):
    resolved = shutil.which(name)
    if resolved:
        return resolved
    candidates = [home / '.local' / 'bin' / name]
    nvm_dir = home / '.nvm' / 'versions' / 'node'
    if nvm_dir.is_dir():
        candidates.extend(sorted(nvm_dir.glob(f'*/bin/{name}'), reverse=True))
    if not os.environ.get('AGENT_RELAY_RELEASE_HOME', '').strip():
        candidates.extend([Path('/opt/homebrew/bin') / name, Path('/usr/local/bin') / name])
    for candidate in candidates:
        if candidate.is_file() and os.access(str(candidate), os.X_OK):
            return str(candidate)
    raise ReleaseError(f'{name} CLI not found on PATH or under {home}')


def run_cli(argv):
    env = dict(os.environ)
    cli_dir = str(Path(argv[0]).parent)
    path_parts = [p for p in env.get('PATH', '').split(os.pathsep) if p]
    if cli_dir and cli_dir not in path_parts:
        env['PATH'] = os.pathsep.join([cli_dir, *path_parts])
    proc = subprocess.run(
        argv,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=env,
        timeout=120,
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f'exit {proc.returncode}'
        raise ReleaseError(f'command failed ({" ".join(argv)}): {detail}')


def _codex_marketplace_section(text):
    lines = text.splitlines(keepends=True)
    in_section = False
    found_section = False
    fields = {}
    ref_indices = []
    for idx, line in enumerate(lines):
        header = TOML_SECTION_RE.match(line)
        if header:
            in_section = header.group(1).strip() == 'marketplaces.agent-relay-marketplace'
            if in_section:
                found_section = True
            continue
        if in_section:
            kv = TOML_KV_RE.match(line)
            if kv:
                fields[kv.group(1)] = kv.group(3)
            if TOML_REF_RE.match(line):
                ref_indices.append(idx)
    return lines, found_section, fields, ref_indices


def read_codex_marketplace(config_path):
    if not config_path.is_file():
        return None
    _, found_section, fields, ref_indices = _codex_marketplace_section(config_path.read_text(encoding='utf-8'))
    if not found_section:
        return None
    return {'fields': fields, 'ref_indices': ref_indices}


def update_codex_marketplace_ref(config_path, tag):
    lines, found_section, _, ref_indices = _codex_marketplace_section(config_path.read_text(encoding='utf-8'))
    if not found_section or len(ref_indices) != 1:
        raise ReleaseError('Codex config.toml missing unique ref in [marketplaces.agent-relay-marketplace]')
    idx = ref_indices[0]
    match = TOML_REF_RE.match(lines[idx])
    newline = '\n' if lines[idx].endswith('\n') else ''
    lines[idx] = f'{match.group(1)}{match.group(2)}{tag}{match.group(2)}{match.group(4).rstrip(chr(10))}{newline}'
    updated = ''.join(lines)
    fd, tmp_name = tempfile.mkstemp(dir=str(config_path.parent), prefix='.config.toml.')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(updated)
        os.replace(tmp_name, str(config_path))
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def sync_local_checkout(repo, local_path, target, label):
    if not local_path.is_dir():
        raise ReleaseError(f'{label} directory missing: {local_path}')
    if local_path.resolve() == Path(repo).resolve():
        head = run_git(local_path, 'rev-parse', 'HEAD').lower()
        if head != target:
            raise ReleaseError(f'{label} HEAD {head} != {target}')
        return
    if not (local_path / '.git').exists():
        raise ReleaseError(f'{label} is not a git repository: {local_path}')
    head = run_git(local_path, 'rev-parse', 'HEAD').lower()
    if head == target:
        return
    if run_git(local_path, 'status', '--porcelain'):
        raise ReleaseError(f'{label} working tree is dirty: {local_path}')
    if 'origin' in run_git(local_path, 'remote').splitlines():
        run_git(local_path, 'fetch', 'origin', '--tags')
    run_git(local_path, 'merge', '--ff-only', target)
    if run_git(local_path, 'rev-parse', 'HEAD').lower() != target:
        raise ReleaseError(f'{label} failed to fast-forward to {target}')


def claude_local_marketplace_path(home):
    known_path = home / '.claude' / 'plugins' / 'known_marketplaces.json'
    if not known_path.is_file():
        return None
    known = read_json(known_path, str(known_path))
    entry = known.get('agent-relay-marketplace')
    if not isinstance(entry, dict):
        return None
    source = entry.get('source')
    if isinstance(source, dict) and source.get('source') == 'directory':
        path = source.get('path')
        if isinstance(path, str) and path.strip():
            return Path(path)
    return None


def detect_hosts(home):
    hosts = {}

    installed_path = home / '.claude' / 'plugins' / 'installed_plugins.json'
    if installed_path.is_file():
        data = read_json(installed_path, str(installed_path))
        plugins = data.get('plugins') if isinstance(data.get('plugins'), dict) else {}
        entries = plugins.get('agent-relay@agent-relay-marketplace')
        if isinstance(entries, list) and entries and isinstance(entries[0], dict):
            hosts['claude'] = {'installed': installed_path, 'scope': entries[0].get('scope')}

    codex_cfg = home / '.codex' / 'config.toml'
    if read_codex_marketplace(codex_cfg) is not None:
        hosts['codex'] = codex_cfg

    agy_dir = home / '.gemini' / 'config' / 'plugins' / 'agent-relay'
    agy_root = home / '.gemini' / 'config' / 'plugins'
    if agy_dir.exists() or agy_dir.is_symlink() or agy_root.is_dir():
        hosts['agy'] = agy_dir

    return hosts


def run_smoke(plugin_dir, host_label):
    script = Path(plugin_dir) / 'hooks' / 'relay_status.py'
    if not script.is_file():
        raise ReleaseError(f'{host_label}: missing {script}')
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(
            os.environ,
            PYTHONDONTWRITEBYTECODE='1',
            HOME=tmp,
            AGENT_RELAY_HOME=str(Path(tmp) / 'agent-relay'),
        )
        proc = subprocess.run(
            [sys.executable, '-B', str(script)],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            env=env,
            timeout=60,
        )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f'exit {proc.returncode}'
        raise ReleaseError(f'{host_label}: relay_status.py failed: {detail}')
    try:
        payload = json.loads(proc.stdout)
    except ValueError as exc:
        raise ReleaseError(f'{host_label}: invalid relay_status.py JSON: {exc}') from None
    if not isinstance(payload, dict) or not isinstance(payload.get('ready'), bool):
        raise ReleaseError(f'{host_label}: unexpected relay_status.py payload')
    return payload


def cmd_prepare(repo):
    version, target, interface = validate_pinned(repo)
    extract_changelog_section(repo, version)
    print(json.dumps({
        'version': version,
        'tag': f'v{version}',
        'target': target,
        'interface': interface,
        'notes': 'CHANGELOG.md',
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_tag(repo):
    version, target, _ = validate_pinned(repo)
    tag = f'v{version}'
    ref = f'refs/tags/{tag}'
    if run_git(repo, 'rev-parse', '--verify', '--quiet', ref, check=False).returncode == 0:
        raise ReleaseError(f'tag {tag} already exists')
    run_git(
        repo,
        '-c', 'user.name=Autopilot Release',
        '-c', 'user.email=autopilot-release@users.noreply.github.com',
        'tag', '--annotate', '--message', tag, '--', tag, target,
    )
    if run_git(repo, 'cat-file', '-t', ref) != 'tag':
        raise ReleaseError(f'{ref} is not an annotated tag')
    resolved = run_git(repo, 'rev-parse', '--verify', f'{ref}^{{commit}}').lower()
    if resolved != target:
        raise ReleaseError(f'{ref} points to {resolved}, expected {target}')
    print(f'tag={tag} target={target}')
    return 0


def cmd_install(repo):
    version, target, _ = validate_pinned(repo)
    tag = f'v{version}'
    home = home_dir()
    hosts = detect_hosts(home)
    if not hosts:
        raise ReleaseError('no configured local plugin hosts found (claude, codex, agy)')

    updated = []
    if 'claude' in hosts:
        local_path = claude_local_marketplace_path(home)
        if local_path is not None:
            sync_local_checkout(repo, local_path, target, 'claude local marketplace')
        claude_cli = find_cli('claude', home)
        run_cli([claude_cli, 'plugin', 'marketplace', 'update', 'agent-relay-marketplace'])
        update_cmd = [claude_cli, 'plugin', 'update']
        scope = hosts['claude'].get('scope')
        if isinstance(scope, str) and scope:
            update_cmd.extend(['--scope', scope])
        update_cmd.append('agent-relay@agent-relay-marketplace')
        run_cli(update_cmd)
        updated.append('claude')

    if 'codex' in hosts:
        codex_cli = find_cli('codex', home)
        info = read_codex_marketplace(hosts['codex'])
        fields = info['fields'] if info else {}
        source_type = fields.get('source_type')
        if source_type == 'git':
            update_codex_marketplace_ref(hosts['codex'], tag)
        elif source_type == 'local':
            source = fields.get('source', '').strip()
            if not source:
                raise ReleaseError('Codex config.toml missing source in [marketplaces.agent-relay-marketplace]')
            sync_local_checkout(repo, Path(source), target, 'codex local marketplace')
        else:
            raise ReleaseError(f'unsupported Codex marketplace source_type: {source_type!r}')
        run_cli([codex_cli, 'plugin', 'marketplace', 'upgrade', 'agent-relay-marketplace'])
        run_cli([codex_cli, 'plugin', 'add', 'agent-relay@agent-relay-marketplace'])
        updated.append('codex')

    if 'agy' in hosts:
        agy_cli = find_cli('agy', home)
        agy_dir = hosts['agy']
        if agy_dir.exists() or agy_dir.is_symlink():
            run_cli([agy_cli, 'plugin', 'uninstall', 'agent-relay'])
        run_cli([agy_cli, 'plugin', 'install', str(Path(repo) / 'plugins' / 'agent-relay')])
        updated.append('agy')

    print(f'tag={tag} target={target} installed={",".join(updated)}')
    return 0


def verify_hosts(repo):
    version, target, interface = validate_pinned(repo)
    home = home_dir()
    hosts = detect_hosts(home)
    if not hosts:
        raise ReleaseError('no configured local plugin hosts found (claude, codex, agy)')

    details = {}
    if 'claude' in hosts:
        data = read_json(hosts['claude']['installed'], str(hosts['claude']['installed']))
        entry = data['plugins']['agent-relay@agent-relay-marketplace'][0]
        if entry.get('version') != version:
            raise ReleaseError(f'claude installed_plugins.json version {entry.get("version")!r} != {version!r}')
        install_path = entry.get('installPath')
        if not isinstance(install_path, str) or not Path(install_path).is_dir():
            raise ReleaseError(f'claude installPath missing: {install_path!r}')
        plugin_dir = Path(install_path)
        manifest = read_json(plugin_dir / '.claude-plugin' / 'plugin.json', 'claude plugin.json')
        if manifest.get('version') != version:
            raise ReleaseError(f'claude cached plugin.json version {manifest.get("version")!r} != {version!r}')
        iface = read_json(plugin_dir / 'interface.json', 'claude interface.json')
        if iface.get('interface') != interface:
            raise ReleaseError(f'claude cached interface {iface.get("interface")!r} != {interface!r}')
        smoke = run_smoke(plugin_dir, 'claude')
        details['claude'] = {'path': str(plugin_dir), 'version': version, 'interface': interface, 'ready': smoke.get('ready')}

    if 'codex' in hosts:
        tag = f'v{version}'
        info = read_codex_marketplace(hosts['codex'])
        fields = info['fields'] if info else {}
        source_type = fields.get('source_type')
        if source_type == 'git':
            ref = fields.get('ref')
            if ref != tag:
                raise ReleaseError(f'codex config.toml ref {ref!r} != {tag!r}')
        elif source_type == 'local':
            source = fields.get('source', '').strip()
            if not source or not Path(source).is_dir():
                raise ReleaseError(f'codex local marketplace missing: {source!r}')
            head = run_git(Path(source), 'rev-parse', 'HEAD').lower()
            if head != target:
                raise ReleaseError(f'codex local marketplace HEAD {head} != {target}')
        else:
            raise ReleaseError(f'unsupported Codex marketplace source_type: {source_type!r}')
        plugin_dir = home / '.codex' / 'plugins' / 'cache' / 'agent-relay-marketplace' / 'agent-relay' / version
        if not plugin_dir.is_dir():
            raise ReleaseError(f'codex cache directory missing: {plugin_dir}')
        for rel in ('.claude-plugin/plugin.json', '.codex-plugin/plugin.json'):
            manifest = read_json(plugin_dir / rel, f'codex {rel}')
            if manifest.get('version') != version:
                raise ReleaseError(f'codex {rel} version {manifest.get("version")!r} != {version!r}')
        iface = read_json(plugin_dir / 'interface.json', 'codex interface.json')
        if iface.get('interface') != interface:
            raise ReleaseError(f'codex cached interface {iface.get("interface")!r} != {interface!r}')
        smoke = run_smoke(plugin_dir, 'codex')
        details['codex'] = {'path': str(plugin_dir), 'sourceType': source_type, 'version': version,
                            'interface': interface, 'ready': smoke.get('ready')}

    if 'agy' in hosts:
        plugin_dir = hosts['agy']
        if not plugin_dir.is_dir():
            raise ReleaseError(f'agy plugin directory missing: {plugin_dir}')
        manifest = read_json(plugin_dir / '.antigravity-plugin' / 'plugin.json', 'agy plugin.json')
        if manifest.get('version') != version:
            raise ReleaseError(f'agy plugin.json version {manifest.get("version")!r} != {version!r}')
        iface = read_json(plugin_dir / 'interface.json', 'agy interface.json')
        if iface.get('interface') != interface:
            raise ReleaseError(f'agy interface {iface.get("interface")!r} != {interface!r}')
        smoke = run_smoke(plugin_dir, 'agy')
        details['agy'] = {'path': str(plugin_dir), 'version': version, 'interface': interface, 'ready': smoke.get('ready')}

    return version, target, interface, details


def cmd_verify(repo):
    version, target, _, details = verify_hosts(repo)
    print(f'tag=v{version} target={target} verified={",".join(sorted(details))}')
    return 0


def cmd_record(repo):
    version, target, interface, details = verify_hosts(repo)
    home = home_dir()
    override = os.environ.get('AGENT_RELAY_RELEASE_RECORD_DIR', '').strip()
    record_dir = Path(override) if override else (home / '.autopilot' / 'release-records' / 'agent-relay')
    record_dir.mkdir(parents=True, exist_ok=True)
    record_path = record_dir / f'v{version}.json'
    url = RELEASE_URL.format(version=version)
    payload = {
        'version': version,
        'tag': f'v{version}',
        'target': target,
        'interface': interface,
        'releaseUrl': url,
        'hosts': details,
        'recordedAt': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    }
    fd, tmp_name = tempfile.mkstemp(dir=str(record_dir), prefix=f'.v{version}.json.')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')
        os.replace(tmp_name, str(record_path))
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    print(f'tag=v{version} target={target}')
    print(url)
    return 0


COMMANDS = {
    'prepare': cmd_prepare,
    'tag': cmd_tag,
    'install': cmd_install,
    'verify': cmd_verify,
    'record': cmd_record,
}


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1 or args[0] not in COMMANDS:
        sys.stderr.write('usage: autopilot_release.py <prepare|tag|install|verify|record>\n')
        return 64
    repo = Path.cwd()
    try:
        return COMMANDS[args[0]](repo)
    except ReleaseError as exc:
        sys.stderr.write(f'autopilot-release: {exc}\n')
        return 1


if __name__ == '__main__':
    sys.exit(main())
