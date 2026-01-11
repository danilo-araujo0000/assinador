import flet as ft
import flet.canvas as cv
import os
import fitz  # PyMuPDF
import tempfile
import base64
import io
import uuid
import time
import asyncio
from PIL import Image, ImageDraw
from PIL import Image, ImageDraw
from monitor_controller import MonitorController
from config import ConfigManager
# Variável global para passar dados entre telas (simples por enquanto)
APP_DATA = {
    "files": [],
    "config": ConfigManager.load_config()
}
class SettingsModal(ft.AlertDialog):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.modal = True
        self.title = ft.Text("Configurações")
        # Carregar valores atuais
        config = APP_DATA["config"]
        self.pen_width = config.get("pen_width", 4)
        self.smoothing_level = config.get("smoothing_level", 2)
        self.signature_color = config.get("signature_color", "black")
        self.save_folder = config.get("save_folder", "")
        self.watch_folder = config.get("watch_folder", "")
        self.default_rect_width = config.get("default_rect_width", 200)
        self.default_rect_height = config.get("default_rect_height", 100)
        self.default_zoom = float(config.get("default_zoom", 1.5))
        # Controles
        self.pen_width_slider = ft.Slider(min=1, max=20, divisions=19, value=self.pen_width, label="{value}")
        self.smoothing_slider = ft.Slider(min=1, max=5, divisions=4, value=self.smoothing_level, label="{value}")
        self.zoom_slider = ft.Slider(min=0.5, max=3.0, divisions=25, value=self.default_zoom, label="{value}")
        self.color_dropdown = ft.Dropdown(
            options=[
                ft.dropdown.Option("black", "Preto"),
                ft.dropdown.Option("blue", "Azul"),
            ],
            value=self.signature_color
        )
        self.folder_text = ft.TextField(value=self.save_folder, expand=True, read_only=True)
        self.watch_folder_text = ft.TextField(value=self.watch_folder, expand=True, read_only=True)
        self.default_width_field = ft.TextField(
            label="Largura",
            value=str(self.default_rect_width),
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER
        )
        self.default_height_field = ft.TextField(
            label="Altura",
            value=str(self.default_rect_height),
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER
        )
        self.content = ft.Container(
            width=520,
            height=380,
            padding=ft.padding.all(10),
            content=ft.Column(
                spacing=10,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Text("Espessura da Caneta"),
                    self.pen_width_slider,
                    ft.Divider(),
                    ft.Text("Nivel de Suavizacao"),
                    self.smoothing_slider,
                    ft.Divider(),
                    ft.Text("Zoom padrao"),
                    self.zoom_slider,
                    ft.Divider(),
                    ft.Text("Cor da Assinatura"),
                    self.color_dropdown,
                    ft.Divider(),
                    ft.Text("Area padrao da assinatura"),
                    ft.Row(
                        controls=[
                            self.default_width_field,
                            self.default_height_field
                        ],
                        expand=True
                    ),
                    ft.Divider(),
                    ft.Text("Pasta monitorada"),
                    ft.Row(
                        controls=[
                            self.watch_folder_text,
                            ft.IconButton(ft.Icons.FOLDER_OPEN, on_click=self.pick_watch_folder)
                        ],
                        expand=True
                    ),
                    ft.Divider(),
                    ft.Text("Pasta de Salvamento Padrao"),
                    ft.Row(
                        controls=[
                            self.folder_text,
                            ft.IconButton(ft.Icons.FOLDER_OPEN, on_click=self.pick_folder)
                        ],
                        expand=True
                    )
                ]
            )
        )
        self.actions = [
            ft.TextButton("Cancelar", on_click=self.cancel),
            ft.ElevatedButton("Salvar", on_click=self.save)
        ]
        self.folder_picker = ft.FilePicker(on_result=self.folder_picker_result)
        self.page.overlay.append(self.folder_picker)
        self.watch_folder_picker = ft.FilePicker(on_result=self.watch_folder_picker_result)
        self.page.overlay.append(self.watch_folder_picker)
    def pick_folder(self, e):
        self.folder_picker.get_directory_path()
    def folder_picker_result(self, e: ft.FilePickerResultEvent):
        if e.path:
            self.folder_text.value = e.path
            self.folder_text.update()
    def pick_watch_folder(self, e):
        self.watch_folder_picker.get_directory_path()
    def watch_folder_picker_result(self, e: ft.FilePickerResultEvent):
        if e.path:
            self.watch_folder_text.value = e.path
            self.watch_folder_text.update()
    def cancel(self, e):
        self.page.close(self)
    def save(self, e):
        def parse_int(value, fallback):
            try:
                return int(value)
            except Exception:
                return fallback
        def parse_float(value, fallback):
            try:
                return float(value)
            except Exception:
                return fallback
        # Atualizar config global
        new_config = {
            "pen_width": int(self.pen_width_slider.value),
            "smoothing_level": int(self.smoothing_slider.value),
            "signature_color": self.color_dropdown.value,
            "save_folder": self.folder_text.value,
            "watch_folder": self.watch_folder_text.value,
            "default_rect_width": parse_int(self.default_width_field.value, self.default_rect_width),
            "default_rect_height": parse_int(self.default_height_field.value, self.default_rect_height),
            "default_zoom": parse_float(self.zoom_slider.value, self.default_zoom)
        }
        APP_DATA["config"].update(new_config)
        ConfigManager.save_config(APP_DATA["config"])
        self.page.close(self)
        self.page.open(ft.SnackBar(content=ft.Text("Configurações salvas!")))
