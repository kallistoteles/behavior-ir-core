(* Frozen before SharedStrBytes105 implementation. The actual strict104
   translation failure is the retained feature RED. These controls operate on
   the compiler's typed AST, not a second Python approximation. *)
open Types
open Values
open TypesUtils
open Expressions
open LlbcAst
open LlbcAstUtils

let run path =
  let acquired = match LlbcOfJson.crate_of_json_file path with
    | Ok k -> k | Error e -> failwith e in
  let original = {acquired with fun_decls=FunDeclId.Map.map
      (PrePasses.erase_body_regions acquired) acquired.fun_decls} in
  let source = FunDeclId.Map.find (FunDeclId.of_int 23) original.fun_decls in
  let input = List.hd source.signature.inputs in
  let output = source.signature.output in
  let checks = ref 0 in
  let check label value = incr checks; if not value then failwith label in
  let reject label f =
    let rejected = try ignore (f ()); false with Invalid_argument _ -> true in
    check label rejected in
  check "exact shared str byte view" (SharedStrBytes105.supports input output);
  check "no reverse cast" (not (SharedStrBytes105.supports output input));
  let mutate = function TRef (r,t,_) -> TRef (r,t,RMut) | _ -> assert false in
  check "no mutable input" (not (SharedStrBytes105.supports (mutate input) output));
  check "no mutable output" (not (SharedStrBytes105.supports input (mutate output)));
  let wrong_element = match output with
    | TRef (r, TSlice (_, proof), RShared) ->
       TRef (r, TSlice (TScalar (TInteger (Unsigned U16)), proof), RShared)
    | _ -> assert false in
  check "no other element" (not (SharedStrBytes105.supports input wrong_element));
  check "no scalar transmute" (not (SharedStrBytes105.supports
    (TScalar (TInteger (Unsigned U8))) (TScalar (TInteger (Signed I8)))));
  let with_region r = function TRef (_,t,k) -> TRef (r,t,k) | _ -> assert false in
  check "no static lifetime extension" (not (SharedStrBytes105.supports input
     (with_region RStatic output)));
  check "no unrelated lifetime" (not (SharedStrBytes105.supports input
     (with_region (RVar (Free (RegionId.of_int 7))) output)));
  let wrong_dest = object
    inherit [_] map_statement as super
    method! visit_statement env st = match st.kind with
      | Assign (dest, UnaryOp (Cast (CastTransmute t), operand)) ->
          let ty=with_region RStatic dest.ty in
          {st with kind=Assign ({dest with ty},UnaryOp (Cast (CastTransmute t),operand))}
      | _ -> super#visit_statement env st
  end in
  let bad_body=match source.body with StructuredBody b ->
      StructuredBody {b with body=wrong_dest#visit_block () b.body}
      | _ -> assert false in
  reject "no destination lifetime extension" (fun () -> SharedStrBytes105.lower
    {original with fun_decls=SharedStrBytes105.with_fun source.def_id
       {source with body=bad_body} original.fun_decls});
  let usize=TScalar (TInteger (Unsigned Usize)) in
  check "shared byte length shape" (SharedStrBytes105.supports_length output usize);
  check "no mutable metadata" (not (SharedStrBytes105.supports_length (mutate output) usize));
  check "no other element metadata" (not (SharedStrBytes105.supports_length wrong_element usize));
  check "no string metadata generalization" (not (SharedStrBytes105.supports_length input usize));
  let raw_slice=match output with TRef (_,t,_) -> TRawPtr (t,RShared) | _ -> assert false in
  check "no raw pointer metadata" (not (SharedStrBytes105.supports_length raw_slice usize));
  check "metadata result is usize" (not (SharedStrBytes105.supports_length output (TScalar TBool)));
  let lowered = SharedStrBytes105.lower original in
  let added=FunDeclId.Map.bindings lowered.fun_decls |> List.filter
      (fun (id,_) -> not (FunDeclId.Map.mem id original.fun_decls)) in
  let by_name name=match List.filter (fun (_, (d:fun_decl)) -> d.item_meta.name=name) added with
    | [(_,d)] -> d | _ -> failwith "unique named new primitive" in
  let helper=by_name SharedStrBytes105.primitive_name in
  let length_helper=by_name SharedStrBytes105.length_name in
  check "only the two required primitives" (List.length added=2);
  check "exact length signature" (length_helper.signature.inputs=[output] &&
      length_helper.signature.output=usize && length_helper.generics=source.generics &&
      not length_helper.signature.is_unsafe && length_helper.src=NormalFun &&
      length_helper.body=OpaqueBody);
  check "existing sparse ID28 is unchanged"
      (FunDeclId.Map.find (FunDeclId.of_int 28) original.fun_decls =
       FunDeclId.Map.find (FunDeclId.of_int 28) lowered.fun_decls);
  check "two fresh primitives" (FunDeclId.Map.cardinal lowered.fun_decls =
     FunDeclId.Map.cardinal original.fun_decls + 2);
  check "same source-bound signature" (helper.signature = source.signature);
  check "same lifetime parameters" (helper.generics = source.generics);
  check "safe ordinary primitive" (not helper.signature.is_unsafe &&
      helper.src = NormalFun && helper.body = OpaqueBody);
  let length_calls=ref 0 in
  let before_count = ref 0 and after_count = ref 0 and calls = ref 0 in
  let count counter helper_calls = object
    inherit [_] iter_crate
    method! visit_UnaryOp _ op arg =
      (match op, arg with
       | Cast (CastTransmute target), Copy (p, _) | Cast (CastTransmute target), Move p
       | Cast (CastTransmute target), Read p ->
          if SharedStrBytes105.supports p.ty target then incr counter
       | _ -> ())
    method! visit_Call _ call _ _ =
      match call.func with
      | FnOpRegular {kind=Fun fid; generics} when fid=helper.def_id ->
        incr helper_calls;
        check "one shared region argument" (List.length generics.regions=1 &&
          generics.types=[] && generics.const_generics=[] && generics.trait_refs=[]);
        check "exactly one original operand" (List.length call.args=1)
      | FnOpRegular {kind=Fun fid; generics} when fid=length_helper.def_id ->
        incr length_calls;
        check "length has one shared region" (List.length generics.regions=1 &&
          generics.types=[] && generics.const_generics=[] && generics.trait_refs=[]);
        check "length reads the original shared view" (match call.args with
          | [Read p] -> SharedStrBytes105.supports_length p.ty usize | _ -> false)
      | _ -> ()
  end in
  (count before_count (ref 0))#visit_crate () original;
  (count after_count calls)#visit_crate () lowered;
  check "actual two source operations" (!before_count=2 && !after_count=0 && !calls=2);
  check "one actual metadata read lowered" (!length_calls=1);
  let metadata_reads k =
    let n=ref 0 in
    let visitor=object inherit [_] iter_crate as super
      method! visit_Assign env dest rv =
        (match SharedStrBytes105.length_source rv with Some _ -> incr n | None -> ());
        super#visit_Assign env dest rv
    end in
    visitor#visit_crate () k; !n in
  check "exact metadata work eliminated" (metadata_reads original=1 && metadata_reads lowered=0);
  check "original crate not mutated" (FunDeclId.Map.cardinal original.fun_decls=28);
  let no_body = {original with fun_decls=FunDeclId.Map.map
      (fun f -> {f with body=OpaqueBody}) original.fun_decls} in
  check "no cast no injection" (SharedStrBytes105.lower no_body == no_body);
  let without = {original with fun_decls=FunDeclId.Map.filter (fun id _ -> id <> source.def_id) original.fun_decls} in
  reject "no invented prototype" (fun () -> SharedStrBytes105.lower without);
  let wrong_region = match source.signature.output with
    | TRef (_,t,k) -> TRef (RStatic,t,k) | _ -> assert false in
  let bad = {source with signature={source.signature with output=wrong_region}} in
  reject "no unrelated output lifetime" (fun () -> SharedStrBytes105.lower
    {original with fun_decls=SharedStrBytes105.with_fun source.def_id bad original.fun_decls});
  reject "no reserved-name spoof" (fun () -> SharedStrBytes105.lower lowered);
  let fake = {source with def_id=helper.def_id; item_meta={source.item_meta with
     name=[PeIdent ("aeneas_internal_sharedstr105", Disambiguator.of_int 3);
           PeIdent ("shared_bytes", Disambiguator.zero)]}} in
  reject "no disambiguated spoof" (fun () -> SharedStrBytes105.lower
    {original with fun_decls=SharedStrBytes105.with_fun fake.def_id fake original.fun_decls});
  Printf.printf "shared string byte-view controls: %d passed\n" !checks;
  exit 0
