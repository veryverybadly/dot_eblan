# eblan_core.py
import os
import json
import hashlib
import base64
from pathlib import Path

EBLAN_MAGIC = b"EBLAN_V1\xFF"
EBLAN_EXT = ".eblan"

class EblanConverter:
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
            "encoder": "EblanConverter v1.0",
        }
        
        if compress:
            import zlib
            data = zlib.compress(data)
            header["compressed"] = True
            header["compression"] = "zlib"
        
        b64_data = base64.b64encode(data)
        header_json = json.dumps(header, indent=2, ensure_ascii=False)
        header_bytes = header_json.encode('utf-8')
        final_data = EBLAN_MAGIC + header_bytes + b'\x00' + b64_data
        
        if output_file is None:
            output_file = Path(input_file).stem + EBLAN_EXT
        
        with open(output_file, 'wb') as f:
            f.write(final_data)
        
        print(f"✅ Закодировано: {input_file} → {output_file}")
        return output_file
    
    @staticmethod
    def decode(eblan_file, output_dir=None, verify=True):
        if not os.path.exists(eblan_file):
            raise FileNotFoundError(f"Файл {eblan_file} не найден!")
        
        with open(eblan_file, 'rb') as f:
            data = f.read()
        
        if not data.startswith(EBLAN_MAGIC):
            raise ValueError("❌ Неверный формат .eblan")
        
        data = data[len(EBLAN_MAGIC):]
        sep_pos = data.find(b'\x00')
        if sep_pos == -1:
            raise ValueError("❌ Неверный формат .eblan (нет разделителя)")
        
        header_bytes = data[:sep_pos]
        b64_data = data[sep_pos+1:]
        
        try:
            header = json.loads(header_bytes.decode('utf-8'))
        except Exception as e:
            raise ValueError(f"❌ Ошибка парсинга заголовка: {e}")
        
        decoded_data = base64.b64decode(b64_data)
        
        if header.get("compressed"):
            import zlib
            decoded_data = zlib.decompress(decoded_data)
        
        if verify:
            calc_md5 = hashlib.md5(decoded_data).hexdigest()
            original_md5 = header.get("md5")
            if calc_md5 != original_md5:
                print(f"⚠️ MD5 не совпадает!")
        
        original_name = header.get("original_name", "restored_file")
        if output_dir:
            output_path = os.path.join(output_dir, original_name)
        else:
            output_path = original_name
        
        with open(output_path, 'wb') as f:
            f.write(decoded_data)
        
        print(f"✅ Декодировано: {eblan_file} → {output_path}")
        return output_path
    
    @staticmethod
    def batch_encode(directory, recursive=False):
        path = Path(directory)
        if not path.is_dir():
            raise NotADirectoryError(f"{directory} не директория")
        
        pattern = "**/*" if recursive else "*"
        files = [f for f in path.glob(pattern) if f.is_file() and f.suffix != EBLAN_EXT]
        
        for file in files:
            try:
                EblanConverter.encode(str(file))
                print(f"  ✅ {file}")
            except Exception as e:
                print(f"  ❌ {file}: {e}")
    
    @staticmethod
    def batch_decode(directory, recursive=False):
        path = Path(directory)
        if not path.is_dir():
            raise NotADirectoryError(f"{directory} не директория")
        
        pattern = f"**/*{EBLAN_EXT}" if recursive else f"*{EBLAN_EXT}"
        eblan_files = list(path.glob(pattern))
        
        for eblan_file in eblan_files:
            try:
                EblanConverter.decode(str(eblan_file))
                print(f"  ✅ {eblan_file}")
            except Exception as e:
                print(f"  ❌ {eblan_file}: {e}")