#!/usr/bin/env python3
"""Decodes every Data sample and checks the values recorded when it was made.
Run: python3 -I tests/check_samples.py   (exits non-zero on a mismatch)"""
import datetime, glob, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools', 'epoc32'))
sys.path.insert(0, os.path.join(root, 'tools', 'epoc16'))
import s5data, s3data

def s(path): return os.path.join(root, 'samples', 'epoc32', 'data', path)
def s16(path): return os.path.join(root, 'samples', 'epoc16', 'data', path)
def d(y, m, day): return datetime.datetime(y, m, day)
failures = 0
def check(name, got, want):
    global failures
    if got != want:
        failures += 1; print('FAIL', name, '\n  got ', got, '\n  want', want)

# Every Series 5 sample decodes.
for path in sorted(glob.glob(s('emulator/*')) + glob.glob(s('real-device/*.dat'))
                   + glob.glob(s('writer-generated/*')) + glob.glob(s('data-resaved/*'))):
    s5data.read(path)

e = lambda p: s5data.read(s(p))[1]
check('types', e('real-device/types.dat'), [
    {'Name': 'a', 'num': 7, 'flt': 1.5, 'dat': d(2000, 1, 1), 'txt': 'hello'},
    {'Name': 'b', 'num': -5, 'flt': -2.5, 'dat': d(1999, 12, 31)}])
check('unicode', [x['Name'] for x in e('real-device/unicode.dat')], ['café', '£5'])
check('deleted', [x['Name'] for x in e('real-device/deleted.dat')], ['a', 'b', 'd', 'e'])
check('two_yn', [(x['yn1'], x['yn2'], x['Notes']) for x in e('real-device/two_yn.dat')],
      [(True, False, ''), (False, True, ''), (True, True, 'n')])
check('longtext', e('real-device/longtext.dat')[0]['Notes'], 'x' * 408)
check('dt3 memo', [x['memo'] for x in e('emulator/dt3_C.bin')], ['m1', 'a\nb'])
check('many', [x['Name'] for x in e('writer-generated/MANY')], ['n%03d' % i for i in range(1, 41)])
check('memos', [len(x['Notes']) for x in e('data-resaved/MEMOS-saved-by-data')], [50, 200, 300, 600, 60, 130, 200])
check('data added', e('data-resaved/BOOKS-saved-by-data')[6],
      {'Title': 'Psion Book', 'Year': -100, 'Rating': -100.0, 'Bought': d(2026, 12, 5), 'Read': False, 'Notes': ''})

names, entries = s3data.read(s16('S3DATA.DBF'))
check('s3 labels', names, ['Name:', 'Home:', 'Work:', 'Fax:', 'Address:', 'Notes:'])
check('s3 entries', entries, [
    {'Name:': 'Ann Lee', 'Home:': '020 7946 0001', 'Address:': '12 High St\nFirst entry'},
    {'Name:': 'Bob Smith', 'Work:': '01234 567890', 'Address:': 'Flat 2, Caf Row'},
    {'Name:': 'Zo', 'Fax:': '555 1234'}])
check('s3 added', s3data.read(s16('S3EDIT.DBF'))[1][3],
      {'Name:': 'Dee Added', 'Work:': '01632 960123', 'Address:': '7 New Road\nTruro', 'Notes:': 'Added by script.'})

print('ok' if not failures else '%d failures' % failures)
sys.exit(1 if failures else 0)
