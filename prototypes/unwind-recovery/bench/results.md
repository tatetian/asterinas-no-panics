| Kernel | Runs | Median | Lowest | Highest |
|---|--:|--:|--:|--:|
| Today's release build (aborts on panic, 8-page kernel stack) | 12 | 67.40 ns | 67.2 ns | 67.9 ns |
| Same, with a 16-page kernel stack | 12 | 68.10 ns | 67.8 ns | 68.7 ns |
| Built with unwinding, 16-page kernel stack | 12 | 73.25 ns | 72.9 ns | 74.0 ns |
