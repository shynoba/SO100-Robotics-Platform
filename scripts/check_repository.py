"""Check document/register consistency only. No robot commands or physical tests."""
from pathlib import Path
import csv
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    with (ROOT / 'validation' / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))

def unique(rows, key):
    ids = [row[key] for row in rows]
    if len(ids) != len(set(ids)) or not all(ids):
        raise ValueError(f'Missing or duplicate identifiers: {key}')
    return set(ids)

def main():
    req = read('SYS-004_Tracabilite.csv')
    risks = read('SAF-002_AMDEC.csv')
    tests = read('VAL-001_Essais.csv')
    unique(req, 'Exigence')
    unique(risks, 'ID SAF')
    test_ids = unique(tests, 'ID')
    for row in req:
        refs = set(re.findall(r'\b(?:T|V)\d{2}\b', row['Essais']))
        if not refs or not refs <= test_ids:
            raise ValueError(f"Unknown/missing test for {row['Exigence']}: {refs-test_ids}")
    for row in risks:
        if int(row['G']) * int(row['O']) * int(row['D']) != int(row['NPR initial']):
            raise ValueError(f"Invalid NPR for {row['ID SAF']}")
        if any(not 1 <= int(row[k]) <= 4 for k in ('G','O','D')):
            raise ValueError(f"Rating outside 1–4: {row['ID SAF']}")
    for row in tests:
        state = row['Statut'].strip().casefold()
        if state in {'réussi','validé','pass','passé','conforme','fail','échoué','non conforme'}:
            fields = ('Version HW/SW','Date','Résultat mesuré','Preuve','Décision')
            if any(not row[key].strip() for key in fields):
                raise ValueError(f"Missing evidence for completed test: {row['ID']}")
    for name in ('SO100_Cahier_des_charges','SO100_Rapport_Academique'):
        for ext in ('.tex','.pdf'):
            if not (ROOT / 'docs' / (name+ext)).is_file():
                raise ValueError(f'Missing document {name+ext}')
    print(f'PASS: {len(req)} requirements, {len(risks)} FMEA rows, {len(tests)} test records; references and arithmetic consistent.')
    print('This check is not a physical validation or safety certification.')

if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        sys.exit(1)
