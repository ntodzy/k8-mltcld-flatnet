# Native bridge with legacy guest forwarding, MTU 1450

Tunnel-free native control for the optimization isolation study. TAPs join `cs740br`, attached to the physical experiment LAN. Guest/bridge/Pod MTU is 1450 and physical MTU 1500, matching the host-VXLAN/bridge comparison. This is distinct from placement native-bridge-1450, whose guest MTU is 1500.

Both prerequisite-matched profiles use kube-proxy replacement and BPF masquerading; legacy selects legacy host forwarding. The original reference is `bridge-1450`. Setup alone does not apply queues, affinity or idle constraints: the isolation runner selects them independently. No host/guest tunnel is installed. Generated configs preserve base settings, SSH keys and management networking.

```bash
# Offline setup preview:
python3 experiments/controls/setup.py bridge-routing-legacy-1450 --reset --dry-run
# LIVE reset/setup and individual measurement:
python3 experiments/controls/setup.py bridge-routing-legacy-1450 --reset
python3 experiments/controls/run.py bridge-routing-legacy-1450 --client worker-1 --server worker-2 \
  --pod-only --diagnostics --samples 5 --duration 30
# Preferred complete native/VXLAN isolation plan, offline:
python3 experiments/cli.py plan isolation
# Restore the host reference after individual runs:
python3 experiments/controls/setup.py host-vxlan-1450 --reset
```

See [isolation methodology and run commands](attribution-study.md). Native path captures require unencapsulated Pod TCP; diagnostic traces reject VXLAN callbacks. Implementation is locally tested; no live measurements have been collected.
