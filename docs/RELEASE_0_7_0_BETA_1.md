# 0.7.0-beta.1: CUDA mining

This Windows 11 x64 beta adds CUDA mining and first-start calibration. The
previous 0.6.0-beta.2 release remains available for users who need its exact
OpenCL build.

## Mining hardware

Mine → Settings offers Automatic (CUDA preferred), CUDA, and OpenCL. Automatic
chooses CUDA when a supported NVIDIA GPU and driver are detected; otherwise it
uses OpenCL when a compatible GPU driver provides it. A selected unavailable
backend reports an error. Mining still uses the managed local node and a CPU
and GPU together. The CPU and GPU usage limits remain in effect.

The application includes the NVIDIA CUDA compiler libraries it uses. It does
not include a display driver or firmware. A compatible NVIDIA GeForce Game
Ready or Studio Driver must already be installed for CUDA mining. On systems
without that driver, install a compatible driver from NVIDIA, then restart the
application. A separate CUDA Toolkit installation is not needed. Systems
without any supported CUDA or OpenCL GPU cannot mine with this beta.

First CUDA start measures the selected CPU and GPU, which can take a few
minutes. Later starts reuse the saved profile while the hardware, driver,
compiler, thread count, and GPU limit match. The mining console shows progress.

On one Windows 11 PC with a Ryzen 7 5800X and RTX 4060, this beta's CUDA
miner averaged 320.2 MH/s in three 45-second offline runs versus 301.9 MH/s
for the 0.6.0-beta.2 OpenCL miner at the same 60% CPU and GPU limits. A
separate local synthetic-work test measured 340.4 versus 305.7 MH/s after
calibration. These are hash-rate measurements on one machine, not real shares,
blocks, or payout estimates. This beta's OpenCL path averaged 298.8 MH/s,
about 1% below the old miner in this test.

## Upgrade from 0.6.0-beta.2

Back up your profile in the existing app and exit Wartnode completely before
running the new installer. The data contract remains 5; profile and backup
formats remain 2. No wallet migration or chain resync is planned for this
upgrade. The installer refuses a downgrade to an older version. Retain the
pre-upgrade backup separately and follow the existing recovery guidance if
reverting after a problem.

## Scope and verification

This is a Windows 11 x64 prerelease for build 22000 and later. Automatic update
discovery remains disabled. Release files use the existing project
signatures; the installer remains Authenticode unsigned under the current beta
policy. Verify the release manifest and exact files using the published
verification instructions before installing. Broader GPU/driver coverage and
the 72-hour soak remain deferred under the beta qualification policy.
