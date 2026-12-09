"""Recheck the scope of the operator frame split on the pinned Rust source pair."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import textwrap

relative='crates/behavior-core/src/admit/typecheck.rs'
if len(sys.argv) != 3:
    raise SystemExit('usage: typecheck_frame.py BASELINE_TYPECHECK_RS CANDIDATE_TYPECHECK_RS')
before, after = [Path(path).read_text() for path in sys.argv[1:]]
assert sha256(before.encode()).hexdigest() == '113887b8a7bea9d6f60afca58ce91ddf333996ead1595eea687d4bc73b3c54d8'
assert sha256(after.encode()).hexdigest() == '5412ae4fa7e1cff46ff1eefa1c7401bcedc00240abfc11a3bef8c769625d256a'

def section(s, start, end):
    lower=s.index(start)
    return s[lower:s.index(end,lower+len(start))]

def normalize(s):
    # Rust removes indentation and the newline after escaped string continuations.
    return textwrap.dedent(re.sub(r'\\\n[ \t]*','',s)).strip()

def frame(a,b):
    outputs={}
    spans=[
        ('all code before dispatcher','//!','    fn expr(','//!','    fn expr('),
        ('non-operator branches',
         '            WExprKind::Lit { ty, value } => {\n',
         '            WExprKind::Op {\n                op: OpName::Union',
         '            WExprKind::Lit { ty, value } => {\n',
         '            WExprKind::Op { .. } => unreachable!'),
        ('operand visitation and failure handling',
         '                let mut typed = Vec::new();','                let operands: Vec<Type>',
         '        let mut typed = Vec::new();','        self.finish_operator(op, typed, loc)'),
        ('typed node construction and conversions',
         '                let operands: Vec<Type>','                Some(expr)',
         '        let operands: Vec<Type>','        Some(expr)'),
        ('remaining type checker',
         '    /// Reports `QUERY_NOT_ALLOWED`','', '    /// Reports `QUERY_NOT_ALLOWED`',''),
    ]
    for name,begin,end,begin2,end2 in spans:
        left=section(a,begin,end) if end else a[a.index(begin):]
        right=section(b,begin2,end2) if end2 else b[b.index(begin2):]
        assert normalize(left)==normalize(right),name
        outputs[name]=sha256(normalize(left).encode()).hexdigest()
    primary=[
        ('set algebra refusal',
         '            WExprKind::Op {\n                op: OpName::Union',
         '            WExprKind::Op {\n                op: OpName::Count',
         '            OpName::Union | OpName::Intersection | OpName::Difference => {',
         '            OpName::Count => {',
         'self.err(', 'return None;', 'None'),
        ('Count and relational scope',
         '            WExprKind::Op {\n                op: OpName::Count',
         '            WExprKind::Op {\n                op: OpName::Exists',
         '            OpName::Count => {',
         '            OpName::Exists | OpName::Referenced if self.lambda => {',
         'if !self.relational_allowed(loc)', 'return Some(Expr::new(', 'Some(Expr::new('),
        ('nonlocal predicate refusal',
         '            WExprKind::Op {\n                op: OpName::Exists | OpName::Referenced,',
         '            WExprKind::Op { op, args } => {',
         '            OpName::Exists | OpName::Referenced if self.lambda => {', '            _ => {}',
         'self.err(', 'return None;', 'None'),
    ]
    for name,l1,l2,r1,r2,body,new_tail,old_tail in primary:
        left=section(a,l1,l2)
        right=section(b,r1,r2)
        left=left[left.index(body):].rsplit('}',1)[0].strip()
        right=right[right.index(body):].rsplit('}',1)[0].strip()
        assert right.count(new_tail)==1
        right=right.replace(new_tail,old_tail,1)
        if name=='Count and relational scope':
            right=right.removesuffix(';')
        left=normalize('\n'.join(line.strip() for line in left.splitlines()))
        right=normalize('\n'.join(line.strip() for line in right.splitlines()))
        assert left==right,name
        outputs[name]=sha256(left.encode()).hexdigest()
    assert 'WExprKind::Op { op, args } => self.operator(op, args, &w.loc)' in b
    assert 'self.finish_operator(op, typed, loc)' in b
    tail=b[b.index('    fn finish_operator('):b.index('    fn enum_map(')]
    assert 'self.expr(' not in tail
    return outputs

evidence=frame(before,after)
for original,changed in [('for a in args {','for a in args.iter().rev() {'),
                         ('OpName::Not, 1','OpName::Not, 2')]:
    modified=after.replace(original,changed,1)
    assert modified!=after
    try:
        frame(before,modified)
    except AssertionError:
        continue
    raise AssertionError('change was not caught')
print(json.dumps({'format':'core038.endpoint150-typecheck-frame.v1',
                 'source':relative,'before_sha256':sha256(before.encode()).hexdigest(),
                 'after_sha256':sha256(after.encode()).hexdigest(),
                 'normalized_byte_matches':evidence,
                 'rejected_controls':['reverse operands','changed Not arity'],
                 'native_execution':False},indent=2))
