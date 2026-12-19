# Direct RGB destination experiment

CPU-only diagnostic based on [shared frame transport](../frame-transfer). Apply probe.diff on top of transfer.patch with git apply --unidiff-zero. Use the same isolated container layout, with the resulting opencv.py and these scripts under direct/. The probe deliberately fails if the bulk write fallback runs. Do not deploy it as-is.

The child reserves a memfd and constructs a NumPy view over its writable mapping. For ordinary reads, cvtColor writes RGB directly to a frame slice. The probe asserts that OpenCV returns the destination address. The BGR retrieval and internal decoder buffers remain. This is not end-to-end zero-copy.

With the size threshold lowered to one byte for coverage, 46/46 videos matched stock RGB hashes and frame charges. A controlled abort in an isolated worker after a partial write was converted to an error in the caller. No parent frame descriptors or mappings remained after that abort. The next request decoded draw.mp4 (323,481,600 RGB bytes) in the same parent with the original threshold. Three subsequent budget rejections and retries passed. No full HTTP, simultaneous worker failure, memory exhaustion, recovery mode or throughput claims.
