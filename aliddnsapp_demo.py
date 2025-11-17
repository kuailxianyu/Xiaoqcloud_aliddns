import tkinter as tk
from tkinter import ttk, scrolledtext
import threading, time, requests, hashlib, os, json
import pystray
from PIL import Image, ImageDraw
import ctypes
import winreg
#小Q云数据 https://cloud.xqyidc.xyz/
API_URL = "https://aliddnsapi.xqyidc.xyz/api.php"  # 修改为你的 API 地址

# 配置文件路径
CONFIG_FILE = os.path.join(os.path.expanduser("~"), "xqyidc_ddns_config.json")

# ------------------- 配置加载与保存 -------------------
def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_config(data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print("保存配置失败:", e)

# ------------------- Windows开机自启 -------------------
def set_autostart(enable=True):
    exe_path = os.path.abspath(__file__)
    reg_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE)
        if enable:
            winreg.SetValueEx(key, "DDNSClient", 0, winreg.REG_SZ, exe_path)
        else:
            try:
                winreg.DeleteValue(key, "DDNSClient")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print("设置开机启动失败:", e)
        return False

# ------------------- Windows气泡提示 -------------------
def show_balloon(title, msg):
    try:
        ctypes.windll.user32.MessageBoxW(0, msg, title, 0)
    except:
        pass

