"""Run real Django tests and write a machine-readable evidence record."""
import datetime
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Blog.settings')
import django
django.setup()
from django.test.runner import DiscoverRunner

cases = []

class EvidenceResult(unittest.TextTestResult):
    def startTest(self, test):
        self.started = time.perf_counter()
        super().startTest(test)

    def record(self, test, status, detail=None):
        item = {'test': test.id(), 'status': status, 'duration_seconds': round(time.perf_counter() - self.started, 4)}
        if detail:
            item['detail'] = detail
        cases.append(item)

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, 'passed')

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, 'failed', self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, 'error', self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record(test, 'skipped', reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.record(subtest, 'failed', self._exc_info_to_string(err, test))

class EvidenceTextRunner(unittest.TextTestRunner):
    resultclass = EvidenceResult

class EvidenceRunner(DiscoverRunner):
    test_runner = EvidenceTextRunner

if __name__ == '__main__':
    started = time.perf_counter()
    report = {
        'generated_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'command': 'python run_tests.py',
        'environment': {'python': platform.python_version(), 'platform': platform.platform(),
                        'django': django.get_version(), 'database': 'SQLite (isolated Django test database + temporary on-disk database)',
                        'packages': {name: importlib.metadata.version(name) for name in ['Django', 'asgiref', 'sqlparse', 'tzdata']}},
        'cases': cases,
        'scope': 'Automated Django test client and independent-process disk persistence. No live browser screenshots or GitHub publication claimed.',
    }
    try:
        failures = EvidenceRunner(verbosity=2).run_tests(['blogs'])
        report['status'] = 'passed' if failures == 0 else 'failed'
        report['failure_count'] = failures
    except Exception as exc:
        failures = 1
        report.update(status='error', error=repr(exc))
        raise
    finally:
        report['test_count'] = len(cases)
        report['duration_seconds'] = round(time.perf_counter() - started, 3)
        Path(__file__).with_name('test-results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    sys.exit(bool(failures))
