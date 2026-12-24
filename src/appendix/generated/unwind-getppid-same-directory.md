| Kernel, built in the second directory | Runs | Median | Lowest | Highest | Reference kernel in the same rounds (median) |
|---|--:|--:|--:|--:|--:|
| Aborts on panic, 8-page kernel stack | 6 | 68.60 ns | 68.3 ns | 69.3 ns | 67.75 ns |
| Aborts on panic, 16-page kernel stack | 6 | 68.10 ns | 67.7 ns | 68.4 ns | 67.40 ns |
| Built with unwinding, 16-page kernel stack | 6 | 72.55 ns | 72.3 ns | 72.7 ns | 67.45 ns |
