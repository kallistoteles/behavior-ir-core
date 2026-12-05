"""Select the frozen available build candidates without adopting incompatible ones."""
import copy
import unittest
from toolchain_dependencies096 import dependency_roots

NAMES=['ocaml','dune_3','findlib','calendar','domainslib','logs','menhir',
       'ocamlgraph','ppx_deriving','ppx_deriving_yojson','ppxlib','progress',
       'unionFind','yojson','zarith']

class DependencyRootsTests(unittest.TestCase):
    def metadata(self):
        rows=[]
        for i,name in enumerate(NAMES):
            path='/nix/store/'+'0'*30+str(i).zfill(2)+'-'+name
            rows.append(dict(name=name,found=True,package=dict(path=path)))
        rows += [dict(name='visitors',found=True,package=dict(path='/nix/store/'+'1'*32+'-visitors-20251010')),
                 dict(name='ppx_deriving_hash',found=False)]
        return dict(system='x86_64-linux',packages=rows)

    def test_exact_fifteen_candidates_exclude_known_incompatible_or_missing_packages(self):
        data=self.metadata();before=copy.deepcopy(data)
        self.assertEqual(dependency_roots(data),[r['package']['path'] for r in data['packages'][:15]])
        self.assertEqual(data,before)

    def test_metadata_row_order_does_not_change_requested_root_order(self):
        data=self.metadata();other=copy.deepcopy(data);other['packages'].reverse()
        self.assertEqual(dependency_roots(data),dependency_roots(other))

    def test_missing_or_unavailable_required_candidates_reject(self):
        for name in NAMES:
            for unavailable in [True,False]:
                data=self.metadata()
                if unavailable:
                    next(r for r in data['packages'] if r['name']==name)['found']=False
                else:data['packages']=[r for r in data['packages'] if r['name']!=name]
                with self.subTest(name=name,unavailable=unavailable),self.assertRaises(ValueError):
                    dependency_roots(data)

    def test_duplicate_rows_or_root_aliases_reject(self):
        data=self.metadata();data['packages'].append(copy.deepcopy(data['packages'][0]))
        with self.assertRaises(ValueError):dependency_roots(data)
        data=self.metadata();data['packages'][1]['package']['path']=data['packages'][0]['package']['path']
        with self.assertRaises(ValueError):dependency_roots(data)

    def test_selected_paths_are_whole_store_objects(self):
        for path in ['/outside','/nix/store/'+'e'*32+'-invalid',
                     '/nix/store/'+'0'*32+'-name/child',None,False]:
            data=self.metadata();data['packages'][0]['package']['path']=path
            with self.subTest(path=path),self.assertRaises(ValueError):dependency_roots(data)

    def test_malformed_metadata_and_truthy_availability_reject(self):
        wrong_system=self.metadata();wrong_system['system']='other'
        cases=[None,[],{},wrong_system,dict(system='x86_64-linux',packages=None)]
        for change in [dict(found=1),dict(package=None),dict(name=False)]:
            data=self.metadata();data['packages'][0].update(change);cases.append(data)
        for data in cases:
            with self.subTest(data=data),self.assertRaises(ValueError):dependency_roots(data)

if __name__=='__main__':unittest.main()
