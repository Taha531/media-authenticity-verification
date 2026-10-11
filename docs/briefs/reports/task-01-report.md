# Task 01 report

STATUS: DONE

## Commits
- 9ed4059 feat(backend): optional evidence panels in plugin details, validated by the runner

## Files changed
- backend/app/panels.py (created)
- backend/app/runner.py (modified)
- backend/tests/test_panels.py (created)
- docs/MODEL_PACKAGING_GUIDE.md (modified)
- backend/plugin_template/handler.py (modified)
- docs/briefs/reports/task-01-report.md (created)

## Command output
For every test / lint / build / script command the task told you to run, in order:

### `cd backend && .venv/Scripts/python.exe -m pytest tests/test_panels.py -q`
```
=================================== ERRORS ====================================
__________________ ERROR collecting tests/test_panels.py ____________________
ImportError while importing test module 'C:\Users\taham\Documents\College\captstone\mainUI1\backend\tests\test_panels.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
C:\Program Files\WindowsApps\PythonSoftwareFoundation.Python.3.12_3.12.2800.0_x64__qbz5n2kfra8p0\Lib\importlib\__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests\test_panels.py:4: in <module>
    from app.panels import clean_panels
E   ModuleNotFoundError: No module named 'app.panels'
=========================== short test summary info ============================
1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.49s
```

### `cd backend && .venv/Scripts/python.exe -m pytest tests/test_panels.py tests/test_runner.py -q`
```
...........                                                              [100%]
11 passed in 3.39s
```

### `cd backend && .venv/Scripts/python.exe -m pytest -q`
```
..............................s.                                         [100%]
============================== warnings summary ===============================
.venv\Lib\site-packages\starlette\testclient.py:40
  C:\Users\taham\Documents\College\captstone\mainUI1\backend\.venv\Lib\site-packages\starlette\testclient.py:40: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = typing.Callable[[], typing.ContextManager[anyio.abc.BlockingPortal]]

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
31 passed, 1 skipped, 1 warning in 41.09s
```

## Deviations from the brief
- None

## Mismatches and problems
- None

## Questions for the reviewer
- None
