#!/usr/bin/env python3
"""
feeder_probe.py — alat bantu memeriksa instalasi Neo Feeder secara langsung.

Kenapa ada: menebak bentuk data Feeder dari dokumentasi sering meleset karena
instalasi berbeda versi. Menjalankan satu aksi dan melihat field aslinya jauh
lebih cepat dan akurat daripada menebak lalu men-debug mapping yang salah.

Hanya memakai pustaka standar Python 3 — tidak perlu instalasi apa pun.

Contoh pemakaian:

  # cek koneksi & kredensial (ambil token + profil PT)
  python feeder_probe.py --url http://10.0.0.5:3003/ws/live2.php \\
      --user admin --password rahasia check

  # lihat struktur balikan satu aksi (1 baris saja, cukup untuk tahu field-nya)
  python feeder_probe.py ... act GetListMahasiswa --limit 1

  # dengan filter
  python feeder_probe.py ... act GetListKelasKuliah \\
      --filter "id_prodi = 'abc-123' and id_semester = '20241'" --limit 5

  # ambil SEMUA baris dengan paginasi otomatis, simpan ke berkas
  python feeder_probe.py ... act GetWilayah --all --out wilayah.json

  # cek periode pelaporan yang terbuka
  python feeder_probe.py ... periode

Kredensial juga bisa lewat environment variable supaya tidak masuk shell history:
  NEO_FEEDER_URL, NEO_FEEDER_USERNAME, NEO_FEEDER_PASSWORD
"""

import argparse
import json
import os
import ssl
import sys
import urllib.error
import urllib.request


class FeederError(RuntimeError):
    pass


def post(url: str, payload: dict, timeout: int, insecure: bool) -> dict:
    """Kirim satu permintaan POST dan kembalikan respons yang sudah dinormalisasi."""
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )

    ctx = None
    if insecure:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raise FeederError(f"HTTP {e.code} dari server: {e.reason}") from e
    except urllib.error.URLError as e:
        raise FeederError(
            f"Tidak bisa menghubungi {url}: {e.reason}. "
            "Periksa host, port, dan apakah Feeder berjalan."
        ) from e

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise FeederError(f"Respons bukan JSON yang valid. 300 karakter pertama:\n{raw[:300]}") from e

    # error_code bisa datang sebagai string pada sebagian build — normalisasi.
    if isinstance(data, dict) and "error_code" in data:
        try:
            data["error_code"] = int(data["error_code"])
        except (TypeError, ValueError):
            pass
    return data


def get_token(url, user, password, timeout, insecure) -> str:
    resp = post(url, {"act": "GetToken", "username": user, "password": password}, timeout, insecure)
    if resp.get("error_code") != 0:
        raise FeederError(
            f"GetToken gagal (error_code={resp.get('error_code')}): "
            f"{resp.get('error_desc') or 'tanpa keterangan'}"
        )
    token = (resp.get("data") or {}).get("token")
    if not token:
        raise FeederError(f"GetToken sukses tapi token kosong. Respons: {resp}")
    return token


def call(url, token, act, timeout, insecure, **params) -> dict:
    payload = {"act": act, "token": token}
    payload.update({k: v for k, v in params.items() if v is not None})
    resp = post(url, payload, timeout, insecure)
    if resp.get("error_code") != 0:
        raise FeederError(
            f"{act} gagal (error_code={resp.get('error_code')}): "
            f"{resp.get('error_desc') or 'tanpa keterangan'}"
        )
    return resp


def fetch_all(url, token, act, timeout, insecure, page_size=1000, **params) -> list:
    """Ambil seluruh baris dengan menaikkan offset sampai halaman lebih pendek dari page_size.

    Ini pola yang wajib dipakai untuk semua Get* — tanpa paginasi, data terpotong
    tanpa memunculkan error sama sekali.
    """
    rows, offset = [], 0
    while True:
        resp = call(url, token, act, timeout, insecure, limit=page_size, offset=offset, **params)
        page = resp.get("data") or []
        if not isinstance(page, list):
            return page  # sebagian aksi mengembalikan objek, bukan daftar
        rows.extend(page)
        sys.stderr.write(f"  … {len(rows)} baris\n")
        if len(page) < page_size:
            return rows
        offset += page_size


