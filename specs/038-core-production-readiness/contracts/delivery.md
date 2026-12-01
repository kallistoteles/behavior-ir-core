# Physical delivery and preserved acceptance

CLI response write/flush/help/diagnostic failures must report operational exit3, without panic or undoing an already published artifact. A published diagnostic sidecar remains the complete original canonical bytes after a later response failure. A successful repeated pure CLI request reproduces its exact response and sidecar, without leftover temporary artifacts.

Through the public behavior-engine facade, a committed Session retains the complete Confirmed receipt, exact history and CommittedUndelivered status after immediate write failure, partial write failure or final flush failure. Neither commit nor retry_pending can create another event in this phase. A fresh sink receives the exact original bytes; successful delivery enables continuation only under the existing current-history check. The real backend must retain the accepted history and have no second event.

The original CLI regressions were observed failing before the delivery repair in checkpoint001. The final external-consumer negative controls exercise already-correct production behavior and require no runtime change. These controls can close the physical delivery implementation tasks T017/T018, but do not establish P6 mathematical correspondence, all eight observations, migration response recovery or complete production readiness.
