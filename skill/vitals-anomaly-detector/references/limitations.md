# Model and Output Limitations

- The IsolationForest is trained unsupervised on the supplied sample data only when at least 30 complete records are available.
- Its default contamination is 5%; this is a screening parameter, not a measured clinical prevalence.
- Missing, invalid and out-of-range readings are reported as `unscored` and never treated as normal.
- Rule alerts are deterministic; ML `watch` alerts indicate an unusual combination but do not provide a diagnosis.
- The examples are synthetic. No clinical validation or external performance claim is made.
- CSV, JSON and Excel input formats are supported; JSON must contain an array of objects or a tabular JSON structure.
