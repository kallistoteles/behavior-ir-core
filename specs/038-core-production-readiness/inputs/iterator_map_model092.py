"""Private candidate for the actual pinned Iterator interface; no tool adoption."""
import hashlib
PIN='f968c0305dd322b2b4b6ea949dfd6176800c090b6274a5d4a011d5396f696a47'
MAP='''@[rust_type "core::iter::adapters::map::Map"]
structure core.iter.adapters.map.Map (I : Type u) (F : Type v) where
  iter : I
  f : F
'''
DEFAULT='''def core.iter.traits.iterator.Iterator.map.default
  {Self F : Type _} (self : Self) (f : F) :
  Result (core.iter.adapters.map.Map Self F) :=
  .ok ⟨self, f⟩

'''
FIELD='''  map : {B F : Type u} → core.ops.function.FnMut F Self_Item B → Self → F →
    Result (core.iter.adapters.map.Map Self F) :=
    fun {_ _} _ self f => core.iter.traits.iterator.Iterator.map.default self f
'''
TRAIT_DEFAULT='''@[trait_default, rust_fun "core::iter::traits::iterator::Iterator::map"]
def core.iter.traits.iterator.Iterator.map.trait_default
  {Self B F Item : Type _}
  (_IteratorInst : core.iter.traits.iterator.Iterator Self Item)
  (_FnMutInst : core.ops.function.FnMut F Item B)
  (self : Self) (f : F) : Result (core.iter.adapters.map.Map Self F) :=
  core.iter.traits.iterator.Iterator.map.default self f

'''
def candidate(original):
 if hashlib.sha256(original).hexdigest()!=PIN:raise ValueError('IteratorOriginalPin')
 text=original.decode()
 if text.count(MAP)!=1:raise ValueError('IteratorMapTypeFrame')
 text=text.replace(MAP,'',1)
 binder='structure core.iter.traits.iterator.Iterator (Self : Type _) (Self_Item : Type _)\n'
 if text.count(binder)!=1:raise ValueError('IteratorUniverseFrame')
 text=text.replace(binder,'structure core.iter.traits.iterator.Iterator (Self : Type u) (Self_Item : Type v)\n',1)
 point='def core.iter.traits.iterator.Iterator.step_by.default\n'
 if text.count(point)!=1:raise ValueError('IteratorDefaultFrame')
 text=text.replace(point,MAP+'\n'+DEFAULT+point,1)
 point='  -- TODO: adding more fields like rev leads to a circularity.\n'
 if text.count(point)!=1:raise ValueError('IteratorFieldFrame')
 text=text.replace(point,FIELD+point,1)
 point='@[trait_default, rust_fun "core::iter::traits::iterator::Iterator::step_by"]\n'
 if text.count(point)!=1:raise ValueError('IteratorTraitDefaultFrame')
 text=text.replace(point,TRAIT_DEFAULT+point,1)
 return text.encode()
