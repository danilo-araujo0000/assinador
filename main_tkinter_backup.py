import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import fitz  # PyMuPDF
from PIL import Image, ImageTk, ImageOps
import io
import uuid
import tempfile
import os

from config import BG_COLOR, BTN_BG, FG_COLOR, ConfigManager
from signature_overlay import SignatureOverlay
from monitor_controller import MonitorController
import icons

class PDFSignatureApp:
    def __init__(self, root, pdf_paths):
        self.root = root
        self.root.title("Assinador de PDF - Selecione a Área")
        self.root.geometry("1024x768")
        self.root.configure(bg=BG_COLOR)
        
        # Gerenciamento de Múltiplos Arquivos
        self.files_data = []
        for path in pdf_paths:
            try:
                self.files_data.append({
                    'path': path,
                    'doc': fitz.open(path),
                    'signatures': {} # {page_num: [sig_dict]}
                })
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao abrir {path}:\n{e}")
        
        if not self.files_data:
            root.destroy()
            return

        self.current_file_index = 0
        
        # Variáveis do Arquivo Atual (serão atualizadas por load_current_file)
        self.pdf_path = None
        self.doc = None
        self.placed_signatures = None
        
        self.zoom_level = 1.5
        
        config = ConfigManager.load_config()
        self.pen_width = config.get("pen_width", 4)
        self.default_rect_width = config.get("default_rect_width", 200)
        self.default_rect_height = config.get("default_rect_height", 100)
        self.smoothing_level = config.get("smoothing_level", 2)
        self.signature_color = config.get("signature_color", "black")
        self.save_folder = config.get("save_folder", "")
        
        # Controle de Monitor
        self.monitor_controller = MonitorController()
        self.monitor_controller.activate_duplicate_mode()
        
        # Forçar janela para frente
        self.root.lift()
        self.root.attributes('-topmost',True)
        self.root.after_idle(self.root.attributes,'-topmost',False)
        self.root.focus_force()
        
        # Variáveis de Seleção
        self.selection_start = None
        self.selection_rect = None
        self.pdf_rect_coords = None 
        
        # Variáveis de Interação
        self.selected_sig = None 
        self.interaction_mode = None 
        self.resize_handle = None 
        self.drag_data = None

        # Variáveis de Renderização
        self.page_images = [] 
        self.page_offsets = [] 
        self.page_dims = [] 
        self.PAGE_SPACING = 20
        
        # Layout Principal
        self.create_menu()
        self.create_widgets()
        
        # Carregar primeiro arquivo
        self.load_current_file()
        
        self.root.bind("<Delete>", self.delete_signature)

    def load_current_file(self):
        data = self.files_data[self.current_file_index]
        self.pdf_path = data['path']
        self.doc = data['doc']
        self.placed_signatures = data['signatures']
        
        # Atualizar título e label
        filename = os.path.basename(self.pdf_path)
        self.lbl_filename.config(text=f"{filename} ({self.current_file_index + 1}/{len(self.files_data)})")
        
        # Resetar seleção
        self.selected_sig = None
        self.selection_rect = None
        self.btn_assinar.config(state="disabled")
        
        self.render_document()

    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        config_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Configurações", menu=config_menu)
        
        config_menu.add_command(label="Espessura da Caneta", command=self.change_pen_width)
        config_menu.add_command(label="Tamanho Padrão da Caixa", command=self.change_default_rect_size)
        config_menu.add_command(label="Nível de Suavização", command=self.change_smoothing_level)
        
        color_menu = tk.Menu(config_menu, tearoff=0)
        config_menu.add_cascade(label="Cor da Assinatura", menu=color_menu)
        color_menu.add_command(label="Preto", command=lambda: self.change_signature_color("black"))
        color_menu.add_command(label="Azul", command=lambda: self.change_signature_color("blue"))
        
        config_menu.add_separator()
        config_menu.add_command(label="Pasta de Salvamento Padrão", command=self.change_save_folder)

    def change_signature_color(self, color):
        self.signature_color = color
        self.save_config()
        messagebox.showinfo("Configuração", f"Cor da assinatura alterada para: {'Preto' if color == 'black' else 'Azul'}")

    def change_save_folder(self):
        folder = filedialog.askdirectory(title="Selecione a Pasta de Salvamento Padrão", initialdir=self.save_folder or "/")
        if folder:
            self.save_folder = folder
            self.save_config()
            messagebox.showinfo("Configuração", f"Pasta de salvamento definida para:\n{folder}")

    def change_smoothing_level(self):
        level = simpledialog.askinteger("Nível de Suavização", "Digite o nível (1-5):\n1=Sem suavização, 5=Máxima", 
                                        parent=self.root, minvalue=1, maxvalue=5, initialvalue=self.smoothing_level)
        if level:
            self.smoothing_level = level
            self.save_config()

    def change_default_rect_size(self):
        w = simpledialog.askinteger("Largura da Caixa", "Digite a largura (50-1000):", 
                                    parent=self.root, minvalue=50, maxvalue=1000, initialvalue=self.default_rect_width)
        if w:
            h = simpledialog.askinteger("Altura da Caixa", "Digite a altura (20-1000):", 
                                        parent=self.root, minvalue=20, maxvalue=1000, initialvalue=self.default_rect_height)
            if h:
                self.default_rect_width = w
                self.default_rect_height = h
                self.save_config()

    def change_pen_width(self):
        new_width = simpledialog.askinteger("Espessura da Caneta", "Digite a espessura (1-20):", 
                                            parent=self.root, minvalue=1, maxvalue=20, initialvalue=self.pen_width)
        if new_width:
            self.pen_width = new_width
            self.save_config()

    def save_config(self):
        data = {
            "pen_width": self.pen_width,
            "default_rect_width": self.default_rect_width,
            "default_rect_height": self.default_rect_height,
            "smoothing_level": self.smoothing_level,
            "signature_color": self.signature_color,
            "save_folder": self.save_folder
        }
        ConfigManager.save_config(data)

    def create_widgets(self):
        # Toolbar
        toolbar = tk.Frame(self.root, bg=BTN_BG, height=60, pady=5)
        toolbar.pack(fill="x", side="top")
        
        # Carregar ícones
        self.icon_prev = icons.get_icon(icons.ICON_PREV)
        self.icon_next = icons.get_icon(icons.ICON_NEXT)
        self.icon_save = icons.get_icon(icons.ICON_SAVE)
        self.icon_print = icons.get_icon(icons.ICON_PRINT)
        self.icon_sign = icons.get_icon(icons.ICON_SIGN)
        self.icon_pdf = icons.get_icon(icons.ICON_PDF)

        # Esquerda: Fechar, Imprimir e Salvar
        frame_left = tk.Frame(toolbar, bg=BTN_BG)
        frame_left.pack(side="left", padx=10)
        
        tk.Button(frame_left, text="Fechar", command=self.return_to_welcome, 
                  bg="#d32f2f", fg="white", relief="flat", font=("Segoe UI", 10, "bold"), padx=10).pack(side="left", padx=5)
        
        tk.Button(frame_left, image=self.icon_print, text=" Imprimir", compound="left", command=self.print_pdf, 
                  bg=BTN_BG, fg=FG_COLOR, relief="flat", font=("Segoe UI", 10, "bold")).pack(side="left", padx=5)
        
        tk.Button(frame_left, image=self.icon_save, text=" Salvar", compound="left", command=self.save_pdf, 
                  bg=BTN_BG, fg=FG_COLOR, relief="flat", font=("Segoe UI", 10, "bold")).pack(side="left", padx=5)

        # Centro: Navegação de Arquivos
        frame_center = tk.Frame(toolbar, bg=BTN_BG)
        frame_center.pack(side="left", expand=True)
        
        tk.Button(frame_center, image=self.icon_prev, command=self.prev_file, bg=BTN_BG, relief="flat").pack(side="left", padx=10)
        self.lbl_filename = tk.Label(frame_center, text="Arquivo", image=self.icon_pdf, compound="left", bg=BTN_BG, fg=FG_COLOR, font=("Segoe UI", 12, "bold"))
        self.lbl_filename.pack(side="left", padx=10)
        tk.Button(frame_center, image=self.icon_next, command=self.next_file, bg=BTN_BG, relief="flat").pack(side="left", padx=10)
        
        # Direita: Assinar
        frame_right = tk.Frame(toolbar, bg=BTN_BG)
        frame_right.pack(side="right", padx=10)
        
        self.btn_assinar = tk.Button(frame_right, image=self.icon_sign, text=" ASSINAR", compound="left", command=self.open_signature_modal, 
                                     bg="#007acc", fg="white", font=("Segoe UI", 10, "bold"), state="disabled", relief="flat", padx=10)
        self.btn_assinar.pack(side="right")

        # Container com Scrollbar para o Canvas
        self.container = tk.Frame(self.root, bg=BG_COLOR)
        self.container.pack(fill="both", expand=True)
        
        self.canvas = tk.Canvas(self.container, bg="#333333", cursor="tcross", highlightthickness=0)
        self.v_scroll = tk.Scrollbar(self.container, orient="vertical", command=self.canvas.yview)
        self.h_scroll = tk.Scrollbar(self.container, orient="horizontal", command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=self.v_scroll.set, xscrollcommand=self.h_scroll.set)
        
        self.v_scroll.pack(side="right", fill="y")
        self.h_scroll.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # Eventos do Mouse no Canvas
        self.canvas.bind("<Button-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind("<Configure>", self.on_canvas_configure)

    def prev_file(self):
        if self.current_file_index > 0:
            self.current_file_index -= 1
            self.load_current_file()

    def next_file(self):
        if self.current_file_index < len(self.files_data) - 1:
            self.current_file_index += 1
            self.load_current_file()

    def render_document(self):
        self.canvas.delete("all")
        self.page_images = []
        self.page_offsets = []
        self.page_dims = []
        
        canvas_width = self.canvas.winfo_width()
        if canvas_width <= 1: canvas_width = 1024 
        
        current_y = self.PAGE_SPACING
        max_width = 0
        
        for i in range(len(self.doc)):
            page = self.doc[i]
            mat = fitz.Matrix(self.zoom_level, self.zoom_level)
            pix = page.get_pixmap(matrix=mat)
            
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            photo = ImageTk.PhotoImage(img)
            self.page_images.append(photo)
            
            if canvas_width > pix.width:
                x_offset = (canvas_width - pix.width) // 2
            else:
                x_offset = 0
            
            self.canvas.create_image(x_offset, current_y, image=photo, anchor="nw")
            self.canvas.create_text(x_offset - 10, current_y, text=f"Pág {i+1}", anchor="ne", fill="white", font=("Segoe UI", 10))
            
            self.page_offsets.append((x_offset, current_y))
            self.page_dims.append((pix.width, pix.height))
            
            current_y += pix.height + self.PAGE_SPACING
            max_width = max(max_width, pix.width)
            
        self.canvas.config(scrollregion=(0, 0, max_width, current_y))
        self.render_signatures()

    def on_canvas_configure(self, event):
        self.render_document()

    def get_page_at_coords(self, cy):
        for i, (offset_x, offset_y) in enumerate(self.page_offsets):
            w, h = self.page_dims[i]
            if offset_y <= cy <= offset_y + h:
                return i, offset_x, offset_y, w, h
        return None

    def render_signatures(self):
        self.canvas.delete("signature")
        self.canvas.delete("handle")
        self.canvas.delete("selection_border")
        
        for page_num, signatures in self.placed_signatures.items():
            if page_num >= len(self.page_offsets): continue
            
            off_x, off_y = self.page_offsets[page_num]
            
            for sig in signatures:
                x = sig['x'] * self.zoom_level + off_x
                y = sig['y'] * self.zoom_level + off_y
                w = sig['width'] * self.zoom_level
                h = sig['height'] * self.zoom_level
                
                img_resized = sig['image'].resize((int(w), int(h)), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img_resized)
                sig['photo_ref'] = photo 
                
                self.canvas.create_image(x, y, image=photo, anchor="nw", tags=("signature", sig['id']))
                
                if self.selected_sig and self.selected_sig['id'] == sig['id']:
                    self.canvas.create_rectangle(x, y, x+w, y+h, outline="#007acc", width=2, tags="selection_border")
                    self.draw_handles(x, y, w, h)

    def draw_handles(self, x, y, w, h):
        size = 8
        handles = {
            'nw': (x, y), 'ne': (x+w, y),
            'sw': (x, y+h), 'se': (x+w, y+h)
        }
        for name, (hx, hy) in handles.items():
            self.canvas.create_rectangle(hx-size/2, hy-size/2, hx+size/2, hy+size/2, 
                fill="#007acc", outline="white", tags=("handle", name))
            
    def on_mouse_wheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def on_double_click(self, event):
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        
        clicked_sig = None
        
        for page_num, signatures in self.placed_signatures.items():
            if page_num >= len(self.page_offsets): continue
            off_x, off_y = self.page_offsets[page_num]
            
            for sig in reversed(signatures):
                x = sig['x'] * self.zoom_level + off_x
                y = sig['y'] * self.zoom_level + off_y
                w = sig['width'] * self.zoom_level
                h = sig['height'] * self.zoom_level
                
                if x <= cx <= x+w and y <= cy <= y+h:
                    clicked_sig = sig
                    break
            if clicked_sig: break
        
        if clicked_sig:
            self.selected_sig = clicked_sig
            self.render_signatures()
        else:
            page_info = self.get_page_at_coords(cy)
            if page_info:
                page_num, off_x, off_y, page_w, page_h = page_info
                
                if off_x <= cx <= off_x + page_w:
                    w, h = self.default_rect_width, self.default_rect_height
                    x0 = cx - w/2
                    y0 = cy - h/2
                    x1 = cx + w/2
                    y1 = cy + h/2
                    
                    if self.selection_rect:
                        self.canvas.delete(self.selection_rect)
                    
                    self.selection_rect = self.canvas.create_rectangle(
                        x0, y0, x1, y1,
                        outline="red", width=2, dash=(4, 2)
                    )
                    
                    rel_x0 = x0 - off_x
                    rel_y0 = y0 - off_y
                    rel_x1 = x1 - off_x
                    rel_y1 = y1 - off_y
                    
                    self.pdf_rect_coords = (page_num, rel_x0, rel_y0, rel_x1, rel_y1)
                    self.btn_assinar.config(state="normal")
                    
                    self.selected_sig = None
                    self.render_signatures()

    def delete_signature(self, event):
        if self.selected_sig:
            for page_num, signatures in self.placed_signatures.items():
                if self.selected_sig in signatures:
                    signatures.remove(self.selected_sig)
                    break
            self.selected_sig = None
            self.render_signatures()

    def on_mouse_down(self, event):
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        
        if self.selected_sig:
            items = self.canvas.find_overlapping(cx-1, cy-1, cx+1, cy+1)
            for item in items:
                tags = self.canvas.gettags(item)
                if "handle" in tags:
                    self.interaction_mode = 'resize'
                    self.resize_handle = tags[1] 
                    page_offset = (0,0)
                    for pn, sigs in self.placed_signatures.items():
                        if self.selected_sig in sigs:
                            page_offset = self.page_offsets[pn]
                            break
                            
                    self.drag_data = {'x': cx, 'y': cy, 'orig_rect': self.selected_sig.copy(), 'page_offset': page_offset}
                    return

            page_num = -1
            for pn, sigs in self.placed_signatures.items():
                if self.selected_sig in sigs:
                    page_num = pn
                    break
            
            if page_num != -1:
                off_x, off_y = self.page_offsets[page_num]
                sig = self.selected_sig
                x = sig['x'] * self.zoom_level + off_x
                y = sig['y'] * self.zoom_level + off_y
                w = sig['width'] * self.zoom_level
                h = sig['height'] * self.zoom_level
                
                if x <= cx <= x+w and y <= cy <= y+h:
                    self.interaction_mode = 'move'
                    self.drag_data = {'x': cx, 'y': cy, 'orig_x': sig['x'], 'orig_y': sig['y']}
                    return

        self.interaction_mode = 'select'
        self.selected_sig = None 
        self.render_signatures()
        
        self.selection_start = (cx, cy)
        
        if self.selection_rect:
            self.canvas.delete(self.selection_rect)
            self.selection_rect = None
            self.btn_assinar.config(state="disabled")

    def on_mouse_drag(self, event):
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        
        if self.interaction_mode == 'move' and self.selected_sig:
            dx = (cx - self.drag_data['x']) / self.zoom_level
            dy = (cy - self.drag_data['y']) / self.zoom_level
            
            self.selected_sig['x'] = self.drag_data['orig_x'] + dx
            self.selected_sig['y'] = self.drag_data['orig_y'] + dy
            self.render_signatures()
            return

        if self.interaction_mode == 'resize' and self.selected_sig:
            orig = self.drag_data['orig_rect']
            dx = (cx - self.drag_data['x']) / self.zoom_level
            dy = (cy - self.drag_data['y']) / self.zoom_level
            
            handle = self.resize_handle
            
            if 'e' in handle: self.selected_sig['width'] = max(10, orig['width'] + dx)
            if 's' in handle: self.selected_sig['height'] = max(10, orig['height'] + dy)
            if 'w' in handle:
                new_w = max(10, orig['width'] - dx)
                self.selected_sig['x'] = orig['x'] + (orig['width'] - new_w)
                self.selected_sig['width'] = new_w
            if 'n' in handle:
                new_h = max(10, orig['height'] - dy)
                self.selected_sig['y'] = orig['y'] + (orig['height'] - new_h)
                self.selected_sig['height'] = new_h
                
            self.render_signatures()
            return

        if not self.selection_start: return
        
        if self.selection_rect:
            self.canvas.coords(self.selection_rect, self.selection_start[0], self.selection_start[1], cx, cy)
        else:
            self.selection_rect = self.canvas.create_rectangle(
                self.selection_start[0], self.selection_start[1], cx, cy,
                outline="red", width=2, dash=(4, 2)
            )

    def on_mouse_up(self, event):
        self.interaction_mode = None
        self.drag_data = None
        
        if not self.selection_start: return
        
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        
        x0, x1 = sorted([self.selection_start[0], cx])
        y0, y1 = sorted([self.selection_start[1], cy])
        
        center_y = (y0 + y1) / 2
        page_info = self.get_page_at_coords(center_y)
        
        if page_info:
            page_num, off_x, off_y, page_w, page_h = page_info
            
            rel_x0 = x0 - off_x
            rel_y0 = y0 - off_y
            rel_x1 = x1 - off_x
            rel_y1 = y1 - off_y
            
            if (rel_x1 - rel_x0) > 10 and (rel_y1 - rel_y0) > 10:
                self.pdf_rect_coords = (page_num, rel_x0, rel_y0, rel_x1, rel_y1)
                self.btn_assinar.config(state="normal")
            else:
                if self.selection_rect:
                    self.canvas.delete(self.selection_rect)
                self.btn_assinar.config(state="disabled")
        else:
            if self.selection_rect:
                self.canvas.delete(self.selection_rect)
            self.btn_assinar.config(state="disabled")
            
        self.selection_start = None

    def open_signature_modal(self):
        SignatureOverlay(self.root, self.apply_signature, pen_width=self.pen_width, smoothing_factor=self.smoothing_level, pen_color=self.signature_color)

    def apply_signature(self, sig_image):
        if not self.pdf_rect_coords: return
        
        page_num, x0, y0, x1, y1 = self.pdf_rect_coords
        
        try:
            gray = sig_image.convert('L')
            inverted = ImageOps.invert(gray)
            bbox = inverted.getbbox()
            if bbox:
                left, top, right, bottom = bbox
                margin = 50
                left = max(0, left - margin)
                top = max(0, top - margin)
                right = min(sig_image.width, right + margin)
                bottom = min(sig_image.height, bottom + margin)
                sig_image = sig_image.crop((left, top, right, bottom))
        except Exception as e:
            print(f"Erro ao recortar imagem: {e}")

        pdf_x0 = x0 / self.zoom_level
        pdf_y0 = y0 / self.zoom_level
        pdf_x1 = x1 / self.zoom_level
        pdf_y1 = y1 / self.zoom_level
        
        if page_num not in self.placed_signatures:
            self.placed_signatures[page_num] = []
            
        new_sig = {
            'id': str(uuid.uuid4()),
            'image': sig_image,
            'x': pdf_x0,
            'y': pdf_y0,
            'width': pdf_x1 - pdf_x0,
            'height': pdf_y1 - pdf_y0
        }
        
        self.placed_signatures[page_num].append(new_sig)
        
        if self.selection_rect:
            self.canvas.delete(self.selection_rect)
            self.selection_rect = None
            self.btn_assinar.config(state="disabled")
        
        self.render_signatures()

    def save_pdf(self):
        if self.save_folder and os.path.exists(self.save_folder):
            filename = os.path.basename(self.pdf_path)
            file_path = os.path.join(self.save_folder, filename)
        else:
            file_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
            
        if file_path:
            # Salvar em arquivo temporário primeiro para evitar corrupção e permitir overwrite
            try:
                fd, temp_path = tempfile.mkstemp(suffix=".pdf")
                os.close(fd)
                
                # Copia o doc atual para não alterar o original na memória se algo der errado
                doc_copy = fitz.open()
                doc_copy.insert_pdf(self.doc)
                
                for page_num, signatures in self.placed_signatures.items():
                    page = doc_copy[page_num]
                    for sig in signatures:
                        rect = fitz.Rect(sig['x'], sig['y'], sig['x'] + sig['width'], sig['y'] + sig['height'])
                        
                        img_byte_arr = io.BytesIO()
                        sig['image'].save(img_byte_arr, format='PNG')
                        img_bytes = img_byte_arr.getvalue()
                        
                        page.insert_image(rect, stream=img_bytes, keep_proportion=False)
                
                doc_copy.save(temp_path)
                doc_copy.close()
                
                # Se for o mesmo arquivo, precisamos fechar o doc atual antes de substituir
                if os.path.abspath(file_path) == os.path.abspath(self.pdf_path):
                    self.doc.close()
                    try:
                        os.replace(temp_path, file_path)
                    except OSError as e:
                        messagebox.showerror("Erro", f"Não foi possível salvar sobre o arquivo original:\n{e}")
                        # Tentar reabrir o original
                        self.doc = fitz.open(self.pdf_path)
                        return
                    
                    # Reabrir o arquivo
                    self.doc = fitz.open(self.pdf_path)
                    self.render_document()
                else:
                    # Se for outro arquivo, apenas movemos o temp
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    os.rename(temp_path, file_path)
                
                messagebox.showinfo("Sucesso", f"Salvo em:\n{file_path}")
                
                # Desligar monitor após salvar (solicitado pelo usuário)
                self.monitor_controller.activate_disconnect_mode()
                
            except Exception as e:
                messagebox.showerror("Erro ao Salvar", f"Ocorreu um erro:\n{e}")

    def print_pdf(self):
        try:
            fd, temp_path = tempfile.mkstemp(suffix=".pdf")
            os.close(fd)
            
            merged_doc = fitz.open()
            
            # Processar todos os arquivos carregados
            for data in self.files_data:
                doc_copy = fitz.open()
                doc_copy.insert_pdf(data['doc'])
                
                signatures = data['signatures']
                
                for page_num, sigs in signatures.items():
                    # Garantir que a página existe
                    if page_num < len(doc_copy):
                        page = doc_copy[page_num]
                        for sig in sigs:
                            rect = fitz.Rect(sig['x'], sig['y'], sig['x'] + sig['width'], sig['y'] + sig['height'])
                            
                            img_byte_arr = io.BytesIO()
                            sig['image'].save(img_byte_arr, format='PNG')
                            img_bytes = img_byte_arr.getvalue()
                            
                            page.insert_image(rect, stream=img_bytes, keep_proportion=False)
                
                merged_doc.insert_pdf(doc_copy)
                doc_copy.close()
            
            merged_doc.save(temp_path)
            merged_doc.close()
            
            try:
                os.startfile(temp_path, "print")
            except OSError as e:
                if getattr(e, 'winerror', 0) == 1155: # No application associated for 'print'
                    # Fallback: Open the file so user can print manually
                    os.startfile(temp_path)
                    messagebox.showinfo("Impressão", "Não foi possível enviar direto para a impressora.\nO arquivo foi aberto para você imprimir.")
                else:
                    raise e
            
            # Desligar monitor e voltar para tela inicial
            self.return_to_welcome()
            
        except Exception as e:
            messagebox.showerror("Erro de Impressão", f"Não foi possível imprimir:\n{e}")

    def return_to_welcome(self):
        self.monitor_controller.activate_disconnect_mode()
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Restaurar estado da janela para Welcome Screen
        self.root.state("normal")
        w = 600
        h = 400
        ws = self.root.winfo_screenwidth()
        hs = self.root.winfo_screenheight()
        x = (ws/2) - (w/2)
        y = (hs/2) - (h/2)
        self.root.geometry('%dx%d+%d+%d' % (w, h, x, y))
        
        WelcomeScreen(self.root)

    def on_closing(self):
        self.monitor_controller.activate_disconnect_mode()
        self.root.destroy()

class WelcomeScreen:
    def __init__(self, root):
        self.root = root
        self.root.title("Assinador de PDF - Início")
        self.root.geometry("600x400")
        self.root.configure(bg=BG_COLOR)
        
        self.file_list = []
        self.icon_pdf = icons.get_icon(icons.ICON_PDF)
        
        # Título
        tk.Label(root, text="Bem-vindo ao Assinador de PDF", font=("Segoe UI", 16, "bold"), bg=BG_COLOR, fg=FG_COLOR).pack(pady=20)
        
        # Lista de Arquivos (Treeview para suportar ícones)
        frame_list = tk.Frame(root, bg=BG_COLOR)
        frame_list.pack(fill="both", expand=True, padx=20, pady=10)
        
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#333333", foreground="white", fieldbackground="#333333", font=("Segoe UI", 10))
        style.map("Treeview", background=[('selected', '#007acc')])
        
        self.tree = ttk.Treeview(frame_list, show="tree", selectmode="extended")
        self.tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = tk.Scrollbar(frame_list, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Botões
        frame_btns = tk.Frame(root, bg=BG_COLOR)
        frame_btns.pack(fill="x", padx=20, pady=20)
        
        tk.Button(frame_btns, text="Adicionar Arquivos", command=self.add_files, 
                  bg=BTN_BG, fg=FG_COLOR, font=("Segoe UI", 10), relief="flat", padx=10, pady=5).pack(side="left")
        
        tk.Button(frame_btns, text="Remover Selecionado", command=self.remove_file, 
                  bg=BTN_BG, fg=FG_COLOR, font=("Segoe UI", 10), relief="flat", padx=10).pack(side="left", padx=10)
        
        tk.Button(frame_btns, text="INICIAR ASSINATURA", command=self.start_app, 
                  bg="#007acc", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=5).pack(side="right")

    def add_files(self):
        paths = filedialog.askopenfilenames(title="Selecione os PDFs", filetypes=[("Arquivos PDF", "*.pdf")])
        for path in paths:
            if path not in self.file_list:
                self.file_list.append(path)
                self.tree.insert("", "end", text=f" {os.path.basename(path)}", image=self.icon_pdf, values=(path,))

    def remove_file(self):
        selection = self.tree.selection()
        for item in selection:
            path = self.tree.item(item, "values")[0]
            if path in self.file_list:
                self.file_list.remove(path)
            self.tree.delete(item)

    def start_app(self):
        if not self.file_list:
            messagebox.showwarning("Aviso", "Adicione pelo menos um arquivo PDF.")
            return
            
        # Limpar tela atual
        for widget in self.root.winfo_children():
            widget.destroy()
            
        # Iniciar App Principal
        self.root.state("zoomed")
        app = PDFSignatureApp(self.root, self.file_list)
        self.root.protocol("WM_DELETE_WINDOW", app.on_closing)

if __name__ == "__main__":
    root = tk.Tk()
    # Centralizar janela inicial
    w = 600
    h = 400
    ws = root.winfo_screenwidth()
    hs = root.winfo_screenheight()
    x = (ws/2) - (w/2)
    y = (hs/2) - (h/2)
    root.geometry('%dx%d+%d+%d' % (w, h, x, y))
    
    WelcomeScreen(root)
    root.mainloop()