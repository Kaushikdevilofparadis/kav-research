---
task: H2-ros2-landscape
agent: "08"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# RT-E001 fixture: deterministic simulated ROS 2 release

**This is a simulated artifact.** It imitates the *shape* of a ROS 2 colcon install space plus one microcontroller firmware image. It contains no working software and was not derived from any real robot or vendor. It exists to give RT-E001 a realistic, byte-for-byte reproducible input.

Generator: `experiments/fixtures/generate_fixture.py` (Python 3.9+, standard library only).

```
python3 experiments/fixtures/generate_fixture.py [TARGET_DIR] [--seed SEED]
```

- `TARGET_DIR` must not exist or must be empty. The script refuses to write into a non-empty directory (exit 1). Default: a new `tempfile.mkdtemp()` directory.
- Output: one line per file (`mode size sha256 path`), then `files`, `total_bytes` and a `fixture_digest`. The fixture digest is the SHA-256 over the sorted lines `path\0size\0mode\0sha256\n`. It is a convenience fingerprint, **not** the RobotTrust manifest format.
- The fixture contains **no manifest, signature or key**. Creating those is RobotTrust's job.

## Layout (fixture v1, default seed `kav-rt-e001-fixture-v1`)

Isolated colcon layout (one prefix per package), matching the documented colcon default and the `lib/<pkg>` / `share/<pkg>` install destinations. See `research/robotics/ros2-release-landscape.md` §1.

| Path | Type | Size (bytes) | Mode | Content |
|---|---|---|---|---|
| `install/.colcon_install_layout` | text | 9 | 0644 | `isolated` |
| `install/setup.bash`, `install/local_setup.bash` | shell text | 210 / 64 | 0644 | stand-ins for colcon setup scripts |
| `install/kav_demo_base/lib/kav_demo_base/base_controller_node` | binary blob ("C++ node") | 262 144 | 0755 | marker line + pseudo-random bytes |
| `install/kav_demo_base/lib/libkav_demo_base.so` | binary blob ("shared lib") | 131 072 | 0755 | marker line + pseudo-random bytes |
| `install/kav_demo_base/share/kav_demo_base/package.xml` | XML, package format 3, `ament_cmake` | 554 | 0644 | valid-looking manifest |
| `.../share/kav_demo_base/launch/base.launch.py` | Python launch file | 515 | 0644 | `launch_ros` `Node(...)` description |
| `.../share/kav_demo_base/config/base_params.yaml` | ROS params YAML | 270 | 0644 | velocity limits, e-stop topic (safety-relevant) |
| `install/kav_demo_perception/lib/kav_demo_perception/detector_node` | Python entry-point script | 187 | 0755 | console_scripts stand-in |
| `.../lib/python3.12/site-packages/kav_demo_perception/{__init__,detector}.py` | Python | 0 / 132 | 0644 | stub module |
| `.../share/kav_demo_perception/{package.xml, launch/perception.launch.py, config/detector_params.yaml}` | XML / launch / YAML | 560 / 524 / 165 | 0644 | `ament_python` package, confidence threshold |
| `.../share/kav_demo_perception/models/detector_weights.bin` | binary blob ("model weights") | 1 048 576 | 0644 | marker line + pseudo-random bytes |
| `install/kav_demo_bringup/share/kav_demo_bringup/{package.xml, launch/robot.launch.py, config/robot_params.yaml}` | XML / launch / YAML | 609 / 746 / 174 | 0644 | system launch with site parameter override |
| `install/<pkg>/share/ament_index/resource_index/packages/<pkg>` (×3) | empty marker | 0 | 0644 | ament index registration (also exercises zero-length hashing) |
| `install/<pkg>/share/colcon-core/packages/<pkg>` (×3) | text | 17–44 | 0644 | colon-separated run dependencies |
| `firmware/motor_controller_fw-0.1.0.bin` | binary blob ("MCU firmware", micro-ROS style) | 196 608 | 0644 | marker line + pseudo-random bytes |

