"""
画像圧縮処理モジュール
"""
import os
from pathlib import Path
from typing import Tuple, Optional
from PIL import Image
import pillow_heif

# WebP/HEIF対応の登録
pillow_heif.register_heif_opener()


class ImageCompressor:
    """画像圧縮クラス"""

    # Webサイト表示に適した圧縮品質のデフォルト値
    DEFAULT_QUALITY = {
        'jpg': 85,  # JPEGは85%で良好な品質とファイルサイズのバランス
        'png': 85,  # PNGも同様
        'webp': 85  # WebPも85%が適切
    }

    # サポートする画像形式
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.webp'}

    def __init__(self, quality_jpg: int = None, quality_png: int = None, quality_webp: int = None):
        """
        初期化

        Args:
            quality_jpg: JPEGの品質 (1-100)
            quality_png: PNGの品質 (1-100)
            quality_webp: WebPの品質 (1-100)
        """
        self.quality_jpg = quality_jpg if quality_jpg is not None else self.DEFAULT_QUALITY['jpg']
        self.quality_png = quality_png if quality_png is not None else self.DEFAULT_QUALITY['png']
        self.quality_webp = quality_webp if quality_webp is not None else self.DEFAULT_QUALITY['webp']

    def is_supported_image(self, file_path: str) -> bool:
        """
        サポートされている画像形式かチェック

        Args:
            file_path: ファイルパス

        Returns:
            サポートされている場合True
        """
        ext = Path(file_path).suffix.lower()
        return ext in self.SUPPORTED_FORMATS

    def generate_output_path(self, input_path: str, output_mode: str, custom_folder: str = "output", output_format: str = "keep") -> str:
        """
        出力パスを生成

        Args:
            input_path: 入力ファイルパス
            output_mode: 出力モード ("overwrite", "same_dir", "desktop")
            custom_folder: カスタムフォルダ名（output_mode="desktop"の場合）
            output_format: 出力形式 ("keep", "jpg", "png", "webp")

        Returns:
            出力ファイルパス
        """
        path = Path(input_path)

        # 出力形式に応じて拡張子を決定
        if output_format == "keep":
            new_suffix = path.suffix
        elif output_format == "jpg":
            new_suffix = ".jpg"
        elif output_format == "png":
            new_suffix = ".png"
        elif output_format == "webp":
            new_suffix = ".webp"
        else:
            new_suffix = path.suffix

        if output_mode == "overwrite":
            # 元ファイルを上書き（形式変換時は別名になる）
            if output_format != "keep" and new_suffix != path.suffix:
                # 形式変換時は元ファイル名+新拡張子
                return str(path.parent / f"{path.stem}{new_suffix}")
            return input_path

        elif output_mode == "same_dir":
            # 同じ場所に_compressedサフィックス付きで保存
            stem = path.stem
            parent = path.parent
            return str(parent / f"{stem}_compressed{new_suffix}")

        elif output_mode == "desktop":
            # デスクトップの指定フォルダに保存
            desktop = Path.home() / "Desktop"
            output_dir = desktop / custom_folder
            output_dir.mkdir(parents=True, exist_ok=True)
            return str(output_dir / f"{path.stem}{new_suffix}")

        else:
            # デフォルトは同じ場所に別名保存
            return self.generate_output_path(input_path, "same_dir", custom_folder, output_format)

    def compress_image(self, input_path: str, output_path: str = None, output_format: str = "keep") -> Tuple[bool, str, Optional[int], int, int]:
        """
        画像を圧縮

        Args:
            input_path: 入力ファイルパス
            output_path: 出力ファイルパス (Noneの場合は_compressedサフィックス付きで保存)
            output_format: 出力形式 ("keep", "jpg", "png", "webp")

        Returns:
            (成功フラグ, メッセージ, 圧縮率%, 元のサイズ(bytes), 圧縮後のサイズ(bytes))
        """
        try:
            # ファイルの存在確認
            if not os.path.exists(input_path):
                return False, f"ファイルが見つかりません: {input_path}", None, 0, 0

            # サポート形式チェック
            if not self.is_supported_image(input_path):
                ext = Path(input_path).suffix.lower()
                return False, f"サポートされていない形式です: {ext}", None, 0, 0

            # 元のファイルサイズ
            original_size = os.path.getsize(input_path)

            # 画像を開く
            img = Image.open(input_path)

            # RGBAモードの場合、背景を白にしてRGBに変換（JPEGの場合）
            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                # 透明度を持つ画像の処理
                if output_path is None or Path(output_path).suffix.lower() in ['.jpg', '.jpeg']:
                    # 白背景を作成
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background

            # 出力パスが指定されていない場合は同じ場所に別名保存
            if output_path is None:
                output_path = self.generate_output_path(input_path, "same_dir", "output", output_format)

            # 出力ディレクトリの作成
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)

            # 拡張子に応じて圧縮（メタ情報を削除）
            ext = Path(output_path).suffix.lower()

            # デバッグ: 使用する品質設定を出力
            print(f"[DEBUG] 圧縮処理: {Path(input_path).name}")
            print(f"[DEBUG] JPEG品質={self.quality_jpg}, PNG品質={self.quality_png}, WebP品質={self.quality_webp}")

            if ext in ['.jpg', '.jpeg']:
                # Exif情報を削除してJPEG保存
                print(f"[DEBUG] JPEG形式で保存: quality={self.quality_jpg}")
                img.save(output_path, 'JPEG', quality=self.quality_jpg, optimize=True, exif=b'')
            elif ext == '.png':
                # PNGの場合、品質が低い場合はWebPに変換してから再度PNGに戻す
                # （色数を減らして容量削減）
                print(f"[DEBUG] PNG形式で保存: quality={self.quality_png}")
                if self.quality_png < 90:
                    # 品質を下げるために、まず縮小してから元のサイズに戻す手法を使う
                    # または色数を減らす（quantize）
                    if img.mode in ('RGBA', 'LA'):
                        # 透明度がある場合はそのまま保存
                        print(f"[DEBUG] PNG透明度あり: 通常保存")
                        img.save(output_path, 'PNG', compress_level=9, optimize=True)
                    else:
                        # 透明度がない場合は色数を減らす
                        # 品質に応じて色数を調整 (quality 1-100 → colors 16-256)
                        colors = max(16, int(self.quality_png * 2.56))
                        print(f"[DEBUG] PNG色数削減: {colors}色")
                        img = img.convert('P', palette=Image.ADAPTIVE, colors=colors)
                        img.save(output_path, 'PNG', compress_level=9, optimize=True)
                else:
                    # 品質90以上の場合は通常の圧縮
                    print(f"[DEBUG] PNG高品質: 通常保存")
                    img.save(output_path, 'PNG', compress_level=9, optimize=True)
            elif ext == '.webp':
                # WebPでもExif情報を削除
                print(f"[DEBUG] WebP形式で保存: quality={self.quality_webp}")
                img.save(output_path, 'WEBP', quality=self.quality_webp, method=6, exif=b'')

            # 圧縮後のファイルサイズ
            compressed_size = os.path.getsize(output_path)

            # 圧縮率を計算
            compression_ratio = int((1 - compressed_size / original_size) * 100) if original_size > 0 else 0

            # ファイルサイズの表示
            original_size_mb = original_size / 1024 / 1024
            compressed_size_mb = compressed_size / 1024 / 1024

            message = f"圧縮完了: {Path(input_path).name}\n"
            message += f"元のサイズ: {original_size_mb:.2f} MB\n"
            message += f"圧縮後: {compressed_size_mb:.2f} MB ({compression_ratio}% 削減)\n"
            message += f"保存先: {output_path}"

            return True, message, compression_ratio, original_size, compressed_size

        except Exception as e:
            return False, f"エラー: {str(e)}", None, 0, 0

    def compress_directory(self, input_dir: str, output_dir: str = None, output_format: str = "keep") -> Tuple[int, int, str, int, int]:
        """
        ディレクトリ内の画像を一括圧縮

        Args:
            input_dir: 入力ディレクトリ
            output_dir: 出力ディレクトリ (Noneの場合は上書き)
            output_format: 出力形式 ("keep", "jpg", "png", "webp")

        Returns:
            (成功数, 失敗数, 結果メッセージ, 元のサイズ合計, 圧縮後のサイズ合計)
        """
        success_count = 0
        fail_count = 0
        messages = []
        total_original_size = 0
        total_compressed_size = 0

        # ディレクトリの存在確認
        if not os.path.isdir(input_dir):
            return 0, 1, f"ディレクトリが見つかりません: {input_dir}", 0, 0

        # 再帰的にファイルを取得
        for root, dirs, files in os.walk(input_dir):
            for file in files:
                input_path = os.path.join(root, file)

                # サポートされている画像形式のみ処理
                if self.is_supported_image(input_path):
                    # 出力パスの決定
                    if output_dir is None:
                        output_path = input_path
                    else:
                        # 相対パスを保持し、形式変換を考慮
                        rel_path = os.path.relpath(input_path, input_dir)
                        base_path = os.path.join(output_dir, rel_path)

                        # 形式変換する場合は拡張子を変更
                        if output_format != "keep":
                            base_path = Path(base_path)
                            if output_format == "jpg":
                                output_path = str(base_path.with_suffix('.jpg'))
                            elif output_format == "png":
                                output_path = str(base_path.with_suffix('.png'))
                            elif output_format == "webp":
                                output_path = str(base_path.with_suffix('.webp'))
                        else:
                            output_path = base_path

                    # 圧縮実行
                    success, message, ratio, orig_size, comp_size = self.compress_image(input_path, output_path, output_format)

                    if success:
                        success_count += 1
                        total_original_size += orig_size
                        total_compressed_size += comp_size
                        messages.append(f"✓ {message}")
                    else:
                        fail_count += 1
                        messages.append(f"✗ {message}")

        # 結果サマリー
        summary = f"\n処理完了: 成功 {success_count}件, 失敗 {fail_count}件\n"
        summary += "\n".join(messages)

        return success_count, fail_count, summary, total_original_size, total_compressed_size
