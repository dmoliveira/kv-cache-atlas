# 🧪 Reproducing the single-layer checks

These scripts use Apple Silicon and the MLX environment packaged with oMLX 0.8.9. The reference versions were MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f and MLX-VLM 0.8.1. A different application build can change module locations, buffer layouts and supported attention masks.

Run the scripts from the repository root on a compatible Mac.

~~~bash
bash checks/smoke.sh
bash checks/layers.sh
~~~

- The first script appends 512 positions in four steps to five cache types, for each of three head geometries. It checks the shape and finiteness of a single attention result and records buffer sizes.
- The second runs a 255-position causal prefill and one decode step through five randomly initialized attention modules. The configuration file records the public source repository and exact revision of each layout.
- Results go to the ignored files `checks/smoke.json` and `checks/layers.json`. The published [cache results](../docs/data/cache-checks.csv) and [layer results](../docs/data/layer-checks.csv) stay unchanged.
- The tests require no pretrained weights. They cannot validate full-model accuracy, speed, energy use or peak memory.

[Inspect the results in the atlas](https://dmoliveira.github.io/kv-cache-atlas/#checks)
