# Direct VM-to-VM bridge controls

This supplementary study runs netperf against guest experiment IPs, with no Pod
or Cilium forwarding in the measured path. It requires the existing bare guests
left after the paused study; it rejects active kubelets or attached network BPF
programs. It does not reset or reinstall Kubernetes.

```bash
python3 experiments/studies/vm_baseline.py \
  --output results/final/exploratory/vm-bridge-controls-YYYYMMDDTHHMMSSZ \
  --repetitions 3 --duration 30
```

Four cases combine native/bridge and host-VXLAN/bridge with baseline and tuned
host profiles. Both use guest MTU 1450 and physical MTU 1500. Baseline uses one
VirtIO queue, original vhost affinity and default physical-host idle policy.
Tuned uses two queues, pinned vhost workers and a 10 µs CPU-latency QoS request.
Cilium forwarding, service replacement and masquerading are absent from these
direct guest-IP measurements and are not part of this tuned profile.

Cross-host endpoints are worker-1 → worker-2; same-host endpoints are worker-3 →
worker-2. Placement, live bridge membership, queues, affinity, MTUs and absence
of network BPF programs are audited. Separate full-size ICMP captures validate
the physical path, including absence of the same-host probe on physical NICs.
These checks are outside the primary benchmark windows.

Each case has three unchanged-state repetitions per placement of TCP_RR (one
byte each way), one TCP_STREAM and four concurrent TCP_STREAM invocations.
The four-stream figure sums the four rates; raw outputs and per-stream timing
are retained. These netperf measurements are supplementary controls, separate
from the Cilium CLI Pod results. Four-stream netperf uses independent TCP
connections and does not imply equal per-stream bandwidth.

The order groups queue counts: native baseline, host VXLAN baseline, host VXLAN
tuned, native tuned. This is one exploratory testbed sequence, not independent
rebuild replication or a randomized factorial experiment. Three 30-second
repetitions give 72 benchmarks and 36 minutes of benchmark time, plus setup,
audits and restoration. The runner shares the collection lock and the matching
distributed workspace lock. Repetitions do not rebuild VMs. Queue-count changes
can gracefully restart guests; affinity is restored before those changes.

`status.json` records the active phase and every completed invocation.
`summary.json` averages repetitions and reports sample SD; P99 is the mean of
invocation P99s. A partial summary retains counts so incomplete cells can be
identified. No instrumented function traces are collected. Servers and idle
requests have leases; normal cleanup restores the pre-existing bare-VM host
VXLAN fabric, one queue and original affinity. It leaves Kubernetes stopped.

```bash
python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print(s["status"], s.get("phase"), len(s["results"]), "/", s["total"], s.get("error", ""))' \
  results/final/exploratory/vm-bridge-controls-YYYYMMDDTHHMMSSZ/status.json
```
