"""Apply the audited one-site Journal codec guard to the pinned source."""

def patch(source: bytes) -> bytes:
    anchor = b"        let temp = self.root.join(format!(\n"
    guard = (
        b"        // Programmatically constructed values can serialize at a depth that\n"
        b"        // the strict journal reader rejects. Check compatibility before staging.\n"
        b"        drop(behavior_core::canonical::strict_value(value).map_err(error)?);\n"
    )
    assert source.count(anchor) == 1
    assert guard not in source
    return source.replace(anchor, guard + anchor, 1)
