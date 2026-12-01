---
task: H2-ros2-landscape
agent: "08"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2-ros2-landscape: ROS 2 release landscape and RT-E001 fixture

## Summary

- Documented how ROS 2 software is built (colcon install space) and shipped: bloom → ros2-gbp release repo → rosdistro PR → buildfarm → apt; Docker Official Image `ros`; micro-ROS firmware; generic OTA (RAUC as the example). Also documented which integrity and authenticity checks exist on each path.
- The main finding: the existing checks are **archive-level** (apt signs `Release`, not packages), **being retired** (Docker Content Trust), **image-level** (RAUC) or **communication-level** (SROS2/DDS Security, which is off by default and permissive unless `Enforce` is set). None gives a cross-organization, per-publisher statement over a colcon install space, its config/launch files and the accompanying MCU firmware. That gap is a hypothesis for RobotTrust, not an observed market fact.
- docs.ros.org blocked automated fetch (bot challenge), so I cited the official docs **source** repo at pinned commit `808589b`. Debian wiki was also blocked; I used the apt-secure man page instead.
- Specified and implemented a deterministic simulated ROS 2 release fixture (25 files, 1.64 MB: 3 packages, launch files, params YAML, blobs standing in for a node, .so, model weights and MCU firmware).

## Files

- `research/robotics/ros2-release-landscape.md`: landscape, mechanism/gap table, SROS2 limits, 21 labelled claims
- `experiments/fixtures/README.md`: fixture specification, differences from a real release
- `experiments/fixtures/generate_fixture.py`: stdlib-only generator
- `runs/day001-live/outputs/H2-fixture-determinism.txt`: raw determinism evidence

## Determinism check result (observed)

Run on 2026-12-01, Python 3.13.18, Linux, two runs into `/tmp/fxA` and `/tmp/fxB`:
- per-file SHA-256 (`sha256sum` over 25 files): **identical**
- fixture digest: `c8a352518653152c8095aa730a574f901e131a04ed4c3f17117828c831d84c80` in both runs, and again in a third run into the default temp dir
- `tar --sort=name --owner=0 --group=0 --numeric-owner` digest: identical (`5d52733e…3642c`)
- rerun into a non-empty dir: refused, exit 1 (as designed)

Not tested: other Python versions or OSes (cross-platform determinism is a *prediction*).

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| colcon isolated install is the default. Executables go to `lib/<pkg>`, data to `share/<pkg>` | established | ros2_documentation@808589b: Colcon-Tutorial.rst, C++ tutorials |
| ROS packages reach apt via bloom → release repo → rosdistro PR → buildfarm sync | established | Releasing-a-Package.rst, First-Time-Release.rst, Release-Team-Repository.rst |
| apt verifies a signed Release file, not per-package signatures | established | https://manpages.debian.org/bookworm/apt/apt-secure.8.en.html |
| ROS apt key is distributed via ros2-apt-source, bootstrapped via curl of GitHub latest + `dpkg -i` | established / observed | https://discourse.openrobotics.org/t/ros-signing-key-migration-guide/43937, Ubuntu-Install-Debs.rst |
| Docker Content Trust is being retired, and the DOI replacement is unnamed | established | https://www.docker.com/blog/retiring-docker-content-trust/ |
| micro-ROS build docs mention no signing or secure boot | observed | https://micro.ros.org/docs/concepts/build_system |
| SROS2 is off by default and permissive unless `ROS_SECURITY_STRATEGY=Enforce` | established | About-Security.rst |
| SROS2 secures communication, not artifact integrity or runtime state | hypothesis | reasoning, see landscape §4 |
| Buildfarm internals, `ros` image signing status, prevalence of install-space shipping | UNVERIFIED | sources not retrieved |
| Fixture generation is deterministic on this machine | observed | H2-fixture-determinism.txt |

All signing mechanisms named are established third-party work, not KAV contributions. A verified fixture manifest would not imply safe robot behaviour or runtime attestation.

## Open questions for the founder

1. Is citing the docs source repo at a pinned commit (instead of the bot-blocked docs.ros.org) acceptable, or should a human re-check the rendered pages?
2. May I run read-only inspection of public `ros:*` image signatures and provenance, or is that outside AGENTS.md §4?
3. Does your prior RobotTrust work on your machine assume a release layout the fixture should match?
4. Should RobotTrust v0.1 reject or record symlinks (relevant to `colcon --symlink-install`)?
5. Can you reach practitioners to confirm how robots are actually updated (debs, install-space tarballs, container images)?
