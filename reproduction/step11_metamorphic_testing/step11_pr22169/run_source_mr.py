"""MR-01 historical LlamaIndex PR #22169 source-expression experiment.

Searches actual first-parent history to locate the nearest buggy revision,
rather than assuming PR head^ is buggy. This does NOT run LlamaIndex itself.
"""
import argparse
import ast
import csv
from datetime import datetime, timezone
from pathlib import Path
import subprocess

PATH = ('llama-index-integrations/vector_stores/'
        'llama-index-vector-stores-qdrant/llama_index/vector_stores/qdrant/base.py')


def git(repo, *args):
    p = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.stdout.strip()


def get_expr(source):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) and node.name == 'aquery':
            for stmt in ast.walk(node):
                if isinstance(stmt, ast.Assign) and any(
                    isinstance(target, ast.Name) and target.id == 'shard_key'
                    for target in stmt.targets
                ):
                    exp = stmt.value
                    if not isinstance(exp, ast.IfExp):
                        raise RuntimeError('Unexpected aquery shard_key expression')
                    return compile(ast.Expression(body=exp), '<upstream aquery>', 'eval'), ast.unparse(exp)
    raise RuntimeError('Could not locate shard_key assignment in aquery()')


def expression_at(repo, revision):
    return get_expr(git(repo, 'show', f'{revision}:{PATH}'))


def find_buggy_ancestor(repo, fixed_sha, max_ancestors):
    # Ancestors along first-parent history, from newest to oldest.
    history = git(repo, 'rev-list', '--first-parent', f'--max-count={max_ancestors + 1}', fixed_sha).splitlines()
    if not history:
        raise RuntimeError('No commits found for fixed ref')
    for sha in history[1:]:
        try:
            _, expr = expression_at(repo, sha)
        except RuntimeError as exc:
            # Shallow history/missing blob/absent method: surface issue, don't fabricate results.
            raise RuntimeError(f'Cannot inspect historical revision {sha}: {exc}') from exc
        if 'if shard_identifier else None' in expr:
            return sha
    raise RuntimeError(
        f'No historical buggy expression found among {len(history)-1} ancestors. '
        'Fetch more PR history with: git fetch --deepen=30 origin pull/22169/head'
    )


def evaluate(code, identifier):
    calls = []
    def selector(value):
        calls.append(value)
        return ('selector', value)
    stub = type('Stub', (), {'_generate_shard_key_selector': staticmethod(selector)})()
    eval(code, {'__builtins__': {}}, {'shard_identifier': identifier, 'self': stub})
    return calls


def run(repo, output, fixed_ref, max_ancestors):
    fixed_sha = git(repo, 'rev-parse', fixed_ref)
    fixed_code, fixed_expr = expression_at(repo, fixed_sha)
    if 'if shard_identifier is not None else None' not in fixed_expr:
        raise RuntimeError('Selected fixed ref does not contain expected corrected expression')
    buggy_sha = find_buggy_ancestor(repo, fixed_sha, max_ancestors)
    buggy_code, buggy_expr = expression_at(repo, buggy_sha)
    if not ('if shard_identifier else None' in buggy_expr and buggy_expr != fixed_expr):
        raise RuntimeError('Buggy and fixed expressions are not the verified expected pair')
    print('Buggy revision:', buggy_sha)
    print('Fixed revision:', fixed_sha)
    print('Buggy expression:', buggy_expr)
    print('Fixed expression:', fixed_expr)
    cases = [(0, 'integer zero'), (1, 'positive integer'), ('shard-a', 'nonempty string'), (None, 'absent identifier')]
    rows = []
    for name, sha, compiled, expr in [('buggy', buggy_sha, buggy_code, buggy_expr), ('fixed', fixed_sha, fixed_code, fixed_expr)]:
        print(f'\n{name}:')
        for value, label in cases:
            calls = evaluate(compiled, value)
            expected = [] if value is None else [value]
            passes = calls == expected
            row = {'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                   'framework': 'LlamaIndex', 'pr': 22169, 'revision': name,
                   'commit': sha, 'case': label, 'identifier': repr(value),
                   'selector_calls': repr(calls), 'outcome': 'PASS' if passes else 'FAIL',
                   'source_expression': expr}
            rows.append(row)
            print(f'  {label:<18} calls={calls!r:<15} MR={row["outcome"]}')
    expected_outcomes = {('buggy', 'integer zero'): 'FAIL', ('fixed', 'integer zero'): 'PASS'}
    for row in rows:
        expected = expected_outcomes.get((row['revision'], row['case']), 'PASS')
        if row['outcome'] != expected:
            raise AssertionError(f'Unexpected result for {row["revision"]}/{row["case"]}: {row["outcome"]}; expected {expected}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'\nSUCCESS: historical source-expression MR detected the known difference.')
    print(f'CSV: {output}')
    print('NOTE: this executes an extracted source expression with a stub, not the full aquery() method.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=Path('results/pr22169_source_mr.csv'))
    parser.add_argument('--fixed-ref', default='FETCH_HEAD')
    parser.add_argument('--max-ancestors', type=int, default=30)
    args = parser.parse_args()
    run(args.repo, args.output, args.fixed_ref, args.max_ancestors)