# ------------------- DDNS客户端 -------------------
class DDNSClient:
    def __init__(self, root):
        self.root = root
        self.root.title("小Q云数据 DDNS客户端")
        self.root.geometry("500x420")
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)
        self.root.bind("<Unmap>", self.on_minimize)

        self.running = False
        self.last_ip = None
        self.current_ip = "未知"

        # 输入框
        frame = tk.Frame(root, padx=10, pady=10)
        frame.pack(fill='x')

        tk.Label(frame, text="域名ID:", width=12, anchor='e').grid(row=0, column=0, pady=5)
        self.record_id_entry = tk.Entry(frame, width=30)
        self.record_id_entry.grid(row=0, column=1, pady=5)

        tk.Label(frame, text="Key:", width=12, anchor='e').grid(row=1, column=0, pady=5)
        self.key_entry = tk.Entry(frame, width=30)
        self.key_entry.grid(row=1, column=1, pady=5)

        tk.Label(frame, text="记录类型:", width=12, anchor='e').grid(row=2, column=0, pady=5)
        self.type_var = tk.StringVar(value="A")
        ttk.Combobox(frame, textvariable=self.type_var, values=["A","AAAA"], width=28).grid(row=2, column=1, pady=5)

        tk.Label(frame, text="更新间隔(秒):", width=12, anchor='e').grid(row=3, column=0, pady=5)
        self.interval_entry = tk.Entry(frame, width=30)
        self.interval_entry.grid(row=3, column=1, pady=5)

        self.autostart_var = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="开机自启动", variable=self.autostart_var).grid(row=4,column=1,sticky='w', pady=5)

        # 日志
        log_frame = tk.Frame(root, padx=10, pady=5)
        log_frame.pack(fill='both', expand=True)
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, state='disabled', font=("Consolas",10))
        self.log_text.pack(fill='both', expand=True)

        # 按钮
        btn_frame = tk.Frame(root, pady=10)
        btn_frame.pack()
        self.start_btn = tk.Button(btn_frame, text="启动", width=15, bg="#4CAF50", fg="white", command=self.start)
        self.start_btn.grid(row=0, column=0, padx=10)
        self.stop_btn = tk.Button(btn_frame, text="停止", width=15, bg="#f44336", fg="white", command=self.stop)
        self.stop_btn.grid(row=0, column=1, padx=10)

        # 托盘
        threading.Thread(target=self.create_tray_icon, daemon=True).start()

        # 加载配置
        self.load_user_config()

    # ------------------- 托盘 -------------------
    def create_tray_icon(self):
        image = Image.new('RGB', (64,64), (0,128,255))
        draw = ImageDraw.Draw(image)
        draw.rectangle((16,16,48,48), fill='white')

        menu = pystray.Menu(
            pystray.MenuItem('打开', lambda: self.show_window()),
            pystray.MenuItem('退出', lambda: self.exit_app())
        )
        self.icon = pystray.Icon("DDNS客户端", image, "小Q云 DDNS客户端", menu)
        self.icon.run()

    def hide_window(self):
        self.root.withdraw()

    def on_minimize(self, event):
        if self.root.state() == "iconic":
            self.hide_window()

    def show_window(self):
        self.root.after(0, self.root.deiconify)
        self.root.after(0, self.root.lift)

    def exit_app(self):
        self.running = False
        if hasattr(self,'icon'):
            self.icon.stop()
        self.root.quit()
        self.root.destroy()

    # ------------------- 配置 -------------------
    def load_user_config(self):
        cfg = load_config()
        self.record_id_entry.insert(0, cfg.get("record_id",""))
        self.key_entry.insert(0, cfg.get("key",""))
        self.type_var.set(cfg.get("type","A"))
        self.interval_entry.insert(0,str(cfg.get("interval",300)))
        self.autostart_var.set(cfg.get("autostart", False))
        if self.autostart_var.get():
            set_autostart(True)

    def save_user_config(self):
        data = {
            "record_id": self.record_id_entry.get().strip(),
            "key": self.key_entry.get().strip(),
            "type": self.type_var.get(),
            "interval": int(self.interval_entry.get()),
            "autostart": self.autostart_var.get()
        }
        save_config(data)
        set_autostart(self.autostart_var.get())

    # ------------------- 启动/停止 -------------------
    def start(self):
        if self.running: return
        self.running = True
        self.log("客户端启动","info")
        self.save_user_config()
        threading.Thread(target=self.run, daemon=True).start()

    def stop(self):
        self.running = False
        self.log("客户端停止","info")

    # ------------------- DDNS主循环 -------------------
    def run(self):
        while self.running:
            record_id = self.record_id_entry.get().strip()
            key = self.key_entry.get().strip()
            rec_type = self.type_var.get()
            try:
                interval = int(self.interval_entry.get())
            except:
                interval = 300

            try:
                ip_url = "https://api.ipify.org" if rec_type=="A" else "https://api6.ipify.org"
                ip = requests.get(ip_url, timeout=5).text.strip()
            except Exception as e:
                self.log(f"获取IP失败: {e}","error")
                time.sleep(interval)
                continue

            self.current_ip = ip
            if ip != self.last_ip:
                self.last_ip = ip
                timestamp = str(int(time.time()))
                sign_str = record_id + rec_type + ip + timestamp + key
                sign = hashlib.md5(sign_str.encode()).hexdigest()
                data = {
                    "record_id": record_id,
                    "type": rec_type,
                    "value": ip,
                    "timestamp": timestamp,
                    "sign": sign
                }
                try:
                    resp = requests.post(API_URL,data=data,timeout=10).json()
                    if resp.get("code")==200:
                        self.log(f"更新成功: {ip}","success")
                        show_balloon("DDNS更新成功", f"{record_id} -> {ip}")
                    else:
                        self.log(f"更新失败: {resp.get('msg')}","error")
                        show_balloon("DDNS更新失败", f"{resp.get('msg')}")
                except Exception as e:
                    self.log(f"请求失败: {e}","error")
                    show_balloon("DDNS请求失败", str(e))
            else:
                self.log(f"IP未变化: {ip}","info")
            time.sleep(interval)

    # ------------------- 日志 -------------------
    def log(self,text,level="info"):
        self.log_text.config(state='normal')
        color={"info":"blue","success":"green","error":"red"}.get(level,"black")
        self.log_text.insert(tk.END,text+"\n",level)
        self.log_text.tag_config(level,foreground=color)
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')

# ------------------- 主程序 -------------------
if __name__=="__main__":
    root = tk.Tk()
    app = DDNSClient(root)
    root.mainloop()
