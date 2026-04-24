# eblan_gui.py
# Полный рабочий GUI для конвертации любых файлов в .eblan и обратно

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
import json
import hashlib
import base64
from pathlib import Path
import time

# ========== ЯДРО КОНВЕРТЕРА ==========
class EblanConverter:
    EBLAN_MAGIC = b"EBLAN_V1\xFF"
    EBLAN_EXT = ".eblan"
    
    @staticmethod
    def encode(input_file, output_file=None, compress=False):
        if not os.path.exists(input_file):
            raise FileNotFoundError(f"Файл {input_file} не найден!")
        
        with open(input_file, 'rb') as f:
            data = f.read()
        
        original_name = os.path.basename(input_file)
        file_size = len(data)
        md5_hash = hashlib.md5(data).hexdigest()
        
        header = {
            "original_name": original_name,
            "original_size": file_size,
            "md5": md5_hash,
            "encoder": "EblanConverter v2.0",
            "timestamp": time.time()
        }
        
        if compress:
            import zlib
            data = zlib.compress(data)
            header["compressed"] = True
            header["compression"] = "zlib"
        
        b64_data = base64.b64encode(data)
        header_json = json.dumps(header, indent=2, ensure_ascii=False)
        header_bytes = header_json.encode('utf-8')
        final_data = EblanConverter.EBLAN_MAGIC + header_bytes + b'\x00' + b64_data
        
        if output_file is None:
            output_file = Path(input_file).stem + EblanConverter.EBLAN_EXT
        
        with open(output_file, 'wb') as f:
            f.write(final_data)
        
        return output_file, file_size, len(final_data), md5_hash
    
    @staticmethod
    def decode(eblan_file, output_dir=None, verify=True):
        if not os.path.exists(eblan_file):
            raise FileNotFoundError(f"Файл {eblan_file} не найден!")
        
        with open(eblan_file, 'rb') as f:
            data = f.read()
        
        if not data.startswith(EblanConverter.EBLAN_MAGIC):
            raise ValueError("Неверный формат .eblan (неправильный заголовок)")
        
        data = data[len(EblanConverter.EBLAN_MAGIC):]
        sep_pos = data.find(b'\x00')
        if sep_pos == -1:
            raise ValueError("Неверный формат .eblan (нет разделителя)")
        
        header_bytes = data[:sep_pos]
        b64_data = data[sep_pos+1:]
        
        try:
            header = json.loads(header_bytes.decode('utf-8'))
        except Exception as e:
            raise ValueError(f"Ошибка парсинга заголовка: {e}")
        
        decoded_data = base64.b64decode(b64_data)
        
        if header.get("compressed"):
            import zlib
            decoded_data = zlib.decompress(decoded_data)
        
        if verify:
            calc_md5 = hashlib.md5(decoded_data).hexdigest()
            original_md5 = header.get("md5")
            if calc_md5 != original_md5:
                raise ValueError(f"Контрольная сумма не совпадает! Файл повреждён.")
        
        original_name = header.get("original_name", "restored_file")
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, original_name)
        else:
            output_path = original_name
        
        # Если файл уже существует, добавляем номер
        counter = 1
        base, ext = os.path.splitext(output_path)
        while os.path.exists(output_path):
            output_path = f"{base}_{counter}{ext}"
            counter += 1
        
        with open(output_path, 'wb') as f:
            f.write(decoded_data)
        
        return output_path, header.get("original_size", len(decoded_data)), len(decoded_data), header.get("md5")
    
    @staticmethod
    def batch_encode(directory, recursive=False, compress=False, callback=None):
        path = Path(directory)
        if not path.is_dir():
            raise NotADirectoryError(f"{directory} не директория")
        
        pattern = "**/*" if recursive else "*"
        all_files = [f for f in path.glob(pattern) if f.is_file() and f.suffix != EblanConverter.EBLAN_EXT]
        
        success_count = 0
        fail_count = 0
        results = []
        
        for i, file in enumerate(all_files):
            try:
                if callback:
                    callback(i, len(all_files), str(file), "encode")
                result = EblanConverter.encode(str(file), compress=compress)
                success_count += 1
                results.append((str(file), True, str(result[0])))
            except Exception as e:
                fail_count += 1
                results.append((str(file), False, str(e)))
        
        if callback:
            callback(len(all_files), len(all_files), "Готово!", "done")
        
        return success_count, fail_count, results
    
    @staticmethod
    def batch_decode(directory, recursive=False, verify=True, callback=None):
        path = Path(directory)
        if not path.is_dir():
            raise NotADirectoryError(f"{directory} не директория")
        
        pattern = f"**/*{EblanConverter.EBLAN_EXT}" if recursive else f"*{EblanConverter.EBLAN_EXT}"
        eblan_files = list(path.glob(pattern))
        
        success_count = 0
        fail_count = 0
        results = []
        
        for i, eblan_file in enumerate(eblan_files):
            try:
                if callback:
                    callback(i, len(eblan_files), str(eblan_file), "decode")
                result = EblanConverter.decode(str(eblan_file), verify=verify)
                success_count += 1
                results.append((str(eblan_file), True, str(result[0])))
            except Exception as e:
                fail_count += 1
                results.append((str(eblan_file), False, str(e)))
        
        if callback:
            callback(len(eblan_files), len(eblan_files), "Готово!", "done")
        
        return success_count, fail_count, results


