"""Reject plausible but incomplete/altered actual-source extraction evidence."""
import copy
import unittest
from graph_closure083 import inspect_graph

ROOT = 'crate::admit::graph::references'
OWNER = 'crates/behavior-core/src/admit/graph.rs'
SOURCE = 'pub(crate) fn references(e: &WExpr, out: &mut BTreeSet<String>) { for a in args { references(a, out); } }'


def fixture():
    return dict(has_errors=False, translated=dict(
        options=dict(preset='Aeneas', mir='Promoted', start_from=[ROOT],
            include=[], opaque=[], exclude=[], no_typecheck=False,
            no_normalize=False, skip_borrowck=False, monomorphize_mut=None),
        files=[dict(crate_name='behavior_core', contents=SOURCE, name=dict(Local=OWNER), id=0)],
        fun_decls=[dict(def_id=0, item_meta=dict(is_local=True, has_errors=False,
            started_from=True, name=[dict(Ident=['references',0])], source_text=SOURCE),
            body=dict(Structured=dict(body=[]))) ]))


class GraphClosure(unittest.TestCase):
    def check(self, ir):
        return inspect_graph(ir, {OWNER: SOURCE.encode()}, ROOT, OWNER)

    def test_complete_source_is_bound_without_claiming_a_proof(self):
        result = self.check(fixture())
        self.assertEqual(result['local_structured_bodies'], 1)
        self.assertEqual(result['roots'][0]['source_text'], SOURCE)
        self.assertFalse(result['whole_product_complete'])
        self.assertEqual(result['proof_status'], 'not_checked')

    def test_missing_opaque_duplicate_or_wrong_actual_root_refuses(self):
        for edit in ['missing', 'opaque', 'duplicate', 'wrong-name', 'wrong-source', 'error']:
            ir = fixture(); rows = ir['translated']['fun_decls']; row = rows[0]
            if edit == 'missing': rows.clear()
            elif edit == 'opaque': row['body'] = 'Opaque'
            elif edit == 'duplicate': rows.append(copy.deepcopy(row))
            elif edit == 'wrong-name': row['item_meta']['name'][-1]['Ident'][0] = 'other'
            elif edit == 'wrong-source': row['item_meta']['source_text'] = 'omitted body'
            else: row['item_meta']['has_errors'] = True
            with self.subTest(edit=edit), self.assertRaises(ValueError): self.check(ir)

    def test_source_disagreement_and_checks_bypasses_refuse(self):
        edits = [('has_errors',True), ('preset',None), ('mir','Optimized'),
                 ('start_from',['other']), ('include',['other']), ('opaque',['other']),
                 ('exclude',['other']), ('no_typecheck',True), ('no_normalize',True),
                 ('skip_borrowck',True), ('monomorphize_mut','All')]
        for key,value in edits:
            ir = fixture()
            if key == 'has_errors': ir[key] = value
            else: ir['translated']['options'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): self.check(ir)
        ir = fixture(); ir['translated']['files'][0]['contents'] += ' changed'
        with self.assertRaises(ValueError): self.check(ir)


if __name__ == '__main__': unittest.main()
