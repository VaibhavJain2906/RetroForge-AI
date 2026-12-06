# Table 10: Consolidated Experimental Limitations

| Limitation Category | Description |
| --- | --- |
| Small Dataset | 4 environments and 3 sample props prevent population-level generalization. |
| Missing Model Revisions | model_commit_hash was unavailable (null) across Hugging Face Colab runs. |
| Safety-Filter Selection Bias | 19/36 (08B) and 9/16 (08B-pilot) outputs filtered; concentrated on stone_crypt & retro_ruins. |
| No Metric Depth / 3D Ground Truth | Depth Anything V2 predicts relative depth; TripoSR unseen side/rear surfaces lack 3D ground truth. |
| Topology & Watertightness Loss | QEM simplification breaks watertightness on several LODs and merges small components. |
| No Human Evaluation | No user study or human artistic preference scores were collected. |
