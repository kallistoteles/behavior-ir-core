# Protect the explicitly excluded historical binary artifacts before canonical boundary scanning.
trap 'case "$BASH_COMMAND" in 'gate "boundary" '*) printf "CORE037_BOUNDARY_PROTECTED_ARTIFACT_STOP\n" >&2; exit 125;; esac' DEBUG
