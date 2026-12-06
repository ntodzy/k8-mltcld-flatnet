#!/usr/bin/env python3
"""One entry point for study discovery, offline plans, collection and analysis."""

import argparse
import subprocess
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.catalogue import STUDIES, FINAL, command


def main():
    parser=argparse.ArgumentParser(description=__doc__,add_help=False)
    parser.add_argument('action',choices=('list','plan','run','analyze'))
    parser.add_argument('study',nargs='?',choices=(*STUDIES,'final'))
    if sys.argv[1:] in ([],['-h'],['--help']):
        parser.print_help();return
    args,extra=parser.parse_known_args()
    if args.action=='list':
        if extra:parser.error('Unexpected options')
        for name,item in STUDIES.items():print(f"{name:20} {item['group']}\n  {item['question']}\n  {item['status']}\n  docs/experiments/{item['guide']}")
        return
    if args.study is None:parser.error('Choose a study; use list for the catalogue')
    if args.study=='final':
        if args.action!='plan':parser.error('final is an offline plan bundle; run each named study separately and inspect restoration between studies')
        names=FINAL
    else:names=(args.study,)
    for name in names:
        try:argv=command(name,args.action,extra)
        except ValueError as exc:parser.error(str(exc))
        print('Study:',name,flush=True)
        subprocess.run(argv,check=True)


if __name__=='__main__':main()