class SignatureDrawModal(ft.AlertDialog):
    def __init__(self, on_result, pen_width=4, pen_color="black", smoothing_level=2):
        super().__init__()
        self.on_result = on_result
        self.modal = True
        self.title = ft.Text("Assine Abaixo")
        color_map = {
            "black": (ft.Colors.BLACK, "black"),
            "blue": (ft.Colors.BLUE, "blue"),
        }
        flet_color, pil_color = color_map.get(pen_color, (ft.Colors.BLACK, "black"))
        self.stroke_color = flet_color
        self.pil_color = pil_color
        self.stroke_width = pen_width
        self.smoothing_level = smoothing_level
        self.shapes = []
        self.canvas = cv.Canvas(
            shapes=self.shapes,
            content=ft.GestureDetector(
                on_pan_start=self.pan_start,
                on_pan_update=self.pan_update,
                drag_interval=max(1, int(20 / max(1, self.smoothing_level))),
            ),
            expand=True
        )
        self.content = ft.Container(
            content=self.canvas,
            width=800,
            height=400,
            bgcolor=ft.Colors.WHITE,
            border=ft.border.all(1, ft.Colors.GREY),
            border_radius=5
        )
        self.actions = [
            ft.TextButton("Limpar", on_click=self.clear),
            ft.TextButton("Cancelar", on_click=self.cancel),
            ft.ElevatedButton("Confirmar", on_click=self.confirm)
        ]
        # PIL Image for saving
        self.pil_image = Image.new("RGBA", (800, 400), (255, 255, 255, 0))
        self.draw = ImageDraw.Draw(self.pil_image)
        self.last_point = None
    def pan_start(self, e: ft.DragStartEvent):
        self.last_point = (e.local_x, e.local_y)
        self.shapes.append(
            cv.Path(
                [cv.Path.MoveTo(e.local_x, e.local_y)],
                paint=ft.Paint(
                    stroke_width=self.stroke_width,
                    color=self.stroke_color,
                    style=ft.PaintingStyle.STROKE,
                    stroke_cap=ft.StrokeCap.ROUND,
                    stroke_join=ft.StrokeJoin.ROUND
                ),
            )
        )
        self.canvas.update()
    def pan_update(self, e: ft.DragUpdateEvent):
        if not self.last_point: return
        # Update Flet Canvas
        self.shapes[-1].elements.append(cv.Path.LineTo(e.local_x, e.local_y))
        self.canvas.update()
        # Update PIL Image
        self.draw.line([self.last_point, (e.local_x, e.local_y)], fill=self.pil_color, width=self.stroke_width)
        self.last_point = (e.local_x, e.local_y)
    def clear(self, e):
        self.shapes.clear()
        self.canvas.update()
        self.pil_image = Image.new("RGBA", (800, 400), (255, 255, 255, 0))
        self.draw = ImageDraw.Draw(self.pil_image)
    def cancel(self, e):
        self.page.close(self)
    def confirm(self, e):
        self.page.close(self)
        self.on_result(self.pil_image)
def ensure_fullscreen(page: ft.Page):
    # Janela maximizada respeitando a barra de tarefas
    page.window.resizable = True
    page.window.maximizable = True
    page.window.full_screen = False
    page.window.maximized = True
def build_welcome_view(page, monitor_controller):
    return ft.View(
        "/",
        [
            WelcomeScreen(page, monitor_controller)
        ],
        padding=0,
        bgcolor=ft.Colors.SURFACE
    )
def build_editor_view(page, monitor_controller):
    return ft.View(
        "/editor",
        [
            EditorScreen(page, monitor_controller)
        ],
        padding=0,
        bgcolor=ft.Colors.SURFACE
    )
def main(page: ft.Page):
    page.title = "Assinador de PDF"
    page.theme_mode = ft.ThemeMode.DARK
    ensure_fullscreen(page)
    page.padding = 0
    page.update()
    # Controle de Monitor (mantendo a logica existente)
    monitor_controller = MonitorController()
    def route_change(route):
        page.views.clear()
        # Tela de Boas-vindas (sempre a base)
        ensure_fullscreen(page)
        page.views.append(build_welcome_view(page, monitor_controller))
        # Tela do Editor
        if page.route == "/editor":
            page.views.append(build_editor_view(page, monitor_controller))
        page.update()
    def view_pop(view):
        if page.views:
            page.views.pop()
        if not page.views:
            page.go("/")
            return
        top_view = page.views[-1]
        page.go(top_view.route)
    page.on_route_change = route_change
    page.on_view_pop = view_pop
    page.go(page.route)