def summarize(rows) -> str:
    """Ringkas struktur hasil supaya mudah dipakai untuk menyusun mapping."""
    if isinstance(rows, dict):
        return "Field: " + ", ".join(sorted(rows.keys()))
    if not rows:
        return "(kosong)"
    if isinstance(rows[0], dict):
        return f"{len(rows)} baris. Field: " + ", ".join(sorted(rows[0].keys()))
    return f"{len(rows)} baris (bukan objek)"


def main() -> int:
    p = argparse.ArgumentParser(
        description="Alat bantu memeriksa instalasi Neo Feeder.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--url", default=os.environ.get("NEO_FEEDER_URL"),
                   help="URL Web Service, mis. http://host:3003/ws/live2.php")
    p.add_argument("--user", default=os.environ.get("NEO_FEEDER_USERNAME"))
    p.add_argument("--password", default=os.environ.get("NEO_FEEDER_PASSWORD"))
    p.add_argument("--timeout", type=int, default=60)
    p.add_argument("--insecure", action="store_true",
                   help="Lewati verifikasi TLS (untuk sertifikat self-signed di jaringan lokal)")

    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="Cek koneksi & kredensial (GetToken + GetProfilPT)")
    sub.add_parser("periode", help="Tampilkan periode pelaporan")

    a = sub.add_parser("act", help="Jalankan satu aksi apa pun")
    a.add_argument("action", help="Nama act, mis. GetListMahasiswa")
    a.add_argument("--filter", default="", help="Potongan SQL WHERE, mis. \"id_semester = '20241'\"")
    a.add_argument("--order", default="")
    a.add_argument("--limit", type=int, default=5)
    a.add_argument("--offset", type=int, default=0)
    a.add_argument("--all", action="store_true", help="Ambil semua baris dengan paginasi")
    a.add_argument("--out", help="Simpan hasil lengkap ke berkas JSON")

    args = p.parse_args()

    missing = [n for n, v in (("--url", args.url), ("--user", args.user),
                              ("--password", args.password)) if not v]
    if missing:
        p.error("wajib diisi (atau lewat env NEO_FEEDER_*): " + ", ".join(missing))

    try:
        sys.stderr.write("Mengambil token…\n")
        token = get_token(args.url, args.user, args.password, args.timeout, args.insecure)
        sys.stderr.write("Token diperoleh.\n")

        if args.cmd == "check":
            pt = call(args.url, token, "GetProfilPT", args.timeout, args.insecure)
            data = pt.get("data")
            row = data[0] if isinstance(data, list) and data else data
            print("Koneksi Neo Feeder OK.")
            if isinstance(row, dict):
                for k in ("nama_perguruan_tinggi", "kode_perguruan_tinggi", "id_perguruan_tinggi"):
                    if k in row:
                        print(f"  {k}: {row[k]}")
            return 0

        if args.cmd == "periode":
            rows = fetch_all(args.url, token, "GetPeriode", args.timeout, args.insecure)
            print(summarize(rows))
            print(json.dumps(rows[:20], indent=2, ensure_ascii=False))
            if len(rows) > 20:
                print(f"… dan {len(rows) - 20} baris lagi")
            return 0

        # cmd == act
        if args.all:
            rows = fetch_all(args.url, token, args.action, args.timeout, args.insecure,
                             filter=args.filter, order=args.order)
        else:
            resp = call(args.url, token, args.action, args.timeout, args.insecure,
                        filter=args.filter, order=args.order,
                        limit=args.limit, offset=args.offset)
            rows = resp.get("data")

        print(summarize(rows))
        preview = rows[:3] if isinstance(rows, list) else rows
        print(json.dumps(preview, indent=2, ensure_ascii=False))

        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                json.dump(rows, f, indent=2, ensure_ascii=False)
            print(f"\nTersimpan ke {args.out}")
        return 0

    except FeederError as e:
        print(f"GAGAL: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
