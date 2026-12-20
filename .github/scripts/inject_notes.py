#!/usr/bin/env python3
"""把 release/notes/<模块>/<版本>.md 的更新说明注入商店目录，其余字段原样保留。

每个 Provider 的说明文件放在 release/notes/<providerId>/<versionName>.md，
与上游仓库约定一致。注入后需再用 gen_catalog.py --resign-from 重签，
因为 payload 变了，签名必须重算。
"""

import argparse
import base64
import json
import os


def read_notes(notes_dir, module, version_name):
    if not notes_dir or not version_name or version_name == "unknown":
        return None
    path = os.path.join(notes_dir, module, "%s.md" % version_name)
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read().strip()
    return text or None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True, help="gen_catalog.py 刚生成的目录")
    parser.add_argument("--notes-dir", required=True, help="如 release/notes")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    with open(args.catalog, "r", encoding="utf-8") as handle:
        envelope = json.load(handle)
    payload = json.loads(base64.b64decode(envelope["payload"]))

    filled = 0
    missing = []
    for entry in payload["entries"]:
        notes = read_notes(args.notes_dir, entry.get("providerId"), entry.get("versionName"))
        if notes:
            entry["releaseNotes"] = notes
            filled += 1
        else:
            missing.append(entry.get("providerId"))

    payload_bytes = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    out = dict(envelope)
    out["payload"] = base64.b64encode(payload_bytes).decode("ascii")
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(out, handle, ensure_ascii=False, separators=(",", ":"))

    print("已注入更新说明：%d/%d 条" % (filled, len(payload["entries"])))
    if missing:
        print("无说明文件：%s" % ", ".join(missing))


if __name__ == "__main__":
    main()
