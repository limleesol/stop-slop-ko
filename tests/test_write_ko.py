import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('write_ko', Path(__file__).resolve().parents[1] / 'scripts/write_ko.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def response(text):
    return subprocess.CompletedProcess([], 0, json.dumps({'subtype': 'success', 'result': text, 'modelUsage': {'test-model': {}}}), '')


class PipelineTests(unittest.TestCase):
    def execute(self, results):
        with tempfile.TemporaryDirectory() as temp:
            request = Path(temp) / 'request.txt'
            request.write_text('운영 3년 차. 수요일 상담. 글만 써줘.', encoding='utf-8')
            out, err = io.StringIO(), io.StringIO()
            with patch.object(runner.subprocess, 'run', side_effect=results) as run:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = runner.main(['--request', str(request), '--model', 'writer', '--editor-model', 'editor'])
            return code, out.getvalue(), err.getvalue(), run.call_args_list

    def test_only_editor_result_is_published(self):
        code, out, err, calls = self.execute([response('PRIVATE DRAFT'), response('FINAL')])
        self.assertEqual((code, out), (0, 'FINAL\n'))
        self.assertEqual(len(calls), 2)
        self.assertNotIn('PRIVATE DRAFT', err)
        first, second = [json.loads(c.kwargs['input']) for c in calls]
        self.assertNotIn('draft', first)
        self.assertEqual(second['draft'], 'PRIVATE DRAFT')
        self.assertEqual(second['request'], first['request'])
        self.assertIn('editor', calls[1].args[0])
        for call in calls:
            self.assertIn('--no-session-persistence', call.args[0])
            self.assertNotIn('--resume', call.args[0])
            self.assertNotIn('--continue', call.args[0])

    def test_writer_failure_stops_before_edit(self):
        code, out, _, calls = self.execute([subprocess.CompletedProcess([], 1, '', 'secret')])
        self.assertEqual((code, out, len(calls)), (1, '', 1))

    def test_both_stages_receive_genre_and_source_material(self):
        with tempfile.TemporaryDirectory() as temp:
            request = Path(temp) / 'request.txt'
            materials = Path(temp) / 'materials.txt'
            request.write_text('기술 안내문 작성', encoding='utf-8')
            materials.write_text('관리자는 보관 기간을 30일로 설정한다.', encoding='utf-8')
            with patch.object(runner, 'invoke', side_effect=[('draft', []), ('final', [])]) as invoke:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    code = runner.main(['--request', str(request), '--materials', str(materials),
                                        '--genre', 'technical'])
            self.assertEqual(code, 0)
            genre = (runner.ROOT / 'references/technical.md').read_text(encoding='utf-8')
            for call in invoke.call_args_list:
                self.assertIn(genre, call.args[0])
                self.assertEqual(call.args[1]['materials'], materials.read_text(encoding='utf-8'))
            self.assertIn(runner.EDITOR, invoke.call_args_list[1].args[0])

    def test_editor_failures_never_publish_draft(self):
        failures = [response(''), response('  '),
                    subprocess.CompletedProcess([], 0, 'not json', ''),
                    subprocess.CompletedProcess([], 0, '{"is_error":true,"result":"secret"}', ''),
                    subprocess.TimeoutExpired('claude', 240), OSError('unavailable')]
        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                code, out, err, _ = self.execute([response('PRIVATE DRAFT'), failure])
                self.assertEqual((code, out), (1, ''))
                self.assertNotIn('PRIVATE DRAFT', err)
                self.assertNotIn('secret', err)

class CodexTests(unittest.TestCase):
    def call(self, events, returncode=0):
        result=subprocess.CompletedProcess([],returncode,'\n'.join(json.dumps(e) for e in events),'private diagnostics')
        with patch.object(runner.subprocess,'run',return_value=result) as run:
            text,models=runner.invoke('instructions',{'request':'write'},'gpt-test',240,'/tmp','codex')
        return text,models,run.call_args

    def test_completed_turn_uses_last_message(self):
        events=[{'type':'item.completed','item':{'type':'agent_message','text':t}} for t in ['progress','final']]
        text,models,call=self.call(events+[{'type':'turn.completed'}])
        self.assertEqual(text,'final')
        self.assertEqual(models,['requested:gpt-test'])
        for flag in ['--ephemeral','--ignore-user-config','read-only','project_doc_max_bytes=0']:
            self.assertIn(flag,call.args[0])
        self.assertNotIn('resume',call.args[0])

    def test_failed_or_incomplete_turn_never_publishes_text(self):
        msg={'type':'item.completed','item':{'type':'agent_message','text':'private draft'}}
        for events in [[msg],[msg,{'type':'turn.failed'}],[msg,{'type':'error'},{'type':'turn.completed'}],[{'type':'turn.completed'}]]:
            with self.subTest(events=events), self.assertRaises(runner.StageError):
                self.call(events)

    def test_different_backend_does_not_inherit_model(self):
        with tempfile.TemporaryDirectory() as temp:
            request=Path(temp)/'request.txt';request.write_text('글 작성')
            with patch.object(runner,'invoke',side_effect=[('draft',[]),('final',[])]) as invoke:
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(runner.main(['--request',str(request),'--model','claude-model','--editor-backend','codex']),0)
            self.assertIsNone(invoke.call_args_list[1].args[2])
            self.assertEqual(invoke.call_args_list[1].args[-1],'codex')


if __name__ == '__main__':
    unittest.main()
