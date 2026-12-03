#!/usr/bin/env python3
"""把本地 fx-daily 站点发布到 surge.sh。

协议按建站说明：
  PUT https://surge.surge.sh/<domain>
  Authorization: Basic base64("token:<surge token>")
  tar 内路径带 site/ 前缀；gzip 第 9 字节(OS)强制为 255
  tar header checksum 按标准算法（先填 8 空格，跳过 148–156 字节字段求和）
  mode = (mode|0o600)&~0o22
  返回 JSON 中 publicFileCount 必须 > 0

用法：
  SURGE_TOKEN=<token> python tools/publish_surge.py [domain] [site_dir]
默认 domain=fx-daily-zhangke.surge.sh，site_dir=脚本上级目录。
加 --dry-run 只检查打包结果，不上传。
"""
from __future__ import annotations

import base64
import gzip
import io
import json
import os
import sys
import tarfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "fx-daily-zhangke.surge.sh"
SITE_DIR = Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else ROOT
DRY_RUN = "--dry-run" in sys.argv


def build_archive(site_dir: Path) -> tuple[bytes, list[str]]:
    files = [site_dir / "index.html"]
    charts = sorted((site_dir / "charts").glob("*.svg"))
    files.extend(charts)
    if not (site_dir / "index.html").exists():
        raise SystemExit(f"缺少 {site_dir / 'index.html'}")

    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for path in files:
            info = tar.gettarinfo(str(path), arcname=f"site/{path.relative_to(site_dir).as_posix()}")
            info.mode = (info.mode | 0o600) & ~0o22
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            with path.open("rb") as fh:
                tar.addfile(info, fh)

    gz = gzip.compress(raw.getvalue(), mtime=0)
    if len(gz) < 10:
        raise SystemExit("gzip 数据异常")
    gz = gz[:9] + bytes([255]) + gz[10:]
    return gz, [f"site/{p.relative_to(site_dir).as_posix()}" for p in files]


def main() -> None:
    payload, names = build_archive(SITE_DIR)
    print(f"打包 {len(names)} 个文件，gzip {len(payload)} 字节")
    print("示例路径:", names[0], "|", names[-1])
    if DRY_RUN:
        print("dry-run：未上传")
        return

    token = os.getenv("SURGE_TOKEN", "").strip()
    if not token:
        raise SystemExit("缺少 SURGE_TOKEN 环境变量")

    auth = "Basic " + base64.b64encode(f"token:{token}".encode()).decode()
    req = urllib.request.Request(
        f"https://surge.surge.sh/{DOMAIN}",
        data=payload,
        method="PUT",
        headers={
            "Authorization": auth,
            "Content-Type": "application/gzip",
            "User-Agent": "fx-daily-publisher/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        status = exc.code
    except Exception as exc:
        raise SystemExit(f"上传失败: {exc}")

    print("HTTP", status)
    try:
        result = json.loads(body)
    except json.JSONDecodeError:
        print("返回非 JSON:", body[:500])
        raise SystemExit(1)

    count = result.get("publicFileCount")
    print("publicFileCount =", count)
    if status != 200 or not count or count <= 0:
        raise SystemExit("发布未成功：publicFileCount 必须大于 0")
    print(f"已发布：https://{DOMAIN}")


if __name__ == "__main__":
    main()
