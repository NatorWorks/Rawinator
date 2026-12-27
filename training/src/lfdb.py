# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import sys,glob,os; sys.path.insert(0,'dl/lensfun/tools/update_database')
import xml_converter as x
from lxml import etree
out='app/rawinator/data/lensfun'
for f in glob.glob(out+'/*'): os.remove(f)
c=x.From2To1()
for f in sorted(glob.glob('dl/lensfun/data/db/*.xml')):
    t=etree.parse(f); r=c(t); t=r if hasattr(r,'getroot') else t
    t.getroot().set('version','1'); t.write(os.path.join(out,os.path.basename(f)),encoding='utf-8',xml_declaration=True)
