#!/usr/bin/env python3
"""Generate the deterministic simulated ROS 2 release fixture for RT-E001.

Specification: experiments/fixtures/README.md

Usage:
    python3 generate_fixture.py [TARGET_DIR] [--seed SEED]

TARGET_DIR must not exist or must be empty. Default: a new temporary directory.
Prints one line per file (mode, size, sha256, relative path) and a fixture
digest over the sorted listing. Standard library only.

This is a SIMULATED artifact. Binary blobs are pseudo-random bytes behind a
plain-text marker; they are not ELF executables, shared libraries, model
weights or microcontroller firmware, and nothing here can be run on a robot.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
from pathlib import Path

FIXTURE_VERSION = "1"
DEFAULT_SEED = "kav-rt-e001-fixture-v1"
FIXED_MTIME = 1764547200  # 2025-12-01T00:00:00Z; any constant works
RELEASE_VERSION = "0.1.0"


def pseudo_random_bytes(seed: str, label: str, size: int) -> bytes:
    """SHA-256 in counter mode. Stable across Python versions and platforms
    (unlike random.randbytes, whose output is not a documented contract)."""
    out = bytearray()
    counter = 0
    prefix = f"{seed}\x00{label}\x00".encode()
    while len(out) < size:
        out += hashlib.sha256(prefix + counter.to_bytes(8, "big")).digest()
        counter += 1
    return bytes(out[:size])


def blob(seed: str, label: str, size: int, kind: str) -> bytes:
    marker = (
        f"KAV-SIMULATED-{kind} NOT-EXECUTABLE fixture=v{FIXTURE_VERSION} "
        f"label={label}\n"
    ).encode()
    return marker + pseudo_random_bytes(seed, label, size - len(marker))


def package_xml(name: str, description: str, build_type: str, deps: list[str]) -> str:
    dep_lines = "".join(f"  <exec_depend>{d}</exec_depend>\n" for d in deps)
    return (
        '<?xml version="1.0"?>\n'
        '<?xml-model href="http://download.ros.org/schema/package_format3.xsd" '
        'schematypens="http://www.w3.org/2001/XMLSchema"?>\n'
        '<package format="3">\n'
        f"  <name>{name}</name>\n"
        f"  <version>{RELEASE_VERSION}</version>\n"
        f"  <description>{description} (KAV simulated fixture)</description>\n"
        '  <maintainer email="fixture@example.invalid">KAV Research fixture</maintainer>\n'
        "  <license>Apache-2.0</license>\n"
        f"{dep_lines}"
        "  <export>\n"
        f"    <build_type>{build_type}</build_type>\n"
        "  </export>\n"
        "</package>\n"
    )


def launch_py(nodes: list[tuple[str, str, str]]) -> str:
    body = "".join(
        "        Node(\n"
        f"            package='{pkg}',\n"
        f"            executable='{exe}',\n"
        f"            parameters=[{params}],\n"
        "        ),\n"
        for pkg, exe, params in nodes
    )
    return (
        "# KAV simulated fixture launch file (never executed by RT-E001)\n"
        "import os\n\n"
        "from ament_index_python.packages import get_package_share_directory\n"
        "from launch import LaunchDescription\n"
        "from launch_ros.actions import Node\n\n\n"
        "def generate_launch_description():\n"
        "    return LaunchDescription([\n"
        f"{body}"
        "    ])\n"
    )


def build_files(seed: str) -> list[tuple[str, bytes, int]]:
    """Return (relative_path, content, mode) for every fixture file."""
    files: list[tuple[str, bytes, int]] = []

    def add(path: str, content: str | bytes, mode: int = 0o644) -> None:
        data = content.encode("utf-8") if isinstance(content, str) else content
        files.append((path, data, mode))

    # --- workspace-level colcon files (simplified) ---
    add("install/.colcon_install_layout", "isolated\n")
    add(
        "install/setup.bash",
        "# KAV simulated fixture: stand-in for colcon's generated setup.bash\n"
        "# A real file sources the underlay and every package's local_setup.\n"
        'export KAV_FIXTURE_PREFIX="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\n',
    )
    add(
        "install/local_setup.bash",
        "# KAV simulated fixture: stand-in for colcon's local_setup.bash\n",
    )

    # --- kav_demo_base: ament_cmake (C++) package ---
    p = "kav_demo_base"
    add(f"install/{p}/lib/{p}/base_controller_node",
        blob(seed, f"{p}/base_controller_node", 262_144, "ELF-STANDIN"), 0o755)
    add(f"install/{p}/lib/lib{p}.so",
        blob(seed, f"{p}/lib{p}.so", 131_072, "SHARED-LIB-STANDIN"), 0o755)
    add(f"install/{p}/share/{p}/package.xml",
        package_xml(p, "Base controller", "ament_cmake", ["rclcpp", "geometry_msgs"]))
    add(f"install/{p}/share/{p}/launch/base.launch.py",
        launch_py([(p, "base_controller_node",
                    "os.path.join(get_package_share_directory('kav_demo_base'), "
                    "'config', 'base_params.yaml')")]))
    add(f"install/{p}/share/{p}/config/base_params.yaml",
        "base_controller_node:\n"
        "  ros__parameters:\n"
        "    wheel_separation: 0.42\n"
        "    wheel_radius: 0.085\n"
        "    max_linear_velocity: 1.2      # m/s -- safety-relevant\n"
        "    max_angular_velocity: 2.0     # rad/s -- safety-relevant\n"
        "    emergency_stop_topic: /e_stop\n"
        "    publish_rate_hz: 50\n")
    add(f"install/{p}/share/ament_index/resource_index/packages/{p}", b"")  # empty marker
    add(f"install/{p}/share/colcon-core/packages/{p}", "geometry_msgs:rclcpp")

    # --- kav_demo_perception: ament_python package ---
    p = "kav_demo_perception"
    add(f"install/{p}/lib/{p}/detector_node",
        "#!/usr/bin/python3\n"
        "# KAV simulated fixture: console_scripts entry point stand-in\n"
        "import sys\n"
        f"from {p}.detector import main\n\n"
        "if __name__ == '__main__':\n"
        "    sys.exit(main())\n", 0o755)
    sp = f"install/{p}/lib/python3.12/site-packages/{p}"
    add(f"{sp}/__init__.py", "")
    add(f"{sp}/detector.py",
        "# KAV simulated fixture: detector node source (not functional)\n"
        "CONFIDENCE_THRESHOLD_DEFAULT = 0.6\n\n\n"
        "def main() -> int:\n"
        "    return 0\n")
    add(f"install/{p}/share/{p}/package.xml",
        package_xml(p, "Obstacle detector", "ament_python", ["rclpy", "sensor_msgs"]))
    add(f"install/{p}/share/{p}/launch/perception.launch.py",
        launch_py([(p, "detector_node",
                    "os.path.join(get_package_share_directory('kav_demo_perception'), "
                    "'config', 'detector_params.yaml')")]))
    add(f"install/{p}/share/{p}/config/detector_params.yaml",
        "detector_node:\n"
        "  ros__parameters:\n"
        "    confidence_threshold: 0.6     # safety-relevant\n"
        "    model_path: models/detector_weights.bin\n"
        "    input_topic: /camera/image_raw\n")
    add(f"install/{p}/share/{p}/models/detector_weights.bin",
        blob(seed, f"{p}/detector_weights.bin", 1_048_576, "MODEL-WEIGHTS-STANDIN"))
    add(f"install/{p}/share/ament_index/resource_index/packages/{p}", b"")
    add(f"install/{p}/share/colcon-core/packages/{p}", "rclpy:sensor_msgs")

    # --- kav_demo_bringup: launch/config-only package ---
    p = "kav_demo_bringup"
    add(f"install/{p}/share/{p}/package.xml",
        package_xml(p, "System bringup", "ament_cmake",
                    ["kav_demo_base", "kav_demo_perception", "launch_ros"]))
    add(f"install/{p}/share/{p}/launch/robot.launch.py",
        launch_py([
            ("kav_demo_base", "base_controller_node",
             "os.path.join(get_package_share_directory('kav_demo_bringup'), "
             "'config', 'robot_params.yaml')"),
            ("kav_demo_perception", "detector_node",
             "os.path.join(get_package_share_directory('kav_demo_bringup'), "
             "'config', 'robot_params.yaml')"),
        ]))
    add(f"install/{p}/share/{p}/config/robot_params.yaml",
        "base_controller_node:\n"
        "  ros__parameters:\n"
        "    max_linear_velocity: 0.8      # site override -- safety-relevant\n"
        "detector_node:\n"
        "  ros__parameters:\n"
        "    confidence_threshold: 0.7\n")
    add(f"install/{p}/share/ament_index/resource_index/packages/{p}", b"")
    add(f"install/{p}/share/colcon-core/packages/{p}",
        "kav_demo_base:kav_demo_perception:launch_ros")

    # --- microcontroller firmware (micro-ROS style), outside the install space ---
    add(f"firmware/motor_controller_fw-{RELEASE_VERSION}.bin",
        blob(seed, "firmware/motor_controller_fw", 196_608, "MCU-FIRMWARE-STANDIN"))

    files.sort(key=lambda f: f[0])
    return files


def write_fixture(target: Path, seed: str) -> list[tuple[str, int, int, str]]:
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise SystemExit(f"refusing to write into non-empty directory: {target}")
    listing = []
    for rel, data, mode in build_files(seed):
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        os.chmod(path, mode)
        os.utime(path, (FIXED_MTIME, FIXED_MTIME))
        listing.append((rel, len(data), mode, hashlib.sha256(data).hexdigest()))
    # fix directory mtimes too (deepest first), so tar/zip of the tree is stable
    for d in sorted((p for p in target.rglob("*") if p.is_dir()),
                    key=lambda p: len(p.parts), reverse=True):
        os.utime(d, (FIXED_MTIME, FIXED_MTIME))
    return listing


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target", nargs="?", help="output directory (default: new temp dir)")
    ap.add_argument("--seed", default=DEFAULT_SEED, help=f"default: {DEFAULT_SEED}")
    args = ap.parse_args(argv)

    target = Path(args.target) if args.target else Path(
        tempfile.mkdtemp(prefix="kav-rt-e001-fixture-"))
    listing = write_fixture(target, args.seed)

    print(f"# KAV RT-E001 simulated ROS 2 release fixture v{FIXTURE_VERSION}")
    print(f"# target: {target.resolve()}")
    print(f"# seed: {args.seed}")
    agg = hashlib.sha256()
    total = 0
    for rel, size, mode, digest in listing:
        print(f"{mode:04o} {size:>9} {digest}  {rel}")
        agg.update(f"{rel}\x00{size}\x00{mode:04o}\x00{digest}\n".encode())
        total += size
    print(f"# files: {len(listing)}  total_bytes: {total}")
    print(f"# fixture_digest: {agg.hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
