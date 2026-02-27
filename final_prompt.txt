The prettytable library currently raises a bare `Exception` for every error condition — invalid arguments, wrong types, out-of-bounds indices, you name it. This makes life difficult for callers who want to catch only specific problems, because they're forced to catch the base `Exception` class and risk swallowing unrelated errors.

Your job is to go through the library code and replace those overly-broad exception raises with appropriate, more specific Python built-in exception types that match the actual nature of each error. No new exception classes needed — just use the right ones from the standard library.

Make sure: all tests under the tests/ directory pass after your changes; update the README if exception behavior is described anywhere; add an entry in CHANGELOG describing this improvement; any public methods you touch should have docstrings and type annotations.

Please create your own virtual environment, install the package together with its test dependencies (see setup.cfg for how extras are declared), and run the full test suite to verify everything works before considering the task done.

Note on environment: the current working directory is not a git repository. Also, whenever you read or write any file, do it through Python and explicitly pass encoding='utf-8'; do not use PowerShell's Set-Content or Out-File as they default to ANSI encoding and will silently corrupt Unicode characters.