class WelcomeScreen(ft.Column):
    def __init__(self, page, monitor_controller):
        super().__init__()
        self.page = page
        self.monitor_controller = monitor_controller
        self.selected_files = APP_DATA["files"]
        self.expand = True
        self.monitoring = False
        self.recent_files_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO)
        # Desligar monitor ao entrar na tela inicial (padrão do app antigo)
        # self.monitor_controller.activate_disconnect_mode() # Comentado para evitar piscadas durante dev
        self.files_list = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO)
        self.update_list()
        self.update_recent_list()
        self.file_picker = ft.FilePicker(on_result=self.pick_files_result)
        self.page.overlay.append(self.file_picker)
        self.controls = [
            ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Container(
                            content=ft.Column(
                                [
                                    ft.Row(
                                        controls=[
                                            ft.IconButton(ft.Icons.SETTINGS, tooltip="Configuracoes", on_click=self.open_settings),
                                        ],
                                        alignment=ft.MainAxisAlignment.CENTER
                                    ),
                                    ft.Text("SELECIONE OS ARQUIVOS PDF para assinar", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_200),
                                ],
                                spacing=5,
                                alignment=ft.MainAxisAlignment.CENTER,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER
                            ),
                            padding=ft.padding.only(top=50, bottom=30),
                            alignment=ft.alignment.center
                        ),
                        ft.Container(
                            content=ft.Column(
                                controls=[
                                    ft.Row(
                                        controls=[
                                            ft.Text("PDFs recentes (1h)", size=14, weight=ft.FontWeight.BOLD),
                                            ft.IconButton(ft.Icons.REFRESH, tooltip="Atualizar", on_click=self.refresh_recent)
                                        ],
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                                    ),
                                    self.recent_files_list
                                ],
                                spacing=10
                            ),
                            expand=2,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                            border_radius=10,
                            padding=20,
                            margin=ft.margin.symmetric(horizontal=50)
                        ),
                        ft.Container(
                            content=self.files_list,
                            expand=1,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                            border_radius=10,
                            padding=20,
                            margin=ft.margin.symmetric(horizontal=50)
                        ),
                        ft.Container(
                            content=ft.Row(
                                controls=[
                                    ft.ElevatedButton(
                                        "Adicionar Arquivos",
                                        icon=ft.Icons.ADD,
                                        on_click=lambda _: self.file_picker.pick_files(allow_multiple=True, allowed_extensions=["pdf"]),
                                        style=ft.ButtonStyle(padding=20, shape=ft.RoundedRectangleBorder(radius=10))
                                    ),
                                    ft.ElevatedButton(
                                        "INICIAR ASSINATURA",
                                        icon=ft.Icons.PLAY_ARROW,
                                        on_click=self.start_click,
                                        bgcolor=ft.Colors.BLUE_600,
                                        color=ft.Colors.WHITE,
                                        style=ft.ButtonStyle(padding=20, shape=ft.RoundedRectangleBorder(radius=10))
                                    )
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                            ),
                            padding=ft.padding.all(50)
                        )
                    ]
                ),
                expand=True,
                bgcolor=ft.Colors.SURFACE
            )
        ]
    def did_mount(self):
        ensure_fullscreen(self.page)
        self.page.update()
        self.monitoring = True
        self.page.run_task(self.monitor_recent)
    def will_unmount(self):
        self.monitoring = False
    def update_list(self):
        self.files_list.controls.clear()
        if not self.selected_files:
            self.files_list.controls.append(
                ft.Container(
                    content=ft.Text("Nenhum arquivo selecionado", italic=True, color=ft.Colors.GREY_400),
                    alignment=ft.alignment.center,
                    padding=20
                )
            )
        else:
            for file_path in self.selected_files:
                self.files_list.controls.append(
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Row([
                                    ft.Icon(ft.Icons.PICTURE_AS_PDF, color=ft.Colors.RED_400),
                                    ft.Text(os.path.basename(file_path), size=16),
                                ]),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=ft.Colors.RED_400,
                                    tooltip="Remover",
                                    on_click=lambda e, path=file_path: self.remove_file(path)
                                )
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                        ),
                        bgcolor=ft.Colors.SURFACE,
                        padding=10,
                        border_radius=10,
                    )
                )
        if self.files_list.page:
            self.files_list.update()
    def refresh_recent(self, e=None):
        self.update_recent_list()
    def get_recent_pdfs(self):
        config = APP_DATA["config"]
        folder = config.get("watch_folder", "")
        if not folder or not os.path.isdir(folder):
            return [], folder
        cutoff = time.time() - 3600
        items = []
        try:
            for entry in os.scandir(folder):
                if not entry.is_file():
                    continue
                if not entry.name.lower().endswith(".pdf"):
                    continue
                mtime = entry.stat().st_mtime
                if mtime >= cutoff:
                    items.append((entry.path, mtime))
        except Exception:
            return [], folder
        items.sort(key=lambda x: x[1], reverse=True)
        return items, folder
    def update_recent_list(self):
        items, folder = self.get_recent_pdfs()
        cache = [(p, int(t)) for p, t in items]
        if hasattr(self, "_recent_cache") and self._recent_cache == cache:
            return
        self._recent_cache = cache
        self.recent_files_list.controls.clear()
        if not folder:
            self.recent_files_list.controls.append(
                ft.Text("Configure a pasta monitorada nas configuracoes.", italic=True, color=ft.Colors.GREY_400)
            )
        elif not items:
            self.recent_files_list.controls.append(
                ft.Text("Nenhum PDF recente (1h).", italic=True, color=ft.Colors.GREY_400)
            )
        else:
            for path, mtime in items:
                timestamp = time.strftime("%H:%M", time.localtime(mtime))
                self.recent_files_list.controls.append(
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Icon(ft.Icons.PICTURE_AS_PDF, color=ft.Colors.RED_400),
                                        ft.Text(os.path.basename(path), size=14),
                                        ft.Text(timestamp, size=12, color=ft.Colors.GREY_500)
                                    ],
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.ADD,
                                    icon_color=ft.Colors.BLUE_400,
                                    tooltip="Selecionar",
                                    on_click=lambda e, p=path: self.add_recent_file(p)
                                )
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                        ),
                        padding=8,
                        bgcolor=ft.Colors.SURFACE,
                        border_radius=8,
                    )
                )
        if self.recent_files_list.page:
            self.recent_files_list.update()
    async def monitor_recent(self):
        while self.monitoring:
            self.update_recent_list()
            await asyncio.sleep(30)
    def add_recent_file(self, path):
        if path not in self.selected_files:
            self.selected_files.append(path)
            self.update_list()
    def remove_file(self, path):
        if path in self.selected_files:
            self.selected_files.remove(path)
            self.update_list()
    def pick_files_result(self, e: ft.FilePickerResultEvent):
        if e.files:
            for f in e.files:
                if f.path not in self.selected_files:
                    self.selected_files.append(f.path)
            self.update_list()
    def start_click(self, e):
        if not self.selected_files:
            self.page.open(ft.SnackBar(content=ft.Text("Selecione pelo menos um arquivo!")))
            return
        # Atualizar dados globais e navegar
        APP_DATA["files"] = self.selected_files
        self.page.go("/editor")
    def open_settings(self, e):
        modal = SettingsModal(self.page)
        self.page.open(modal)
