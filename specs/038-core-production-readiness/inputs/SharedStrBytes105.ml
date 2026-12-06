(* Narrow compiler primitive under the existing ordinary-compiler boundary.
   A valid shared str is an immutable UTF8 byte span. This lowering does not
   allocate or write; it preserves the same span and one input/output lifetime.
   The symbolic call machinery, rather than a fresh unlinked reference, owns
   the borrow relationship. The Lean Str representation is Slice U8, so its
   pure data interpretation is id. No reverse/mutable/general transmute. *)
open Types
open TypesUtils
open Values
open Expressions
open LlbcAst
open LlbcAstUtils

let reserved = "aeneas_internal_sharedstr105"
let primitive_name = to_name [reserved; "shared_bytes"]

let supports input output =
  match input, output with
  | TRef (ri, TAdt {builtin=Some TStr; generics; _}, RShared),
    TRef (ro, TSlice (TScalar (TInteger (Unsigned U8)), None), RShared) ->
      ri = ro && generics = empty_generic_args
  | _ -> false

let prototype (crate : crate) =
  let candidates = FunDeclId.Map.values crate.fun_decls |> List.filter
    (fun f -> match f.item_meta.name with
      | [PeIdent ("core",_); PeIdent ("str",_); PeImpl _;
         PeIdent ("as_bytes",_)] -> true
      | _ -> false) in
  match candidates with
  | [f] ->
      let g=f.generics and s=f.signature in
      let valid = match g.regions, s.inputs, s.output with
        | [r], [(TRef (ri,_,RShared) as i)], (TRef (ro,_,RShared) as o) ->
           r.index=RegionId.zero && r.late_bound &&
           ri=RVar (Free r.index) && ro=ri && supports i o
        | _ -> false in
      if not valid || {g with regions=[]} <> empty_generic_params ||
         s.is_unsafe || s.is_variadic || s.abi <> AbiRust then
        invalid_arg "SharedStrBytes105.prototype signature/lifetime";
      (match f.body with StructuredBody _ -> f
       | _ -> invalid_arg "SharedStrBytes105.prototype requires actual body")
  | _ -> invalid_arg "SharedStrBytes105.prototype requires unique actual as_bytes"

(* FunDeclId.Map is an immutable HashMap, not a mutable or tree map.
   of_list keeps the last binding, as specified by Charon.Collections.HashMap. *)
let with_fun id (definition : fun_decl) declarations =
  FunDeclId.Map.of_list (FunDeclId.Map.bindings declarations @ [id,definition])

let length_name = to_name [reserved; "byte_len"]
let usize = TScalar (TInteger (Unsigned Usize))

let supports_length input output =
  match input with
  | TRef (_,TSlice (TScalar (TInteger (Unsigned U8)),None),RShared) -> output=usize
  | _ -> false

(* Only the explicit, non-retagging read of shared-byte-slice metadata.
   Metadata carried inside Ref construction remains with the existing pass. *)
let length_source = function
  | Use ((Copy (p,_) | Read p),NoRetag) ->
      (match p.kind with
       | PlaceProjection (inner,PtrMetadata) when supports_length inner.ty p.ty -> Some inner
       | _ -> None)
  | _ -> None

let lower (crate : crate) : crate =
  FunDeclId.Map.iter (fun _ f -> match f.item_meta.name with
    | PeIdent (head,_)::_ when head=reserved ->
       invalid_arg "SharedStrBytes105.reserved name collision"
    | _ -> ()) crate.fun_decls;
  let operand_ty = function
    | Copy (p,_) | Read p | Move p -> p.ty
    | Constant c -> c.ty in
  let eligible target operand = supports (operand_ty operand) target in
  let found_cast=ref false and found_length=ref false in
  let scan=object
    inherit [_] iter_crate as super
    method! visit_UnaryOp env op operand =
      (match op with Cast (CastTransmute target) when eligible target operand ->
         found_cast:=true | _ -> ());
      super#visit_UnaryOp env op operand
    method! visit_Assign env dest rv =
      (match length_source rv with Some _ -> found_length:=true | None -> ());
      super#visit_Assign env dest rv
  end in
  scan#visit_crate () crate;
  if not (!found_cast || !found_length) then crate else
  let base=prototype crate in
  let max_id=FunDeclId.Map.fold (fun id _ n -> Stdlib.max n (FunDeclId.to_int id))
      crate.fun_decls (-1) in
  let fid=FunDeclId.of_int (max_id+1) in
  let len_id=FunDeclId.of_int (max_id+1+(if !found_cast then 1 else 0)) in
  let primitive id name signature =
    {base with def_id=id; signature; src=NormalFun; body=OpaqueBody;
     item_meta={base.item_meta with name; source_text=None;
       is_local=false; started_from=false; is_extern=true}} in
  let helper=primitive fid primitive_name base.signature in
  let length_signature={base.signature with inputs=[base.signature.output];output=usize} in
  let length_helper=primitive len_id length_name length_signature in
  let call (st:statement) (dest:place) id operand region =
    let generics={empty_generic_args with regions=[region]} in
    let invocation={func=FnOpRegular {kind=Fun id;generics};args=[operand];safety=Inherit} in
    let on_unwind={span=st.span;block_id=BlockId.zero;statements=[]} in
    {st with kind=Call (invocation,dest,on_unwind)} in
  let region = function TRef (r,_,RShared) -> r | _ -> assert false in
  let visitor=object
    inherit [_] map_statement as super
    method! visit_statement env st =
      match st.kind with
      | Assign (dest,UnaryOp (Cast (CastTransmute target),operand))
        when eligible target operand ->
          if dest.ty <> target then invalid_arg "SharedStrBytes105.destination type mismatch";
          call st dest fid operand (region (operand_ty operand))
      | Assign (dest,rv) ->
          (match length_source rv with
           | Some input ->
               if dest.ty <> usize then invalid_arg "SharedStrBytes105.length destination mismatch";
               call st dest len_id (Read input) (region input.ty)
           | None -> super#visit_statement env st)
      | _ -> super#visit_statement env st
  end in
  let fun_decls=FunDeclId.Map.map (fun f -> match f.body with
     | StructuredBody b -> {f with body=StructuredBody
          {b with body=visitor#visit_block () b.body}}
     | _ -> f) crate.fun_decls in
  let helpers=(if !found_cast then [helper] else []) @
              (if !found_length then [length_helper] else []) in
  let item_names=Meta.AnyDeclIdHashMap.of_list
      (List.map (fun (f:fun_decl) -> (Meta.IdFun f.def_id,f.item_meta.name)) helpers @
       Meta.AnyDeclIdHashMap.bindings crate.item_names) in
  {crate with fun_decls=List.fold_left (fun ds (f:fun_decl) -> with_fun f.def_id f ds) fun_decls helpers;
     item_names;declarations=Option.map (fun ds ->
       List.map (fun (f:fun_decl) -> FunGroup (NonRecGroup f.def_id)) helpers @ ds) crate.declarations}
