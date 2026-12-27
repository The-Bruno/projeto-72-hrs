"""CA80-01: conflitos alheios ao app não escondem falhas da árvore usada."""
import ast
from contextlib import redirect_stdout
from importlib.metadata import PackageNotFoundError
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import unittest
from unittest.mock import patch

from packaging.requirements import Requirement
from tools import check_colab_dependencies as checker


class ColabDependencyCheck(unittest.TestCase):
    def validate(self, packages, roots=('demo==1',), constraints=()):
        def lookup(name):
            if name not in packages:
                raise PackageNotFoundError(name)
            version, dependencies = packages[name]
            return SimpleNamespace(version=version, requires=dependencies)
        return checker.validate(map(Requirement, roots), map(Requirement, constraints), lookup)

    def test_transitive_missing_and_wrong_versions_are_blocked(self):
        errors, _ = self.validate({
            'demo': ('1', ['child>=2', 'missing>=1']), 'child': ('1', []),
        })
        self.assertEqual(len(errors), 2)
        self.assertTrue(any('demo: exige child>=2' in error for error in errors))
        self.assertTrue(any('missing' in error for error in errors))

    def test_direct_pin_and_transitive_constraint_are_enforced(self):
        errors, _ = self.validate(
            {'demo': ('2', ['child>=1']), 'child': ('2', [])}, constraints=('child==1',),
        )
        self.assertEqual(len(errors), 2)
        self.assertTrue(any('requirements.txt' in error for error in errors))
        self.assertTrue(any('constraints.txt' in error for error in errors))

    def test_markers_extras_cycles_and_unused_global_packages(self):
        errors, checked = self.validate({
            'demo': ('1', ['child', 'extra>=1; extra == "feature"',
                           'not-for-python; python_version < "1"']),
            'child': ('1', ['demo[feature]']), 'extra': ('1', []),
            'unrelated': ('1', ['broken']),
        })
        self.assertEqual(errors, [])
        self.assertEqual(checked, ['child', 'demo', 'extra'])
        errors, checked = self.validate({'demo': ('1', ['missing; extra == "feature"'])})
        self.assertEqual(errors, [])
        self.assertEqual(checked, ['demo'])

    def test_all_consumers_are_checked_even_after_visiting_package(self):
        errors, _ = self.validate({
            'demo': ('1', ['child>=2', 'other']),
            'other': ('1', ['child>=1']), 'child': ('1', []),
        })
        self.assertEqual(len(errors), 1)
        self.assertIn('child>=2', errors[0])

    def test_global_conflict_is_visible_and_app_failure_still_stops(self):
        output = StringIO()
        diagnostic = subprocess.CompletedProcess([], 1, 'unrelated requires missing')
        with patch.object(checker.subprocess, 'run', return_value=diagnostic), \
             patch.object(checker, 'validate', return_value=([], ['demo'])), \
             redirect_stdout(output):
            self.assertEqual(checker.main(), 0)
        self.assertIn('unrelated requires missing', output.getvalue())
        self.assertIn('AVISO', output.getvalue())
        with patch.object(checker.subprocess, 'run', return_value=diagnostic), \
             patch.object(checker, 'validate', return_value=(['demo requires child'], ['demo'])), \
             redirect_stdout(StringIO()):
            self.assertEqual(checker.main(), 1)

    def test_diagnostic_execution_error_is_not_ignored(self):
        diagnostic = subprocess.CompletedProcess([], 2, 'diagnostic failure')
        with patch.object(checker.subprocess, 'run', return_value=diagnostic), \
             redirect_stdout(StringIO()), self.assertRaises(subprocess.CalledProcessError):
            checker.main()

    def test_generated_notebook_calls_checker_before_importing_application(self):
        root = Path(__file__).resolve().parents[1]
        notebook = json.loads((root / 'colab/simulador_banestes.ipynb').read_text(encoding='utf-8'))
        codes = [''.join(cell['source']) for cell in notebook['cells'] if cell['cell_type'] == 'code']
        for source in codes:
            ast.parse(source)
        self.assertIn("'tools/check_colab_dependencies.py'", codes[0])
        self.assertIn('check=True', codes[0])
        # Gerar novamente não pode modificar o artefato versionado.
        before = (root / 'colab/simulador_banestes.ipynb').read_bytes()
        subprocess.run([sys.executable, str(root / 'tools/build_notebook.py')], check=True)
        self.assertEqual(before, (root / 'colab/simulador_banestes.ipynb').read_bytes())


if __name__ == '__main__':
    unittest.main()