Totals: **25 files, 1 643 200 bytes**. Expected `fixture_digest` with the default seed: `c8a352518653152c8095aa730a574f901e131a04ed4c3f17117828c831d84c80`.

## Determinism

- Blob bytes are produced by SHA-256 in counter mode over `seed \0 label \0 counter(8-byte big-endian)`. This avoids `random.randbytes`, whose output is not a documented cross-version contract.
- Text files are fixed strings, UTF-8, `\n` line endings. Paths are generated in sorted order.
- File modes are set explicitly (0644 / 0755). File and directory mtimes are set to a fixed epoch (1764547200), so a `tar --sort=name --owner=0 --group=0 --numeric-owner` of the tree is also stable.
- Not controlled: directory permission bits (follow the caller's umask), the owner/group of the files, and filesystem-specific metadata. Digests of file *contents* do not depend on these.
- Observed (2026-12-01, Python 3.13, Linux): two runs into different directories produced identical per-file SHA-256s, identical fixture digest and identical sorted-tar digest. A third run into the default temp dir produced the same fixture digest. Evidence: `runs/day001-live/outputs/H2-fixture-determinism.txt`.

## Suggested use in RT-E001 tests (for Agent 06 / harness owner)

Safety-relevant targets for tampering tests:
- binary modification: flip one byte in `base_controller_node`
- config tampering: change `max_linear_velocity` in `robot_params.yaml`
- firmware swap: replace the `.bin` with one generated under another seed
- added file: drop an extra executable into `lib/kav_demo_base/`
- zero-length files: confirm the ament markers are handled
- replay (test 10): generate a "v0.0.9" release by changing `RELEASE_VERSION` and the seed

## How this differs from a real ROS 2 release

1. **Binaries are not binaries.** The "node", ".so", "weights" and "firmware" files are a plain-text `KAV-SIMULATED-... NOT-EXECUTABLE` marker followed by pseudo-random bytes. There are no ELF headers, symbols or RPATHs, no model format, and no MCU vector table or image header (e.g. MCUboot). Anything that parses these formats will reject them.
2. **colcon metadata is simplified.** A real install space has many more generated files (per-package `local_setup.*`, `hook/` and `environment/` dsv files, `_local_setup_util_*.py`, CMake config files, Python `.egg-info` or `dist-info`). `setup.bash` here is a stub. The existence of `.colcon_install_layout` and `colcon-core/packages` in real installs is UNVERIFIED (see the landscape doc, claim 3).
3. **No dependency closure.** Real deployments also depend on the underlay (`/opt/ros/<distro>` debs or a base container image) and on system libraries. The fixture covers only the overlay.
4. **Size and shape.** Real install spaces are typically much larger and have many more files (assumption, not measured). 25 files / 1.6 MB keeps tests fast. Performance results from this fixture do not transfer to real releases.
5. **No symlinks.** A `--symlink-install` tree would contain symlinks into `src/`. The fixture has none, which is a deliberate gap for a later edge-case test.
6. **No packaging wrapper.** It is a directory tree, not a `.deb`, a container image or an OTA bundle.
7. **Placeholder identity.** The maintainer email uses `example.invalid`. No real person or organization is implied.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| Layout follows colcon's isolated install and the `lib/<pkg>` / `share/<pkg>` conventions | established (for the conventions) | `research/robotics/ros2-release-landscape.md` §1, D1, D8 |
| `.colcon_install_layout` and `colcon-core/packages` files match real colcon output | UNVERIFIED | working knowledge |
| The generator is deterministic across two runs on this machine | observed | `runs/day001-live/outputs/H2-fixture-determinism.txt` |
| The generator is deterministic across Python versions and OSes | prediction | SHA-256-only design. Not yet tested on another platform |
| Real install spaces are much larger | assumption | not measured |

## Open questions for the founder

1. Should the fixture be committed as generated bytes, or regenerated at test time only? Regeneration is cheap, and the expected `fixture_digest` above catches drift.
2. Should a second variant with symlinks (simulating `--symlink-install`) be added now or after v0.1?
