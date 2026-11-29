#!/usr/bin/env python3
"""Generate Korean prose, then edit it in a separate Claude or Codex session."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EDITOR = (ROOT / 'references/final-edit.md').read_text(encoding='utf-8')


class StageError(Exception):
    pass


def invoke(system, payload, model, timeout, cwd, backend='claude'):
    if backend == 'codex':
        return invoke_codex(system, payload, model, timeout, cwd)
    cmd = ['claude', '-p', '--safe-mode', '--tools', '',
           '--disable-slash-commands', '--no-session-persistence',
           '--output-format', 'json', '--system-prompt', system]
    if model:
        cmd += ['--model', model]
    try:
        response = subprocess.run(cmd, input=json.dumps(payload, ensure_ascii=False),
                                  capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired as exc:
        raise StageError('호출 시간 초과') from exc
    except OSError as exc:
        raise StageError('Claude CLI 실행 실패: 설치·실행 권한을 확인하세요') from exc
    if response.returncode:
        raise StageError(f'CLI 실패(종료 코드 {response.returncode})')
    try:
        data = json.loads(response.stdout)
    except (ValueError, TypeError) as exc:
        raise StageError('CLI 응답이 JSON 형식이 아닙니다') from exc
    if not isinstance(data, dict) or data.get('is_error') or data.get('subtype') != 'success':
        raise StageError('CLI가 성공 응답을 반환하지 않았습니다')
    result = data.get('result')
    if not isinstance(result, str) or not result.strip():
        raise StageError('빈 결과를 반환했습니다')
    # Provider diagnostics can contain private text; retain metadata only.
    return result, list(data.get('modelUsage', {}))


def invoke_codex(system, payload, model, timeout, cwd):
    cmd = ['codex', 'exec', '--ignore-user-config', '--ephemeral',
           '--skip-git-repo-check', '--sandbox', 'read-only',
           '--disable', 'shell_tool', '--disable', 'apps',
           '-c', 'project_doc_max_bytes=0', '--json', '-']
    if model:
        cmd += ['--model', model]
    prompt = system + '\n\n입력 JSON:\n' + json.dumps(payload, ensure_ascii=False)
    try:
        response = subprocess.run(cmd, input=prompt, capture_output=True,
                                  text=True, timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired as exc:
        raise StageError('호출 시간 초과') from exc
    except OSError as exc:
        raise StageError('Codex CLI 실행 실패: 설치·실행 권한을 확인하세요') from exc
    if response.returncode:
        raise StageError(f'CLI 실패(종료 코드 {response.returncode})')
    try:
        events = [json.loads(line) for line in response.stdout.splitlines() if line.strip()]
        if any(not isinstance(e, dict) for e in events):
            raise ValueError()
    except (ValueError, TypeError) as exc:
        raise StageError('CLI 응답이 JSONL 형식이 아닙니다') from exc
    if any(e.get('type') in ('error', 'turn.failed') for e in events) or not any(
            e.get('type') == 'turn.completed' for e in events):
        raise StageError('CLI가 성공 응답을 반환하지 않았습니다')
    messages = [e['item'].get('text') for e in events
                if e.get('type') == 'item.completed' and isinstance(e.get('item'), dict)
                and e['item'].get('type') == 'agent_message']
    result = messages[-1] if messages else None
    if not isinstance(result, str) or not result.strip():
        raise StageError('빈 결과를 반환했습니다')
    # Events do not expose the resolved model; do not claim this is observed metadata.
    return result, [f'requested:{model}' if model else 'codex-default (unreported)']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', required=True, type=Path, help='요청을 담은 UTF-8 파일')
    parser.add_argument('--materials', type=Path, help='원재료를 담은 UTF-8 파일')
    parser.add_argument('--genre', choices=['general', 'technical', 'planning', 'marketing'], default='general')
    parser.add_argument('--audience', default='요청에 지정된 독자')
    parser.add_argument('--backend', choices=['claude', 'codex'], default='claude')
    parser.add_argument('--editor-backend', choices=['claude', 'codex'])
    parser.add_argument('--model', help='작성 모델. 생략하면 선택한 CLI 기본 모델')
    parser.add_argument('--editor-model', help='교정 모델. 같은 백엔드면 작성 모델을 상속')
    parser.add_argument('--timeout', type=int, default=240, help='호출당 제한 시간(초)')
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error('--timeout은 양수여야 합니다')
    stage = '입력'
    try:
        request = args.request.read_text(encoding='utf-8')
        if not request.strip():
            raise StageError('요청 파일이 비어 있습니다')
        materials = args.materials.read_text(encoding='utf-8') if args.materials else ''
        skill = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        if args.genre != 'general':
            skill += '\n' + (ROOT / 'references' / f'{args.genre}.md').read_text(encoding='utf-8')
        payload = dict(request=request, materials=materials, genre=args.genre, audience=args.audience)
        writer = skill + '\n이 호출은 초안 작성 단계다. 별도 교정 호출은 실행 프로그램이 담당한다. 도구 호출이나 교정 완료 주장을 하지 말고 초안만 반환한다.'
        with tempfile.TemporaryDirectory(prefix='stop-slop-ko-') as cwd:
            stage = '작성'
            draft, models = invoke(writer, payload, args.model, args.timeout, cwd, args.backend)
            print(json.dumps(dict(stage='draft_received', models=models), ensure_ascii=False), file=sys.stderr)
            stage = '교정'
            # A new process, no resume/session options or conversation history.
            editor_backend = args.editor_backend or args.backend
            editor_model = args.editor_model or (args.model if editor_backend == args.backend else None)
            final, models = invoke(skill + '\n\n' + EDITOR, dict(payload, draft=draft),
                                   editor_model, args.timeout, cwd, editor_backend)
        print(json.dumps(dict(stage='edit_received', models=models), ensure_ascii=False), file=sys.stderr)
    except (StageError, OSError, UnicodeError) as exc:
        print(f'{stage} 단계 실패: {exc}', file=sys.stderr)
        return 1
    sys.stdout.write(final.rstrip() + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
