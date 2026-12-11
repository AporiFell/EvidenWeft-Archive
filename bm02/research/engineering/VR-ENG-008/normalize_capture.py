"""Consolidate identical line-trace repeats in the first capture without changing pixels."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with args.raw.open(encoding='utf-8') as source, args.output.open('w', encoding='utf-8') as output:
        for line in source:
            record = json.loads(line)
            samples = {}
            for sample in record['samples']:
                key = sample['id']
                if key in samples:
                    assert samples[key] == sample, (key, samples[key], sample)
                samples[key] = sample
            record['samples'] = list(samples.values())
            output.write(json.dumps(record, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
