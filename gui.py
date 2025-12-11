"""
GUI実装モジュール
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import os
import json
from pathlib import Path
from compressor import ImageCompressor
import threading


class ImageCompressorGUI:
    """画像圧縮ツールのGUI"""

    def __init__(self, root):
        """初期化"""
        self.root = root
        self.root.title("画像圧縮ツール")
        self.root.geometry("800x680")
        self.root.resizable(True, True)

        # 設定ファイルのパス
        self.config_file = Path.home() / ".imgoptim_config.json"

        # 圧縮設定のデフォルト値
        self.quality_jpg = tk.IntVar(value=ImageCompressor.DEFAULT_QUALITY['jpg'])
        self.quality_png = tk.IntVar(value=ImageCompressor.DEFAULT_QUALITY['png'])
        self.quality_webp = tk.IntVar(value=ImageCompressor.DEFAULT_QUALITY['webp'])
        self.use_custom_quality = tk.BooleanVar(value=False)

        # 出力設定のデフォルト値
        self.output_mode = tk.StringVar(value="same_dir")
        self.custom_folder_name = tk.StringVar(value="output")

        # 出力形式設定
        self.output_format = tk.StringVar(value="keep")  # keep, jpg, png, webp

        # 処理中フラグ
        self.is_processing = False

        # ドロップされたファイルリスト
        self.dropped_files = []

        # 設定を読み込み
        self._load_settings()

        self._setup_ui()

        # 終了時に設定を保存
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _setup_ui(self):
        """UI構築"""
        # タイトル
        title_frame = ttk.Frame(self.root, padding="10")
        title_frame.pack(fill=tk.X)

        title_label = ttk.Label(
            title_frame,
            text="画像圧縮ツール",
            font=("Meiryo UI", 16, "bold")
        )
        title_label.pack()

        subtitle_label = ttk.Label(
            title_frame,
            text="ファイルまたはフォルダをドラッグ&ドロップしてください",
            font=("Meiryo UI", 10)
        )
        subtitle_label.pack()

        # ドロップエリア
        drop_frame = ttk.LabelFrame(self.root, text="ドロップエリア", padding="20")
        drop_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.drop_area = tk.Label(
            drop_frame,
            text="📁\n\nここにファイルまたは\nフォルダをドロップ",
            font=("Meiryo UI", 12),
            bg="#f0f0f0",
            relief=tk.SUNKEN,
            bd=2
        )
        self.drop_area.pack(fill=tk.BOTH, expand=True)

        # ドラッグ&ドロップの設定
        self.drop_area.drop_target_register(DND_FILES)
        self.drop_area.dnd_bind('<<Drop>>', self._on_drop)

        # 設定エリア（2カラムレイアウト）
        settings_container = ttk.Frame(self.root)
        settings_container.pack(fill=tk.X, padx=10, pady=5)

        # 左カラム：出力設定
        output_frame = ttk.LabelFrame(settings_container, text="出力設定", padding="10")
        output_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        ttk.Radiobutton(
            output_frame,
            text="元ファイルを上書き",
            variable=self.output_mode,
            value="overwrite"
        ).pack(anchor=tk.W, pady=1)

        ttk.Radiobutton(
            output_frame,
            text="同じ場所に別名保存",
            variable=self.output_mode,
            value="same_dir"
        ).pack(anchor=tk.W, pady=1)

        ttk.Radiobutton(
            output_frame,
            text="デスクトップに保存:",
            variable=self.output_mode,
            value="desktop"
        ).pack(anchor=tk.W, pady=1)

        self.folder_entry = ttk.Entry(
            output_frame,
            textvariable=self.custom_folder_name,
            width=20
        )
        self.folder_entry.pack(anchor=tk.W, padx=(20, 0), pady=1)

        # 右カラム：圧縮設定
        options_frame = ttk.LabelFrame(settings_container, text="圧縮設定", padding="10")
        options_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))

        # 出力形式選択
        format_frame = ttk.Frame(options_frame)
        format_frame.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(format_frame, text="出力形式:", font=("Meiryo UI", 9, "bold")).pack(anchor=tk.W)

        format_options = ttk.Frame(format_frame)
        format_options.pack(fill=tk.X, padx=(10, 0))

        ttk.Radiobutton(
            format_options,
            text="形式維持",
            variable=self.output_format,
            value="keep"
        ).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Radiobutton(
            format_options,
            text="JPEG",
            variable=self.output_format,
            value="jpg"
        ).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Radiobutton(
            format_options,
            text="PNG",
            variable=self.output_format,
            value="png"
        ).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Radiobutton(
            format_options,
            text="WebP",
            variable=self.output_format,
            value="webp"
        ).pack(side=tk.LEFT)

        # 区切り線
        ttk.Separator(options_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)

        # カスタム品質の有効/無効
        custom_check = ttk.Checkbutton(
            options_frame,
            text="カスタム圧縮率を使用",
            variable=self.use_custom_quality,
            command=self._toggle_custom_quality
        )
        custom_check.pack(anchor=tk.W, pady=1)

        # 品質設定フレーム
        self.quality_frame = ttk.Frame(options_frame)
        self.quality_frame.pack(fill=tk.X, pady=2)

        # JPEG品質
        jpg_frame = ttk.Frame(self.quality_frame)
        jpg_frame.pack(fill=tk.X, pady=1)
        ttk.Label(jpg_frame, text="JPEG:", width=7).pack(side=tk.LEFT)
        self.jpg_spinbox = ttk.Spinbox(
            jpg_frame,
            from_=1,
            to=100,
            textvariable=self.quality_jpg,
            width=5,
            justify=tk.CENTER
        )
        self.jpg_spinbox.pack(side=tk.LEFT, padx=3)

        # PNG品質
        png_frame = ttk.Frame(self.quality_frame)
        png_frame.pack(fill=tk.X, pady=1)
        ttk.Label(png_frame, text="PNG:", width=7).pack(side=tk.LEFT)
        self.png_spinbox = ttk.Spinbox(
            png_frame,
            from_=1,
            to=100,
            textvariable=self.quality_png,
            width=5,
            justify=tk.CENTER
        )
        self.png_spinbox.pack(side=tk.LEFT, padx=3)

        # WebP品質
        webp_frame = ttk.Frame(self.quality_frame)
        webp_frame.pack(fill=tk.X, pady=1)
        ttk.Label(webp_frame, text="WebP:", width=7).pack(side=tk.LEFT)
        self.webp_spinbox = ttk.Spinbox(
            webp_frame,
            from_=1,
            to=100,
            textvariable=self.quality_webp,
            width=5,
            justify=tk.CENTER
        )
        self.webp_spinbox.pack(side=tk.LEFT, padx=3)

        # 初期状態では無効化
        self._toggle_custom_quality()

        # ログエリア
        log_frame = ttk.LabelFrame(self.root, text="処理ログ", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=8,
            font=("Consolas", 9),
            wrap=tk.WORD
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # ボタンエリア
        button_frame = ttk.Frame(self.root, padding="5")
        button_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.execute_button = ttk.Button(
            button_frame,
            text="圧縮実行",
            command=self._execute_compression,
            state=tk.DISABLED
        )
        self.execute_button.pack(side=tk.LEFT, padx=5)

        self.clear_files_button = ttk.Button(
            button_frame,
            text="ファイルをクリア",
            command=self._clear_files,
            state=tk.DISABLED
        )
        self.clear_files_button.pack(side=tk.LEFT, padx=5)

        self.clear_log_button = ttk.Button(
            button_frame,
            text="ログクリア",
            command=self._clear_log
        )
        self.clear_log_button.pack(side=tk.LEFT, padx=5)

        # 初期メッセージ
        self._log("準備完了。ファイルまたはフォルダをドロップしてください。")

    def _load_settings(self):
        """設定を読み込み"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)

                # 圧縮設定を復元
                self.quality_jpg.set(config.get('quality_jpg', 85))
                self.quality_png.set(config.get('quality_png', 85))
                self.quality_webp.set(config.get('quality_webp', 85))
                self.use_custom_quality.set(config.get('use_custom_quality', False))

                # 出力設定を復元
                self.output_mode.set(config.get('output_mode', 'same_dir'))
                self.custom_folder_name.set(config.get('custom_folder_name', 'output'))
                self.output_format.set(config.get('output_format', 'keep'))

        except Exception as e:
            print(f"設定の読み込みに失敗: {e}")

    def _save_settings(self):
        """設定を保存"""
        try:
            config = {
                'quality_jpg': self.quality_jpg.get(),
                'quality_png': self.quality_png.get(),
                'quality_webp': self.quality_webp.get(),
                'use_custom_quality': self.use_custom_quality.get(),
                'output_mode': self.output_mode.get(),
                'custom_folder_name': self.custom_folder_name.get(),
                'output_format': self.output_format.get(),
            }

            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)

        except Exception as e:
            print(f"設定の保存に失敗: {e}")

    def _on_closing(self):
        """終了時の処理"""
        self._save_settings()
        self.root.destroy()

    def _toggle_custom_quality(self):
        """カスタム品質設定の有効/無効切り替え"""
        state = tk.NORMAL if self.use_custom_quality.get() else tk.DISABLED

        self.jpg_spinbox.config(state=state)
        self.png_spinbox.config(state=state)
        self.webp_spinbox.config(state=state)

    def _log(self, message: str):
        """ログ出力"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def _clear_log(self):
        """ログクリア"""
        self.log_text.delete(1.0, tk.END)

    def _clear_files(self):
        """ドロップされたファイルをクリア"""
        self.dropped_files = []
        self.execute_button.config(state=tk.DISABLED)
        self.clear_files_button.config(state=tk.DISABLED)
        self.drop_area.config(bg="#f0f0f0")
        self._log("ファイルリストをクリアしました。")

    def _on_drop(self, event):
        """ドロップイベント処理"""
        if self.is_processing:
            messagebox.showwarning("処理中", "現在処理中です。完了までお待ちください。")
            return

        # ドロップされたファイル/フォルダのパスを取得
        files = self.root.tk.splitlist(event.data)

        if not files:
            return

        # Tkinter特有の波括弧を削除
        files = [f.strip('{}') for f in files]

        # ファイルリストに追加
        self.dropped_files.extend(files)

        # ドロップエリアの色を変更
        self.drop_area.config(bg="#e0f0ff")

        # ボタンを有効化
        self.execute_button.config(state=tk.NORMAL)
        self.clear_files_button.config(state=tk.NORMAL)

        # ログに追加
        self._log(f"\n{len(files)}個のファイル/フォルダを追加しました:")
        for file in files:
            self._log(f"  - {file}")
        self._log(f"\n合計: {len(self.dropped_files)}個")
        self._log("「圧縮実行」ボタンを押して処理を開始してください。")

    def _execute_compression(self):
        """圧縮実行"""
        if not self.dropped_files:
            messagebox.showwarning("警告", "処理するファイルがありません。")
            return

        # 別スレッドで処理を実行
        thread = threading.Thread(target=self._process_files, args=(self.dropped_files[:],))
        thread.daemon = True
        thread.start()

    def _process_files(self, files):
        """ファイル処理（別スレッド実行）"""
        self.is_processing = True

        # ボタンを無効化
        self.execute_button.config(state=tk.DISABLED)
        self.clear_files_button.config(state=tk.DISABLED)

        self.drop_area.config(bg="#ffe0e0")
        self._log("\n" + "=" * 50)
        self._log("処理開始...")

        try:
            # 圧縮設定
            if self.use_custom_quality.get():
                # IntVarから整数型で取得
                jpg_quality = int(self.quality_jpg.get())
                png_quality = int(self.quality_png.get())
                webp_quality = int(self.quality_webp.get())

                compressor = ImageCompressor(
                    quality_jpg=jpg_quality,
                    quality_png=png_quality,
                    quality_webp=webp_quality
                )
                self._log(f"カスタム品質設定: JPEG={jpg_quality}, "
                         f"PNG={png_quality}, WebP={webp_quality}")
            else:
                compressor = ImageCompressor()
                self._log("デフォルト品質設定を使用（Webサイト表示最適化）")

            # 出力設定
            output_mode = self.output_mode.get()
            custom_folder = self.custom_folder_name.get()
            output_format = self.output_format.get()

            # 出力形式の表示
            format_names = {
                'keep': '形式維持',
                'jpg': 'JPEG',
                'png': 'PNG',
                'webp': 'WebP'
            }
            self._log(f"出力形式: {format_names.get(output_format, output_format)}")

            if output_mode == "overwrite":
                self._log("出力設定: 元ファイルを上書き")
            elif output_mode == "same_dir":
                self._log("出力設定: 同じ場所に別名で保存")
            elif output_mode == "desktop":
                self._log(f"出力設定: デスクトップの「{custom_folder}」フォルダに保存")

            total_success = 0
            total_fail = 0
            total_original_size = 0  # 合計元サイズ
            total_compressed_size = 0  # 合計圧縮後サイズ

            for file_path in files:
                # Tkinter特有の波括弧を削除
                file_path = file_path.strip('{}')

                self._log(f"\n処理対象: {file_path}")

                if os.path.isfile(file_path):
                    # ファイルの場合
                    if compressor.is_supported_image(file_path):
                        # 出力パスを生成
                        output_path = compressor.generate_output_path(
                            file_path,
                            output_mode,
                            custom_folder,
                            output_format
                        )
                        success, message, ratio, orig_size, comp_size = compressor.compress_image(
                            file_path,
                            output_path,
                            output_format
                        )
                        if success:
                            total_success += 1
                            total_original_size += orig_size
                            total_compressed_size += comp_size
                            self._log(f"✓ {message}")
                        else:
                            total_fail += 1
                            self._log(f"✗ {message}")
                    else:
                        self._log(f"スキップ: サポートされていない形式です")

                elif os.path.isdir(file_path):
                    # ディレクトリの場合
                    if output_mode == "overwrite":
                        output_dir = None  # 上書き
                    elif output_mode == "same_dir":
                        # 同じ場所に別名で保存の場合、ディレクトリ内で個別処理
                        output_dir = None  # compress_directoryは使わずに個別処理
                        # 再帰的にファイルを処理
                        for root, dirs, files_in_dir in os.walk(file_path):
                            for file in files_in_dir:
                                input_file = os.path.join(root, file)
                                if compressor.is_supported_image(input_file):
                                    output_path = compressor.generate_output_path(
                                        input_file,
                                        output_mode,
                                        custom_folder,
                                        output_format
                                    )
                                    success, message, ratio, orig_size, comp_size = compressor.compress_image(
                                        input_file,
                                        output_path,
                                        output_format
                                    )
                                    if success:
                                        total_success += 1
                                        total_original_size += orig_size
                                        total_compressed_size += comp_size
                                        self._log(f"✓ {message}")
                                    else:
                                        total_fail += 1
                                        self._log(f"✗ {message}")
                        continue  # 次のファイルへ
                    elif output_mode == "desktop":
                        # デスクトップのフォルダに保存
                        from pathlib import Path
                        desktop = Path.home() / "Desktop"
                        output_dir = str(desktop / custom_folder)

                    if output_dir is not None or output_mode == "overwrite":
                        success_count, fail_count, summary, orig_size, comp_size = compressor.compress_directory(
                            file_path,
                            output_dir,
                            output_format
                        )
                        total_success += success_count
                        total_fail += fail_count
                        total_original_size += orig_size
                        total_compressed_size += comp_size
                        self._log(summary)

                else:
                    self._log(f"エラー: パスが見つかりません")

            # 処理結果サマリー
            self._log("\n" + "=" * 50)
            self._log(f"全体の処理結果: 成功 {total_success}件, 失敗 {total_fail}件")

            # 全体の圧縮サイズ情報を表示
            if total_success > 0:
                total_original_mb = total_original_size / 1024 / 1024
                total_compressed_mb = total_compressed_size / 1024 / 1024
                total_reduction = int((1 - total_compressed_size / total_original_size) * 100) if total_original_size > 0 else 0

                self._log(f"\n合計元サイズ: {total_original_mb:.2f} MB")
                self._log(f"合計圧縮後: {total_compressed_mb:.2f} MB")
                self._log(f"合計削減量: {total_original_mb - total_compressed_mb:.2f} MB ({total_reduction}% 削減)")

            self._log("=" * 50)

            if total_fail == 0 and total_success > 0:
                msg = f"すべての画像を圧縮しました。\n\n成功: {total_success}件\n"
                msg += f"元のサイズ: {total_original_mb:.2f} MB\n"
                msg += f"圧縮後: {total_compressed_mb:.2f} MB\n"
                msg += f"削減量: {total_original_mb - total_compressed_mb:.2f} MB ({total_reduction}% 削減)"
                messagebox.showinfo("完了", msg)
            elif total_success > 0:
                msg = f"処理が完了しました。\n\n成功: {total_success}件\n失敗: {total_fail}件\n"
                msg += f"元のサイズ: {total_original_mb:.2f} MB\n"
                msg += f"圧縮後: {total_compressed_mb:.2f} MB\n"
                msg += f"削減量: {total_original_mb - total_compressed_mb:.2f} MB ({total_reduction}% 削減)"
                messagebox.showwarning("完了（一部エラー）", msg)
            else:
                messagebox.showerror("エラー", "画像の圧縮に失敗しました。")

        except Exception as e:
            self._log(f"\n予期しないエラー: {str(e)}")
            messagebox.showerror("エラー", f"予期しないエラーが発生しました:\n{str(e)}")

        finally:
            self.is_processing = False
            self.drop_area.config(bg="#f0f0f0")
            # ファイルリストをクリア
            self.dropped_files = []
            self.execute_button.config(state=tk.DISABLED)
            self.clear_files_button.config(state=tk.DISABLED)


def main():
    """メイン関数"""
    root = TkinterDnD.Tk()
    app = ImageCompressorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
