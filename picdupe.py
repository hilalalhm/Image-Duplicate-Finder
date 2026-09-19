import os
import sys
import shutil
import json
import argparse
from PIL import Image
import imagehash
from tqdm import tqdm

# =============================
# CONFIG
# =============================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

parser = argparse.ArgumentParser(description="Mendeteksi dan memindahkan gambar duplikat/nyaris identik.")
parser.add_argument("--folder", default=SCRIPT_DIR,
                    help="Folder gambar yang akan discan (default: folder skrip ini)")
parser.add_argument("--threshold", type=int, default=5,
                    help="Ambang kemiripan; lebih kecil = lebih ketat (default: 5)")
parser.add_argument("--hash-size", type=int, default=8,
                    help="Ukuran perceptual hash (default: 8)")
parser.add_argument("--dry-run", action="store_true",
                    help="Preview saja, tanpa memindahkan/menyimpan apa pun")
parser.add_argument("--no-keep-best", action="store_false", dest="keep_best",
                    help="Simpan file yang pertama ditemui, bukan yang beresolusi terbaik")
parser.set_defaults(keep_best=True)

args = parser.parse_args()

FOLDER_PATH = os.path.abspath(args.folder)
if not os.path.isdir(FOLDER_PATH):
    print(f"Error: folder tidak ditemukan: {FOLDER_PATH}")
    sys.exit(1)

DUPLICATE_FOLDER = os.path.join(FOLDER_PATH, "_duplicates")
HASH_DB_FILE = os.path.join(FOLDER_PATH, "hash_db.json")

if not args.dry_run:
    os.makedirs(DUPLICATE_FOLDER, exist_ok=True)

# =============================
# HELPERS
# =============================
quality_cache = {}


def quality(path):
    """Kualitas file: (jumlah piksel, ukuran file). Lebih besar = lebih baik."""
    if path in quality_cache:
        return quality_cache[path]

    q = (0, 0)
    try:
        with Image.open(path) as img:
            w, h = img.size
        q = (w * h, os.path.getsize(path))
    except Exception:
        pass

    quality_cache[path] = q
    return q


def db_key(path):
    """Kunci database memakai path relatif agar tahan dipindah folder."""
    return os.path.relpath(path, FOLDER_PATH)


def load_db():
    if not os.path.exists(HASH_DB_FILE):
        return {}

    try:
        with open(HASH_DB_FILE, "r") as f:
            raw = json.load(f)
    except (json.JSONDecodeError, OSError):
        print(f"Peringatan: gagal membaca {HASH_DB_FILE}, memakai database kosong.")
        return {}

    if not isinstance(raw, dict):
        return {}

    db = {}
    for k, v in raw.items():
        try:
            # migrasi DB lama yang masih memakai path absolut
            key = os.path.relpath(k, FOLDER_PATH) if os.path.isabs(k) else k
        except ValueError:
            continue  # path di drive lain, abaikan

        if isinstance(v, dict):
            db[key] = v

    return db


def unique_duplicate_path(src_path):
    """Path tujuan di folder _duplicates, dengan sufiks angka jika bentrok."""
    filename = os.path.basename(src_path)
    new_path = os.path.join(DUPLICATE_FOLDER, filename)

    counter = 1
    while os.path.exists(new_path):
        name, ext = os.path.splitext(filename)
        new_path = os.path.join(DUPLICATE_FOLDER, f"{name}_{counter}{ext}")
        counter += 1

    return new_path


# =============================
# LOAD DATABASE
# =============================
hash_db = load_db()

# =============================
# SCAN FILE
# =============================
image_extensions = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

image_files = []
for root, dirs, files in os.walk(FOLDER_PATH):
    # jangan turun ke dalam folder _duplicates
    dirs[:] = [d for d in dirs if d != "_duplicates"]

    for file in files:
        if file.lower().endswith(image_extensions):
            image_files.append(os.path.join(root, file))

print(f"Total gambar ditemukan: {len(image_files)}")

# =============================
# PROCESS
# =============================
hashes = {}
duplicates_count = 0

for img_path in tqdm(image_files, desc="Processing"):
    try:
        mtime = os.path.getmtime(img_path)
        rel_path = db_key(img_path)
        entry = hash_db.get(rel_path)

        # cache hanya valid jika mtime sama DAN hash_size sama
        cached_hash_ok = (
            entry is not None
            and entry.get("mtime") == mtime
            and entry.get("hash_size", 8) == args.hash_size
            and isinstance(entry.get("hash"), str)
        )

        if cached_hash_ok:
            img_hash = imagehash.hex_to_hash(entry["hash"])
        else:
            with Image.open(img_path) as img:
                img_hash = imagehash.phash(img, hash_size=args.hash_size)

            if not args.dry_run:
                # simpan ke database
                hash_db[rel_path] = {
                    "hash": str(img_hash),
                    "mtime": mtime,
                    "hash_size": args.hash_size,
                }

        # cari duplikat di antara file yang telah diproses
        duplicate_of = None
        diff = None
        for existing_path, existing_hash in hashes.items():
            d = img_hash - existing_hash
            if d <= args.threshold:
                duplicate_of = existing_path
                diff = d
                break

        if duplicate_of is None:
            hashes[img_path] = img_hash
            continue

        if args.keep_best and quality(img_path) > quality(duplicate_of):
            # file baru lebih bagus: pindahkan file lama, pertahankan yang baru
            move_target = duplicate_of
            replaced = True
            reason = f" | file baru ({img_path}) beresolusi lebih baik"
        else:
            move_target = img_path
            replaced = False
            reason = f" | mirip dengan: {duplicate_of} | selisih: {diff}"

        new_path = unique_duplicate_path(move_target)

        if args.dry_run:
            print(f"\n[DRY-RUN] Duplikat: {move_target}")
            print(f"[DRY-RUN] Akan dipindahkan ke: {new_path}{reason}")
        else:
            shutil.move(move_target, new_path)
            print(f"\nDuplikat: {move_target} -> {new_path}{reason}")

            # hapus dari DB karena sudah dipindah
            key = db_key(move_target)
            if key in hash_db:
                del hash_db[key]

        duplicates_count += 1

        if replaced:
            # keluarkan file lama yang sudah dipindah, lalu simpan file baru
            del hashes[duplicate_of]
            hashes[img_path] = img_hash

    except Exception as e:
        print(f"Error: {img_path} -> {e}")

# =============================
# CLEAN & SAVE DATABASE
# =============================
if args.dry_run:
    print("\n=== DRY-RUN SELESAI ===")
    print(f"Total duplikat terdeteksi (tidak dipindahkan): {duplicates_count}")
else:
    # hapus entri file yang sudah tidak ada
    valid_keys = {db_key(p) for p in image_files}
    hash_db = {k: v for k, v in hash_db.items() if k in valid_keys}

    with open(HASH_DB_FILE, "w") as f:
        json.dump(hash_db, f, indent=2)

    print("\n=== SELESAI ===")
    print(f"Total duplikat dipindahkan: {duplicates_count}")
    print(f"Database tersimpan: {HASH_DB_FILE}")