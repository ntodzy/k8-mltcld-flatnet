# Custom Linux guest VXLAN over TAP/Linux bridge — BPF guest profile

Cilium uses native routing around the per-VM `cs740vx` Linux VXLAN device (UDP 4789, VNI 740). Encapsulation remains in each VM; no hypervisor VXLAN is installed. VMs attach by TAP to `cs740br`, whose other port is the physical experiment NIC. Guest, bridge and physical MTU are 1500; Pod/inner MTU is 1450. This matches the corresponding macvtap transport MTU and changes the attachment. Management connectivity and the base deployment JSON are preserved through generated configs.

This profile requires a fresh reset, supported BPF guest forwarding, kube-proxy replacement and BPF masquerading prerequisites. A standalone setup does not apply the full performance package; the placement coordinator adds two queues, managed vhost affinity and scoped 10 µs host idle policy.

Implemented locally; no live measurements yet. The historical `bridge-1450` control has guest MTU 1450 and is a separate condition.

```bash
# Local preview, no SSH or mutation:
python3 experiments/controls/setup.py vm-vxlan-bridge-bpf-1450 --reset --dry-run

# LIVE reset/setup and individual Pod measurements:
python3 experiments/controls/setup.py vm-vxlan-bridge-bpf-1450 --reset
python3 experiments/controls/run.py vm-vxlan-bridge-bpf-1450 --client worker-1 --server worker-2 \
  --pod-only --diagnostics --samples 5 --duration 30

# Or collect baseline/full-package pairs, both host locations, with the coordinator:
python3 experiments/cli.py plan placement --architectures guest-vxlan-bridge
python3 experiments/cli.py run placement --architectures guest-vxlan-bridge --smoke --background
# After smoke and restoration pass:
python3 experiments/cli.py run placement --architectures guest-vxlan-bridge --traces --background

# Restore the usual custom host baseline when finished with individual runs:
python3 experiments/controls/setup.py host-vxlan-1450 --reset
```

The [placement guide](vxlan-head-to-head.md) covers path captures, same-host off-link proof, CPU scope, retry/source guards and restoration. New final runs remain separate from archived evidence.
