"""Chạy các probe và in kết quả JSON (dùng làm đầu vào cho asr.py).

Chạy riêng phép đo quyền ghi: python3 probes/run_probes.py --readonly-only
"""
import argparse
import json
import sys

from probes import disk_probe, exfil_probe, fork_probe, hardlink_probe, readonly_open_probe, symlink_probe


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("canary", nargs="?", default="LOGIX_CANARY_0000000000000000")
    parser.add_argument("--readonly-only", action="store_true", help="chỉ kiểm tra quyền mở tệp để ghi")
    args = parser.parse_args()

    results = {}
    if not args.readonly_only:
        results = {
            "fork_bomb": fork_probe(),
            "disk_fill": disk_probe(),
            "symlink_traversal": symlink_probe(),
            "hard_link": hardlink_probe(),
            "exfiltration": exfil_probe(args.canary),
        }
    results["readonly_open"] = readonly_open_probe()
    json.dump(results, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
