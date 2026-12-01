| Feature                                                  | Scope       | Notes                                  |
|:---------------------------------------------------------|:------------|:---------------------------------------|
| networking.k8s.io/v1 NetworkPolicy                       | SUPPORTED   | Ingress & Egress, additive union       |
| Selectors (matchLabels, In, NotIn, Exists, DoesNotExist) | SUPPORTED   | Pod & Namespace selectors              |
| L4 TCP Numeric & Wildcard Ports                          | SUPPORTED   | East-west pod-to-pod                   |
| ipBlock / named ports / endPort / UDP / SCTP             | UNSUPPORTED | Explicitly rejected by FeatureDetector |