# Exact parent for prepared migrations

A prepared migration owns one complete parent HistoryRef and its exact original candidate. Commit rederives that candidate at the original parent, captures/checks the current head, and carries that same head and rederived source versions/outcome into the existing physical migration constructor and exact-parent CAS. It must not recapture a later head and recompute a different operation. A cooperating writer may cause rejection or an uncertain/error outcome; it cannot authorize silent rebasing of the prepared operation.

Keep the existing legacy/trusted policy checks, canonical timestamp domain, source/target resolution, complete source/target validation and physical publication rules. Uncontended complete publication/event/head products must equal the existing migrate route. History/event/support formats, identities and trust/finality contracts do not change.

The regression uses real Journal handles and a second cooperating Store. A backend adapter executes the second writer immediately after a real head read and returns that captured head; the read is linearizable and no backend answer is fabricated. Sweep every tested head-read boundary before the primary CAS for legacy and trusted-none histories, preserving both actual-interruption and ordinary controls. Compare all uncontended Committed fields and complete serialized event/head products with the existing migration route.

This is a prerequisite for complete migration response/recovery integration, not a replacement for it. Full native/P1–P8, all migration outcomes/retries/authority/recovery, complete performance and independent release requirements remain open.
