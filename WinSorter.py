import os
import shutil
import hashlib
import ctypes
import sys
from datetime import datetime
from PIL import Image
from pathlib import Path

# Снимаем лимиты на размер изображений
Image.MAX_IMAGE_PIXELS = None 

def set_keep_awake():
    """Запрещает Windows засыпать"""
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)

def set_allow_sleep():
    """Возвращает стандартный режим сна"""
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)

def get_file_hash(path):
    try:
        file_size = os.path.getsize(path)
        hasher = hashlib.md5()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hasher.update(chunk)
        return f"{file_size}_{hasher.hexdigest()}"
    except: return None

def get_best_date(path):
    try:
        image = Image.open(path)
        info = image._getexif()
        if info:
            for tag in [36867, 306]:
                if tag in info:
                    return datetime.strptime(info[tag], '%Y:%m:%d %H:%M:%S')
    except: pass
    try:
        stats = os.stat(path)
        return datetime.fromtimestamp(min(stats.st_mtime, stats.st_ctime))
    except: return None

def draw_progress_bar(current, total, bar_len=40):
    """Рисует красивый индикатор в консоли"""
    percent = float(current) / total
    arrow = '█' * int(round(percent * bar_len) - 1) + '█'
    spaces = ' ' * (bar_len - len(arrow))
    sys.stdout.write(f"\r📊 Прогресс: |{arrow}{spaces}| {int(percent * 100)}% ({current}/{total} файлов)")
    sys.stdout.flush()

def main():
    print("="*60)
    print("      WARP SORTER v5.2 — ПРОФЕССИОНАЛЬНАЯ СОРТИРОВКА")
    print("="*60)
    
    src_input = input("👉 Откуда (Источник): ").strip().replace('"', '')
    dst_input = input("👉 Куда (Архив): ").strip().replace('"', '')
    
    source, output = Path(src_input), Path(dst_input)
    if not source.exists():
        print("❌ Ошибка: Путь не найден!")
        return

    output.mkdir(parents=True, exist_ok=True)
    set_keep_awake()

    media_exts = ('.jpg', '.jpeg', '.png', '.heic', '.webp', '.gif', '.bmp', '.tiff', '.tif', '.psd',
                  '.mp4', '.mov', '.avi', '.mkv', '.wmv', '.mpg', '.mpeg', '.3gp', '.m4v', '.dng')
    media_exts += tuple(ext.upper() for ext in media_exts)
    
    junk_names = ('Thumbs.db', 'desktop.ini', '$RECYCLE.BIN')
    junk_exts = ('.lnk', '.url', '.tmp', '.ini', '.aae', '.AAE')
    
    # Сначала считаем общее количество файлов для прогресс-бара
    print("\n🔍 Анализируем файлы, подождите...")
    all_files = []
    for root, dirs, files in os.walk(source):
        if str(output) in root: continue
        for file in files:
            if file.lower().endswith(media_exts):
                all_files.append(Path(root) / file)
    
    total_files = len(all_files)
    if total_files == 0:
        print("🤷‍♂️ Медиафайлов не найдено.")
        return

    print(f"🚀 Найдено файлов: {total_files}. Начинаем работу...\n")
    
    hashes_seen = set()
    moved_count = 0

    try:
        for i, file_path in enumerate(all_files, 1):
            # Обновляем прогресс-бар
            draw_progress_bar(i, total_files)

            # А. ПРОВЕРКА НА ДУБЛИКАТЫ
            f_hash = get_file_hash(file_path)
            if f_hash and f_hash in hashes_seen:
                try: file_path.unlink()
                except: pass
                continue
            
            if f_hash: hashes_seen.add(f_hash)

            # Б. СОРТИРОВКА
            date = get_best_date(file_path)
            if date:
                target_dir = output / str(date.year) / date.strftime('%m-%B')
                target_dir.mkdir(parents=True, exist_ok=True)
                
                target_path = target_dir / file_path.name
                c = 1
                while target_path.exists():
                    target_path = target_dir / f"{file_path.stem}_{c}{file_path.suffix}"
                    c += 1
                
                try:
                    shutil.move(str(file_path), str(target_path))
                    moved_count += 1
                except: pass
        
        # В. ОЧИСТКА МУСОРА И ПУСТЫХ ПАПОК (после основного цикла)
        for root, dirs, files in os.walk(source, topdown=False):
            for file in files:
                if file in junk_names or any(file.lower().endswith(ext) for ext in junk_exts):
                    try: (Path(root) / file).unlink()
                    except: pass
            for name in dirs:
                dir_path = Path(root) / name
                try:
                    if not any(dir_path.iterdir()):
                        dir_path.rmdir()
                except: pass

    finally:
        set_allow_sleep()

    print("\n\n" + "="*60)
    print(f"✅ ГОТОВО, БОСС! Файлов обработано: {moved_count}")
    print("🔥 Твоя 'Девятизарядная' обойма пополнилась свежим медиа.")
    print("="*60)
    input("\nНажмите Enter, чтобы закрыть...")

if __name__ == "__main__":
    main()