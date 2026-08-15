import os
import shutil
import json
from PIL import Image
import imagehash
from tqdm import tqdm

# =============================
# CONFIG
# =============================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FOLDER_PATH = SCRIPT_DIR
DUPLICATE_FOLDER = os.path.join(SCRIPT_DIR, "_duplicates")
HASH_DB_FILE = os.path.join(SCRIPT_DIR, "hash_db.json")

HASH_SIZE = 8
SIMILARITY_THRESHOLD = 5

os.makedirs(DUPLICATE_FOLDER, exist_ok=True)

# =============================
# LOAD DATABASE
# =============================
if os.path.exists(HASH_DB_FILE):
    with open(HASH_DB_FILE, "r") as f:
        hash_db = json.load(f)
else:
    hash_db = {}

# =============================
# SCAN FILE
# =============================
image_extensions = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

image_files = []
for root, dirs, files in os.walk(FOLDER_PATH):
    if "_duplicates" in root:
        continue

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

        # =============================
        # CEK DATABASE
        # =============================
        if img_path in hash_db and hash_db[img_path]["mtime"] == mtime:
            img_hash = imagehash.hex_to_hash(hash_db[img_path]["hash"])
        else:
            with Image.open(img_path) as img:
                img_hash = imagehash.phash(img, hash_size=HASH_SIZE)

            # simpan ke database
            hash_db[img_path] = {
                "hash": str(img_hash),
                "mtime": mtime
            }

        found_duplicate = False

        for existing_path, existing_hash in hashes.items():
            diff = img_hash - existing_hash

            if diff <= SIMILARITY_THRESHOLD:
                filename = os.path.basename(img_path)
                new_path = os.path.join(DUPLICATE_FOLDER, filename)

                counter = 1
                while os.path.exists(new_path):
                    name, ext = os.path.splitext(filename)
                    new_path = os.path.join(DUPLICATE_FOLDER, f"{name}_{counter}{ext}")
                    counter += 1

                shutil.move(img_path, new_path)

                print(f"\nDuplikat: {img_path}")
                print(f"Mirip dengan: {existing_path} | selisih: {diff}")

                duplicates_count += 1
                found_duplicate = True

                # hapus dari DB karena sudah dipindah
                if img_path in hash_db:
                    del hash_db[img_path]

                break

        if not found_duplicate:
            hashes[img_path] = img_hash

    except Exception as e:
        print(f"Error: {img_path} -> {e}")

# =============================
# CLEAN DATABASE (hapus file yg sudah gak ada)
# =============================
valid_paths = set(image_files)
hash_db = {k: v for k, v in hash_db.items() if k in valid_paths}

# =============================
# SAVE DATABASE
# =============================
with open(HASH_DB_FILE, "w") as f:
    json.dump(hash_db, f, indent=2)

# =============================
# RESULT
# =============================
print("\n=== SELESAI ===")
print(f"Total duplikat dipindahkan: {duplicates_count}")
print(f"Database tersimpan: {HASH_DB_FILE}")