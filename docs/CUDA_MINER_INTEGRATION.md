# CUDA miner integration

The 0.7.0-beta.1 miner is built from the BRminer fork pinned in
`scripts/ci/sources.lock.json`. Wartnode keeps local solo mining, CPU proof
verification, process CPU quotas, GPU pacing, and the existing OpenCL backend.
The CUDA path and first-start calibration are built from the retained source.

**Mine → Settings** offers Automatic, CUDA, and OpenCL. Automatic selects CUDA
when the installed NVIDIA driver and bundled compiler detect a supported GPU;
otherwise it uses a detected OpenCL GPU. Selecting an unavailable backend shows
an error. The first CUDA start calibrates the selected GPU and can take a few
minutes. Later starts reuse the profile while the hardware, driver, compiler,
thread count, and GPU limit match. The mining console shows progress.

The Windows package includes the hash-pinned NVIDIA NVRTC 13.4.92 compiler DLL
and its matching builtins DLL from CUDA Toolkit 13.4.3. It does not include a
display driver or firmware. A compatible NVIDIA Game Ready or Studio Driver
must be installed for CUDA mining; the CUDA Toolkit itself is unnecessary.
OpenCL uses the installed graphics driver's runtime. See
[build instructions](BUILD.md) and [source and component notices](SOURCE_ACCESS.md).

Hosted Windows CI builds and packages both backends and runs CPU regressions.
Physical CUDA and OpenCL checks and clean Windows 11 upgrade testing are separate
release qualifications. The offline benchmark and synthetic job measurements in
the [beta notes](RELEASE_0_7_0_BETA_1.md) do not submit blocks.