class EditorScreen(ft.Column):
    def __init__(self, page, monitor_controller):
        super().__init__()
        self.page = page
        self.monitor_controller = monitor_controller
        self.files = APP_DATA["files"]
        self.current_file_index = 0
        config = APP_DATA["config"]
        self.zoom_level = float(config.get("default_zoom", 1.5))
        self.doc = None
        self.page_controls = {} # {page_index: StackControl}
        self.file_signatures = {} # {file_path: {page_index: [signature_data]}}
        self.selected_sig_id = None
        self.sig_drag = None
        self.sig_handle_size = 14
        self.default_rect_width = config.get("default_rect_width", 200)
        self.default_rect_height = config.get("default_rect_height", 100)
        self.selection_overlay = None
        self.selection_page_index = None
        self.selection_start = None
        self.selection_last = None
        self.current_rect = None
        self.current_click_pos = (0, 0)
        self.expand = True
        self.btn_prev = ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Anterior", on_click=self.prev_file)
        self.btn_next = ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Proximo", on_click=self.next_file)
        self.file_label = ft.Text("", size=16, weight=ft.FontWeight.BOLD)
        self.pdf_column = ft.Column(
            spacing=20,
            scroll=ft.ScrollMode.ALWAYS,
            expand=True,
            alignment=ft.MainAxisAlignment.START,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        self.btn_assinar = ft.ElevatedButton(
            "ASSINAR",
            icon=ft.Icons.BORDER_COLOR,
            on_click=self.open_signature_modal,
            bgcolor=ft.Colors.BLUE_600,
            color=ft.Colors.WHITE,
            disabled=True
        )
        self.controls = [
            ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Container(
                            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                            padding=5,
                            content=ft.Row(
                                controls=[
                                    ft.Row(
                                        controls=[
                                            ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda _: self.page.go("/")),
                                            ft.IconButton(ft.Icons.CLOSE, tooltip="Fechar", on_click=self.on_close_click),
                                            self.btn_prev,
                                            self.btn_next,
                                            self.file_label,
                                        ]
                                    ),
                                    ft.Row(
                                        controls=[
                                            ft.IconButton(ft.Icons.ZOOM_IN, tooltip="Zoom In", on_click=self.zoom_in),
                                            ft.IconButton(ft.Icons.ZOOM_OUT, tooltip="Zoom Out", on_click=self.zoom_out),
                                            ft.IconButton(ft.Icons.SETTINGS, tooltip="Configurações", on_click=self.open_settings),
                                            self.btn_assinar,
                                            ft.IconButton(ft.Icons.SAVE, tooltip="Salvar", icon_color=ft.Colors.BLUE_400, on_click=self.save_pdf),
                                            ft.IconButton(ft.Icons.PRINT, tooltip="Imprimir", icon_color=ft.Colors.GREEN_400, on_click=self.print_pdf),
                                        ]
                                    )
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                            )
                        ),
                        ft.Container(
                            content=self.pdf_column,
                            expand=True,
                            bgcolor=ft.Colors.SURFACE,
                            padding=20
                        )
                    ]
                ),
                expand=True
            )
        ]
    def did_mount(self):
        self.monitor_controller.activate_duplicate_mode()
        ensure_fullscreen(self.page)
        self.page.update()
        self.load_file()
    def on_close_click(self, e):
        self.return_to_welcome()
    def load_file(self):
        if not self.files: return
        file_path = self.files[self.current_file_index]
        try:
            self.selected_sig_id = None
            self.sig_drag = None
            if file_path not in self.file_signatures:
                self.file_signatures[file_path] = {}
            self.doc = fitz.open(file_path)
            self.render_pages()
            self.update_file_nav()
        except Exception as e:
            print(f"Erro ao abrir PDF: {e}")
    def update_file_nav(self):
        if not self.files:
            self.btn_prev.disabled = True
            self.btn_next.disabled = True
            self.file_label.value = ""
        else:
            self.btn_prev.disabled = self.current_file_index <= 0
            self.btn_next.disabled = self.current_file_index >= len(self.files) - 1
            self.file_label.value = os.path.basename(self.files[self.current_file_index])
        self.btn_prev.update()
        self.btn_next.update()
        self.file_label.update()
    def prev_file(self, e):
        if self.current_file_index > 0:
            self.current_file_index -= 1
            self.load_file()
    def next_file(self, e):
        if self.current_file_index < len(self.files) - 1:
            self.current_file_index += 1
            self.load_file()
    def render_pages(self):
        self.clear_selection_overlay()
        self.pdf_column.controls.clear()
        self.page_controls.clear()
        for i in range(len(self.doc)):
            page = self.doc[i]
            mat = fitz.Matrix(self.zoom_level, self.zoom_level)
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            img_base64 = base64.b64encode(img_data).decode("utf-8")
            img_control = ft.Image(
                src_base64=img_base64,
                fit=ft.ImageFit.CONTAIN,
                width=pix.width,
                height=pix.height,
                border_radius=5
            )
            img_container = ft.Container(
                width=pix.width,
                height=pix.height,
                content=img_control,
                ignore_interactions=True
            )
            # Stack para conter a imagem e as assinaturas
            page_stack = ft.Stack(
                width=pix.width,
                height=pix.height,
                controls=[
                    # Camada transparente para capturar cliques
                    ft.GestureDetector(
                        width=pix.width,
                        height=pix.height,
                        on_pan_start=lambda e, p_idx=i: self.on_pan_start(e, p_idx),
                        on_pan_update=lambda e, p_idx=i: self.on_pan_update(e, p_idx),
                        on_pan_end=lambda e, p_idx=i: self.on_pan_end(e, p_idx),
                        on_tap_down=lambda e, p_idx=i: self.on_tap(e, p_idx),
                        on_double_tap_down=lambda e, p_idx=i: self.on_double_tap(e, p_idx),
                        content=ft.Container(bgcolor=ft.Colors.TRANSPARENT)
                    ),
                    img_container,
                ]
            )
            self.page_controls[i] = page_stack
            self.pdf_column.controls.append(
                ft.Container(
                    content=page_stack,
                    padding=10,
                    bgcolor=ft.Colors.BLACK54,
                    border_radius=5,
                    alignment=ft.alignment.center
                )
            )
            # Restaurar assinaturas se houver (ao dar zoom)
            file_path = self.files[self.current_file_index]
            page_sigs = self.file_signatures.get(file_path, {}).get(i, [])
            for sig_data in page_sigs:
                sig_control = self._build_signature_control(sig_data, i)
                if sig_control:
                    page_stack.controls.append(sig_control)
        self.update()
    def _build_signature_control(self, sig_data, page_index):
        img_bytes = sig_data.get("img_bytes")
        if not img_bytes:
            return None
        sig_zoom = float(sig_data.get("zoom", self.zoom_level) or self.zoom_level)
        scale = self.zoom_level / sig_zoom if sig_zoom else 1.0
        left = float(sig_data.get("left", 0)) * scale
        top = float(sig_data.get("top", 0)) * scale
        width = float(sig_data.get("width", 0)) * scale
        height = float(sig_data.get("height", 0)) * scale
        if width <= 0 or height <= 0:
            return None
        img_base64 = base64.b64encode(img_bytes).decode("utf-8")
        border = None
        if sig_data.get("id") == self.selected_sig_id:
            border = ft.border.all(2, ft.Colors.BLUE_400)
        img = ft.Image(
            src_base64=img_base64,
            width=width,
            height=height,
            fit=ft.ImageFit.CONTAIN
        )
        img_container = ft.Container(
            width=width,
            height=height,
            border=border,
            content=img,
            ignore_interactions=True
        )
        controls = [img_container]
        if sig_data.get("id") == self.selected_sig_id:
            hs = self.sig_handle_size
            handles = [
                ("nw", 0, 0),
                ("ne", max(0, width - hs), 0),
                ("sw", 0, max(0, height - hs)),
                ("se", max(0, width - hs), max(0, height - hs)),
            ]
            for name, hx, hy in handles:
                handle = ft.Container(
                    left=hx,
                    top=hy,
                    width=hs,
                    height=hs,
                    bgcolor=ft.Colors.BLUE_400,
                    border=ft.border.all(1, ft.Colors.WHITE),
                    ignore_interactions=True
                )
                handle.data = {"handle": name}
                controls.append(handle)
        stack = ft.Stack(width=width, height=height, controls=controls)
        sig_control = ft.Container(
            left=left,
            top=top,
            width=width,
            height=height,
            content=stack,
            ignore_interactions=True
        )
        sig_control.data = sig_data
        return sig_control
    def _ensure_selection_overlay(self, page_index):
        if self.selection_overlay and self.selection_page_index != page_index:
            prev_stack = self.page_controls.get(self.selection_page_index)
            if prev_stack and self.selection_overlay in prev_stack.controls:
                prev_stack.controls.remove(self.selection_overlay)
                prev_stack.update()
            self.selection_overlay = None
            self.selection_page_index = None
        if not self.selection_overlay:
            self.selection_overlay = ft.Container(
                border=ft.border.all(2, ft.Colors.RED_400),
                bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.RED_400),
                ignore_interactions=True,
            )
            self.selection_page_index = page_index
            stack = self.page_controls.get(page_index)
            if stack:
                stack.controls.append(self.selection_overlay)
                stack.update()
    def clear_selection_overlay(self):
        if self.selection_overlay and self.selection_page_index in self.page_controls:
            stack = self.page_controls[self.selection_page_index]
            if self.selection_overlay in stack.controls:
                stack.controls.remove(self.selection_overlay)
                stack.update()
        self.selection_overlay = None
        self.selection_page_index = None
        self.set_sign_button_state(False)
    def update_selection_overlay(self, page_index, x0, y0, x1, y1):
        self._ensure_selection_overlay(page_index)
        left = min(x0, x1)
        top = min(y0, y1)
        width = max(1, abs(x1 - x0))
        height = max(1, abs(y1 - y0))
        self.selection_overlay.left = left
        self.selection_overlay.top = top
        self.selection_overlay.width = width
        self.selection_overlay.height = height
        stack = self.page_controls.get(page_index)
        if stack:
            stack.update()
    def set_sign_button_state(self, enabled: bool):
        if not self.btn_assinar:
            return
        self.btn_assinar.disabled = not enabled
        self.btn_assinar.update()
    def clear_selected_signature(self):
        if self.selected_sig_id:
            self.selected_sig_id = None
            self.sig_drag = None
            self.render_pages()
    def _hit_signature(self, page_index, x, y):
        if not self.files:
            return None
        file_path = self.files[self.current_file_index]
        sigs = self.file_signatures.get(file_path, {}).get(page_index, [])
        for sig in reversed(sigs):
            sig_zoom = float(sig.get("zoom", self.zoom_level) or self.zoom_level)
            scale = self.zoom_level / sig_zoom if sig_zoom else 1.0
            left = float(sig.get("left", 0)) * scale
            top = float(sig.get("top", 0)) * scale
            width = float(sig.get("width", 0)) * scale
            height = float(sig.get("height", 0)) * scale
            if left <= x <= left + width and top <= y <= top + height:
                return sig
        return None
    def _get_handle_for_signature(self, sig_data, x, y):
        sig_zoom = float(sig_data.get("zoom", self.zoom_level) or self.zoom_level)
        scale = self.zoom_level / sig_zoom if sig_zoom else 1.0
        left = float(sig_data.get("left", 0)) * scale
        top = float(sig_data.get("top", 0)) * scale
        width = float(sig_data.get("width", 0)) * scale
        height = float(sig_data.get("height", 0)) * scale
        hs = self.sig_handle_size
        if left <= x <= left + hs and top <= y <= top + hs:
            return "nw"
        if left + width - hs <= x <= left + width and top <= y <= top + hs:
            return "ne"
        if left <= x <= left + hs and top + height - hs <= y <= top + height:
            return "sw"
        if left + width - hs <= x <= left + width and top + height - hs <= y <= top + height:
            return "se"
        return None
    def _get_signature_data_by_id(self, file_path, page_index, sig_id):
        for sig in self.file_signatures.get(file_path, {}).get(page_index, []):
            if sig.get("id") == sig_id:
                return sig
        return None
    def _find_signature_control(self, page_index, sig_id):
        stack = self.page_controls.get(page_index)
        if not stack:
            return None
        for ctrl in stack.controls:
            data = getattr(ctrl, "data", None)
            if isinstance(data, dict) and data.get("id") == sig_id:
                return ctrl
        return None
    def _is_in_handle_area(self, width, height, x, y):
        hs = self.sig_handle_size
        if x <= hs and y <= hs:
            return True
        if x >= (width - hs) and y <= hs:
            return True
        if x <= hs and y >= (height - hs):
            return True
        if x >= (width - hs) and y >= (height - hs):
            return True
        return False
    def _update_signature_control(self, control, sig_data):
        sig_zoom = float(sig_data.get("zoom", self.zoom_level) or self.zoom_level)
        scale = self.zoom_level / sig_zoom if sig_zoom else 1.0
        left = float(sig_data.get("left", 0)) * scale
        top = float(sig_data.get("top", 0)) * scale
        width = float(sig_data.get("width", 0)) * scale
        height = float(sig_data.get("height", 0)) * scale
        control.left = left
        control.top = top
        control.width = width
        control.height = height
        stack = control.content
        if stack:
            stack.width = width
            stack.height = height
            if stack.controls:
                img_container = stack.controls[0]
                img_container.width = width
                img_container.height = height
                if getattr(img_container, "content", None):
                    img_container.content.width = width
                    img_container.content.height = height
                if sig_data.get("id") == self.selected_sig_id:
                    img_container.border = ft.border.all(2, ft.Colors.BLUE_400)
                else:
                    img_container.border = None
                hs = self.sig_handle_size
                for handle in stack.controls[1:]:
                    if not isinstance(getattr(handle, "data", None), dict):
                        continue
                    name = handle.data.get("handle")
                    if not name:
                        continue
                    if name == "nw":
                        handle.left, handle.top = 0, 0
                    elif name == "ne":
                        handle.left, handle.top = max(0, width - hs), 0
                    elif name == "sw":
                        handle.left, handle.top = 0, max(0, height - hs)
                    elif name == "se":
                        handle.left, handle.top = max(0, width - hs), max(0, height - hs)
        control.update()
    def on_signature_double_tap(self, e, page_index, sig_id):
        if not sig_id:
            return
        self.selected_sig_id = sig_id
        self.sig_drag = None
        self.clear_selection_overlay()
        self.render_pages()
    def on_signature_pan_start(self, e, page_index, sig_id):
        if sig_id != self.selected_sig_id:
            return
        file_path = self.files[self.current_file_index]
        sig_data = self._get_signature_data_by_id(file_path, page_index, sig_id)
        if not sig_data:
            return
        width = e.control.width or 0
        height = e.control.height or 0
        if self._is_in_handle_area(width, height, e.local_x, e.local_y):
            return
        self.sig_drag = {
            "mode": "move",
            "sig_data": sig_data,
            "zoom": float(sig_data.get("zoom", self.zoom_level) or self.zoom_level),
        }
    def on_signature_pan_update(self, e, page_index, sig_id):
        if not self.sig_drag or sig_id != self.selected_sig_id:
            return
        if self.sig_drag.get("mode") != "move":
            return
        sig_data = self.sig_drag.get("sig_data")
        sig_zoom = self.sig_drag.get("zoom", self.zoom_level) or self.zoom_level
        scale_back = sig_zoom / self.zoom_level if self.zoom_level else 1.0
        sig_data["left"] = sig_data.get("left", 0) + (e.delta_x * scale_back)
        sig_data["top"] = sig_data.get("top", 0) + (e.delta_y * scale_back)
        control = self._find_signature_control(page_index, sig_id)
        if control:
            self._update_signature_control(control, sig_data)
    def on_signature_pan_end(self, e, page_index, sig_id):
        if sig_id == self.selected_sig_id:
            self.sig_drag = None
    def on_signature_handle_pan_start(self, e, page_index, sig_id, handle):
        if sig_id != self.selected_sig_id:
            return
        file_path = self.files[self.current_file_index]
        sig_data = self._get_signature_data_by_id(file_path, page_index, sig_id)
        if not sig_data:
            return
        self.sig_drag = {
            "mode": "resize",
            "handle": handle,
            "sig_data": sig_data,
            "zoom": float(sig_data.get("zoom", self.zoom_level) or self.zoom_level),
        }
    def on_signature_handle_pan_update(self, e, page_index, sig_id, handle):
        if not self.sig_drag or sig_id != self.selected_sig_id:
            return
        if self.sig_drag.get("mode") != "resize":
            return
        sig_data = self.sig_drag.get("sig_data")
        sig_zoom = self.sig_drag.get("zoom", self.zoom_level) or self.zoom_level
        scale_back = sig_zoom / self.zoom_level if self.zoom_level else 1.0
        handle = self.sig_drag.get("handle", "")
        dx = e.delta_x * scale_back
        dy = e.delta_y * scale_back
        if "e" in handle:
            sig_data["width"] = max(20, sig_data.get("width", 0) + dx)
        if "s" in handle:
            sig_data["height"] = max(20, sig_data.get("height", 0) + dy)
        if "w" in handle:
            new_w = max(20, sig_data.get("width", 0) - dx)
            sig_data["left"] = sig_data.get("left", 0) + (sig_data.get("width", 0) - new_w)
            sig_data["width"] = new_w
        if "n" in handle:
            new_h = max(20, sig_data.get("height", 0) - dy)
            sig_data["top"] = sig_data.get("top", 0) + (sig_data.get("height", 0) - new_h)
            sig_data["height"] = new_h
        control = self._find_signature_control(page_index, sig_id)
        if control:
            self._update_signature_control(control, sig_data)
    def on_signature_handle_pan_end(self, e, page_index, sig_id, handle):
        if sig_id == self.selected_sig_id:
            self.sig_drag = None
    def open_signature_modal(self, e=None):
        if not self.current_rect:
            self.page.open(ft.SnackBar(content=ft.Text("Selecione uma area para assinar.")))
            return
        config = APP_DATA["config"]
        pen_width = config.get("pen_width", 4)
        pen_color = config.get("signature_color", "black")
        smoothing_level = config.get("smoothing_level", 2)
        modal = SignatureDrawModal(
            self.add_signature,
            pen_width=pen_width,
            pen_color=pen_color,
            smoothing_level=smoothing_level
        )
        self.page.open(modal)
    def on_pan_start(self, e: ft.DragStartEvent, page_index):
        hit = self._hit_signature(page_index, e.local_x, e.local_y)
        if hit:
            if self.selected_sig_id and hit.get("id") == self.selected_sig_id:
                handle = self._get_handle_for_signature(hit, e.local_x, e.local_y)
                mode = "resize" if handle else "move"
                self.sig_drag = {
                    "mode": mode,
                    "handle": handle,
                    "sig_data": hit,
                    "zoom": float(hit.get("zoom", self.zoom_level) or self.zoom_level),
                }
                self.clear_selection_overlay()
            return
        self.sig_drag = None
        self.clear_selected_signature()
        self.current_page_index = page_index
        self.selection_start = (e.local_x, e.local_y)
        self.selection_last = (e.local_x, e.local_y)
        self.current_rect = None
        self.set_sign_button_state(False)
        self.update_selection_overlay(page_index, e.local_x, e.local_y, e.local_x, e.local_y)
    def on_pan_update(self, e: ft.DragUpdateEvent, page_index):
        if self.sig_drag:
            sig_data = self.sig_drag.get("sig_data")
            sig_zoom = self.sig_drag.get("zoom", self.zoom_level) or self.zoom_level
            scale_back = sig_zoom / self.zoom_level if self.zoom_level else 1.0
            mode = self.sig_drag.get("mode")
            handle = self.sig_drag.get("handle", "")
            dx = e.delta_x * scale_back
            dy = e.delta_y * scale_back
            if mode == "move":
                sig_data["left"] = sig_data.get("left", 0) + dx
                sig_data["top"] = sig_data.get("top", 0) + dy
            else:
                if "e" in handle:
                    sig_data["width"] = max(20, sig_data.get("width", 0) + dx)
                if "s" in handle:
                    sig_data["height"] = max(20, sig_data.get("height", 0) + dy)
                if "w" in handle:
                    new_w = max(20, sig_data.get("width", 0) - dx)
                    sig_data["left"] = sig_data.get("left", 0) + (sig_data.get("width", 0) - new_w)
                    sig_data["width"] = new_w
                if "n" in handle:
                    new_h = max(20, sig_data.get("height", 0) - dy)
                    sig_data["top"] = sig_data.get("top", 0) + (sig_data.get("height", 0) - new_h)
                    sig_data["height"] = new_h
            control = self._find_signature_control(page_index, sig_data.get("id"))
            if control:
                self._update_signature_control(control, sig_data)
            return
        if not self.selection_start:
            return
        x0, y0 = self.selection_start
        self.selection_last = (e.local_x, e.local_y)
        self.update_selection_overlay(page_index, x0, y0, e.local_x, e.local_y)
    def on_pan_end(self, e: ft.DragEndEvent, page_index):
        if self.sig_drag:
            self.sig_drag = None
            return
        if not self.selection_start:
            return
        x0, y0 = self.selection_start
        x1 = getattr(e, "local_x", None)
        y1 = getattr(e, "local_y", None)
        if x1 is None or y1 is None:
            if self.selection_last:
                x1, y1 = self.selection_last
            else:
                x1, y1 = x0, y0
        width = abs(x1 - x0)
        height = abs(y1 - y0)
        self.selection_start = None
        self.selection_last = None
        if width < 10 or height < 10:
            self.clear_selection_overlay()
            return
        left = min(x0, x1)
        top = min(y0, y1)
        self.current_rect = (left, top, width, height)
        self.update_selection_overlay(page_index, left, top, left + width, top + height)
        self.set_sign_button_state(True)
    def set_default_rect_at(self, x, y, page_index):
        config = APP_DATA["config"]
        w = config.get("default_rect_width", self.default_rect_width)
        h = config.get("default_rect_height", self.default_rect_height)
        left = x - w / 2
        top = y - h / 2
        self.current_page_index = page_index
        self.current_rect = (left, top, w, h)
        self.update_selection_overlay(page_index, left, top, left + w, top + h)
        self.set_sign_button_state(True)
    def on_tap(self, e: ft.TapEvent, page_index):
        if self.selection_start:
            return
        if self._hit_signature(page_index, e.local_x, e.local_y):
            return
        self.clear_selected_signature()
        self.set_default_rect_at(e.local_x, e.local_y, page_index)
    def on_double_tap(self, e: ft.TapEvent, page_index):
        hit_sig = self._hit_signature(page_index, e.local_x, e.local_y)
        if hit_sig:
            self.selected_sig_id = hit_sig.get("id")
            self.sig_drag = None
            self.clear_selection_overlay()
            self.render_pages()
            return
        self.clear_selected_signature()
        self.set_default_rect_at(e.local_x, e.local_y, page_index)
    def on_page_click(self, e: ft.TapEvent, page_index):
        self.current_click_pos = (e.local_x, e.local_y)
        self.current_page_index = page_index
        self.open_signature_modal()
    def add_signature(self, pil_image):
        if not pil_image: return
        # Crop image to content
        bbox = pil_image.getbbox()
        if bbox:
            pil_image = pil_image.crop(bbox)
        # Convert to base64
        img_byte_arr = io.BytesIO()
        pil_image.save(img_byte_arr, format='PNG')
        img_bytes = img_byte_arr.getvalue()
        if self.current_rect:
            rect_left, rect_top, rect_w, rect_h = self.current_rect
            img_w, img_h = pil_image.size
            scale = min(rect_w / img_w, rect_h / img_h)
            draw_w = img_w * scale
            draw_h = img_h * scale
            left = rect_left + (rect_w - draw_w) / 2
            top = rect_top + (rect_h - draw_h) / 2
        else:
            x, y = self.current_click_pos
            img_w, img_h = pil_image.size
            scale = 0.5
            draw_w = img_w * scale
            draw_h = img_h * scale
            left = x - draw_w / 2
            top = y - draw_h / 2
        sig_data = {
            "id": str(uuid.uuid4()),
            "img_bytes": img_bytes,
            "left": float(left),
            "top": float(top),
            "width": float(draw_w),
            "height": float(draw_h),
            "zoom": float(self.zoom_level)
        }
        sig_control = self._build_signature_control(sig_data, self.current_page_index)
        if not sig_control:
            return
        # Adicionar ao Stack da página correta
        # MAS depois da imagem de fundo.
        stack = self.page_controls[self.current_page_index]
        # O último elemento é o GestureDetector
        stack.controls.append(sig_control)
        file_path = self.files[self.current_file_index]
        if file_path not in self.file_signatures:
            self.file_signatures[file_path] = {}
        if self.current_page_index not in self.file_signatures[file_path]:
            self.file_signatures[file_path][self.current_page_index] = []
        self.file_signatures[file_path][self.current_page_index].append(sig_data)
        self.current_rect = None
        self.clear_selection_overlay()
        self.update()
    def _insert_signatures(self, doc, sigs):
        for page_index, sig_list in sigs.items():
            if page_index >= len(doc):
                continue
            page = doc[page_index]
            for sig in sig_list:
                img_bytes = sig.get("img_bytes")
                if not img_bytes:
                    continue
                left = sig.get("left", 0)
                top = sig.get("top", 0)
                width = sig.get("width", 0)
                height = sig.get("height", 0)
                zoom = sig.get("zoom", self.zoom_level) or self.zoom_level
                if width <= 0 or height <= 0:
                    continue
                rect = fitz.Rect(
                    left / zoom,
                    top / zoom,
                    (left + width) / zoom,
                    (top + height) / zoom
                )
                page.insert_image(rect, stream=img_bytes, keep_proportion=False)
    def _build_doc_copy_for_file(self, file_path):
        doc_copy = fitz.open(file_path)
        sigs = self.file_signatures.get(file_path, {})
        self._insert_signatures(doc_copy, sigs)
        return doc_copy
    def _get_save_path(self, file_path):
        config = APP_DATA["config"]
        save_folder = config.get("save_folder", "")
        base_name, ext = os.path.splitext(os.path.basename(file_path))
        file_name = f"{base_name}_assinado{ext}"
        if save_folder and os.path.isdir(save_folder):
            return os.path.join(save_folder, file_name)
        return os.path.join(os.path.dirname(file_path), file_name)
    def save_pdf(self, e=None):
        if not self.files:
            return
        saved = 0
        errors = []
        for file_path in self.files:
            out_path = self._get_save_path(file_path)
            try:
                fd, temp_path = tempfile.mkstemp(suffix=".pdf")
                os.close(fd)
                doc_copy = self._build_doc_copy_for_file(file_path)
                doc_copy.save(temp_path)
                doc_copy.close()
                os.replace(temp_path, out_path)
                saved += 1
            except Exception as err:
                errors.append(f"{os.path.basename(file_path)}: {err}")
        if errors:
            self.page.open(ft.SnackBar(content=ft.Text(f"Erro ao salvar: {errors[0]}")))
        if saved:
            self.page.open(ft.SnackBar(content=ft.Text(f"Salvos {saved}/{len(self.files)}")))
            self.ask_close_after_action("salvar")
    def print_pdf(self, e=None):
        if not self.files:
            return
        try:
            fd, temp_path = tempfile.mkstemp(suffix=".pdf")
            os.close(fd)
            file_path = self.files[self.current_file_index]
            doc_copy = self._build_doc_copy_for_file(file_path)
            doc_copy.save(temp_path)
            doc_copy.close()
            try:
                os.startfile(temp_path, "print")
            except OSError as err:
                if getattr(err, "winerror", 0) == 1155:
                    os.startfile(temp_path)
                    self.page.open(ft.SnackBar(content=ft.Text("Arquivo aberto para imprimir.")))
                else:
                    raise err
            self.ask_close_after_action("imprimir")
        except Exception as err:
            self.page.open(ft.SnackBar(content=ft.Text(f"Erro ao imprimir: {err}")))
    def return_to_welcome(self):
        try:
            if self.doc:
                self.doc.close()
        except Exception:
            pass
        APP_DATA["files"] = []
        self.files = APP_DATA["files"]
        self.file_signatures = {}
        self.page.go("/")
        self.page.run_task(self._delayed_disconnect)
    async def _delayed_disconnect(self):
        await asyncio.sleep(1.0)
        self.monitor_controller.activate_disconnect_mode()
    def ask_close_after_action(self, action_label):
        def handle_yes(e):
            self.page.close(dialog)
            self.return_to_welcome()
        def handle_no(e):
            self.page.close(dialog)
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Deseja fechar?"),
            content=ft.Text(f"Deseja fechar apos {action_label}?"),
            actions=[
                ft.TextButton("Nao", on_click=handle_no),
                ft.ElevatedButton("Sim", on_click=handle_yes),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.open(dialog)
    def zoom_in(self, e):
        self.zoom_level += 0.25
        self.render_pages()
    def zoom_out(self, e):
        if self.zoom_level > 0.5:
            self.zoom_level -= 0.25
            self.render_pages()
    def open_settings(self, e):
        modal = SettingsModal(self.page)
        self.page.open(modal)
if __name__ == "__main__":
    ft.app(target=main)
