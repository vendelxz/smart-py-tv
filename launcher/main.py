import ctypes
import queue
import sys
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from monitor import StateMonitor, TVView, describe
from server import ServerEvents, ServerProcess, ServerStatus, server_port
from settings import backend_problem, load_backend_dir, save_backend_dir

MAX_LOG_LINES = 500
REFRESH_MS = 100

STATUS_LABELS = {
    ServerStatus.STOPPED: "Servidor parado",
    ServerStatus.BUILDING: "Gerando o build do front...",
    ServerStatus.STARTING: "Iniciando o servidor...",
    ServerStatus.RUNNING: "Servidor rodando na porta {port}",
}


class LauncherWindow:
    def __init__(self, port: int) -> None:
        self._port = port
        self._backend_dir = load_backend_dir()
        self._events: ServerEvents = queue.Queue()
        self._server = ServerProcess(self._events)
        self._monitor: StateMonitor | None = None

        ctk.set_appearance_mode("dark")
        self.root = ctk.CTk()
        self.root.title("Controle da TV")
        self.root.geometry("620x600")
        self.root.minsize(480, 460)
        self.root.grid_columnconfigure((0, 1), weight=1, uniform="half")
        self.root.grid_rowconfigure(5, weight=1)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        folder = ctk.CTkFrame(self.root, fg_color="transparent")
        folder.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(16, 8))
        folder.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(folder, text="Pasta do backend").grid(row=0, column=0, sticky="w")
        self.folder_entry = ctk.CTkEntry(folder)
        self.folder_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        self.folder_button = ctk.CTkButton(folder, text="Alterar", width=90, command=self.choose_folder)
        self.folder_button.grid(row=1, column=1)
        self._show_folder()

        self.start_button = ctk.CTkButton(self.root, text="Iniciar servidor", height=40, command=self.start)
        self.start_button.grid(row=1, column=0, sticky="ew", padx=(16, 4), pady=8)
        self.stop_button = ctk.CTkButton(
            self.root, text="Parar servidor", height=40, fg_color="#8b2e2e", hover_color="#a53a3a", command=self.stop
        )
        self.stop_button.grid(row=1, column=1, sticky="ew", padx=(4, 16), pady=8)

        self.status_label = ctk.CTkLabel(self.root, text="", anchor="w")
        self.status_label.grid(row=2, column=0, columnspan=2, sticky="ew", padx=16)

        tv = ctk.CTkFrame(self.root)
        tv.grid(row=3, column=0, columnspan=2, sticky="ew", padx=16, pady=8)
        self.tv_title = ctk.CTkLabel(tv, text="", anchor="w", font=ctk.CTkFont(weight="bold"))
        self.tv_title.pack(fill="x", padx=12, pady=(8, 0))
        self.tv_details = ctk.CTkLabel(tv, text="", anchor="w", justify="left", wraplength=560)
        self.tv_details.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(self.root, text="Logs", anchor="w").grid(row=4, column=0, sticky="w", padx=16)
        self.log_box = ctk.CTkTextbox(self.root, wrap="none", font=ctk.CTkFont(family="Consolas", size=12))
        self.log_box.grid(row=5, column=0, columnspan=2, sticky="nsew", padx=16, pady=(0, 16))
        self.log_box.configure(state="disabled")

        self._set_status(ServerStatus.STOPPED)
        self.root.after(REFRESH_MS, self._refresh)

    def choose_folder(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self._backend_dir, title="Pasta backend do smart-py-tv")
        if not chosen:
            return
        self._backend_dir = Path(chosen)
        save_backend_dir(self._backend_dir)
        self._show_folder()
        problem = backend_problem(self._backend_dir)
        if problem is not None:
            self._log([problem])

    def start(self) -> None:
        problem = backend_problem(self._backend_dir)
        if problem is not None:
            self._log([problem])
            return
        self._set_status(ServerStatus.STARTING)
        self._server.start(self._backend_dir, self._port)

    def stop(self) -> None:
        self.stop_button.configure(state="disabled")
        self._server.stop()

    def close(self) -> None:
        self._server.stop()
        if self._monitor is not None:
            self._monitor.stop()
        self.root.destroy()

    def _show_folder(self) -> None:
        self.folder_entry.configure(state="normal")
        self.folder_entry.delete(0, "end")
        self.folder_entry.insert(0, str(self._backend_dir))
        self.folder_entry.configure(state="readonly")

    def _set_status(self, status: ServerStatus) -> None:
        stopped = status == ServerStatus.STOPPED
        self.status_label.configure(text=STATUS_LABELS[status].format(port=self._port))
        self.start_button.configure(state="normal" if stopped else "disabled")
        self.folder_button.configure(state="normal" if stopped else "disabled")
        self.stop_button.configure(state="disabled" if stopped else "normal")

        if status == ServerStatus.RUNNING and self._monitor is None:
            self._monitor = StateMonitor(self._port)
            self._monitor.start()
        elif stopped:
            if self._monitor is not None:
                self._monitor.stop()
                self._monitor = None
            self._show_tv("TV: --", "")

    def _show_tv(self, title: str, details: str) -> None:
        self.tv_title.configure(text=title)
        self.tv_details.configure(text=details)

    def _log(self, lines: list[str]) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", "".join(f"{line}\n" for line in lines))
        excess = int(self.log_box.index("end-1c").split(".")[0]) - 1 - MAX_LOG_LINES
        if excess > 0:
            self.log_box.delete("1.0", f"{excess + 1}.0")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _refresh(self) -> None:
        lines: list[str] = []
        # Limite por ciclo para um log muito verboso não travar a janela
        for _ in range(200):
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                break
            if isinstance(event, ServerStatus):
                self._set_status(event)
            else:
                lines.append(event)
        if lines:
            self._log(lines)

        while self._monitor is not None and not self._monitor.updates.empty():
            view: TVView | None = self._monitor.updates.get_nowait()
            if view is None:
                self._show_tv("Nenhuma TV cadastrada", "Cadastre a TV pelo controle no celular.")
            else:
                self._show_tv(*describe(view))
        self.root.after(REFRESH_MS, self._refresh)


def main() -> None:
    if getattr(sys, "frozen", False):
        # O PyInstaller restringe a busca de DLLs à pasta do exe e isso vazaria para o python do venv
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    LauncherWindow(server_port()).root.mainloop()


if __name__ == "__main__":
    main()
