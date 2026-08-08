import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from resume_analyzer import analyze_resume, format_result, read_text_from_file


class ResumeAnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Intelligent Resume Analyzer")
        self.root.geometry("800x600")

        tk.Label(root, text="Job Description", font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
        self.jd_text = tk.Text(root, height=8)
        self.jd_text.pack(fill="x", padx=10, pady=2)

        tk.Label(root, text="Resume File", font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
        self.file_var = tk.StringVar()
        entry = tk.Entry(root, textvariable=self.file_var)
        entry.pack(fill="x", padx=10, pady=2)
        tk.Button(root, text="Browse", command=self.choose_file).pack(anchor="e", padx=10, pady=2)

        tk.Button(root, text="Analyze Resume", command=self.analyze, bg="#4CAF50", fg="white").pack(pady=10)

        self.score_label = tk.Label(root, text="Score: 0%", font=("Arial", 14, "bold"), fg="#2E7D32")
        self.score_label.pack(anchor="w", padx=10, pady=(0, 4))
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(root, variable=self.progress_var, maximum=1.0)
        self.progress_bar.pack(fill="x", padx=10, pady=(0, 8))

        self.result_text = tk.Text(root, height=16)
        self.result_text.pack(fill="both", expand=True, padx=10, pady=10)

    def choose_file(self):
        path = filedialog.askopenfilename(filetypes=[("Text/Word files", "*.txt *.docx"), ("All files", "*.*")])
        if path:
            self.file_var.set(path)

    def analyze(self):
        jd_text = self.jd_text.get("1.0", tk.END).strip()
        resume_path = self.file_var.get().strip()

        if not jd_text:
            messagebox.showerror("Input Error", "Please enter a job description.")
            return

        if not resume_path or not os.path.exists(resume_path):
            messagebox.showerror("Input Error", "Please select a valid resume file.")
            return

        try:
            resume_text = read_text_from_file(resume_path)
            result = analyze_resume(jd_text, resume_text)
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return

        self.progress_var.set(result["score"])
        self.score_label.config(text=f"Score: {result['score'] * 100:.0f}%")
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, format_result(result))


if __name__ == "__main__":
    root = tk.Tk()
    ResumeAnalyzerApp(root)
    root.mainloop()
