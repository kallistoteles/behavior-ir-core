# Stop the unchanged canonical script before the forbidden broad artifact scan.
trap '[[ "$BASH_COMMAND" != *scripts/check-boundary.sh* ]] || { echo CORE037_BOUNDARY_PROTECTED_ARTIFACT_STOP >&2; exit 125; }' DEBUG
