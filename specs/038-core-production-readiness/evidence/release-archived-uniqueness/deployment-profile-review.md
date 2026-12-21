# Verify the deployment campaign and host profile

Keep `verify_deployment_run.py` and the corrected kit's `verify_host_run.py`
together. The original host verifier still checks the frozen endpoint,
all eight observations and the complete latency and recovery outputs.

Before running the campaign, capture the intended environment using an
existing directory on the designated ext4 test volume. Keep the profile
under the reviewer's control outside the kit and the two result directories.
Use the same label and CPU selections for the actual campaign.

```sh
python3 -B verify_deployment_run.py capture /path/on/test/ext4 \
    --host-label your-host-and-storage --worker-cpu 4 --controller-cpus 6 7 \
    > expected-deployment.json
```

Run the [deployment command](../../release-candidate.md#run-the-frozen-campaign-on-the-deployment-host)
from the research checkout to preserve the resident, lifecycle and
review results together. To repeat the review independently, use the
produced kit and the external expected profile.

```sh
python3 -B verify_deployment_run.py review /path/to/kit /path/to/resident /path/to/lifecycle \
    --expected-deployment expected-deployment.json
```

The report binds the expected profile and the original run receipts. The
review returns 0 when both the profile and all five latency criteria pass,
2 when a valid campaign has a latency miss, and 1 when the profile or
evidence is incomplete or differs.

The profile covers the operator label, selected mount and options, kernel,
CPU model and placement. Keep the separate device interruption record that
identifies the storage and its cache and persistence configuration.

The guest control matched all 3,721 original products, 682 complete
observations and 22 process restarts. The independently captured profile
matched the archived guest's mount, kernel and CPU information. A
different expected mount source was rejected against the same complete
outputs. The run remained at four of five passing latency trials.

[Deployment reviewer](verify_deployment_run.py) · [Frozen result verifier](verify_host_run.py) ·
[Guest profile](guest-deployment-profile.json) · [Guest check script](check_deployment_profile.py) ·
[Guest check results](deployment-profile-guest-review.json)