# ========== GUI ПРИЛОЖЕНИЯ ==========
# Настройка внешнего вида
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class EblanGUI:
    def __init__(self):
        self.window = ctk.CTk()
        
        # Попробуй загрузить иконку
        try:
            self.window.iconbitmap("icon.ico")
        except:
            pass  # Если иконки нет - просто игнорируем
        
class EblanGUI:
    def __init__(self):
        self.window = ctk.CTk()
        self.window.title("Eblan Encoder v2.0 — Конвертируй без потерь")
        self.window.geometry("800x650")
        self.window.minsize(700, 550)
        
        # Переменные
        self.select_file_path = None
        
        self.setup_ui()
        
    def setup_ui(self):
        # Главный контейнер
        self.main_container = ctk.CTkFrame(self.window)
        self.main_container.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Заголовок
        self.create_header()
        
        # Вкладки
        self.tabview = ctk.CTkTabview(self.main_container)
        self.tabview.pack(fill="both", expand=True, pady=(10, 0))
        
        self.encode_tab = self.tabview.add("📦 Закодировать")
        self.decode_tab = self.tabview.add("📂 Декодировать")
        self.batch_tab = self.tabview.add("⚡ Пакетно")
        self.info_tab = self.tabview.add("ℹ️ О программе")
        
        self.setup_encode_tab()
        self.setup_decode_tab()
        self.setup_batch_tab()
        self.setup_info_tab()
    
    def create_header(self):
        header_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 10))
        
        title = ctk.CTkLabel(
            header_frame,
            text="🔒 EBLAN ENCODER",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack()
        
        subtitle = ctk.CTkLabel(
            header_frame,
            text="Любые файлы → .eblan → Полное восстановление",
            font=ctk.CTkFont(size=12)
        )
        subtitle.pack()
    
    def setup_encode_tab(self):
        # Карточка выбора файла
        file_card = ctk.CTkFrame(self.encode_tab, corner_radius=15)
        file_card.pack(fill="x", padx=20, pady=15)
        
        ctk.CTkLabel(file_card, text="📁 Исходный файл", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=15, pady=(15,5))
        
        file_select_frame = ctk.CTkFrame(file_card, fg_color="transparent")
        file_select_frame.pack(fill="x", padx=15, pady=(0,15))
        
        self.encode_file_path = ctk.CTkEntry(file_select_frame, placeholder_text="Выберите файл...", height=40)
        self.encode_file_path.pack(side="left", fill="x", expand=True, padx=(0,10))
        
        ctk.CTkButton(file_select_frame, text="Обзор", command=self.select_encode_file, width=100, height=40).pack(side="right")
        
        # Карточка опций
        options_card = ctk.CTkFrame(self.encode_tab, corner_radius=15)
        options_card.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(options_card, text="⚙️ Настройки", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=15, pady=(15,10))
        
        self.compress_var = ctk.BooleanVar()
        compress_switch = ctk.CTkSwitch(options_card, text="Сжать данные (zlib — меньший размер, но медленнее)", variable=self.compress_var)
        compress_switch.pack(anchor="w", padx=15, pady=5)
        
        # Карточка вывода
        output_card = ctk.CTkFrame(self.encode_tab, corner_radius=15)
        output_card.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(output_card, text="💾 Выходной файл", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=15, pady=(15,5))
        
        output_select_frame = ctk.CTkFrame(output_card, fg_color="transparent")
        output_select_frame.pack(fill="x", padx=15, pady=(0,15))
        
        self.encode_output_path = ctk.CTkEntry(output_select_frame, placeholder_text="Оставьте пустым для авто-имени", height=40)
        self.encode_output_path.pack(side="left", fill="x", expand=True, padx=(0,10))
        
        ctk.CTkButton(output_select_frame, text="Сохранить как", command=self.select_encode_output, width=120, height=40).pack(side="right")
        
        # Кнопка запуска
        self.encode_button = ctk.CTkButton(
            self.encode_tab,
            text="🚀 ЗАКОДИРОВАТЬ",
            command=self.run_encode,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=10
        )
        self.encode_button.pack(pady=20, padx=20, fill="x")
        
        # Прогресс
        self.encode_progress = ctk.CTkProgressBar(self.encode_tab, height=8)
        self.encode_progress.pack(fill="x", padx=20, pady=(0,10))
        self.encode_progress.set(0)
        
        # Лог
        log_label = ctk.CTkLabel(self.encode_tab, text="📋 Лог операции:", anchor="w")
        log_label.pack(fill="x", padx=20, pady=(10,5))
        
        self.encode_log = ctk.CTkTextbox(self.encode_tab, height=150, font=ctk.CTkFont(size=11))
        self.encode_log.pack(fill="both", expand=True, padx=20, pady=(0,20))
    
    def setup_decode_tab(self):
        # Карточка выбора .eblan файла
        file_card = ctk.CTkFrame(self.decode_tab, corner_radius=15)
        file_card.pack(fill="x", padx=20, pady=15)
        
        ctk.CTkLabel(file_card, text="📂 .eblan файл", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=15, pady=(15,5))
        
        file_select_frame = ctk.CTkFrame(file_card, fg_color="transparent")
        file_select_frame.pack(fill="x", padx=15, pady=(0,15))
        
        self.decode_file_path = ctk.CTkEntry(file_select_frame, placeholder_text="Выберите .eblan файл...", height=40)
        self.decode_file_path.pack(side="left", fill="x", expand=True, padx=(0,10))
        
        ctk.CTkButton(file_select_frame, text="Обзор", command=self.select_decode_file, width=100, height=40).pack(side="right")
        
        # Карточка директории
        dir_card = ctk.CTkFrame(self.decode_tab, corner_radius=15)
        dir_card.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(dir_card, text="📁 Сохранить в", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=15, pady=(15,5))
        
        dir_select_frame = ctk.CTkFrame(dir_card, fg_color="transparent")
        dir_select_frame.pack(fill="x", padx=15, pady=(0,15))
        
        self.decode_output_dir = ctk.CTkEntry(dir_select_frame, placeholder_text="Оставьте пустым для папки с файлом", height=40)
        self.decode_output_dir.pack(side="left", fill="x", expand=True, padx=(0,10))
        
        ctk.CTkButton(dir_select_frame, text="Выбрать папку", command=self.select_decode_dir, width=120, height=40).pack(side="right")
        
        # Опции
        options_card = ctk.CTkFrame(self.decode_tab, corner_radius=15)
        options_card.pack(fill="x", padx=20, pady=10)
        
        self.verify_var = ctk.BooleanVar(value=True)
        verify_switch = ctk.CTkSwitch(options_card, text="Проверять контрольную сумму MD5 (рекомендуется)", variable=self.verify_var)
        verify_switch.pack(anchor="w", padx=15, pady=15)
        
        # Кнопка запуска
        self.decode_button = ctk.CTkButton(
            self.decode_tab,
            text="🔓 ДЕКОДИРОВАТЬ",
            command=self.run_decode,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=10
        )
        self.decode_button.pack(pady=20, padx=20, fill="x")
        
        # Прогресс
        self.decode_progress = ctk.CTkProgressBar(self.decode_tab, height=8)
        self.decode_progress.pack(fill="x", padx=20, pady=(0,10))
        self.decode_progress.set(0)
        
        # Лог
        log_label = ctk.CTkLabel(self.decode_tab, text="📋 Лог операции:", anchor="w")
        log_label.pack(fill="x", padx=20, pady=(10,5))
        
        self.decode_log = ctk.CTkTextbox(self.decode_tab, height=150, font=ctk.CTkFont(size=11))
        self.decode_log.pack(fill="both", expand=True, padx=20, pady=(0,20))
    
    def setup_batch_tab(self):
        # Карточка директории
        dir_card = ctk.CTkFrame(self.batch_tab, corner_radius=15)
        dir_card.pack(fill="x", padx=20, pady=15)
        
        ctk.CTkLabel(dir_card, text="📁 Директория", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=15, pady=(15,5))
        
        dir_select_frame = ctk.CTkFrame(dir_card, fg_color="transparent")
        dir_select_frame.pack(fill="x", padx=15, pady=(0,15))
        
        self.batch_dir_path = ctk.CTkEntry(dir_select_frame, placeholder_text="Выберите папку...", height=40)
        self.batch_dir_path.pack(side="left", fill="x", expand=True, padx=(0,10))
        
        ctk.CTkButton(dir_select_frame, text="Выбрать папку", command=self.select_batch_dir, width=120, height=40).pack(side="right")
        
        # Режим
        mode_card = ctk.CTkFrame(self.batch_tab, corner_radius=15)
        mode_card.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(mode_card, text="🔄 Режим обработки", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=15, pady=(15,5))
        
        self.batch_mode = ctk.CTkSegmentedButton(
            mode_card,
            values=["📦 В .eblan", "📂 Из .eblan"],
            font=ctk.CTkFont(size=13)
        )
        self.batch_mode.pack(pady=10, padx=15)
        self.batch_mode.set("📦 В .eblan")
        
        self.recursive_var = ctk.BooleanVar()
        recursive_switch = ctk.CTkSwitch(mode_card, text="Обрабатывать подпапки рекурсивно", variable=self.recursive_var)
        recursive_switch.pack(anchor="w", padx=15, pady=(5,15))
        
        # Доп опции
        self.batch_compress_var = ctk.BooleanVar()
        batch_compress_switch = ctk.CTkSwitch(mode_card, text="Сжимать (только для режима кодирования)", variable=self.batch_compress_var)
        batch_compress_switch.pack(anchor="w", padx=15, pady=(0,15))
        
        # Кнопка запуска
        self.batch_button = ctk.CTkButton(
            self.batch_tab,
            text="▶️ ЗАПУСТИТЬ ПАКЕТНУЮ ОБРАБОТКУ",
            command=self.run_batch,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=10
        )
        self.batch_button.pack(pady=20, padx=20, fill="x")
        
        # Прогресс
        self.batch_progress = ctk.CTkProgressBar(self.batch_tab, height=8)
        self.batch_progress.pack(fill="x", padx=20, pady=(0,10))
        self.batch_progress.set(0)
        
        # Статус
        self.batch_status = ctk.CTkLabel(self.batch_tab, text="Готов к работе", font=ctk.CTkFont(size=12))
        self.batch_status.pack(pady=(0,5))
        
        # Лог
        log_label = ctk.CTkLabel(self.batch_tab, text="📋 Лог операций:", anchor="w")
        log_label.pack(fill="x", padx=20, pady=(10,5))
        
        self.batch_log = ctk.CTkTextbox(self.batch_tab, height=200, font=ctk.CTkFont(size=11))
        self.batch_log.pack(fill="both", expand=True, padx=20, pady=(0,20))
    
    def setup_info_tab(self):
        info_frame = ctk.CTkFrame(self.info_tab, corner_radius=15)
        info_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        info_text = """
╔══════════════════════════════════════════════════════════╗
.                    EBLAN ENCODER v2.0                    
╠══════════════════════════════════════════════════════════╣
                                                          
  📦 Что это?                                             
  Утилита для конвертации ЛЮБЫХ файлов в фирменный        
  формат .eblan и обратно БЕЗ ПОТЕРЬ качества.           
                                                          
  🔒 Особенности:                                         
  • Полное восстановление байт-в-байт                     
  • Сохранение оригинального имени файла                  
  • Контрольная сумма MD5 для проверки целостности        
  • Опциональное сжатие (zlib)                            
  • Пакетная обработка папок                              
                                                          
  Изображения, видео, аудио, документы, архивы, exe       
                                                          
  💡 Как использовать:                                    
  1. Выберите файл/папку                                  
 2. Нажмите кнопку кодирования/декодирования             
  3. Готово!                                              
                                                          
  📂 Структура .eblan файла:                             
  [MAGIC][JSON заголовок][Данные в Base64] 
  📂 Структура .eblan файла:                              
  [MAGIC][JSON заголовок][Данные в Base64]                                   
          это вайбкод кста. by @swar_q                    
╚══════════════════════════════════════════════════════════╝
        """
        
        info_label = ctk.CTkLabel(info_frame, text=info_text, font=ctk.CTkFont(size=12), justify="left")
        info_label.pack(pady=20, padx=20)
    
    # ========== ЛОГИКА ==========
    def log_message(self, log_widget, message, is_error=False):
        prefix = "❌ " if is_error else "✅ "
        if not is_error and not message.startswith("✅"):
            prefix = "📌 "
        log_widget.insert("end", f"{prefix}{message}\n")
        log_widget.see("end")
    
    def select_encode_file(self):
        file = filedialog.askopenfilename(title="Выберите файл для кодирования")
        if file:
            self.encode_file_path.delete(0, "end")
            self.encode_file_path.insert(0, file)
    
    def select_encode_output(self):
        file = filedialog.asksaveasfilename(defaultextension=".eblan", filetypes=[("Eblan files", "*.eblan")])
        if file:
            self.encode_output_path.delete(0, "end")
            self.encode_output_path.insert(0, file)
    
    def select_decode_file(self):
        file = filedialog.askopenfilename(filetypes=[("Eblan files", "*.eblan")], title="Выберите .eblan файл")
        if file:
            self.decode_file_path.delete(0, "end")
            self.decode_file_path.insert(0, file)
    
    def select_decode_dir(self):
        directory = filedialog.askdirectory(title="Выберите папку для сохранения")
        if directory:
            self.decode_output_dir.delete(0, "end")
            self.decode_output_dir.insert(0, directory)
    
    def select_batch_dir(self):
        directory = filedialog.askdirectory(title="Выберите папку для пакетной обработки")
        if directory:
            self.batch_dir_path.delete(0, "end")
            self.batch_dir_path.insert(0, directory)
    
    def run_encode(self):
        input_file = self.encode_file_path.get()
        if not input_file:
            messagebox.showerror("Ошибка", "Выберите файл для кодирования!")
            return
        
        def task():
            self.encode_button.configure(state="disabled", text="⏳ Кодирую...")
            self.encode_progress.set(0.5)
            self.encode_log.delete("1.0", "end")
            
            try:
                output_file = self.encode_output_path.get() or None
                compress = self.compress_var.get()
                
                self.log_message(self.encode_log, f"Файл: {input_file}")
                self.log_message(self.encode_log, f"Сжатие: {'Да' if compress else 'Нет'}")
                
                result_path, orig_size, eblan_size, md5 = EblanConverter.encode(input_file, output_file, compress)
                
                self.encode_progress.set(1)
                self.log_message(self.encode_log, f"Сохранён: {result_path}")
                self.log_message(self.encode_log, f"Размер оригинал: {orig_size:,} байт")
                self.log_message(self.encode_log, f"Размер .eblan: {eblan_size:,} байт")
                self.log_message(self.encode_log, f"MD5: {md5}")
                self.log_message(self.encode_log, "ГОТОВО! Файл закодирован успешно.")
                
                messagebox.showinfo("Успех", f"Файл закодирован!\n{result_path}")
                
            except Exception as e:
                self.encode_progress.set(0)
                self.log_message(self.encode_log, str(e), is_error=True)
                messagebox.showerror("Ошибка", str(e))
            finally:
                self.encode_button.configure(state="normal", text="🚀 ЗАКОДИРОВАТЬ")
                self.encode_progress.set(0)
        
        threading.Thread(target=task, daemon=True).start()
    
    def run_decode(self):
        input_file = self.decode_file_path.get()
        if not input_file:
            messagebox.showerror("Ошибка", "Выберите .eblan файл для декодирования!")
            return
        
        def task():
            self.decode_button.configure(state="disabled", text="⏳ Декодирую...")
            self.decode_progress.set(0.5)
            self.decode_log.delete("1.0", "end")
            
            try:
                output_dir = self.decode_output_dir.get() or None
                verify = self.verify_var.get()
                
                self.log_message(self.decode_log, f"Файл: {input_file}")
                self.log_message(self.decode_log, f"Проверка MD5: {'Да' if verify else 'Нет'}")
                
                result_path, orig_size, restored_size, md5 = EblanConverter.decode(input_file, output_dir, verify)
                
                self.decode_progress.set(1)
                self.log_message(self.decode_log, f"Восстановлен: {result_path}")
                self.log_message(self.decode_log, f"Ожидаемый размер: {orig_size:,} байт")
                self.log_message(self.decode_log, f"Восстановлено: {restored_size:,} байт")
                self.log_message(self.decode_log, f"MD5: {md5}")
                self.log_message(self.decode_log, "ГОТОВО! Файл успешно декодирован.")
                
                messagebox.showinfo("Успех", f"Файл декодирован!\n{result_path}")
                
            except Exception as e:
                self.decode_progress.set(0)
                self.log_message(self.decode_log, str(e), is_error=True)
                messagebox.showerror("Ошибка", str(e))
            finally:
                self.decode_button.configure(state="normal", text="🔓 ДЕКОДИРОВАТЬ")
                self.decode_progress.set(0)
        
        threading.Thread(target=task, daemon=True).start()
    
    def update_batch_progress(self, current, total, filename, mode):
        percent = current / total if total > 0 else 0
        self.batch_progress.set(percent)
        action = "Кодирую" if mode == "encode" else "Декодирую"
        self.batch_status.configure(text=f"{action}: {current}/{total} - {os.path.basename(filename)}")
        
        # Логируем каждый файл
        self.batch_log.insert("end", f"📌 {action}: {os.path.basename(filename)}\n")
        self.batch_log.see("end")
        self.window.update_idletasks()
    
    def run_batch(self):
        directory = self.batch_dir_path.get()
        if not directory:
            messagebox.showerror("Ошибка", "Выберите директорию для обработки!")
            return
        
        mode = self.batch_mode.get()
        recursive = self.recursive_var.get()
        
        def task():
            self.batch_button.configure(state="disabled", text="⏳ Обработка...")
            self.batch_progress.set(0)
            self.batch_log.delete("1.0", "end")
            self.batch_status.configure(text="Обработка...")
            
            try:
                if "В .eblan" in mode:
                    compress = self.batch_compress_var.get()
                    self.batch_log.insert("end", f"📦 Пакетное кодирование: {directory}\n")
                    self.batch_log.insert("end", f"Рекурсивно: {'Да' if recursive else 'Нет'}\n")
                    self.batch_log.insert("end", f"Сжатие: {'Да' if compress else 'Нет'}\n\n")
                    
                    success, fail, results = EblanConverter.batch_encode(
                        directory, recursive, compress,
                        callback=lambda c, t, f, m: self.update_batch_progress(c, t, f, m)
                    )
                else:
                    verify = True
                    self.batch_log.insert("end", f"📂 Пакетное декодирование: {directory}\n")
                    self.batch_log.insert("end", f"Рекурсивно: {'Да' if recursive else 'Нет'}\n\n")
                    
                    success, fail, results = EblanConverter.batch_decode(
                        directory, recursive, verify,
                        callback=lambda c, t, f, m: self.update_batch_progress(c, t, f, m)
                    )
                
                self.batch_progress.set(1)
                self.batch_log.insert("end", f"\n{'='*50}\n")
                self.batch_log.insert("end", f"✅ Успешно: {success}\n")
                if fail > 0:
                    self.batch_log.insert("end", f"❌ Ошибок: {fail}\n")
                    for name, ok, msg in results:
                        if not ok:
                            self.batch_log.insert("end", f"   • {os.path.basename(name)}: {msg}\n")
                
                self.batch_status.configure(text=f"Готово! Успешно: {success}, Ошибок: {fail}")
                messagebox.showinfo("Готово", f"Пакетная обработка завершена!\nУспешно: {success}\nОшибок: {fail}")
                
            except Exception as e:
                self.batch_status.configure(text="Ошибка!")
                self.batch_log.insert("end", f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {str(e)}\n")
                messagebox.showerror("Ошибка", str(e))
            finally:
                self.batch_button.configure(state="normal", text="▶️ ЗАПУСТИТЬ ПАКЕТНУЮ ОБРАБОТКУ")
                self.batch_progress.set(0)
        
        threading.Thread(target=task, daemon=True).start()
    
    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    app = EblanGUI()
    app.run()