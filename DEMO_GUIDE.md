# Five-minute demonstration

1. Start one controller as described in README. Open the local dashboard and choose New analysis.
2. Select Weak security tests, leave template generation enabled and start. Follow the events. The original suite checks that document 11 is present. It can still pass if document 22 appears too.
3. Inspect the diff and both Pytest outputs. A surviving change scores 0%. Open validation to compare PASS with BOUNDARY. Download Test.py and both reports. The original suite stays unchanged.
4. Select Strong security tests. Both tenant directions include negative checks. A detected change scores 100% for this single case.
5. Explain the difference using [actual evidence](screens/evidence.png). If a run is inconclusive, inspect the baseline output, check Docker Desktop and rebuild the runner image. Do not count failed infrastructure as coverage.
