#!/usr/bin/env python3
"""
PDF Grid Merger - macOS GUI Application
여러 페이지로 나뉜 PDF 파일을 하나의 페이지로 병합하는 프로그램

사용법: python3 pdf_grid_merger.py
필요 패키지: pip3 install pypdf
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
import threading

# pypdf 설치 확인
try:
    from pypdf import PdfReader, PdfWriter, PageObject, Transformation
except ImportError:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "패키지 미설치",
        "pypdf 라이브러리가 설치되어 있지 않습니다.\n\n"
        "터미널에서 아래 명령어를 실행해주세요:\n"
        "pip3 install pypdf"
    )
    sys.exit(1)


class PDFGridMergerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF Grid Merger")
        self.root.resizable(True, True)

        # 윈도우 크기 및 위치
        window_width = 640
        window_height = 720
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.minsize(560, 640)

        # 상태 변수
        self.pdf_path = tk.StringVar(value="")
        self.cols_var = tk.IntVar(value=3)
        self.rows_var = tk.IntVar(value=4)
        self.order_var = tk.StringVar(value="lr_tb")  # 좌→우, 위→아래
        self.total_pages = 0
        self.page_width = 0.0
        self.page_height = 0.0

        # macOS 스타일 설정
        self._setup_styles()

        # UI 구성
        self._build_ui()

    def _setup_styles(self):
        """macOS 느낌의 스타일 설정"""
        style = ttk.Style()
        style.theme_use("aqua" if "aqua" in style.theme_names() else "clam")

        style.configure("Title.TLabel", font=("SF Pro Display", 18, "bold"))
        style.configure("Subtitle.TLabel", font=("SF Pro Text", 11), foreground="#666666")
        style.configure("Section.TLabel", font=("SF Pro Text", 13, "bold"))
        style.configure("Info.TLabel", font=("SF Pro Text", 11))
        style.configure("Status.TLabel", font=("SF Pro Text", 11), foreground="#888888")
        style.configure("Warning.TLabel", font=("SF Pro Text", 11), foreground="#CC6600")

        style.configure("Action.TButton", font=("SF Pro Text", 13))

    def _build_ui(self):
        """전체 UI 구성"""
        # 메인 컨테이너
        main_frame = ttk.Frame(self.root, padding=24)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 제목
        ttk.Label(main_frame, text="PDF Grid Merger", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            main_frame,
            text="여러 페이지의 PDF를 하나의 페이지로 병합합니다",
            style="Subtitle.TLabel"
        ).pack(anchor=tk.W, pady=(2, 16))

        # 구분선
        ttk.Separator(main_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 16))

        # ── 1. 파일 선택 ──
        self._build_file_section(main_frame)

        # ── 2. 그리드 설정 ──
        self._build_grid_section(main_frame)

        # ── 3. 배치 순서 ──
        self._build_order_section(main_frame)

        # ── 4. 미리보기 ──
        self._build_preview_section(main_frame)

        # ── 5. 실행 버튼 & 상태 ──
        self._build_action_section(main_frame)

    def _build_file_section(self, parent):
        """파일 선택 영역"""
        ttk.Label(parent, text="📄 PDF 파일", style="Section.TLabel").pack(anchor=tk.W, pady=(0, 6))

        file_frame = ttk.Frame(parent)
        file_frame.pack(fill=tk.X, pady=(0, 4))

        self.file_entry = ttk.Entry(file_frame, textvariable=self.pdf_path, state="readonly")
        self.file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        ttk.Button(file_frame, text="파일 선택…", command=self._select_file).pack(side=tk.RIGHT)

        # 파일 정보 표시
        self.info_label = ttk.Label(parent, text="파일을 선택해주세요", style="Status.TLabel")
        self.info_label.pack(anchor=tk.W, pady=(0, 16))

    def _build_grid_section(self, parent):
        """그리드 설정 영역"""
        ttk.Label(parent, text="📐 그리드 설정", style="Section.TLabel").pack(anchor=tk.W, pady=(0, 6))

        grid_frame = ttk.Frame(parent)
        grid_frame.pack(fill=tk.X, pady=(0, 4))

        # 열 수
        ttk.Label(grid_frame, text="열 (Columns):", style="Info.TLabel").pack(side=tk.LEFT)
        cols_spin = ttk.Spinbox(
            grid_frame, from_=1, to=20, width=5,
            textvariable=self.cols_var, command=self._on_grid_changed
        )
        cols_spin.pack(side=tk.LEFT, padx=(4, 20))
        cols_spin.bind("<KeyRelease>", lambda e: self._on_grid_changed())

        # 행 수
        ttk.Label(grid_frame, text="행 (Rows):", style="Info.TLabel").pack(side=tk.LEFT)
        rows_spin = ttk.Spinbox(
            grid_frame, from_=1, to=20, width=5,
            textvariable=self.rows_var, command=self._on_grid_changed
        )
        rows_spin.pack(side=tk.LEFT, padx=(4, 0))
        rows_spin.bind("<KeyRelease>", lambda e: self._on_grid_changed())

        # 그리드 용량 정보
        self.grid_info_label = ttk.Label(parent, text="총 슬롯: 12칸", style="Status.TLabel")
        self.grid_info_label.pack(anchor=tk.W, pady=(2, 16))

    def _build_order_section(self, parent):
        """배치 순서 선택 영역"""
        ttk.Label(parent, text="🔄 배치 순서", style="Section.TLabel").pack(anchor=tk.W, pady=(0, 6))

        order_frame = ttk.Frame(parent)
        order_frame.pack(fill=tk.X, pady=(0, 16))

        ttk.Radiobutton(
            order_frame, text="좌→우, 위→아래",
            variable=self.order_var, value="lr_tb",
            command=self._on_grid_changed
        ).pack(side=tk.LEFT, padx=(0, 20))

        ttk.Radiobutton(
            order_frame, text="위→아래, 좌→우",
            variable=self.order_var, value="tb_lr",
            command=self._on_grid_changed
        ).pack(side=tk.LEFT)

    def _build_preview_section(self, parent):
        """미리보기 영역"""
        ttk.Label(parent, text="👁 배치 미리보기", style="Section.TLabel").pack(anchor=tk.W, pady=(0, 6))

        # Canvas 프레임
        preview_frame = ttk.Frame(parent, relief="solid", borderwidth=1)
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 16))

        self.preview_canvas = tk.Canvas(
            preview_frame, bg="#F5F5F5", highlightthickness=0, height=180
        )
        self.preview_canvas.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        # 초기 미리보기
        self._update_preview()

    def _build_action_section(self, parent):
        """실행 버튼 및 상태 영역"""
        # 상태 메시지
        self.status_label = ttk.Label(parent, text="", style="Status.TLabel")
        self.status_label.pack(anchor=tk.W, pady=(0, 4))

        # 프로그레스바
        self.progress = ttk.Progressbar(parent, mode="indeterminate", length=200)

        # 실행 버튼
        self.merge_btn = ttk.Button(
            parent, text="병합 실행", style="Action.TButton",
            command=self._start_merge
        )
        self.merge_btn.pack(fill=tk.X, ipady=6)

    # ──────────────── 이벤트 핸들러 ────────────────

    def _select_file(self):
        """PDF 파일 선택"""
        path = filedialog.askopenfilename(
            title="PDF 파일 선택",
            filetypes=[("PDF 파일", "*.pdf"), ("모든 파일", "*.*")]
        )
        if not path:
            return

        try:
            reader = PdfReader(path)
            self.total_pages = len(reader.pages)

            if self.total_pages == 0:
                messagebox.showwarning("경고", "페이지가 없는 PDF 파일입니다.")
                return

            page = reader.pages[0]
            self.page_width = float(page.mediabox.width)
            self.page_height = float(page.mediabox.height)

            self.pdf_path.set(path)

            # 포인트 → cm 변환 (1pt = 0.0352778cm)
            w_cm = self.page_width * 0.0352778
            h_cm = self.page_height * 0.0352778

            self.info_label.config(
                text=f"총 {self.total_pages}페이지  |  "
                     f"페이지 크기: {self.page_width:.0f} × {self.page_height:.0f} pt "
                     f"({w_cm:.1f} × {h_cm:.1f} cm)",
                style="Info.TLabel"
            )
            self._on_grid_changed()

        except Exception as e:
            messagebox.showerror("오류", f"PDF 파일을 읽을 수 없습니다.\n\n{e}")

    def _on_grid_changed(self):
        """그리드 설정 변경 시"""
        try:
            cols = self.cols_var.get()
            rows = self.rows_var.get()
        except (tk.TclError, ValueError):
            return

        if cols < 1 or rows < 1:
            return

        total_slots = cols * rows
        info_text = f"총 슬롯: {total_slots}칸"

        if self.total_pages > 0:
            if self.total_pages > total_slots:
                info_text += f"  ⚠️ {self.total_pages - total_slots}페이지 초과 (무시됨)"
                self.grid_info_label.config(style="Warning.TLabel")
            elif self.total_pages < total_slots:
                info_text += f"  ({total_slots - self.total_pages}칸 빈 공간)"
                self.grid_info_label.config(style="Status.TLabel")
            else:
                info_text += "  ✅ 딱 맞음"
                self.grid_info_label.config(style="Info.TLabel")

        self.grid_info_label.config(text=info_text)
        self._update_preview()

    def _update_preview(self):
        """미리보기 캔버스 갱신"""
        canvas = self.preview_canvas
        canvas.delete("all")

        try:
            cols = self.cols_var.get()
            rows = self.rows_var.get()
        except (tk.TclError, ValueError):
            return

        if cols < 1 or rows < 1:
            return

        canvas.update_idletasks()
        cw = canvas.winfo_width() or 580
        ch = canvas.winfo_height() or 180

        padding = 16
        avail_w = cw - padding * 2
        avail_h = ch - padding * 2

        cell_w = avail_w / cols
        cell_h = avail_h / rows

        # 종횡비 유지
        if self.page_width > 0 and self.page_height > 0:
            page_ratio = self.page_width / self.page_height
            cell_ratio = cell_w / cell_h
            if cell_ratio > page_ratio:
                cell_w = cell_h * page_ratio
            else:
                cell_h = cell_w / page_ratio

        # 중앙 정렬
        total_w = cell_w * cols
        total_h = cell_h * rows
        offset_x = (cw - total_w) / 2
        offset_y = (ch - total_h) / 2

        for r in range(rows):
            for c in range(cols):
                # 배치 순서에 따른 페이지 번호 계산
                if self.order_var.get() == "lr_tb":
                    page_num = r * cols + c + 1
                else:
                    page_num = c * rows + r + 1

                x1 = offset_x + c * cell_w
                y1 = offset_y + r * cell_h
                x2 = x1 + cell_w - 2
                y2 = y1 + cell_h - 2

                has_page = (self.total_pages == 0) or (page_num <= self.total_pages)

                if has_page:
                    fill = "#FFFFFF"
                    outline = "#AAAAAA"
                    text_color = "#333333"
                else:
                    fill = "#EEEEEE"
                    outline = "#CCCCCC"
                    text_color = "#BBBBBB"

                canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=1)

                font_size = max(8, min(14, int(min(cell_w, cell_h) / 3)))
                canvas.create_text(
                    (x1 + x2) / 2, (y1 + y2) / 2,
                    text=str(page_num),
                    font=("SF Pro Text", font_size),
                    fill=text_color
                )

    def _start_merge(self):
        """병합 시작"""
        # 유효성 검사
        if not self.pdf_path.get():
            messagebox.showwarning("경고", "PDF 파일을 먼저 선택해주세요.")
            return

        try:
            cols = self.cols_var.get()
            rows = self.rows_var.get()
        except (tk.TclError, ValueError):
            messagebox.showwarning("경고", "열과 행에 올바른 숫자를 입력해주세요.")
            return

        if cols < 1 or rows < 1:
            messagebox.showwarning("경고", "열과 행은 1 이상이어야 합니다.")
            return

        total_slots = cols * rows
        if self.total_pages > total_slots:
            proceed = messagebox.askyesno(
                "페이지 초과",
                f"PDF는 {self.total_pages}페이지이지만 "
                f"그리드는 {total_slots}칸입니다.\n\n"
                f"초과 {self.total_pages - total_slots}페이지는 무시됩니다.\n"
                f"계속하시겠습니까?"
            )
            if not proceed:
                return

        # 저장 경로
        input_name = os.path.splitext(os.path.basename(self.pdf_path.get()))[0]
        default_name = f"{input_name}_merged.pdf"

        output_path = filedialog.asksaveasfilename(
            title="저장 위치 선택",
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF 파일", "*.pdf")]
        )
        if not output_path:
            return

        # UI 비활성화
        self.merge_btn.config(state="disabled")
        self.progress.pack(fill=tk.X, pady=(0, 8))
        self.progress.start(10)
        self.status_label.config(text="병합 진행 중…")

        # 백그라운드 스레드에서 실행
        thread = threading.Thread(
            target=self._do_merge,
            args=(self.pdf_path.get(), output_path, cols, rows),
            daemon=True
        )
        thread.start()

    def _do_merge(self, input_path, output_path, cols, rows):
        """실제 병합 로직 (백그라운드 스레드)"""
        try:
            reader = PdfReader(input_path)
            pw = float(reader.pages[0].mediabox.width)
            ph = float(reader.pages[0].mediabox.height)

            final_w = pw * cols
            final_h = ph * rows

            merged_page = PageObject.create_blank_page(width=final_w, height=final_h)

            total_slots = cols * rows
            pages_to_place = min(len(reader.pages), total_slots)

            for idx in range(pages_to_place):
                page = reader.pages[idx]

                if self.order_var.get() == "lr_tb":
                    col = idx % cols
                    row = idx // cols
                else:
                    col = idx // rows
                    row = idx % rows

                tx = col * pw
                ty = (rows - 1 - row) * ph

                transformation = Transformation().translate(tx, ty)
                merged_page.merge_transformed_page(page, transformation)

            writer = PdfWriter()
            writer.add_page(merged_page)

            with open(output_path, "wb") as f:
                writer.write(f)

            # UI 업데이트 (메인 스레드)
            self.root.after(0, self._on_merge_complete, output_path, final_w, final_h)

        except Exception as e:
            self.root.after(0, self._on_merge_error, str(e))

    def _on_merge_complete(self, output_path, final_w, final_h):
        """병합 완료 콜백"""
        self.progress.stop()
        self.progress.pack_forget()
        self.merge_btn.config(state="normal")

        w_cm = final_w * 0.0352778
        h_cm = final_h * 0.0352778

        self.status_label.config(
            text=f"✅ 완료: {final_w:.0f} × {final_h:.0f} pt ({w_cm:.1f} × {h_cm:.1f} cm)"
        )

        result = messagebox.askyesno(
            "병합 완료",
            f"PDF 병합이 완료되었습니다!\n\n"
            f"저장 위치: {output_path}\n"
            f"페이지 크기: {w_cm:.1f} × {h_cm:.1f} cm\n\n"
            f"파일을 열어보시겠습니까?"
        )
        if result:
            os.system(f'open "{output_path}"')

    def _on_merge_error(self, error_msg):
        """병합 오류 콜백"""
        self.progress.stop()
        self.progress.pack_forget()
        self.merge_btn.config(state="normal")
        self.status_label.config(text="❌ 오류 발생")
        messagebox.showerror("오류", f"병합 중 오류가 발생했습니다.\n\n{error_msg}")


def main():
    root = tk.Tk()

    # macOS 메뉴바 설정
    if sys.platform == "darwin":
        try:
            root.createcommand('tk::mac::Quit', root.destroy)
        except Exception:
            pass

    app = PDFGridMergerApp(root)

    # 윈도우 리사이즈 시 미리보기 갱신
    root.bind("<Configure>", lambda e: app._update_preview() if e.widget == root else None)

    root.mainloop()


if __name__ == "__main__":
    main()
