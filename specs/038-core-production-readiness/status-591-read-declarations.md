# Stage 591 — Exact read declarations and projection items

The strictly emitted Rust read entry now has an exact model for the optional module read block, read declaration list, named read entries, value and projection bodies, and projection items. The model preserves read and projection item order. The first refusal retains its exact diagnostic and location. In a projection item, object closure precedes the choice between `field` and `derived`. A non-empty name preserves its original tag and value.

This binds the read callback trial at commit `5592949bc3376838b675b35c092e7186722450eb` and tree `c009c1f9f5350f1945c1f9ace42f742a6648df78`. The named string, map and formatting library contracts and the parameter, expression and location decoding contracts remain explicit. The read-entry trial still needs a same-tree composition through the full public admission and an integrated production candidate.

A fresh kernel accepted eight roots, including the read block and ordered read list. It rejected a wrong read-block proof. A model that relabels a `derived` projection item as a `field` failed the source correspondence proof. The native comparison checked all sixteen field/derived sequences of length four in versions 0.7 and 0.8. All 32 accepted ordered products and all 12 first refusals matched byte for byte, including refusals after 130 valid projection items. Earlier read-block comparisons on the same trial supply a further 60 observations. [Stage 587](status-587-public-module-closing.md)

The [archived evidence](evidence/read-declarations591/archive-index.json) includes the source bindings, generated proof models, replay controls, and independent native comparison. Run `python3 -B verify_packet.py` from that directory to recheck the archived bindings.
