# Image Duplicate Finder

A lightweight Python tool for detecting duplicate and visually similar images using **Perceptual Hashing (pHash)**.

The tool scans images in a folder and its subfolders, compares their visual similarity, and automatically moves detected duplicates into a separate `_duplicates` folder.

## ✨ Features

* 🔍 Detect duplicate and visually similar images
* 🖼️ Supports JPG, JPEG, PNG, BMP, and WEBP
* ⚡ Uses Perceptual Hashing (pHash)
* 💾 Caches image hashes for faster subsequent scans
* 📁 Automatically moves detected duplicates to `_duplicates`
* 📊 Progress bar powered by `tqdm`
* 🔄 Automatically updates the hash database
* 🗂️ Scans subfolders recursively

## 📦 Supported Image Formats

```text
.jpg
.jpeg
.png
.bmp
.webp
```

## 🛠️ Requirements

* Python 3.9+
* Pillow
* ImageHash
* tqdm

## 🚀 Installation

Clone the repository:

```bash
git clone https://github.com/hilalalhm/Image-Duplicate-Finder.git
cd Image-Duplicate-Finder
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## ▶️ Usage

Place `dupe.py` inside the folder containing the images you want to scan.

Then run:

```bash
python dupe.py
```

The script will automatically scan the directory where `dupe.py` is located, including its subfolders.

### Example

```text
Images/
├── dupe.py
├── photo1.jpg
├── photo2.jpg
├── photo3.png
└── subfolder/
    └── photo4.jpg
```

Run:

```bash
python dupe.py
```

Detected duplicate images will be moved to:

```text
_duplicates/
```

The hash database will be stored as:

```text
hash_db.json
```

## ⚙️ Configuration

You can adjust the similarity settings directly in `dupe.py`:

```python
HASH_SIZE = 8
SIMILARITY_THRESHOLD = 5
```

### `HASH_SIZE`

Controls the size of the perceptual hash.

Higher values can provide more hash detail but may increase processing time.

### `SIMILARITY_THRESHOLD`

Controls how similar two images must be before they are considered duplicates.

```text
Lower value  → stricter matching
Higher value → more tolerant matching
```

The default value is:

```python
SIMILARITY_THRESHOLD = 5
```

## 🧠 How It Works

The tool uses **Perceptual Hashing (pHash)** to generate a compact hash representing the visual characteristics of each image.

Instead of comparing filenames or file sizes, the program compares the generated image hashes using **Hamming Distance**.

For example:

```text
Image A → a8f3c912...
Image B → a8f3c914...

Hash difference → 2
```

If the difference is within the configured `SIMILARITY_THRESHOLD`, the image is considered visually similar.

This allows the tool to detect images that may have:

* Different filenames
* Different file formats
* Slight visual changes
* Resized versions
* Minor compression differences

## 💾 Hash Database

The program uses:

```text
hash_db.json
```

to store previously calculated image hashes.

This prevents the program from recalculating hashes for unchanged images during future scans.

The database stores information such as:

```json
{
  "image.jpg": {
    "hash": "9f0c1e...",
    "mtime": 1755220000.123
  }
}
```

The database is automatically updated when files are modified.

## 📂 Project Structure

```text
Image-Duplicate-Finder/
│
├── dupe.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── _duplicates/
│   └── detected duplicate images
│
└── hash_db.json
```

> `_duplicates/` and `hash_db.json` are automatically generated and should not be committed to the repository.

## 📋 Example Output

```text
Total images found: 150

Processing: 100%|████████████████████| 150/150

Duplicate: C:\Images\photo_copy.jpg
Similar to: C:\Images\photo.jpg | difference: 2

=== COMPLETED ===
Total duplicates moved: 1
Database saved: C:\Images\hash_db.json
```

## ⚠️ Important Notes

The tool **moves** detected duplicate images instead of deleting them.

This provides an additional safety layer, allowing you to review the files inside `_duplicates/` before permanently deleting them.

Always keep a backup of important images before running automated file-management tools.

## 📄 License

This project is licensed under the **MIT License**.
