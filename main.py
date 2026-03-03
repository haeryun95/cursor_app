import os
import json
import ctypes
import tkinter as tk
from tkinter import messagebox
import winreg

# --- WinAPI constants ---
SPI_SETCURSORS = 0x0057
SPIF_SENDCHANGE = 0x02

# --- Registry path ---
CURSORS_KEY_PATH = r"Control Panel\Cursors"

# 바꿀 대상: 기본 화살표 커서
CURSOR_VALUE_NAME = "Arrow"

# 원래 값 백업 파일(프로그램 폴더에 생성됨)
BACKUP_FILE = os.path.join(os.path.dirname(__file__), "cursor_backup.json")


def reg_get(name: str) -> str:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CURSORS_KEY_PATH, 0, winreg.KEY_READ) as key:
        value, _typ = winreg.QueryValueEx(key, name)
        return value


def reg_set(name: str, value: str) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CURSORS_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_EXPAND_SZ, value)


def reload_system_cursors() -> bool:
    res = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETCURSORS, 0, None, SPIF_SENDCHANGE
    )
    return bool(res)


def ensure_backup_exists():
    # 최초 1회 현재 커서 경로 저장
    if os.path.exists(BACKUP_FILE):
        return
    original = reg_get(CURSOR_VALUE_NAME)
    with open(BACKUP_FILE, "w", encoding="utf-8") as f:
        json.dump({"original_arrow": original}, f, ensure_ascii=False, indent=2)


def load_backup() -> str | None:
    if not os.path.exists(BACKUP_FILE):
        return None
    try:
        with open(BACKUP_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("original_arrow")
    except Exception:
        return None


def list_cursor_files(list_dir: str):
    if not os.path.isdir(list_dir):
        return []
    files = []
    for name in os.listdir(list_dir):
        lower = name.lower()
        if lower.endswith(".cur") or lower.endswith(".ani"):
            full = os.path.join(list_dir, name)
            if os.path.isfile(full):
                files.append(full)
    files.sort(key=lambda p: os.path.basename(p).lower())
    return files


def apply_arrow_cursor(cursor_path: str):
    if not os.path.exists(cursor_path):
        raise FileNotFoundError(cursor_path)

    reg_set(CURSOR_VALUE_NAME, cursor_path)

    if not reload_system_cursors():
        raise RuntimeError("커서 적용 실패 (SystemParametersInfoW 실패)")


def restore_original_cursor():
    original = load_backup()
    if not original:
        raise RuntimeError("백업 파일이 없어서 복구할 수 없어 (cursor_backup.json 없음).")

    reg_set(CURSOR_VALUE_NAME, original)

    if not reload_system_cursors():
        raise RuntimeError("복구 적용 실패 (SystemParametersInfoW 실패)")


def main():
    base_dir = os.path.dirname(__file__)
    list_dir = os.path.join(base_dir, "list")

    root = tk.Tk()
    root.title("커서 선택기 (윈도우 Arrow 변경)")
    root.geometry("640x380")

    try:
        ensure_backup_exists()
    except Exception as e:
        messagebox.showerror("오류", f"초기 커서 백업 실패:\n{e}")

    top = tk.Frame(root)
    top.pack(fill="x", padx=12, pady=10)

    tk.Label(top, text="list 폴더의 .cur / .ani 목록", font=("맑은 고딕", 12, "bold")).pack(anchor="w")
    tk.Label(
        top,
        text="선택 후 [적용]을 누르면 윈도우 기본 화살표 커서(Arrow)가 바뀜.\n"
             "[초기 마우스로 되돌리기]는 프로그램 첫 실행 때 커서로 복구함.",
        justify="left"
    ).pack(anchor="w", pady=(6, 0))

    mid = tk.Frame(root)
    mid.pack(fill="both", expand=True, padx=12, pady=10)

    lb = tk.Listbox(mid, font=("맑은 고딕", 11))
    lb.pack(side="left", fill="both", expand=True)

    scrollbar = tk.Scrollbar(mid, command=lb.yview)
    scrollbar.pack(side="right", fill="y")
    lb.config(yscrollcommand=scrollbar.set)

    status = tk.Label(root, text="준비됨", anchor="w")
    status.pack(fill="x", padx=12)

    btn_row = tk.Frame(root)
    btn_row.pack(fill="x", padx=12, pady=12)

    cursor_files = []

    def refresh_list():
        nonlocal cursor_files
        cursor_files = list_cursor_files(list_dir)
        lb.delete(0, tk.END)

        if not cursor_files:
            lb.insert(tk.END, "(list 폴더에 .cur 또는 .ani 파일이 없어)")
            status.config(text="파일 없음: list 폴더에 .cur/.ani 넣어줘")
            return

        for p in cursor_files:
            lb.insert(tk.END, os.path.basename(p))
        status.config(text=f"{len(cursor_files)}개 로드됨")

    def on_apply():
        if not cursor_files:
            messagebox.showinfo("안내", "list 폴더에 .cur/.ani 파일을 넣어줘!")
            return

        sel = lb.curselection()
        if not sel:
            messagebox.showinfo("안내", "목록에서 하나 선택해줘.")
            return

        idx = sel[0]
        if idx >= len(cursor_files):
            messagebox.showinfo("안내", "커서 파일을 선택해줘.")
            return

        path = cursor_files[idx]
        try:
            apply_arrow_cursor(path)
            status.config(text=f"적용됨: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("오류", str(e))

    def on_restore():
        try:
            restore_original_cursor()
            status.config(text="원래 커서로 복구 완료")
            messagebox.showinfo("완료", "초기 마우스(원래 커서)로 되돌렸어.")
        except Exception as e:
            messagebox.showerror("오류", str(e))

    def on_reload():
        refresh_list()

    tk.Button(btn_row, text="적용", height=2, command=on_apply).pack(side="left", fill="x", expand=True, padx=(0, 6))
    tk.Button(btn_row, text="초기 마우스로 되돌리기", height=2, command=on_restore).pack(side="left", fill="x", expand=True, padx=6)
    tk.Button(btn_row, text="목록 새로고침", height=2, command=on_reload).pack(side="left", fill="x", expand=True, padx=(6, 0))

    refresh_list()
    root.mainloop()


if __name__ == "__main__":
    main()