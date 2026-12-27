# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import sys,os
def main():
    a=sys.argv[1:]
    if '--probe-gpu' in a:
        from .core import engine; engine.probe(); return 0
    if '--worker' in a:
        from . import worker; worker.main(); return 0
    if '--version' in a: from . import APP,VERSION; print(APP,VERSION); return 0
    if '--cli' in a or '--help' in a or '-h' in a: from .cli import run; return run([x for x in a if x!='--cli'])
    from .ui.main import run; return run(a)
sys.exit(main())
