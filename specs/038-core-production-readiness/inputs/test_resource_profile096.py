"""The compiler build profile changes only its three declared storage ceilings."""
import copy,hashlib,json
from pathlib import Path
import unittest
from unittest.mock import patch
from run import select_profile

F=Path(__file__).absolute().parents[1]

class CompilerProfileTests(unittest.TestCase):
    def values(self):
        return [json.loads((F/'inputs'/n).read_bytes()) for n in
                ['profile-data-reserve3824.json','profile-compiler-build10g.json','resource-amendment-009.json']]

    def test_actual_selector_accepts_the_exact_new_profile(self):
        path,digest=select_profile(F,'compiler-build10g')
        self.assertEqual(path,F/'inputs/profile-compiler-build10g.json')
        self.assertEqual(digest,hashlib.sha256(path.read_bytes()).hexdigest())

    def test_only_three_exact_ceilings_change_without_mutating_inputs(self):
        from resource_profile096 import validate_extension
        base,new,amend=self.values();before=copy.deepcopy((base,new,amend))
        validate_extension(base,new,amend)
        self.assertEqual((base,new,amend),before)
        self.assertEqual(new['limits']['cache_bytes'],10*1024**3)
        self.assertEqual(new['limits']['temporary_bytes'],1152*1024**2)
        self.assertEqual(new['limits']['combined_bytes'],12*1024**3+128*1024**2)

    def test_every_other_limit_is_preserved(self):
        from resource_profile096 import validate_extension
        base,new,amend=self.values()
        for field in base['limits']:
            if field in {'cache_bytes','temporary_bytes','combined_bytes'}:continue
            altered=copy.deepcopy(new);altered['limits'][field]+=1
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_extension(base,altered,amend)

    def test_wrong_ceilings_and_booleans_reject(self):
        from resource_profile096 import validate_extension
        base,new,amend=self.values()
        for field in ['cache_bytes','temporary_bytes','combined_bytes']:
            for value in [True,new['limits'][field]-1,new['limits'][field]+1]:
                altered=copy.deepcopy(new);altered['limits'][field]=value
                with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                    validate_extension(base,altered,amend)

    def test_nonlimit_context_and_original_clocks_cannot_change(self):
        from resource_profile096 import validate_extension
        base,new,amend=self.values()
        for field in ['allocation','roots','inputs','stage','product_adoption','native_profile','work_id','specification_ref','blocking_ref','format','outcome','record_id','reason']:
            altered=copy.deepcopy(new);altered[field]=None
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_extension(base,altered,amend)
        altered=copy.deepcopy(new);altered['unexpected']=True
        with self.assertRaises(ValueError):validate_extension(base,altered,amend)
        for field,key,value in [('allocation','goal_created_utc_seconds',base['allocation']['goal_created_utc_seconds']+1),
                                ('roots','cache','/other-owned-path'),
                                ('native_profile','overflow_checks',False),
                                ('outcome','acceptance','accepted'),
                                ('specification_ref','sha256','0'*64)]:
            altered=copy.deepcopy(new);altered[field][key]=value
            with self.subTest(field=field,key=key),self.assertRaises(ValueError):
                validate_extension(base,altered,amend)

    def test_equal_valued_type_changes_are_not_unchanged_fields(self):
        from resource_profile096 import validate_extension
        base,new,amend=self.values()
        for field,key,value in [('limits','cpu_workers',True),('limits','sample_seconds',True),
                                ('limits','address_space_bytes',float(new['limits']['address_space_bytes'])),
                                ('native_profile','overflow_checks',1)]:
            altered=copy.deepcopy(new);altered[field][key]=value
            with self.subTest(field=field,key=key),self.assertRaises(ValueError):
                validate_extension(base,altered,amend)

    def test_amendment_must_list_exact_deltas_and_no_unrelated_fields(self):
        from resource_profile096 import validate_extension
        base,new,amend=self.values()
        for field,value in [('only_resource_changes',[]),('format','other'),
                            ('base_profile',{}),('next_profile',{}),('allocation',{}),('extra',True)]:
            altered=copy.deepcopy(amend);altered[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_extension(base,new,altered)
        for field in ['before','after']:
            altered=copy.deepcopy(amend);altered['only_resource_changes'][0][field]=float(altered['only_resource_changes'][0][field])
            with self.subTest(field=field),self.assertRaises(ValueError):validate_extension(base,new,altered)

    def test_selector_rejects_tampered_raw_profile_amendment_and_allocation(self):
        import resource_profile096 as resource
        original=resource.read
        for name in ['profile-compiler-build10g.json','resource-amendment-009.json','allocation-phase66.json']:
            target=F/'inputs'/name
            def altered(path):return original(path)+b' ' if path==target else original(path)
            with self.subTest(name=name),patch.object(resource,'read',side_effect=altered),self.assertRaises(ValueError):
                select_profile(F,'compiler-build10g')

    def test_selector_cannot_bypass_frame_validation_with_self_consistent_new_hashes(self):
        import resource_profile096 as resource
        base,new,amend=self.values();new['outcome']['acceptance']='accepted'
        raw=(json.dumps(new,indent=2)+'\n').encode();profile_sha=hashlib.sha256(raw).hexdigest()
        amend['next_profile']['sha256']=profile_sha;amended=(json.dumps(amend,indent=2)+'\n').encode()
        original=resource.read
        def altered(path):
            if path==F/'inputs/profile-compiler-build10g.json':return raw
            if path==F/'inputs/resource-amendment-009.json':return amended
            return original(path)
        with patch.object(resource,'PROFILE_SHA',profile_sha),patch.object(resource,'AMENDMENT_SHA',hashlib.sha256(amended).hexdigest()),patch.object(resource,'read',side_effect=altered),self.assertRaises(ValueError):
            select_profile(F,'compiler-build10g')

    def test_original_profile_remains_the_original_choice(self):
        path,digest=select_profile(F,'data-reserve3824')
        self.assertEqual(path,F/'inputs/profile-data-reserve3824.json')
        self.assertEqual(digest,'b08b8f3b30101b96f54194bf1f02eab3b139cb068416b62990d987da9c8a012f')

if __name__=='__main__':unittest.main()
