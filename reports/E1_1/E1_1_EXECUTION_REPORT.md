# E1.1 Confirmatory Re-Evaluation Report

## Track A (Split-Aware Online/Prequential Evaluation)
| Model | Val PR-AUC | Locked Threshold | Test PR-AUC | Test ROC-AUC | Test F1 | Precision | Recall |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `B1_StrictPI` | 0.5582 | 0.2867 | 0.5329 | 0.8167 | 0.4996 | 0.5393 | 0.4654 |
| `B2_Context_StrictPI` | 0.1987 | 0.1868 | 0.1882 | 0.6075 | 0.2826 | 0.1844 | 0.6044 |
| `B3_History` | 0.4853 | 0.2051 | 0.4768 | 0.7935 | 0.5080 | 0.6206 | 0.4300 |

## Track B (5-Fold Repository-Disjoint, n=198,615, 18,465 repos; SHA-Filtered Refit n=173,936)
| Model | 5-Fold Macro AP | Pooled OOF AP | SHA-Filtered Refit AP | Per-Project Macro AP (n=7,635) | Pooled ROC-AUC |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `B1_StrictPI` | 0.5695 | 0.5696 | 0.5572 | 0.5457 | 0.8199 |
| `B2_Context_StrictPI` | 0.2373 | 0.2348 | 0.2263 | 0.4928 | 0.6111 |
| `B3_History` | 0.4811 | 0.5126 | 0.5104 | 0.4700 | 0.7901 |

## Paired Repository-Level Cluster Bootstrap (5,000 Resamples, Pooled OOF)
| Contrast | Point Estimate | Boot Mean | 95% Percentile CI |
| :--- | ---: | ---: | :--- |
| `B1_StrictPI - B3_History` | +0.0570 | +0.0570 | `[0.0498, 0.0644]` |
| `B1_StrictPI - B2_Context_StrictPI` | +0.3348 | +0.3341 | `[0.3201, 0.3483]` |
