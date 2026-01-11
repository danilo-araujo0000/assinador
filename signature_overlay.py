import tkinter as tk
from PIL import Image, ImageDraw
from config import BG_COLOR

class SignatureOverlay(tk.Frame):
    """
    Modal de assinatura na mesma tela (Overlay).
    Cobre a tela inteira com um fundo semitransparente (simulado) e coloca a área de assinatura no centro.
    """
    def __init__(self, parent, on_confirm, pen_width=4, smoothing_factor=2, pen_color="black"):
        super().__init__(parent, bg=BG_COLOR)
        self.on_confirm_callback = on_confirm
        self.pen_width = pen_width
        self.smoothing_factor = smoothing_factor
        self.pen_color = pen_color
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        
        # Container centralizado para a área de assinatura
        self.container = tk.Frame(self, bg="white", padx=2, pady=2)
        self.container.place(relx=0.5, rely=0.5, anchor="center", width=800, height=500)
        
        # Título
        tk.Label(self.container, text="Faça sua Assinatura", font=("Segoe UI", 16), bg="white", fg="#333").pack(pady=15)
        
        # Canvas para desenho
        self.canvas = tk.Canvas(self.container, bg="white", cursor="cross", highlightthickness=1, highlightbackground="#ccc")
        self.canvas.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Imagem PIL para desenhar em memória (com supersampling)
        self.base_width = 760
        self.base_height = 350
        self.image_pil = Image.new("RGB", (self.base_width * self.smoothing_factor, self.base_height * self.smoothing_factor), "white")
        self.draw = ImageDraw.Draw(self.image_pil)
        
        # Botões
        frame_btn = tk.Frame(self.container, bg="white")
        frame_btn.pack(fill="x", pady=20, padx=20)
        
        tk.Button(frame_btn, text="Confirmar", command=self.confirmar, 
                  bg="#28a745", fg="white", font=("Segoe UI", 10, "bold"), padx=20, relief="flat").pack(side="right", padx=5)
        tk.Button(frame_btn, text="Limpar (F6)", command=self.limpar, 
                  bg="#ffc107", fg="black", font=("Segoe UI", 10), padx=20, relief="flat").pack(side="right", padx=5)
        tk.Button(frame_btn, text="Cancelar", command=self.destroy, 
                  bg="#dc3545", fg="white", font=("Segoe UI", 10), padx=20, relief="flat").pack(side="left", padx=5)

        # Eventos de desenho
        self.last_point = None
        self.canvas.bind("<Button-1>", self.start_draw)
        self.canvas.bind("<B1-Motion>", self.drawing)
        self.canvas.bind("<ButtonRelease-1>", self.stop_draw)
        
        # Foca no frame para capturar eventos se necessário
        self.focus_set()
        
        # Bind da tecla F6 para limpar
        self.bind_all("<F6>", self.limpar)

    def start_draw(self, event):
        self.last_point = (event.x, event.y)

    def drawing(self, event):
        if self.last_point:
            x, y = event.x, event.y
            # Desenha no Canvas (visualização)
            self.canvas.create_line(self.last_point[0], self.last_point[1], x, y, 
                                    fill=self.pen_color, width=self.pen_width, capstyle=tk.ROUND, smooth=True)
            
            # Desenha na imagem PIL (com escala)
            start = (self.last_point[0] * self.smoothing_factor, self.last_point[1] * self.smoothing_factor)
            end = (x * self.smoothing_factor, y * self.smoothing_factor)
            width = self.pen_width * self.smoothing_factor
            
            self.draw.line([start, end], fill=self.pen_color, width=width)
            self.last_point = (x, y)

    def stop_draw(self, event):
        self.last_point = None

    def limpar(self, event=None):
        self.canvas.delete("all")
        self.image_pil.paste("white", (0, 0, self.image_pil.width, self.image_pil.height))

    def confirmar(self):
        if self.on_confirm_callback:
            # Redimensiona para o tamanho original com alta qualidade (suavização)
            if self.smoothing_factor > 1:
                final_image = self.image_pil.resize((self.base_width, self.base_height), Image.Resampling.LANCZOS)
            else:
                final_image = self.image_pil
            self.on_confirm_callback(final_image)
        self.destroy()

    def destroy(self):
        self.unbind_all("<F6>")
        super().destroy()
