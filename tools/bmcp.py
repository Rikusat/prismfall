"""
PRISMFALL — Blender ブリッジ (bmcp)

Blender 5.1 公式 MCP 拡張 (`bl_ext.user_default.mcp`) が listen している
TCP ソケットに、null 終端 JSON で Python を投げて実行結果を受け取る。

  プロトコル: {"type":"execute","code":<str>,"strict_json":true}\0
              -> {"status":"ok","result":{...}}\0

Blender 側スクリプトは **`result` に JSON 化可能な dict を代入**すること
(公式拡張の仕様。代入しないと戻り値が空になる)。

使い方:
    uv run --no-project python tools/bmcp.py <script.py>
    uv run --no-project python tools/bmcp.py -c "import bpy; result={'v': bpy.app.version_string}"

前提: Blender が起動し、Preferences > Add-ons > "MCP" が有効で
      サーバが :9876 で listen していること。

※ 恒久整備タスク: 公式ブリッジ MCP サーバへの一本化 (KICKOFF.md 【7】)。
   それが済めばこのファイルは不要になる。
"""

import argparse
import json
import socket
import sys

HOST = "127.0.0.1"
PORT = 9876


class BlenderNotReachable(RuntimeError):
    pass


def execute(code: str, timeout: float = 120.0, host: str = HOST, port: int = PORT) -> dict:
    """Blender 内で code を実行し、公式拡張のレスポンス dict を返す。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
    except OSError as ex:
        raise BlenderNotReachable(
            "Blender の MCP サーバ ({}:{}) に接続できません。"
            "Blender を起動し Add-ons の 'MCP' を有効化してください。({})".format(host, port, ex)
        ) from ex
    try:
        s.sendall((json.dumps({"type": "execute", "code": code, "strict_json": True}) + "\0").encode("utf-8"))
        buf = bytearray()
        while b"\0" not in buf:
            chunk = s.recv(4096)
            if not chunk:
                break
            buf += chunk
    finally:
        s.close()

    raw = bytes(buf).split(b"\0", 1)[0].decode("utf-8", "replace")
    if not raw:
        raise BlenderNotReachable("空レスポンス。別クライアントがポートを掴んでいる可能性があります。")
    return json.loads(raw)


def run_file(path: str, **kw) -> dict:
    with open(path, encoding="utf-8") as fh:
        return execute(fh.read(), **kw)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bmcp", description="Blender へ Python を送って実行する")
    ap.add_argument("script", nargs="?", help="Blender 内で実行する .py のパス")
    ap.add_argument("-c", "--code", help="インラインで実行するコード")
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--port", type=int, default=PORT)
    args = ap.parse_args(argv)

    if not args.script and not args.code:
        ap.error("script か -c のどちらかが必要です")

    try:
        resp = (execute(args.code, timeout=args.timeout, port=args.port) if args.code
                else run_file(args.script, timeout=args.timeout, port=args.port))
    except BlenderNotReachable as ex:
        print("ERROR: {}".format(ex), file=sys.stderr)
        return 2

    print(json.dumps(resp, indent=2, ensure_ascii=False))
    # 公式拡張は失敗時 status="error" を返す (traceback は message)
    return 0 if resp.get("status") == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
