## V7 Studio | Iteration 26 | 15 December 2026

Qt reported Direct3D11. [Raw Studio samples](test-runs/v7-studio/samples.json) retain CPU, system CPU, process RSS, 20 ms heartbeat intervals and afterRendering timestamps. Process CPU is divided by logical processor count. Six seconds per mode, three minimized. This run preceded final layout and meter adjustments.

| Mode | CPU median / p95 % | Peak RSS MiB | Frames | Render interval median / p95 / p99 ms |
|---|---|---|---|---|
| Idle | 0.76 / 1.88 | 478 | 0 | inactive |
| Balanced | 0.76 / 1.27 | 474 | 352 | 17.00 / 17.96 / 18.22 |
| Cinematic | 0.78 / 2.14 | 504 | 346 | 17.00 / 18.05 / 18.20 |
| Eco | 0 / 0.68 | 499 | 1 | single update |
| Minimized | 0 / 0.97 | 495 | 0 | inactive |

The first QML timer prototype captured at most two frames per mode. A precise GUI timer with delta time recovered animation in [prototype two](test-runs/v7-prototype2/samples.json). The initial idle test included hover and a 932 ms interval. Hover was removed. The integrated Cinematic transition still saw a 179 ms heartbeat gap. Do not interpret rendering callbacks as actual monitor presentation. [PresentMon](https://github.com/GameTechDev/PresentMon) was unavailable.

[Windows Get-Counter samples](test-runs/v7-studio/gpu.json) captured three snapshots of the benchmark Python process. Peak observed 3D utilization was 3.90%, shared memory 56.3 MiB and dedicated usage zero in these samples. No reliable per-mode compute attribution. NVIDIA global used memory reached 521 MiB in the Studio samples. The Qt adapter identity was not established. Neither this global number nor the brief process trace proves a VRAM budget.
